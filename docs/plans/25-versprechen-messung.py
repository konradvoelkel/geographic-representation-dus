"""Rechnet die Zahlen von `25-versprechen.md` nach (Vorhaben 25, Stufe 1: Wahlprogramme und Versprechen).

    uv run python -I docs/plans/25-versprechen-messung.py absaetze              # Absätze der Programme (lokal)
    flock /media/konrad/xtraspace/georep/gpu-queue/gpu.lock \\
      uv run python -I docs/plans/25-versprechen-messung.py extrahieren          # Zusagen je Absatz (qwen3.6:27b)
    flock … uv run python -I docs/plans/25-versprechen-messung.py kandidaten     # Top 10 Vorgänge je Zusage
    uv run python -I docs/plans/25-versprechen-messung.py stichprobe             # b und c ziehen, Aufträge schreiben
    # danach: docs/plans/25-versprechen-kodierer.py (A und B), georep validate merge, Schlichtung
    uv run python -I docs/plans/25-versprechen-messung.py stichprobe-d           # Treffer für Teil d
    uv run python -I docs/plans/25-versprechen-messung.py stichprobe-e           # Anträge und Absätze für Teil e
    uv run python -I docs/plans/25-versprechen-messung.py auswertung             # Teile a bis e und Urteil

Die Texte der Programme sind urheberrechtlich geschützt (`docs/plans/25-quellen.md`): sie, die Absätze, die
Zusagesätze und die Aufträge liegen **nur lokal** unter `messdaten/25-versprechen/` und
`messdaten/kodierung/25-versprechen*/`. Ins Repo kommen Kennungen, Hashes, Codes und Zahlen
(`validierung/25-versprechen*/`).

Alles, was vor dem ersten Lauf feststand, steht hier als Konstante und in `25-versprechen.md`, § 9
(Commit „Regeln, Codebuecher und Skript fuer Vorhaben 25 vorab“): Dokumentliste, Absatzregel, Prompt der
Extraktion, Kandidatenregel, Schichten, Seeds und Größen, Nachziehregel für Teil d, Kriterium.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import Any

os.environ.setdefault("POLARS_MAX_THREADS", "4")
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from georep.enrich.embeddings import embedding_files, query_prompt  # noqa: E402
from georep.layout import Layout  # noqa: E402
from georep.ml.base import (  # noqa: E402
    EmbeddingUse,
    GenerationOptions,  # noqa: E402
    GenerationUse,
)
from georep.ml.batch import embed_texts, generate_texts, progress_log  # noqa: E402
from georep.ml.cache import ModelCache  # noqa: E402
from georep.ml.ollama import (  # noqa: E402
    client_from_settings,
    embedder_from_settings,
    generator_from_settings,
)
from georep.search.bm25 import Tokenizer, bm25_scores, ranking, rrf  # noqa: E402
from georep.search.query import word_index  # noqa: E402
from georep.search.vectors import normalise  # noqa: E402
from georep.settings import Settings, load_settings  # noqa: E402
from georep.stores import RawTextStore  # noqa: E402
from georep.validation.codebook import load_codebook  # noqa: E402
from georep.validation.measures import krippendorff_alpha, stratified_share, wilson_interval  # noqa: E402
from georep.validation.paths import ValidationPaths  # noqa: E402
from georep.validation.sample import allocate, rank, write_sample  # noqa: E402
from georep.validation.tasks import questions, write_assignment  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MESSDATEN = Path(os.environ.get("GEOREP_MESSDATEN", "/media/konrad/xtraspace/georep/messdaten"))
PROGRAMME = Path(
    os.environ.get("GEOREP_PROGRAMME", "/media/konrad/xtraspace/georep/fremddaten/programme")
)
LOKAL = MESSDATEN / "25-versprechen"  # Absätze, Zusagen, Kandidaten: nie ins Repo
KODIERUNG = MESSDATEN / "kodierung"
VALID = Path(
    os.environ.get("GEOREP_VALIDIERUNG", ROOT / "validierung")
)  # nur für Trockenläufe anders
PROJEKTE = {
    "b": "25-versprechen-zusagen",
    "c": "25-versprechen",
    "d": "25-versprechen-erfuellung",
    "e": "25-versprechen-recall",
}
PROFIL = "duesseldorf"

# ================================================================================================
# Vorab festgelegt (25-versprechen.md, § 9, 2026-11-29). Nicht nach einem Ergebnis ändern.
# ================================================================================================
# Hauptperiode 2020 bis 2025: Langfassungen der Programme 2020 und die Kooperationsvereinbarung vom
# Januar 2021; Kurzfassungen (SPD, LINKE) bleiben draußen, sie wiederholen die Langfassung.
# (Kennung, Partei oder Vereinbarung, Pfad unter fremddaten/programme)
DOKUMENTE: tuple[tuple[str, str, str], ...] = (
    ("cdu20", "CDU", "2020/cdu/wahlprogramm_cdu_duesseldorf_07-07-2020_12-30.txt"),
    ("spd20", "SPD", "2020/spd/Wahlprogramm2020-Final.txt"),
    (
        "gruene20",
        "GRÜNE",
        "2020/gruene/b90-gruene-kv-duesseldorf-wahlprogramm-kommunalwahl-2020.txt",
    ),
    ("fdp20", "FDP", "2020/fdp/fdp-kommunalwahlprogramm_2020.txt"),
    ("linke20", "LINKE", "2020/linke/programm.txt"),
    ("volt20", "Volt", "2020/volt/kommunalwahlprogramm_duesseldorf_2020.txt"),
    ("tsh20", "TIERSCHUTZ hier!", "2020/tierschutz-hier/Wahlprogramm-Duesseldorf.txt"),
    (
        "koop21",
        "Vereinbarung CDU/GRÜNE",
        "2020/vereinbarung-cdu-gruene/Koop-vereinbarung-CDU-GRUENE_2021-02.txt",
    ),
)
GRUPPEN = tuple(d[0] for d in DOKUMENTE)
PARTEI = {d[0]: d[1] for d in DOKUMENTE}
# Absatzregel: je Seite, Silbentrennung entfernt, Seitenzahlen und Kopfzeilen (gleiche kurze Zeile auf
# mindestens 5 Seiten) gestrichen; Block an Leerzeile oder Aufzählungszeichen; Blöcke unter MIN_ZEICHEN
# werden mit dem folgenden derselben Seite verbunden, Blöcke über MAX_ZEICHEN an Satzgrenzen in Stücke
# von höchstens MAX_ZEICHEN geteilt; Absätze unter KLEINSTER_ABSATZ Zeichen oder mit weniger als der Hälfte
# Buchstaben (Inhaltsverzeichnis) fallen weg.
MIN_ZEICHEN = 250
MAX_ZEICHEN = 900
KLEINSTER_ABSATZ = 80
KOPFZEILE_SEITEN = 5
# Extraktion (Prompt Fassung 25-zusagen-1): null bis drei Zusagen je Absatz
EXTRAKTION_PROMPT = "25-zusagen-1"
MODELL_EXTRAKTION = "qwen3.6:27b"
NUM_PREDICT = 500
CAP_CODES = (
    "1 Wirtschaft und Finanzen allgemein; 2 Bürgerrechte, Gleichstellung; 3 Gesundheit und Pflege; "
    "4 Landwirtschaft, Ernährung, Tierschutz; 5 Arbeit und Beschäftigung; 6 Bildung und Schule; "
    "7 Umwelt und Klima; 8 Energie; 9 Migration und Integration; 10 Verkehr; "
    "12 Recht, Ordnung, Kriminalität; 13 Soziales, Kinder, Jugend, Sport; "
    "14 Wohnen und Stadtentwicklung; 15 Wirtschaft, Handel, Tourismus, Bevölkerungsschutz; "
    "16 Verteidigung und Zivilschutz; 17 Wissenschaft, Technik, Kommunikation; "
    "18 Außenhandel und internationale Wirtschaft; 19 Internationales und Europa; "
    "20 Staat und Verwaltung; 21 Öffentliche Flächen, Grün und Wasser; 23 Kultur; 99 keines"
)
CODES = {c.split()[0] for c in CAP_CODES.split("; ")}
SYSTEM = (
    "Du liest Absätze aus dem Kommunalwahlprogramm einer Partei (oder der Kooperationsvereinbarung) für "
    "den Rat einer deutschen Großstadt und schreibst die darin enthaltenen Zusagen heraus. "
    "Antworte ausschließlich mit einem JSON-Objekt, ohne Text davor oder danach."
)
REGELN = (
    "Eine Zusage ist ein konkretes Vorhaben, das die Partei oder die Kooperation tun will, so dass sich "
    "später feststellen lässt, ob die Handlung geschah: ein Gegenstand (was) und eine Handlung der Stadt, "
    "des Rats oder der Verwaltung (bauen, einführen, abschaffen, erhöhen, fördern, einrichten, beenden, "
    "prüfen lassen). Menge und Frist sind nicht nötig. Keine Zusage sind eine Haltung oder ein Leitbild, "
    "ein Rückblick auf Erreichtes, die Beschreibung des Ist-Zustands, eine Forderung an Bund oder Land ohne "
    "eigene Handlung der Stadt, Kritik an anderen Parteien, eine Überschrift. "
    "Schlage null bis drei Zusagen vor, die der Absatz wirklich trägt, je in einem Satz in eigenen Worten "
    "(höchstens 200 Zeichen, ohne wörtliche Übernahme längerer Textstücke). Enthält der Absatz keine Zusage, "
    "ist die Liste leer. Gib je Zusage das Politikfeld an (Nummer aus: " + CAP_CODES + ").\n"
    'Antwortformat: {"zusagen": [{"satz": "...", "politikfeld": 10}]}'
)
# Kandidaten (Teil c): je Zusage die TIEFE nächsten Vorgänge der Hauptperiode, hybrid (BM25 und Einbettung,
# RRF) über die Einheiten von Vorhaben 18, nur Anträge und Beschlussvorlagen; je Vorgang (14) das beste
# Dokument; die Anfrage ist der Zusagesatz, die Partei zählt nicht.
POOL_INSTRUMENTE = (
    "antrag",
    "haushaltsantrag",
    "aenderungsantrag",
    "pruefauftrag",
    "beschlussvorlage",
)
TIEFE = 10
BAENDER = (("r1", 1, 1), ("r2-3", 2, 3), ("r4-10", 4, 10))
# Stichproben (Größe, Seed): vorab; gezogen wird mit georep.validation.sample.rank (SHA-256), equal.
N_B, SEED_B = 100, 2501
N_C, SEED_C = 100, 2502
N_KONTROLLE, SEED_KONTROLLE = 20, 2512
N_D, SEED_D = 30, 2503
N_E, SEED_E = 30, 2504
SEED_E_ANTRAEGE = 2514
E_TIEFE = 12  # Absätze je Antrag in der unabhängigen Tiefensuche
E_AB = "2021-01-19"  # Unterzeichnung der Kooperationsvereinbarung: Anträge ab diesem Tag
AUSSCHNITT = 3500
AUSSCHNITT_E = 2500
# Kriterium (25-versprechen.md, § 4 mit der Präzisierung in § 9)
KRIT_PRAEZISION = 0.8
KRIT_ALPHA = 0.7
KRIT_EXTRAKTION = 0.8
KRIT_KONTROLLE = 0.15
KRIT_ALPHA_ERFUELLUNG = 0.67


# --- Hilfen ----------------------------------------------------------------------------------------
def sha12(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def settings() -> Settings:
    return load_settings(cwd=ROOT, profile=PROFIL)


def paths_of(projekt: str) -> ValidationPaths:
    wurzel = Path(os.environ["GEOREP_VALIDATION__CODING_ROOT"])
    return ValidationPaths(projekt, VALID / projekt, wurzel / projekt)


def squeeze(text: str) -> str:
    text = text.replace("\f", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()


# --- Absätze ---------------------------------------------------------------------------------------
BULLET = re.compile(r"^\s*[•·▪●○■□◦►➢–]\s|^\s*[-]|^\s*-\s+\S")
PAGE_NUMBER = re.compile(r"^\s*(?:Seite\s+)?\d{1,3}(?:\s+\d{1,3})?\s*$")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-ZÄÖÜ„\"(])")


def seiten_bloecke(page: str, header: set[str]) -> list[str]:
    """Die Blöcke einer Seite: Silbentrennung entfernt, Kopfzeilen und Seitenzahlen gestrichen."""
    blocks: list[list[str]] = [[]]
    for line in page.split("\n"):
        stripped = line.strip()
        if not stripped:
            if blocks[-1]:
                blocks.append([])
            continue
        if PAGE_NUMBER.match(stripped) or stripped in header:
            continue
        if BULLET.match(line) and blocks[-1]:
            blocks.append([])
        parts = blocks[-1]
        if parts and parts[-1].endswith("-") and stripped[:1].islower():
            parts[-1] = parts[-1][:-1] + stripped
        elif parts and parts[-1].endswith("-"):
            parts[-1] = parts[-1] + stripped
        else:
            parts.append(stripped)
        # ``parts`` ist eine Liste von Zeilen; Zeilenumbruch wird unten zu einem Leerzeichen
    return [re.sub(r"[\ue000-\uf8ff]", "•", " ".join(b)) for b in blocks if b]


def zerlegen(block: str) -> list[str]:
    """Ein zu langer Block wird an Satzgrenzen in Stücke von höchstens MAX_ZEICHEN geteilt."""
    if len(block) <= MAX_ZEICHEN:
        return [block]
    pieces: list[str] = []
    current = ""
    for sentence in SENTENCE_END.split(block):
        if current and len(current) + 1 + len(sentence) > MAX_ZEICHEN:
            pieces.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        pieces.append(current)
    return pieces


def buchstaben_anteil(text: str) -> float:
    return sum(1 for c in text if unicodedata.category(c).startswith("L")) / max(len(text), 1)


def absaetze() -> pl.DataFrame:
    rows: list[dict[str, object]] = []
    for kennung, partei, rel in DOKUMENTE:
        pages = (PROGRAMME / rel).read_text(encoding="utf-8").split("\f")
        seen: Counter[str] = Counter(
            line.strip()
            for page in pages
            for line in set(page.split("\n"))
            if line.strip() and len(line.strip()) < 80
        )
        header = {line for line, n in seen.items() if n >= KOPFZEILE_SEITEN}
        for number, page in enumerate(pages, start=1):
            carried = ""
            made: list[str] = []
            for block in seiten_bloecke(page, header):
                carried = f"{carried} {block}".strip()
                if len(carried) >= MIN_ZEICHEN:
                    made += zerlegen(carried)
                    carried = ""
            if carried:
                if made and len(carried) < MIN_ZEICHEN:
                    made[-1] = f"{made[-1]} {carried}"
                    made[-1:] = zerlegen(made[-1])
                else:
                    made.append(carried)
            for n, text in enumerate(made, start=1):
                if len(text) < KLEINSTER_ABSATZ or buchstaben_anteil(text) < 0.5:
                    continue
                rows.append(
                    {
                        "absatz_id": f"{kennung}-s{number:03d}-{n:02d}",
                        "dok": kennung,
                        "partei": partei,
                        "seite": number,
                        "nr": n,
                        "text": text,
                        "sha12": sha12(text),
                    }
                )
    return pl.DataFrame(rows)


# --- Extraktion ------------------------------------------------------------------------------------
def extraktion_prompt(text: str) -> str:
    return f"{REGELN}\n\n=== ABSATZ ===\n{text}\n\nAntwort (nur das JSON-Objekt):"


def lesen(antwort: str) -> list[dict[str, object]] | None:
    m = re.search(r"\{.*\}", antwort, re.S)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    if not isinstance(obj, dict):
        return None
    found = obj.get("zusagen", [])  # ein leeres Objekt heißt: keine Zusage
    if not isinstance(found, list):
        return None
    out: list[dict[str, object]] = []
    for item in found[:3]:
        if isinstance(item, dict) and isinstance(item.get("satz"), str) and item["satz"].strip():
            cap = str(item.get("politikfeld", "99")).strip()
            out.append(
                {
                    "satz": " ".join(item["satz"].split())[:300],
                    "politikfeld": cap if cap in CODES else "99",
                }
            )
    return out


def extrahieren(modell: str) -> None:
    cfg = settings()
    layout = Layout.from_settings(cfg)
    para = pl.read_parquet(LOKAL / "absaetze.parquet")
    client = client_from_settings(cfg.ml)
    options = GenerationOptions(
        temperature=0.0, seed=0, num_ctx=4096, num_predict=NUM_PREDICT, think=False
    )
    use = GenerationUse(
        generator_from_settings(cfg.ml, client, model=modell), EXTRAKTION_PROMPT, options
    )
    prompts = [extraktion_prompt(t) for t in para["text"].to_list()]
    t0 = time.perf_counter()
    with ModelCache(layout.ml_cache, use.name) as cache:
        found = generate_texts(use, cache, prompts, system=SYSTEM, progress=progress_log())
    print(found.report.line())
    zusagen: list[dict[str, object]] = []
    kaputt = 0
    for row, text in zip(para.iter_rows(named=True), found.texts, strict=True):
        parsed = lesen(text or "")
        if parsed is None:
            kaputt += 1
            continue
        for k, item in enumerate(parsed, start=1):
            zusagen.append(
                {
                    "zusage_id": f"{row['absatz_id']}-z{k}",
                    "absatz_id": row["absatz_id"],
                    "dok": row["dok"],
                    "partei": row["partei"],
                    "k": k,
                    "satz": item["satz"],
                    "politikfeld": item["politikfeld"],
                }
            )
    pl.DataFrame(zusagen).write_parquet(LOKAL / "zusagen.parquet")
    pl.DataFrame(
        {
            "absatz_id": para["absatz_id"],
            "antwort": [t or "" for t in found.texts],
            "abgeschnitten": found.truncated,
        }
    ).write_parquet(LOKAL / "extraktion_roh.parquet")
    print(
        f"{len(zusagen)} Zusagen aus {para.height} Absätzen, {kaputt} unlesbare Antworten, "
        f"{time.perf_counter() - t0:.0f} s, Modell {modell}"
    )


# --- Kandidaten ------------------------------------------------------------------------------------
def pool_ids(layout: Layout) -> set[str]:
    funktion = pl.read_parquet(layout.processed / "dokumente_funktion.parquet")
    return set(funktion.filter(pl.col("instrument").is_in(POOL_INSTRUMENTE))["id"].to_list())


def kandidaten(
    ziel: str = "kandidaten.parquet", tiefe: int = TIEFE, ausschluss: set[str] | None = None
) -> None:
    cfg = settings()
    layout = Layout.from_settings(cfg)
    zus = pl.read_parquet(LOKAL / "zusagen.parquet")
    pool = pool_ids(layout) - (ausschluss or set())
    emb_cfg = cfg.embeddings
    # Einheiten und Stückvektoren wie in georep.search.query.embedding_ranking
    files = embedding_files(layout)
    chunks = pl.read_parquet(files.chunks, columns=["datei", "vektor"])
    corpus = pl.read_parquet(layout.corpus, columns=["id", "file_name"])
    units = (
        corpus.filter(pl.col("file_name").is_in(chunks.get_column("datei").unique().implode()))
        .group_by("file_name")
        .agg(pl.col("id").min())
        .sort("id")
    )
    position = {d: i for i, d in enumerate(units.get_column("file_name").to_list())}
    owner = np.asarray([position[d] for d in chunks.get_column("datei").to_list()], dtype=np.int64)
    order = np.argsort(owner, kind="stable")
    owner = owner[order]
    vectors = np.asarray(chunks.get_column("vektor").to_numpy(), dtype=np.float32)[order]
    starts = np.flatnonzero(np.r_[True, owner[1:] != owner[:-1]])
    present = owner[starts]
    unit_ids = units.get_column("id").to_list()
    in_pool = np.asarray([unit_ids[i] in pool for i in present], dtype=bool)
    # Anfragen einbetten (Prompt 18-anfrage-1, wie georep search)
    client = client_from_settings(cfg.ml)
    use = EmbeddingUse(embedder_from_settings(cfg.ml, client), query_prompt(cfg))
    queries = [cfg.ml.embedding.query_prefix + s for s in zus["satz"].to_list()]
    with ModelCache(layout.ml_cache, use.name) as cache:
        got = embed_texts(use, cache, queries, batch_size=32, progress=progress_log())
    if not bool(got.present.all()):
        raise SystemExit("nicht alle Anfragen eingebettet")
    q = normalise(got.vectors)
    index, _ = word_index(layout, cfg)
    tokenize = Tokenizer()
    vorgang = pl.read_parquet(layout.processed / "dokumente_vorgang.parquet").select(
        "id", "vorgang"
    )
    v_of = dict(zip(vorgang["id"].to_list(), vorgang["vorgang"].to_list(), strict=True))
    rows: list[dict[str, object]] = []
    block = 250
    for lo in range(0, q.shape[0], block):
        sims = vectors @ q[lo : lo + block].T  # Stücke x Anfragen
        best = np.maximum.reduceat(sims, starts, axis=0)[in_pool]  # Einheiten im Pool x Anfragen
        pool_units = [unit_ids[i] for i in present[in_pool]]
        for j in range(best.shape[1]):
            zid = zus["zusage_id"][lo + j]
            col = best[:, j]
            sem = [
                (pool_units[i], float(col[i]))
                for i in ranking(col.astype(np.float64), emb_cfg.fusion_depth)
            ]
            scores = bm25_scores(
                index, tokenize(zus["satz"][lo + j]), emb_cfg.bm25.k1, emb_cfg.bm25.b
            )
            mask = np.asarray([u in pool for u in index.ids], dtype=bool)
            masked = np.where(mask, scores, 0.0)
            words = [
                (index.ids[i], float(masked[i]))
                for i in ranking(masked, emb_cfg.fusion_depth, positive_only=True)
            ]
            fused = rrf(
                [[u for u, _ in words], [u for u, _ in sem]], emb_cfg.rrf_k, emb_cfg.fusion_depth
            )
            seen: set[str] = set()
            place = 0
            for unit, score in fused:
                key = v_of.get(unit, unit)
                if key in seen:
                    continue
                seen.add(key)
                place += 1
                rows.append(
                    {
                        "zusage_id": zid,
                        "rang": place,
                        "vorgang": key,
                        "dok_id": unit,
                        "score": score,
                    }
                )
                if place == tiefe:
                    break
        print(f"{min(lo + block, q.shape[0])}/{q.shape[0]} Zusagen", flush=True)
    pl.DataFrame(rows).write_parquet(LOKAL / ziel)
    print(f"{len(rows)} Kandidatenpaare für {zus.height} Zusagen")


# --- Stichproben -----------------------------------------------------------------------------------
def band_of(r: int) -> str:
    return next(name for name, lo, hi in BAENDER if lo <= r <= hi)


def bottom_k(seed: int, frame: pl.DataFrame, key: str, k: int) -> list[str]:
    ids = sorted(frame[key].to_list(), key=lambda i: rank(seed, str(i)))
    return ids[:k]


def ziehen(
    seed: int, n: int, frame: pl.DataFrame, key: str, schicht: str
) -> tuple[pl.DataFrame, dict[str, int]]:
    """Gleich viele je Schicht (``allocate`` equal), kleine ganz; (Stichprobe mit schicht_n, Größen)."""
    sizes = {str(s): c for s, c in frame.group_by(schicht).len().iter_rows()}
    take = allocate(sizes, min(n, sum(sizes.values())), "equal")
    chosen: list[str] = []
    for s, k in take.items():
        chosen += bottom_k(seed, frame.filter(pl.col(schicht) == s), key, k)
    out = frame.filter(pl.col(key).is_in(chosen)).with_columns(
        pl.col(schicht).replace_strict(sizes, return_dtype=pl.Int64).alias("schicht_n")
    )
    return out, sizes


def titel_und_text(layout: Layout, dok_ids: Sequence[str]) -> dict[str, dict[str, str]]:
    corpus = pl.read_parquet(
        layout.corpus, columns=["id", "name", "paper_type", "file_name", "date", "reference"]
    ).filter(pl.col("id").is_in(list(dok_ids)))
    store = RawTextStore(layout.raw_texts)
    out: dict[str, dict[str, str]] = {}
    for r in corpus.iter_rows(named=True):
        raw = str(store.rows.get(r["file_name"], {}).get("text", ""))
        out[r["id"]] = {
            "titel": " ".join((r["name"] or "").split()),
            "art": r["paper_type"] or "",
            "datum": str(r["date"]),
            "ausschnitt": squeeze(raw)[:AUSSCHNITT],
            "file_name": r["file_name"],
        }
    return out


def aufgaben_schreiben(
    projekt: str,
    frame: pl.DataFrame,
    tasks: list[dict[str, Any]],
    meta: dict[str, object],
) -> None:
    paths = paths_of(projekt)
    codebook = load_codebook(paths.codebook, projekt)
    write_sample(paths, frame, meta)
    for coder in ("A", "B"):
        ordered = sorted(tasks, key=lambda t: rank(codebook.sample.seed, f"{coder}|{t['id']}"))
        write_assignment(paths, coder, ordered, codebook, force=True)
    print(f"{projekt}: {frame.height} Einheiten, Aufträge unter {paths.coding}")


def paar_aufgabe(
    cb: Any,
    z: dict[str, Any],
    absatz: str,
    d: dict[str, str],
    key: str,
    kontext: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Der Auftrag für ein Paar (Zusage, Vorgang): Zusage mit Absatz, Vorgang mit Ausschnitt."""
    task: dict[str, Any] = {
        "id": key,
        "vorhaben": cb.project,
        "codebuch_version": cb.version,
        "dokumente": [
            {"rolle": "zusage", "text": z["satz"], "absatz": absatz},
            {
                "rolle": "vorgang",
                "titel": d["titel"],
                "art": d["art"],
                "datum": d["datum"],
                "ausschnitt": d["ausschnitt"],
            },
        ],
        "fragen": questions(cb),
        "antwort": None,
    }
    if kontext:
        task["kontext"] = kontext
    return task


