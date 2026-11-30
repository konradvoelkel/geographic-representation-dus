"""Umbaurunde von Vorhaben 25 (Plan `25-versprechen.md`, § 15): Kandidatenregel und zweite Stufe.

    flock /media/konrad/xtraspace/georep/gpu-queue/gpu.lock uv run python -I docs/plans/25-versprechen-runde2.py kandidaten
    flock … uv run python -I docs/plans/25-versprechen-runde2.py stufe2      # zieht die Stichprobe (Seed 2602)
    uv run python -I docs/plans/25-versprechen-runde2.py stichprobe          # Aufträge, Kontrollpaare (Seed 2612)
    # danach 25-versprechen-kodierer.py A/B mit dem Vorhaben 25-versprechen-2, georep validate merge, Schlichtung
    uv run python -I docs/plans/25-versprechen-runde2.py auswertung

Die Regeln stehen vor dem ersten Lauf im Plan (§ 15, Commit „Regeln der Umbaurunde 25 vorab“). Texte nur lokal.
Nutzt `25-versprechen-messung.py` als Modul.
"""

from __future__ import annotations

import csv
import importlib.util
import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import polars as pl

_spec = importlib.util.spec_from_file_location(
    "m", Path(__file__).with_name("25-versprechen-messung.py")
)
assert _spec is not None and _spec.loader is not None
m = importlib.util.module_from_spec(_spec)
sys.modules["m"] = m
_spec.loader.exec_module(m)

PROJEKT = "25-versprechen-2"
TIEFE2 = 3
SEED_R2, SEED_KONTROLLE2, SEED_GP2 = 2602, 2612, 2615
MAX_JE_DOK = 250  # höchstens so viele Paare je Dokument durch die zweite Stufe
BLOCK = 40
AUSSCHNITT_S2 = 2500
ZIEL = {
    "cdu20": 13,
    "spd20": 13,
    "gruene20": 13,
    "koop21": 13,
    "fdp20": 12,
    "linke20": 12,
    "volt20": 12,
    "tsh20": 12,
}
# Berichts-, Informations- und Einladungsvorgänge (Plan § 15): Titelmuster oder Antragsblock (die 400 Zeichen ab dem
# ersten „Antrag:“, „Beschlussdarstellung:“ oder „Beschlussvorschlag“) mit Bitte um Bericht, Vorstellung, Information
# oder Einladung. Einmal vor der Ziehung festgelegt.
TITEL_BERICHT = re.compile(
    r"\b(Bericht\w*|Information(?:en)?|Vorstellung|Vorstellen|Einladung|Sachstand|Stand (?:der|des|von)|Präsenzbericht)\b",
    re.I,
)
BLOCK_START = re.compile(r"(Antrag:|Beschlussdarstellung:|Beschlussvorschlag)")
BLOCK_BERICHT = re.compile(
    r"(zu berichten|berichten|Bericht|vorzustellen|vorstellen|einzuladen|einladen|zu informieren|informieren|unterrichten|Auskunft)",
    re.I,
)
S2_SYSTEM = (
    "Du prüfst für den Rat einer deutschen Großstadt, ob ein Vorgang eine Zusage aus einem Wahlprogramm "
    "tatsächlich umsetzt. Antworte ausschließlich mit einem JSON-Objekt, ohne Text davor oder danach."
)
S2_REGELN = (
    "Antworte nur dann `ja`, wenn der Vorgang selbst die Handlung der Zusage ausführen oder beauftragen will und "
    "Gegenstand und Handlung übereinstimmen (ganz oder in einem benannten abgrenzbaren Teil, etwa ein Ort). "
    "Berichte, Informationen, Anfragen, Einladungen, gleiches Thema bei anderem Gegenstand, Erhalt statt Ausbau "
    "und Prüfaufträge zu etwas anderem sind `nein`. Im Zweifel `nein`. Beantworte vor der Wahl die Gegenfrage: "
    "Welches Detail der Zusage fehlt im Vorgang?"
)
S2_FORMAT = '{"fehlendes_detail": "...", "umsetzung": "ja|nein"}'