def lies_stichprobe(projekt: str) -> pl.DataFrame:
    return pl.read_csv(VALID / projekt / "stichprobe.csv", infer_schema=False)


def lies_labels(projekt: str, frage: str) -> dict[str, dict[str, str]]:
    """Die Labels einer Frage aus `labels.csv` des Repos: id -> {a, b, s, label}."""
    out: dict[str, dict[str, str]] = {}
    with (VALID / projekt / "labels.csv").open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["frage"] == frage:
                out[r["id"]] = {
                    "a": r["kodierer_a"],
                    "b": r["kodierer_b"],
                    "s": r["schlichtung"],
                    "label": r["label"],
                }
    return out


def stichprobe() -> None:
    cfg = settings()
    layout = Layout.from_settings(cfg)
    zus = pl.read_parquet(LOKAL / "zusagen.parquet")
    para = pl.read_parquet(LOKAL / "absaetze.parquet")
    kand = pl.read_parquet(LOKAL / "kandidaten.parquet")
    p_text = dict(zip(para["absatz_id"].to_list(), para["text"].to_list(), strict=True))
    p_sha = dict(zip(para["absatz_id"].to_list(), para["sha12"].to_list(), strict=True))
    z_row = {r["zusage_id"]: r for r in zus.iter_rows(named=True)}
    # b: je Absatz mit Zusage die erste Zusage (k = 1), Schicht = Dokument
    pop_b = zus.filter(pl.col("k") == 1).with_columns(pl.col("dok").alias("schicht"))
    samp_b, sizes_b = ziehen(SEED_B, N_B, pop_b, "zusage_id", "schicht")
    cb = load_codebook(paths_of(PROJEKTE["b"]).codebook, PROJEKTE["b"])
    tasks_b = []
    rows_b = []
    for r in samp_b.sort("zusage_id").iter_rows(named=True):
        zid = r["zusage_id"]
        rows_b.append(
            {
                "id": f"{zid}|{r['absatz_id']}",
                "schicht": r["schicht"],
                "schicht_n": r["schicht_n"],
                "id_a": zid,
                "id_b": r["absatz_id"],
                "start": None,
                "end": None,
                "absatz_sha12": p_sha[r["absatz_id"]],
            }
        )
        tasks_b.append(
            {
                "id": f"{zid}|{r['absatz_id']}",
                "vorhaben": cb.project,
                "codebuch_version": cb.version,
                "dokumente": [
                    {"rolle": "zusage", "text": r["satz"]},
                    {"rolle": "absatz", "text": p_text[r["absatz_id"]]},
                ],
                "fragen": questions(cb),
                "antwort": None,
            }
        )
    meta_b = {
        "vorhaben": cb.project,
        "codebuch_version": cb.version,
        "profil": PROFIL,
        "einheit": cb.unit,
        "grundgesamtheit": "zusagen.parquet (k = 1; lokal)",
        "grundgesamtheit_sha256": hashlib.sha256(
            (LOKAL / "zusagen.parquet").read_bytes()
        ).hexdigest(),
        "absaetze_sha256": hashlib.sha256((LOKAL / "absaetze.parquet").read_bytes()).hexdigest(),
        "einheiten": pop_b.height,
        "groesse": len(rows_b),
        "seed": SEED_B,
        "schicht": "dok",
        "aufteilung": "equal",
        "selbstgewichtend": False,
        "schichten": {
            s: {"grundgesamtheit": n, "stichprobe": samp_b.filter(pl.col("schicht") == s).height}
            for s, n in sizes_b.items()
        },
    }
    aufgaben_schreiben(PROJEKTE["b"], pl.DataFrame(rows_b), tasks_b, meta_b)
    # c: Paare (Zusage, Rang), Schicht = Band x Dokument
    kz = kand.join(zus.select("zusage_id", "dok", "politikfeld"), on="zusage_id")
    kz = kz.with_columns(
        pl.col("rang").map_elements(band_of, return_dtype=pl.String).alias("band")
    ).with_columns((pl.col("band") + "|" + pl.col("dok")).alias("schicht"))
    kz = kz.with_columns((pl.col("zusage_id") + "|" + pl.col("dok_id")).alias("paar"))
    samp_c, sizes_c = ziehen(SEED_C, N_C, kz, "paar", "schicht")
    # Kontrollpaare: Zusage mit zufälligem Vorgang desselben Politikfelds, nicht unter ihren Top 10
    felder = pl.read_parquet(layout.raw / "politikfelder_paket.parquet").select("id", "politikfeld")
    pool = pool_ids(layout)
    vorgang = pl.read_parquet(layout.processed / "dokumente_vorgang.parquet").select(
        "id", "vorgang"
    )
    pool_docs = (
        felder.filter(pl.col("id").is_in(list(pool)))
        .join(vorgang, on="id")
        .sort("id")
        .unique(subset=["vorgang"], keep="first", maintain_order=True)
    )
    top = defaultdict(set)
    for zid, v in zip(kand["zusage_id"].to_list(), kand["vorgang"].to_list(), strict=True):
        top[zid].add(v)
    gesehen = set(samp_c["zusage_id"].to_list())
    kontrollen: list[tuple[str, str]] = []
    for zid in sorted(z_row, key=lambda i: rank(SEED_KONTROLLE, i)):
        feld = z_row[zid]["politikfeld"]
        if feld == "99" or zid in gesehen:
            continue
        cand = pool_docs.filter(
            (pl.col("politikfeld") == feld) & ~pl.col("vorgang").is_in(list(top[zid]))
        )
        if cand.height < 50:
            continue
        pick = sorted(cand["id"].to_list(), key=lambda i: rank(SEED_KONTROLLE, f"{zid}|{i}"))[0]
        kontrollen.append((zid, pick))
        if len(kontrollen) == N_KONTROLLE:
            break
    dok_ids = sorted(set(samp_c["dok_id"].to_list()) | {d for _, d in kontrollen})
    docs = titel_und_text(layout, dok_ids)
    cc = load_codebook(paths_of(PROJEKTE["c"]).codebook, PROJEKTE["c"])
    tasks_c, rows_c = [], []

    def einheit(zid: str, dok: str, schicht: str, schicht_n: int) -> None:
        r = z_row[zid]
        d = docs[dok]
        key = f"{zid}|{d['file_name']}"
        rows_c.append(
            {
                "id": key,
                "schicht": schicht,
                "schicht_n": schicht_n,
                "id_a": zid,
                "id_b": dok,
                "start": None,
                "end": None,
                "absatz_sha12": p_sha[r["absatz_id"]],
            }
        )
        tasks_c.append(paar_aufgabe(cc, r, p_text[r["absatz_id"]], d, key))

    for r in samp_c.sort("paar").iter_rows(named=True):
        einheit(r["zusage_id"], r["dok_id"], r["schicht"], r["schicht_n"])
    for zid, dok in kontrollen:
        einheit(zid, dok, "kontrolle", 0)
    meta_c = {
        "vorhaben": cc.project,
        "codebuch_version": cc.version,
        "profil": PROFIL,
        "einheit": cc.unit,
        "grundgesamtheit": "kandidaten.parquet (Top 10 je Zusage; lokal)",
        "grundgesamtheit_sha256": hashlib.sha256(
            (LOKAL / "kandidaten.parquet").read_bytes()
        ).hexdigest(),
        "zusagen_sha256": hashlib.sha256((LOKAL / "zusagen.parquet").read_bytes()).hexdigest(),
        "einheiten": kz.height,
        "groesse": samp_c.height,
        "kontrollpaare": len(kontrollen),
        "seed": SEED_C,
        "seed_kontrolle": SEED_KONTROLLE,
        "schicht": "band|dok",
        "aufteilung": "equal",
        "selbstgewichtend": False,
        "schichten": {
            s: {"grundgesamtheit": n, "stichprobe": samp_c.filter(pl.col("schicht") == s).height}
            for s, n in sizes_c.items()
        },
    }
    aufgaben_schreiben(PROJEKTE["c"], pl.DataFrame(rows_c), tasks_c, meta_c)