def berichte(layout: Any) -> set[str]:
    """Dokumente des Pools, die nach Titel oder Antragsblock ein Bericht sind."""
    pool = m.pool_ids(layout)
    corpus = pl.read_parquet(layout.corpus, columns=["id", "name", "file_name"]).filter(
        pl.col("id").is_in(list(pool))
    )
    store = m.RawTextStore(layout.raw_texts)
    out: set[str] = set()
    for r in corpus.iter_rows(named=True):
        if TITEL_BERICHT.search(r["name"] or ""):
            out.add(r["id"])
            continue
        raw = m.squeeze(str(store.rows.get(r["file_name"], {}).get("text", "")))
        hit = BLOCK_START.search(raw)
        if hit and BLOCK_BERICHT.search(raw[hit.start() : hit.start() + 400]):
            out.add(r["id"])
    return out


def kandidaten2() -> None:
    layout = m.Layout.from_settings(m.settings())
    weg = berichte(layout)
    print(f"{len(weg)} Dokumente als Bericht ausgeschlossen (von {len(m.pool_ids(layout))})")
    m.kandidaten("kandidaten2.parquet", TIEFE2, weg)


def s2_prompt(z: dict[str, Any], absatz: str, d: dict[str, str]) -> str:
    return (
        f"{S2_REGELN}\n\n=== EINHEIT ===\n--- Zusage ---\n{z['satz']}\n\n--- Absatz des Programms ---\n{absatz}\n\n"
        f"--- Vorgang ---\nTitel: {d['titel']}\nArt: {d['art']}\nDatum: {d['datum']}\n"
        f"Anfang des Dokuments:\n{d['ausschnitt'][:AUSSCHNITT_S2]}\n\nAntwortformat (nur dieses JSON-Objekt):\n{S2_FORMAT}"
    )