# --- Teil d: Nachziehen und Stichprobe ---------------------------------------------------------------
POSITIV = ("ja", "teilweise")
SEED_NACHZUG = 2523
N_NACHZUG = 40


def tabellen() -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    return (
        pl.read_parquet(LOKAL / "zusagen.parquet"),
        pl.read_parquet(LOKAL / "absaetze.parquet"),
        pl.read_parquet(LOKAL / "kandidaten.parquet"),
    )


def nachzug(runde: int) -> None:
    """Teil d, Nachziehregel: 40 Paare der Rangbänder 1 bis 3 außerhalb der Stichprobe, nur A und B."""
    cfg = settings()
    layout = Layout.from_settings(cfg)
    zus, para, kand = tabellen()
    projekt = f"25-versprechen-nachzug-{runde}"
    ordner = VALID / projekt
    ordner.mkdir(exist_ok=True)
    quelle = (VALID / PROJEKTE["c"] / "codebuch.toml").read_text(encoding="utf-8")
    (ordner / "codebuch.toml").write_text(
        quelle.replace('project = "25-versprechen"', f'project = "{projekt}"', 1)
        .replace("seed = 2502", f"seed = {SEED_NACHZUG + runde}", 1)
        .replace(
            "# Codebuch Vorhaben 25",
            f"# Nachzug {runde} (Teil d), Codebuch von Teil c, sonst gleich:\n# Codebuch Vorhaben 25",
            1,
        ),
        encoding="utf-8",
    )
    gezogen: set[tuple[str, str]] = set()
    for name in sorted(p.name for p in VALID.glob("25-versprechen*")):
        f = VALID / name / "stichprobe.csv"
        if (name == PROJEKTE["c"] or name.startswith("25-versprechen-nachzug")) and f.is_file():
            s = pl.read_csv(f, infer_schema=False)
            gezogen |= set(zip(s["id_a"].to_list(), s["id_b"].to_list(), strict=True))
    pop = (
        kand.filter(pl.col("rang") <= 3)
        .join(zus.select("zusage_id", "dok"), on="zusage_id")
        .with_columns(
            (pl.col("zusage_id") + "|" + pl.col("dok_id")).alias("paar"),
            pl.col("dok").alias("schicht"),
        )
    )
    pop = pop.filter(
        pl.struct("zusage_id", "dok_id").map_elements(
            lambda r: (r["zusage_id"], r["dok_id"]) not in gezogen, return_dtype=pl.Boolean
        )
    )
    samp, sizes = ziehen(SEED_NACHZUG + runde, N_NACHZUG, pop, "paar", "schicht")
    docs = titel_und_text(layout, sorted(set(samp["dok_id"].to_list())))
    cb = load_codebook(ordner / "codebuch.toml", projekt)
    z_row = {r["zusage_id"]: r for r in zus.iter_rows(named=True)}
    p_text = dict(zip(para["absatz_id"].to_list(), para["text"].to_list(), strict=True))
    p_sha = dict(zip(para["absatz_id"].to_list(), para["sha12"].to_list(), strict=True))
    rows, tasks = [], []
    for r in samp.sort("paar").iter_rows(named=True):
        z, d = z_row[r["zusage_id"]], docs[r["dok_id"]]
        key = f"{r['zusage_id']}|{d['file_name']}"
        rows.append(
            {
                "id": key,
                "schicht": r["schicht"],
                "schicht_n": r["schicht_n"],
                "id_a": r["zusage_id"],
                "id_b": r["dok_id"],
                "start": None,
                "end": None,
                "absatz_sha12": p_sha[z["absatz_id"]],
            }
        )
        tasks.append(paar_aufgabe(cb, z, p_text[z["absatz_id"]], d, key))
    meta = {
        "vorhaben": projekt,
        "codebuch_version": cb.version,
        "profil": PROFIL,
        "einheit": cb.unit,
        "grundgesamtheit": "kandidaten.parquet (Ränge 1 bis 3 ohne die Stichprobe von Teil c; lokal)",
        "einheiten": pop.height,
        "groesse": len(rows),
        "seed": SEED_NACHZUG + runde,
        "schicht": "dok",
        "aufteilung": "equal",
        "selbstgewichtend": False,
    }
    aufgaben_schreiben(projekt, pl.DataFrame(rows), tasks, meta)