def stufe2() -> None:
    cfg = m.settings()
    layout = m.Layout.from_settings(cfg)
    zus, para, _ = m.tabellen()
    kand = pl.read_parquet(m.LOKAL / "kandidaten2.parquet").join(
        zus.select("zusage_id", "dok"), on="zusage_id"
    )
    z_row = {r["zusage_id"]: r for r in zus.iter_rows(named=True)}
    p_text = dict(zip(para["absatz_id"].to_list(), para["text"].to_list(), strict=True))
    alt = m.lies_stichprobe(m.PROJEKTE["c"])
    gezogen = set(zip(alt["id_a"].to_list(), alt["id_b"].to_list(), strict=True))
    kand = kand.with_columns((pl.col("zusage_id") + "|" + pl.col("dok_id")).alias("paar"))
    kand = kand.filter(
        ~pl.struct("zusage_id", "dok_id").map_elements(
            lambda r: (r["zusage_id"], r["dok_id"]) in gezogen, return_dtype=pl.Boolean
        )
    )
    cache_path = m.LOKAL / "stufe2.jsonl"
    cache: dict[str, str] = {}
    if cache_path.is_file():
        for line in cache_path.read_text(encoding="utf-8").splitlines():
            o = json.loads(line)
            cache[o["paar"]] = o["antwort"]
    client = m.client_from_settings(cfg.ml)
    gen = m.generator_from_settings(cfg.ml, client, model="qwen3.6:27b")
    t0 = time.perf_counter()
    summary: dict[str, dict[str, Any]] = {}
    with cache_path.open("a", encoding="utf-8") as out:
        for dok, ziel in ZIEL.items():
            sub = kand.filter(pl.col("dok") == dok)
            order = sorted(sub["paar"].to_list(), key=lambda p: m.rank(SEED_R2, p))
            by = {r["paar"]: r for r in sub.iter_rows(named=True)}
            passes: list[str] = []
            processed = 0
            for lo in range(0, min(len(order), MAX_JE_DOK), BLOCK):
                chunk = order[lo : lo + BLOCK]
                docs = m.titel_und_text(layout, sorted({by[p]["dok_id"] for p in chunk}))
                for p in chunk:
                    r = by[p]
                    if p not in cache:
                        z = z_row[r["zusage_id"]]
                        opt = m.GenerationOptions(
                            temperature=0.0, seed=0, num_ctx=8192, num_predict=300, think=False
                        )
                        txt = ""
                        for v in range(3):
                            opt = m.GenerationOptions(
                                temperature=0.0, seed=v, num_ctx=8192, num_predict=300, think=False
                            )
                            txt = gen.generate(
                                s2_prompt(z, p_text[z["absatz_id"]], docs[r["dok_id"]]),
                                system=S2_SYSTEM,
                                options=opt,
                            ).text
                            mm = re.search(r"\{.*\}", txt, re.S)
                            try:
                                if mm and json.loads(mm.group(0)).get("umsetzung") in (
                                    "ja",
                                    "nein",
                                ):
                                    break
                            except json.JSONDecodeError:
                                pass
                        cache[p] = txt
                        out.write(
                            json.dumps({"paar": p, "antwort": txt}, ensure_ascii=False) + "\n"
                        )
                        out.flush()
                    processed += 1
                    mm = re.search(r"\{.*\}", cache[p], re.S)
                    try:
                        ja = bool(mm) and json.loads(mm.group(0)).get("umsetzung") == "ja"  # type: ignore[union-attr]
                    except json.JSONDecodeError:
                        ja = False
                    if ja:
                        passes.append(p)
                    if len(passes) == ziel:
                        break
                if len(passes) == ziel:
                    break
            n_h = len(order)
            if len(passes) == ziel and processed > 1:
                rate = (ziel - 1) / (
                    processed - 1
                )  # unverzerrt bei Abbruch nach dem ziel-ten Treffer
            else:
                rate = len(passes) / max(processed, 1)
            summary[dok] = {
                "paare": n_h,
                "verarbeitet": processed,
                "treffer": len(passes),
                "rate": rate,
                "n_geschaetzt": max(round(n_h * rate), len(passes)),
                "gewaehlt": passes,
            }
            print(
                dok,
                {k: v for k, v in summary[dok].items() if k != "gewaehlt"},
                f"{time.perf_counter() - t0:.0f} s",
                flush=True,
            )
    (m.LOKAL / "stufe2_ergebnis.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8"
    )


def stichprobe() -> None:
    cfg = m.settings()
    layout = m.Layout.from_settings(cfg)
    zus, para, kand_alt = m.tabellen()
    kand2 = pl.read_parquet(m.LOKAL / "kandidaten2.parquet")
    rang = {
        f"{a}|{b}": r
        for a, b, r in zip(kand2["zusage_id"], kand2["dok_id"], kand2["rang"], strict=True)
    }
    erg = json.loads((m.LOKAL / "stufe2_ergebnis.json").read_text(encoding="utf-8"))
    z_row = {r["zusage_id"]: r for r in zus.iter_rows(named=True)}
    p_text = dict(zip(para["absatz_id"].to_list(), para["text"].to_list(), strict=True))
    p_sha = dict(zip(para["absatz_id"].to_list(), para["sha12"].to_list(), strict=True))
    cb = m.load_codebook(m.paths_of(PROJEKT).codebook, PROJEKT)
    # Kontrollpaare wie in Runde 1 (Plan § 9), Seed 2612
    felder = pl.read_parquet(layout.raw / "politikfelder_paket.parquet").select("id", "politikfeld")
    pool = m.pool_ids(layout)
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
    for zid, v in zip(kand_alt["zusage_id"].to_list(), kand_alt["vorgang"].to_list(), strict=True):
        top[zid].add(v)
    gewaehlt = [p for d in erg.values() for p in d["gewaehlt"]]
    benutzt = {p.split("|")[0] for p in gewaehlt}
    kontrollen: list[tuple[str, str]] = []
    for zid in sorted(z_row, key=lambda i: m.rank(SEED_KONTROLLE2, i)):
        feld = z_row[zid]["politikfeld"]
        if feld == "99" or zid in benutzt:
            continue
        cand = pool_docs.filter(
            (pl.col("politikfeld") == feld) & ~pl.col("vorgang").is_in(list(top[zid]))
        )
        if cand.height < 50:
            continue
        pick = sorted(cand["id"].to_list(), key=lambda i: m.rank(SEED_KONTROLLE2, f"{zid}|{i}"))[0]
        kontrollen.append((zid, pick))
        if len(kontrollen) == m.N_KONTROLLE:
            break
    dok_ids = sorted({p.split("|")[1] for p in gewaehlt} | {d for _, d in kontrollen})
    docs = m.titel_und_text(layout, dok_ids)
    rows, tasks = [], []

    def einheit(zid: str, dok: str, schicht: str, n: int) -> None:
        z, d = z_row[zid], docs[dok]
        key = f"{zid}|{d['file_name']}"
        rows.append(
            {
                "id": key,
                "schicht": schicht,
                "schicht_n": n,
                "id_a": zid,
                "id_b": dok,
                "start": None,
                "end": None,
                "absatz_sha12": p_sha[z["absatz_id"]],
                "rang": rang.get(f"{zid}|{dok}", ""),
            }
        )
        tasks.append(m.paar_aufgabe(cb, z, p_text[z["absatz_id"]], d, key))

    for dok, d in erg.items():
        for p in d["gewaehlt"]:
            zid, doc = p.split("|")
            einheit(zid, doc, dok, max(d["n_geschaetzt"], len(d["gewaehlt"])))
    for zid, doc in kontrollen:
        einheit(zid, doc, "kontrolle", 0)
    meta = {
        "vorhaben": PROJEKT,
        "codebuch_version": cb.version,
        "profil": m.PROFIL,
        "einheit": cb.unit,
        "grundgesamtheit": "kandidaten2.parquet (Ränge 1 bis 3 ohne Berichte) nach der zweiten Stufe; lokal",
        "einheiten": sum(d["paare"] for d in erg.values()),
        "groesse": len(gewaehlt),
        "kontrollpaare": len(kontrollen),
        "seed": SEED_R2,
        "seed_kontrolle": SEED_KONTROLLE2,
        "schicht": "dok",
        "aufteilung": "sequentiell je Dokument bis zum Ziel; N_h aus der Trefferrate der zweiten Stufe geschätzt",
        "selbstgewichtend": False,
        "schichten": {
            k: {
                "paare": v["paare"],
                "verarbeitet": v["verarbeitet"],
                "treffer": v["treffer"],
                "n_geschaetzt": v["n_geschaetzt"],
            }
            for k, v in erg.items()
        },
    }
    m.aufgaben_schreiben(PROJEKT, pl.DataFrame(rows), tasks, meta)