def nachzug_labels(runde: int) -> None:
    """Die Antworten von A und B eines Nachzugs als `labels.csv` ins Repo (ohne Schlichtung)."""
    projekt = f"25-versprechen-nachzug-{runde}"
    wurzel = Path(os.environ["GEOREP_VALIDATION__CODING_ROOT"]) / projekt
    ant = {
        c: {
            json.loads(z)["id"]: json.loads(z)["zuordnung"]
            for z in (wurzel / c / "antworten.jsonl").read_text(encoding="utf-8").splitlines()
        }
        for c in ("A", "B")
    }
    with (VALID / projekt / "labels.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "frage", "kodierer_a", "kodierer_b", "schlichtung", "label"])
        for i in sorted(ant["A"]):
            a, b = ant["A"][i], ant["B"][i]
            w.writerow([i, "zuordnung", a, b, "", a if a == b else "uneinig"])


def treffer_pool() -> list[tuple[str, str, str, str]]:
    """Treffer für Teil d: (Zusage, Dokument, Schlüssel, Herkunft)."""
    pool: list[tuple[str, str, str, str]] = []
    samp = lies_stichprobe(PROJEKTE["c"])
    lab = lies_labels(PROJEKTE["c"], "zuordnung")
    for r in samp.iter_rows(named=True):
        if r["schicht"] != "kontrolle" and lab[r["id"]]["label"] in POSITIV:
            pool.append((r["id_a"], r["id_b"], r["id"], "c"))
    for ordner in sorted(VALID.glob("25-versprechen-nachzug-*")):
        if not (ordner / "labels.csv").is_file():
            continue
        s = pl.read_csv(ordner / "stichprobe.csv", infer_schema=False)
        lab = lies_labels(ordner.name, "zuordnung")
        for r in s.iter_rows(named=True):
            if lab[r["id"]]["a"] in POSITIV and lab[r["id"]]["b"] in POSITIV:
                pool.append((r["id_a"], r["id_b"], r["id"], ordner.name))
    return pool


def beschlusslage(layout: Layout, dok_ids: Sequence[str]) -> dict[str, str]:
    b = pl.read_parquet(layout.processed / "beschlusslage.parquet").filter(
        pl.col("id").is_in(list(dok_ids))
    )
    return {
        r[
            "id"
        ]: f"{r['klasse']} (Ergebnis: {r['result'] or 'keines'}; Gremium {r['entscheidung_gremium'] or '-'}; "
        f"Datum {r['entscheidung_datum'] or '-'}; Beratungen {r['beratungen']})"
        for r in b.iter_rows(named=True)
    }


def stichprobe_d() -> None:
    cfg = settings()
    layout = Layout.from_settings(cfg)
    zus, para, _ = tabellen()
    pool = treffer_pool()
    print(f"{len(pool)} Treffer (Ziel {N_D})")
    if len(pool) < N_D:
        print("zu wenige: erst `nachzug --runde N` und kodieren")
        return
    gewaehlt = sorted(pool, key=lambda t: rank(SEED_D, t[2]))[:N_D]
    docs = titel_und_text(layout, sorted({t[1] for t in gewaehlt}))
    lage = beschlusslage(layout, sorted(docs))
    cb = load_codebook(paths_of(PROJEKTE["d"]).codebook, PROJEKTE["d"])
    z_row = {r["zusage_id"]: r for r in zus.iter_rows(named=True)}
    p_text = dict(zip(para["absatz_id"].to_list(), para["text"].to_list(), strict=True))
    p_sha = dict(zip(para["absatz_id"].to_list(), para["sha12"].to_list(), strict=True))
    rows, tasks = [], []
    for zid, dok, _, _herkunft in sorted(gewaehlt):
        z, d = z_row[zid], docs[dok]
        key = f"{zid}|{d['file_name']}"
        rows.append(
            {
                "id": key,
                "schicht": "d",
                "schicht_n": len(pool),
                "id_a": zid,
                "id_b": dok,
                "start": None,
                "end": None,
                "absatz_sha12": p_sha[z["absatz_id"]],
            }
        )
        tasks.append(
            paar_aufgabe(
                cb, z, p_text[z["absatz_id"]], d, key, {"beschlusslage": lage.get(dok, "unbekannt")}
            )
        )
    meta = {
        "vorhaben": cb.project,
        "codebuch_version": cb.version,
        "profil": PROFIL,
        "einheit": cb.unit,
        "grundgesamtheit": "Treffer von Teil c und den Nachzügen (lokal)",
        "einheiten": len(pool),
        "groesse": len(rows),
        "seed": SEED_D,
        "schicht": "",
        "aufteilung": "equal",
        "selbstgewichtend": True,
    }
    aufgaben_schreiben(PROJEKTE["d"], pl.DataFrame(rows), tasks, meta)


# --- Teil e: Anträge und Absätze -----------------------------------------------------------------------
def stichprobe_e() -> None:
    cfg = settings()
    layout = Layout.from_settings(cfg)
    zus, para, _ = tabellen()
    funktion = pl.read_parquet(layout.processed / "dokumente_funktion.parquet")
    urheber = pl.read_parquet(layout.processed / "dokumente_urheber.parquet")
    korpus = pl.read_parquet(layout.corpus, columns=["id", "date"])
    kooperation = {"CDU", "GRUENE"}
    pop = (
        funktion.filter(pl.col("instrument").is_in(["antrag", "haushaltsantrag"]))
        .join(urheber, on="id")
        .join(korpus, on="id")
        .filter(
            (pl.col("urheber_art") == "Fraktion")
            & (pl.col("date") >= pl.lit(E_AB).str.to_date())
            & (pl.col("parteien").list.len() > 0)
            & pl.col("parteien").list.eval(pl.element().is_in(list(kooperation))).list.all()
        )
        .sort("id")
    )
    vorgang = pl.read_parquet(layout.processed / "dokumente_vorgang.parquet").select(
        "id", "vorgang"
    )
    ids = sorted(pop["id"].to_list(), key=lambda i: rank(SEED_E_ANTRAEGE, i))
    gewaehlt: list[str] = []
    gesehen: set[str] = set()
    v_of = dict(zip(vorgang["id"].to_list(), vorgang["vorgang"].to_list(), strict=True))
    for i in ids:  # ein Antrag je Vorgang
        if v_of.get(i, i) in gesehen:
            continue
        gesehen.add(v_of.get(i, i))
        gewaehlt.append(i)
        if len(gewaehlt) == N_E:
            break
    docs = titel_und_text(layout, gewaehlt)
    pl.DataFrame(
        {
            "dok_id": gewaehlt,
            "vorgang": [v_of.get(i, i) for i in gewaehlt],
            "file_name": [docs[i]["file_name"] for i in gewaehlt],
        }
    ).write_parquet(LOKAL / "e_antraege.parquet")
    # unabhängige Tiefensuche über alle Absätze von CDU 2020, GRÜNEN 2020 und der Vereinbarung
    pool_p = para.filter(pl.col("dok").is_in(["cdu20", "gruene20", "koop21"]))
    client = client_from_settings(cfg.ml)
    embedder = embedder_from_settings(cfg.ml, client)
    use = EmbeddingUse(embedder, "25-absaetze-1")
    emb = cfg.ml.embedding
    with ModelCache(layout.ml_cache, use.name) as cache:
        p_vec = normalise(
            embed_texts(
                use,
                cache,
                [emb.document_prefix + t for t in pool_p["text"].to_list()],
                batch_size=16,
                progress=progress_log(),
            ).vectors
        )
        queries = [
            emb.query_prefix + f"{docs[i]['titel']} {docs[i]['ausschnitt'][:600]}" for i in gewaehlt
        ]
        q_vec = normalise(embed_texts(use, cache, queries, batch_size=16).vectors)
    tokenize = Tokenizer()
    from georep.search.bm25 import build_index, count_terms

    pid = pool_p["absatz_id"].to_list()
    index = build_index(pid, count_terms(pool_p["text"].to_list(), tokenize))
    bm = cfg.embeddings.bm25
    cb = load_codebook(paths_of(PROJEKTE["e"]).codebook, PROJEKTE["e"])
    p_text = dict(zip(pid, pool_p["text"].to_list(), strict=True))
    p_sha = dict(zip(pid, pool_p["sha12"].to_list(), strict=True))
    rows, tasks = [], []
    for n, i in enumerate(gewaehlt):
        sims = p_vec @ q_vec[n]
        sem = [pid[j] for j in ranking(sims.astype(np.float64), 50)]
        scores = bm25_scores(index, tokenize(queries[n][len(emb.query_prefix) :]), bm.k1, bm.b)
        words = [pid[j] for j in ranking(scores, 50, positive_only=True)]
        top = rrf([words, sem], cfg.embeddings.rrf_k, 50)[:E_TIEFE]
        d = {**docs[i], "ausschnitt": docs[i]["ausschnitt"][:AUSSCHNITT_E]}
        for absatz, _ in top:
            key = f"{absatz}|{d['file_name']}"
            rows.append(
                {
                    "id": key,
                    "schicht": "e",
                    "schicht_n": N_E * E_TIEFE,
                    "id_a": absatz,
                    "id_b": i,
                    "start": None,
                    "end": None,
                    "absatz_sha12": p_sha[absatz],
                }
            )
            tasks.append(
                {
                    "id": key,
                    "vorhaben": cb.project,
                    "codebuch_version": cb.version,
                    "dokumente": [
                        {"rolle": "absatz", "text": p_text[absatz]},
                        {
                            "rolle": "antrag",
                            "titel": d["titel"],
                            "art": d["art"],
                            "datum": d["datum"],
                            "ausschnitt": d["ausschnitt"],
                        },
                    ],
                    "fragen": questions(cb),
                    "antwort": None,
                }
            )
    meta = {
        "vorhaben": cb.project,
        "codebuch_version": cb.version,
        "profil": PROFIL,
        "einheit": cb.unit,
        "grundgesamtheit": "30 Anträge x 12 Absätze der Tiefensuche (lokal)",
        "einheiten": len(rows),
        "groesse": len(rows),
        "seed": SEED_E_ANTRAEGE,
        "schicht": "",
        "aufteilung": "equal",
        "selbstgewichtend": True,
        "antraege": len(gewaehlt),
    }
    aufgaben_schreiben(PROJEKTE["e"], pl.DataFrame(rows), tasks, meta)


# --- Auswertung -----------------------------------------------------------------------------------------
def fmt(x: float | None, n: int = 3) -> str:
    return "–" if x is None else f"{x:.{n}f}".replace(".", ",")


def pct(x: float) -> str:
    return f"{100 * x:.1f}".replace(".", ",") + " %"


def alpha_of(pairs: Sequence[tuple[str, str]], categories: Sequence[str]) -> float | None:
    return krippendorff_alpha([[a, b] for a, b in pairs], "nominal", categories)


def gewichtet(
    samp: pl.DataFrame, wert: dict[str, float]
) -> tuple[float, tuple[float, float], float, int]:
    """Hochgerechneter Anteil: (Schätzer, Wilson, n_eff, N) aus Schichten; `wert` je Schlüssel 0..1."""
    hits: dict[str, tuple[float, int]] = {}
    sizes: dict[str, int] = {}
    for r in samp.iter_rows(named=True):
        x, m = hits.get(r["schicht"], (0.0, 0))
        hits[r["schicht"]] = (x + wert[r["id"]], m + 1)
        sizes[r["schicht"]] = int(r["schicht_n"])
    res = stratified_share(hits, sizes)  # type: ignore[arg-type]  # Treffer dürfen halbe Werte sein
    return res.estimate, res.interval, res.effective_n, res.population


def wort_zahl(text: str) -> int:
    return len(re.findall(r"[^\W\d_]{2,}", text))


def teil_a() -> dict[str, Any]:
    zus, para, _ = tabellen()
    roh = pl.read_parquet(LOKAL / "extraktion_roh.parquet")
    para = para.join(roh.select("absatz_id", "antwort"), on="absatz_id")
    para = para.with_columns(
        pl.col("text").map_elements(wort_zahl, return_dtype=pl.Int64).alias("woerter")
    )
    n_z = zus.group_by("absatz_id").len().rename({"len": "zusagen"})
    para = para.join(n_z, on="absatz_id", how="left").with_columns(pl.col("zusagen").fill_null(0))
    para = para.with_columns(
        pl.col("antwort")
        .map_elements(lambda a: lesen(a) is None, return_dtype=pl.Boolean)
        .alias("unlesbar")
    )
    je = (
        para.group_by("dok", "partei")
        .agg(
            pl.len().alias("absaetze"),
            (pl.col("zusagen") > 0).sum().alias("mit_zusage"),
            pl.col("zusagen").sum().alias("zusagen"),
            pl.col("woerter").sum().alias("woerter"),
            pl.col("unlesbar").sum().alias("unlesbar"),
        )
        .with_columns(
            (pl.col("mit_zusage") / pl.col("absaetze")).alias("anteil"),
            (1000 * pl.col("zusagen") / pl.col("woerter")).alias("dichte"),
        )
        .sort("dok")
    )
    med = float(je["dichte"].median())  # type: ignore[arg-type]
    je = je.with_columns(
        ((pl.col("dichte") > 2 * med) | (pl.col("dichte") < med / 2)).alias("ausreisser")
    )
    print("\n## Teil a: Umfang (je Dokument)")
    print(
        "dok | Partei | Absätze | mit Zusage | Anteil | Zusagen | Wörter | je 1000 Wörter | unlesbar | Ausreißer"
    )
    for r in je.iter_rows(named=True):
        print(
            f"{r['dok']} | {r['partei']} | {r['absaetze']} | {r['mit_zusage']} | {pct(r['anteil'])} | {r['zusagen']} | "
            f"{r['woerter']} | {fmt(r['dichte'], 1)} | {r['unlesbar']} | {'ja' if r['ausreisser'] else ''}"
        )
    tot = je.select(
        pl.col("absaetze").sum(),
        pl.col("mit_zusage").sum(),
        pl.col("zusagen").sum(),
        pl.col("unlesbar").sum(),
    )
    print(
        f"Summe: {tot.row(0)} (Absätze, mit Zusage, Zusagen, unlesbar); Median der Dichte {fmt(med, 1)}"
    )
    pf = zus.group_by("politikfeld").len().sort("len", descending=True)
    print(
        "Politikfelder der Zusagen (Code: Zahl):", ", ".join(f"{a}: {b}" for a, b in pf.iter_rows())
    )
    return {"je_dok": je.to_dicts(), "median_dichte": med}


def teil_b() -> dict[str, Any]:
    p = PROJEKTE["b"]
    samp = lies_stichprobe(p)
    lab = lies_labels(p, "zusage")
    grund = lies_labels(p, "grund")
    wert = {i: 1.0 if lab[i]["label"] == "ja" else 0.0 for i in samp["id"].to_list()}
    est, ci, neff, n_pop = gewichtet(samp, wert)
    k = int(sum(wert.values()))
    lo, hi = wilson_interval(k, len(wert))
    g = json.loads((VALID / p / "guete.json").read_text(encoding="utf-8"))["fragen"]["zusage"]
    print("\n## Teil b: Extraktion")
    print(f"Präzision roh {k}/{len(wert)} = {fmt(k / len(wert))} (Wilson {fmt(lo)} bis {fmt(hi)})")
    print(
        f"hochgerechnet {fmt(est)} ({fmt(ci[0])} bis {fmt(ci[1])}; n_eff {fmt(neff, 1)}, N {n_pop})"
    )
    print(
        f"α der Kodierer {fmt(g['krippendorff_alpha'])} (κ {fmt(g['cohen_kappa'])}, gleich {g['einig']} von {g['n']})"
    )
    print("Gründe bei nein:", dict(Counter(v["label"] for v in grund.values() if v["label"])))
    je: dict[str, list[float]] = defaultdict(list)
    for r in samp.iter_rows(named=True):
        je[r["schicht"]].append(wert[r["id"]])
    print("je Dokument (ja/n):", {d: f"{int(sum(v))}/{len(v)}" for d, v in sorted(je.items())})
    return {
        "praezision": est,
        "intervall": ci,
        "roh": k / len(wert),
        "alpha": g["krippendorff_alpha"],
    }


def teil_c() -> dict[str, Any]:
    p = PROJEKTE["c"]
    samp = lies_stichprobe(p)
    lab = lies_labels(p, "zuordnung")
    reg = samp.filter(pl.col("schicht") != "kontrolle")
    kon = samp.filter(pl.col("schicht") == "kontrolle")
    mild = {i: 1.0 if lab[i]["label"] in POSITIV else 0.0 for i in reg["id"].to_list()}
    streng = {
        i: {"ja": 1.0, "teilweise": 0.5}.get(lab[i]["label"], 0.0) for i in reg["id"].to_list()
    }
    est, ci, neff, n_pop = gewichtet(reg, mild)
    est_s, ci_s, _, _ = gewichtet(reg, streng)
    k = int(sum(mild.values()))
    lo, hi = wilson_interval(k, len(mild))
    cats = ("ja", "teilweise", "nein")
    g = json.loads((VALID / p / "guete.json").read_text(encoding="utf-8"))["fragen"]["zuordnung"]
    print("\n## Teil c: Zuordnung")
    print(f"Endlabels (100 reguläre): {dict(Counter(lab[i]['label'] for i in mild))}")
    print(
        f"Präzision mild roh {k}/{len(mild)} = {fmt(k / len(mild))} (Wilson {fmt(lo)} bis {fmt(hi)})"
    )
    print(
        f"hochgerechnet mild {fmt(est)} ({fmt(ci[0])} bis {fmt(ci[1])}; n_eff {fmt(neff, 1)}, N {n_pop}); streng {fmt(est_s)} ({fmt(ci_s[0])} bis {fmt(ci_s[1])})"
    )
    for band, _lo_r, _hi_r in BAENDER:
        sub = reg.filter(pl.col("schicht").str.starts_with(band + "|"))
        if sub.height:
            e, c2, _, nn = gewichtet(sub, mild)
            xs = int(sum(mild[i] for i in sub["id"].to_list()))
            print(
                f"  Band {band}: {xs}/{sub.height} roh, hochgerechnet {fmt(e)} ({fmt(c2[0])} bis {fmt(c2[1])}), N {nn}"
            )
    a_all = [(lab[i]["a"], lab[i]["b"]) for i in samp["id"].to_list()]
    a_reg = [(lab[i]["a"], lab[i]["b"]) for i in reg["id"].to_list()]
    al_all, al_reg = alpha_of(a_all, cats), alpha_of(a_reg, cats)
    gleich = sum(1 for a, b in a_all if a == b)
    print(
        f"α über 120 Einheiten {fmt(al_all)} (merge: {fmt(g['krippendorff_alpha'])}); nur reguläre {fmt(al_reg)}; gleich {gleich} von {len(a_all)}"
    )
    for who in ("a", "b"):
        ja_all = sum(1 for i in samp["id"].to_list() if lab[i][who] == "ja")
        ja_pos = sum(1 for i in samp["id"].to_list() if lab[i][who] in POSITIV)
        print(f"  Kodierer {who.upper()}: ja {ja_all}/120, ja oder teilweise {ja_pos}/120")
    kj = [lab[i]["label"] for i in kon["id"].to_list()]
    kj_a = sum(1 for i in kon["id"].to_list() if lab[i]["a"] == "ja")
    kj_b = sum(1 for i in kon["id"].to_list() if lab[i]["b"] == "ja")
    kpos = sum(1 for x in kj if x in POSITIV)
    print(
        f"Kontrollpaare ({len(kj)}): Endlabel {dict(Counter(kj))}; ja {kj.count('ja')}/{len(kj)} = {pct(kj.count('ja') / len(kj))}; ja oder teilweise {kpos}; A ja {kj_a}, B ja {kj_b}"
    )
    gp = VALID / p / "gegenpruefung.csv"
    out: dict[str, Any] = {}
    if gp.is_file():
        rows = list(csv.DictReader(gp.open(encoding="utf-8")))
        n = len(rows)
        for who in ("a", "b"):
            print(
                f"  Gegenprüfung: {who.upper()} gleich dem blinden Urteil in {sum(1 for r in rows if lab[r['id']][who] == r['label'])} von {n}"
            )
        print(
            f"  Gegenprüfung: Endlabel gleich dem blinden Urteil in {sum(1 for r in rows if lab[r['id']]['label'] == r['label'])} von {n}"
        )
        out["gegenpruefung_n"] = n
    out.update(
        praezision=est,
        intervall=ci,
        streng=est_s,
        alpha=al_all,
        kontrolle_ja=kj.count("ja") / len(kj),
    )
    return out


def teil_d() -> dict[str, Any]:
    p = PROJEKTE["d"]
    lab = lies_labels(p, "erfuellung")
    cats = ("erfuellt", "teilweise", "nicht", "nicht_entscheidbar")
    pairs = [(v["a"], v["b"]) for v in lab.values()]
    al = alpha_of(pairs, cats)
    final = Counter(v["label"] for v in lab.values())
    ne = final["nicht_entscheidbar"] / len(lab)
    print("\n## Teil d: Erfüllung (nur Kodierbarkeit)")
    print(
        f"{len(lab)} Treffer; Endlabels {dict(final)}; α {fmt(al)}; gleich {sum(1 for a, b in pairs if a == b)} von {len(pairs)}; nicht entscheidbar {pct(ne)}"
    )
    print(
        f"  Erfüllung auf der Seite: {'nein (α < ' + fmt(KRIT_ALPHA_ERFUELLUNG, 2) + ')' if al is None or al < KRIT_ALPHA_ERFUELLUNG else 'ja, α genügt'}"
    )
    return {"alpha": al, "nicht_entscheidbar": ne, "n": len(lab)}


def teil_e() -> dict[str, Any]:
    p = PROJEKTE["e"]
    samp = lies_stichprobe(p)
    lab = lies_labels(p, "stuetzt")
    zus, _, kand = tabellen()
    ant = pl.read_parquet(LOKAL / "e_antraege.parquet")
    top = defaultdict(set)
    for zid, v in zip(kand["zusage_id"].to_list(), kand["vorgang"].to_list(), strict=True):
        top[zid].add(v)
    absatz_zus: dict[str, list[str]] = defaultdict(list)
    for zid, a in zip(zus["zusage_id"].to_list(), zus["absatz_id"].to_list(), strict=True):
        absatz_zus[a].append(zid)
    ja_pairs = [
        (r["id_a"], r["id_b"]) for r in samp.iter_rows(named=True) if lab[r["id"]]["label"] == "ja"
    ]
    je_antrag: dict[str, list[str]] = defaultdict(list)
    for a, d in ja_pairs:
        je_antrag[d].append(a)
    gefunden = 0
    ohne_zusage = 0
    nur_extraktion = 0
    nur_kandidat = 0
    v_of = dict(zip(ant["dok_id"].to_list(), ant["vorgang"].to_list(), strict=True))
    for d, absaetze_ in je_antrag.items():
        zids = [z for a in absaetze_ for z in absatz_zus.get(a, [])]
        if any(v_of[d] in top[z] for z in zids):
            gefunden += 1
        elif not zids:
            nur_extraktion += 1  # kein Absatz mit ja trägt eine extrahierte Zusage
        else:
            nur_kandidat += 1  # Zusage extrahiert, Vorgang nicht unter den zehn Kandidaten
    ohne_zusage = sum(1 for a, _ in ja_pairs if not absatz_zus.get(a))
    n_pos = len(je_antrag)
    lo, hi = wilson_interval(gefunden, n_pos) if n_pos else (0.0, 0.0)
    cats = ("ja", "nein")
    al = alpha_of([(v["a"], v["b"]) for v in lab.values()], cats)
    print("\n## Teil e: Recall")
    print(
        f"{len(ant)} Anträge, {len(samp)} Paare; Endlabel ja {len(ja_pairs)} Paare bei {n_pos} Anträgen mit passender Zusage; α {fmt(al)}"
    )
    print(
        f"Recall {gefunden}/{n_pos} = {fmt(gefunden / n_pos if n_pos else None)} (Wilson {fmt(lo)} bis {fmt(hi)})"
    )
    print(
        f"Verfehlt: {nur_extraktion} ohne extrahierte Zusage in den Absätzen mit ja, {nur_kandidat} Zusage extrahiert, Vorgang nicht unter den zehn; Absatz-Paare mit ja ohne extrahierte Zusage: {ohne_zusage} von {len(ja_pairs)}"
    )
    return {"recall": gefunden / n_pos if n_pos else None, "n": n_pos, "alpha": al}


def auswertung() -> None:
    a = teil_a()
    b = teil_b()
    c = teil_c()
    d = teil_d() if (VALID / PROJEKTE["d"] / "labels.csv").is_file() else {}
    e = teil_e() if (VALID / PROJEKTE["e"] / "labels.csv").is_file() else {}
    gates = {
        "Präzision der Zuordnung (mild) ≥ 0,8": c["praezision"] >= KRIT_PRAEZISION,
        "α Teil c ≥ 0,7": c["alpha"] is not None and c["alpha"] >= KRIT_ALPHA,
        "Präzision der Extraktion ≥ 0,8": b["praezision"] >= KRIT_EXTRAKTION,
        "Kontrollpaare ja ≤ 15 %": c["kontrolle_ja"] <= KRIT_KONTROLLE,
    }
    print("\n## Urteil (Plan § 4 und § 9)")
    for k, v in gates.items():
        print(f"  {'erfüllt' if v else 'NICHT erfüllt'}: {k}")
    print("Urteil:", "bauen" if all(gates.values()) else "umbauen (eine Runde, dann verwerfen)")
    (LOKAL / "ergebnis.json").write_text(
        json.dumps(
            {"a": a, "b": b, "c": c, "d": d, "e": e}, ensure_ascii=False, indent=1, default=str
        ),
        encoding="utf-8",
    )


def main(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument(
        "teil",
        choices=[
            "absaetze",
            "extrahieren",
            "kandidaten",
            "stichprobe",
            "nachzug",
            "nachzug-labels",
            "stichprobe-d",
            "stichprobe-e",
            "auswertung",
        ],
    )
    ap.add_argument("--modell", default=MODELL_EXTRAKTION)
    ap.add_argument("--runde", type=int, default=1)
    args = ap.parse_args(argv)
    LOKAL.mkdir(parents=True, exist_ok=True)
    if args.teil == "absaetze":
        frame = absaetze()
        frame.write_parquet(LOKAL / "absaetze.parquet")
        print(
            frame.group_by("dok")
            .agg(pl.len(), pl.col("text").str.len_chars().sum().alias("zeichen"))
            .sort("dok")
        )
    elif args.teil == "extrahieren":
        extrahieren(args.modell)
    elif args.teil == "kandidaten":
        kandidaten()
    elif args.teil == "stichprobe":
        stichprobe()
    elif args.teil == "nachzug":
        nachzug(args.runde)
    elif args.teil == "nachzug-labels":
        nachzug_labels(args.runde)
    elif args.teil == "stichprobe-d":
        stichprobe_d()
    elif args.teil == "stichprobe-e":
        stichprobe_e()
    else:
        auswertung()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