def auswertung() -> None:
    samp = m.lies_stichprobe(PROJEKT)
    lab = m.lies_labels(PROJEKT, "zuordnung")
    reg = samp.filter(pl.col("schicht") != "kontrolle")
    kon = samp.filter(pl.col("schicht") == "kontrolle")
    mild = {i: 1.0 if lab[i]["label"] in m.POSITIV else 0.0 for i in reg["id"].to_list()}
    streng = {
        i: {"ja": 1.0, "teilweise": 0.5}.get(lab[i]["label"], 0.0) for i in reg["id"].to_list()
    }
    est, ci, neff, n_pop = m.gewichtet(reg, mild)
    est_s, ci_s, _, _ = m.gewichtet(reg, streng)
    k = int(sum(mild.values()))
    lo, hi = m.wilson_interval(k, len(mild))
    cats = ("ja", "teilweise", "nein")
    g = json.loads((m.VALID / PROJEKT / "guete.json").read_text(encoding="utf-8"))["fragen"][
        "zuordnung"
    ]
    print("## Runde 2, Teil c")
    print(f"Endlabels reguläre ({len(mild)}): {dict(m.Counter(lab[i]['label'] for i in mild))}")
    print(f"mild roh {k}/{len(mild)} = {m.fmt(k / len(mild))} (Wilson {m.fmt(lo)} bis {m.fmt(hi)})")
    print(
        f"hochgerechnet mild {m.fmt(est)} ({m.fmt(ci[0])} bis {m.fmt(ci[1])}; n_eff {m.fmt(neff, 1)}, N {n_pop}); streng {m.fmt(est_s)} ({m.fmt(ci_s[0])} bis {m.fmt(ci_s[1])})"
    )
    for r in range(1, TIEFE2 + 1):
        sub = [i for i, s in zip(reg["id"], reg["rang"], strict=True) if s == str(r)]
        if sub:
            print(f"  Rang {r}: {int(sum(mild[i] for i in sub))}/{len(sub)}")
    je: dict[str, list[float]] = defaultdict(list)
    for r in reg.iter_rows(named=True):
        je[r["schicht"]].append(mild[r["id"]])
    print("  je Dokument:", {d: f"{int(sum(v))}/{len(v)}" for d, v in sorted(je.items())})
    ids = samp["id"].to_list()
    al = m.alpha_of([(lab[i]["a"], lab[i]["b"]) for i in ids], cats)
    al_reg = m.alpha_of([(lab[i]["a"], lab[i]["b"]) for i in reg["id"].to_list()], cats)
    print(
        f"α {m.fmt(al)} (merge {m.fmt(g['krippendorff_alpha'])}); reguläre {m.fmt(al_reg)}; gleich {sum(1 for i in ids if lab[i]['a'] == lab[i]['b'])} von {len(ids)}"
    )
    for who in ("a", "b"):
        print(
            f"  Kodierer {who.upper()}: ja {sum(1 for i in ids if lab[i][who] == 'ja')}, ja oder teilweise {sum(1 for i in ids if lab[i][who] in m.POSITIV)} von {len(ids)}"
        )
    kj = [lab[i]["label"] for i in kon["id"].to_list()]
    print(
        f"Kontrollpaare ({len(kj)}): {dict(m.Counter(kj))}; ja {kj.count('ja')}/{len(kj)} = {m.pct(kj.count('ja') / len(kj))}"
    )
    gp = m.VALID / PROJEKT / "gegenpruefung.csv"
    if gp.is_file():
        rows = list(csv.DictReader(gp.open(encoding="utf-8")))
        for who in ("a", "b"):
            print(
                f"  Gegenprüfung {who.upper()}: {sum(1 for r in rows if lab[r['id']][who] == r['label'])} von {len(rows)}"
            )
        print(
            f"  Gegenprüfung Endlabel: {sum(1 for r in rows if lab[r['id']]['label'] == r['label'])} von {len(rows)}"
        )
    erg = json.loads((m.LOKAL / "stufe2_ergebnis.json").read_text(encoding="utf-8"))
    print(
        "Stufe 2:",
        {
            d: (v["verarbeitet"], v["treffer"], v["n_geschaetzt"], v["paare"])
            for d, v in erg.items()
        },
    )
    gates = {
        "Präzision (mild, hochgerechnet) ≥ 0,8": est >= m.KRIT_PRAEZISION,
        "α ≥ 0,7": al is not None and al >= m.KRIT_ALPHA,
        "Kontrollpaare ja ≤ 15 %": kj.count("ja") / len(kj) <= m.KRIT_KONTROLLE,
        "Extraktion (Runde 1, unverändert) ≥ 0,8": True,
    }
    for k2, v in gates.items():
        print(f"  {'erfüllt' if v else 'NICHT erfüllt'}: {k2}")
    print("Urteil:", "bauen" if all(gates.values()) else "verworfen (keine zweite Umbaurunde)")


if __name__ == "__main__":
    {
        "kandidaten": kandidaten2,
        "stufe2": stufe2,
        "stichprobe": stichprobe,
        "auswertung": auswertung,
    }[sys.argv[1]]()
