"""Rechnet die Zahlen von `21-geld.md` nach (Vorhaben 21 „Geld auf der Karte", Stufe 1).

    uv run python -I docs/plans/21-geld-messung.py [--runde 1|2] [--teil bestand|a|b|stichprobe|c|d|e|f|alle]

`--runde 2` (Umbaurunde, Plan § 14) rechnet mit den Regeln der Runde 2 (Konstanten `LISTENTITEL`,
`INFO_ARTEN`, `GRENZE_BETRAG`; nur Beschlussvorschlag, kein Rückfall), liest und schreibt unter
`validierung/21-geld-2/` und `messdaten/21-geld-2/`; ohne den Schalter bleibt Runde 1 bytegleich.

Liest, was `georep run` für die Profile schreibt (Pfade aus `georep paths`): `processed/kennungen.parquet`
(Vorhaben 12, Art `betrag`, mit `section`), `dokumente_abschnitte.parquet` und `dokumente_kopf.parquet`
(11), `dokumente_vorgang.parquet` (14), `dokumente_wahlbezirke_stelle.parquet` und `treffer_stellen.parquet`
(16), `beschlusslage.parquet` (26), `wahlbezirke_bedarf.parquet` (22), `wahlbezirke_kontext.parquet`
(`hb_score`, Quartiersatlas) und `wahlbezirke_auswertung.parquet` (Wahlbeteiligung), dazu den Rohtextstore
(nur für den Merker „Bezirksmittel", Teil a) und den Haushaltsplan Düsseldorf 2025 (Entwurf) unter
`$GEOREP_FREMDDATEN/../haushalt/` (Teil d, nicht im Repo, Prüfsumme wird geprüft). Die Schritte `sections`,
`places`, `identifiers`, `need`, `council_results`, `outcomes` müssen für das Profil gelaufen sein
(`georep run <schritt>`; `kennungen` und die Stelle liegen vor 2026-11-29 nicht in `processed/`).

Teile (Messplan § 3): `a` Umfang, `b` Vorgänge, `stichprobe` (Grundgesamtheit der Zuordnungen und
Aufgaben für `georep validate`), `c` Güte (aus den Labels der Kodierung), `d` Haushalt, `e` Empfindlichkeit,
`f` Hypothesen HG1 und HG2 (explorativ). Mönchengladbach: nur Teil a und b (keine Stelle, § 6 des Plans).

Die Regeln (§ 2) stehen vor dem ersten Lauf im Messplan (Commit 9437794); hier sind sie Code. Was die
Auslegung offen ließ, steht als Konstante mit Begründung: `BEZIRKSMITTEL` (Antwort 2 von Konrad) wurde vor
der Kodierung festgelegt.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from types import ModuleType

os.environ.setdefault("POLARS_MAX_THREADS", "4")
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
from scipy import stats  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
MESSDATEN = Path(os.environ.get("GEOREP_MESSDATEN", "/media/konrad/xtraspace/georep/messdaten"))
HAUSHALT = Path(
    os.environ.get("GEOREP_HAUSHALT", "/media/konrad/xtraspace/georep/fremddaten/haushalt")
)
ARBEIT = MESSDATEN / "21-geld"
VALID = REPO / "validierung" / "21-geld"
RUNDE = 1  # `--runde 2` setzt 2 und biegt ARBEIT und VALID um (`runde_setzen`)
# Regeln der Umbaurunde (Plan § 14), festgelegt vor der Ziehung der neuen Stichprobe (Seed 2122):
# Listentitel aus den Titeln der Fehlfälle von Runde 1 (Unterhaltung von Grundstücken im Stadtbezirk, Bauunterhalt
# nach Liste, Verwendung von Haushaltsmitteln); Informationsvorlagen und Beträge über 100 Mio. € bekommen keinen Betrag.
LISTENTITEL = re.compile(
    r"Unterhaltung von Grundstücken|Bauunterhalt|\bListe\b|Verwendung (?:von|der) (?:\w+ )?(?:Haushalts)?[Mm]ittel"
)
INFO_ARTEN = frozenset({"Informationsvorlage", "Bezirksvertretung Informationsvorlage"})
GRENZE_BETRAG = 1e8
SEED_RUNDE2 = 2122
# Fälle aus Runde 1, die als Beispiele im Codebuch Fassung 2 stehen und darum nicht in die neue Stichprobe kommen
BEISPIELE_RUNDE1 = (
    "00448689.pdf-730",
    "00438662.pdf-925",
    "00459637.pdf-7078",
    "00421195.pdf-2380",
    "00392005.pdf-650",
    "00437097.pdf-969",
)
AUSGESCHLOSSEN = {"gross": 0}


def runde_setzen(runde: int) -> None:
    global RUNDE, ARBEIT, VALID
    RUNDE = runde
    if runde == 2:
        ARBEIT = MESSDATEN / "21-geld-2"
        VALID = REPO / "validierung" / "21-geld-2"


BEDARF22 = REPO / "docs" / "plans" / "22-bedarf-messung.py"
HAUSHALT_XML = "investitionsmassnahmen-haushalt-2025-entwurf.xml"
HAUSHALT_SHA = "42d85251625e3d752d9c16a66fc9604c79049a896a265c4289a7c6b9876ae017"
HAUSHALT_BYTES = 1652312
PROFIL = "duesseldorf"
SEED = 21
PERMUTATIONEN = 10_000
BOOTSTRAP = 2_000
ALPHA = 0.05
GESAMTSTAEDTISCH = 5  # Plan § 2.4: mehr als 5 Wahlbezirke heißt gesamtstädtisch
KRITERIUM_PRAEZISION = 0.9  # Plan § 4
KRITERIUM_ALPHA = 0.8
# Verfügungsmittel der Bezirksvertretungen (Antwort 2 von Konrad, 2026-11-29). Festgelegt vor der
# Kodierung; der Merker steht im Fenster von ±400 Zeichen um den Betrag und im Beschlussvorschlag. Die
# Kodierung (Frage `bezirksmittel`) misst, wie oft die Regel recht hat.
BEZIRKSMITTEL = re.compile(
    r"Verfügungsmittel|Bezirksmittel|Bezirksvertretungsmittel|bezirklich\w*\s+(?:Haushalts)?[Mm]ittel"
    r"|(?:Haushalts)?[Mm]ittel\s+(?:der|des)\s+(?:Bezirksvertretung|Bezirks)\w*"
    r"|(?:Budget|Etat)\s+der\s+Bezirksvertretung"
)
FENSTER_MITTEL = 400


# --- Hilfen ----------------------------------------------------------------------------------------
def fmt(x: float, nachkomma: int = 3) -> str:
    """Deutsch: Komma als Dezimaltrenner, schmales Leerzeichen als Tausendertrenner (wie die Seite)."""
    s = f"{x:,.{nachkomma}f}"
    return s.replace(",", " ").replace(".", ",")


def eur(x: float) -> str:
    if abs(x) >= 1e9:
        return f"{fmt(x / 1e9, 2)} Mrd. €"
    if abs(x) >= 1e6:
        return f"{fmt(x / 1e6, 1)} Mio. €"
    return f"{fmt(x, 0)} €"


def pct(a: float, b: float) -> str:
    return "–" if not b else f"{fmt(100 * a / b, 1)} %"


def paths(profile: str) -> dict[str, str]:
    exe = Path(sys.executable).parent / "georep"
    out = subprocess.run(
        [str(exe), "--profile", profile, "paths"], check=True, capture_output=True, text=True
    ).stdout
    return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def wilson(k: float, n: float, z: float = 1.959964) -> tuple[float, float]:
    if n <= 0:
        return float("nan"), float("nan")
    p = k / n
    nenner = 1 + z * z / n
    mitte = (p + z * z / (2 * n)) / nenner
    halb = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / nenner
    return max(0.0, mitte - halb), min(1.0, mitte + halb)


def lade_modul(pfad: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, pfad)
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    sys.modules[name] = modul
    spec.loader.exec_module(modul)
    return modul


def wb_de(w: int) -> str:
    return f"WB {w}"


# --- Laden und Regeln (Plan § 2) ----------------------------------------------------------------
class Daten:
    """Alle Eingaben eines Profils; `stelle` ist leer, wo das Profil keine Stelle hat (MG)."""

    def __init__(self, profil: str) -> None:
        self.profil = profil
        p = paths(profil)
        self.root = Path(p["root"])
        self.proc = Path(p["processed"])
        self.text_store = Path(p["text_store"]).with_name("rohtexte.parquet")
        papers = pl.read_parquet(self.root / "interim" / "papers.parquet").select(
            "id", "name", "paper_type", pl.col("date").alias("datum"), "file_name"
        )
        kopf = pl.read_parquet(self.proc / "dokumente_kopf.parquet").select(
            "id", "formular", "beschlussvorschlag", "beratungsfolge"
        )
        self.docs = papers.join(kopf, on="id", how="left").with_columns(
            pl.col("beratungsfolge")
            .list.eval(pl.element().struct.field("gremium"))
            .alias("gremien")
        )
        self.kennungen = pl.read_parquet(self.proc / "kennungen.parquet")
        self.abschnitte = pl.read_parquet(self.proc / "dokumente_abschnitte.parquet")
        self.vorgang = pl.read_parquet(self.proc / "dokumente_vorgang.parquet")
        stelle = self.proc / "dokumente_wahlbezirke_stelle.parquet"
        self.stelle = (
            pl.read_parquet(stelle)
            if stelle.exists()
            else pl.DataFrame(
                schema={
                    "id": pl.String,
                    "wahlkreis_id": pl.Int64,
                    "erwaehnungen": pl.Int64,
                    "handelt_von": pl.Boolean,
                }
            )
        )
        bl = self.proc / "beschlusslage.parquet"
        self.beschlusslage = pl.read_parquet(bl) if bl.exists() else None

    def hat_bv_abschnitt(self) -> set[str]:
        return set(
            self.abschnitte.filter(
                (pl.col("kind") == "abschnitt") & (pl.col("section") == "beschlussvorschlag")
            )
            .get_column("id")
            .to_list()
        )


def kandidaten(d: Daten) -> pl.DataFrame:
    """Regel 1: Beträge aus dem Beschlussvorschlag; fehlt der Abschnitt, aus der Sachdarstellung.
    Runde 2: nur der Beschlussvorschlag, keine Informationsvorlage, kein Listentitel."""
    bv = d.hat_bv_abschnitt()
    b = d.kennungen.filter(pl.col("kind") == "betrag").with_columns(
        pl.col("norm").cast(pl.Float64).alias("betrag"),
        pl.col("id").is_in(list(bv)).alias("hat_bv"),
    )
    if RUNDE >= 2:
        raus = d.docs.filter(
            pl.col("paper_type").is_in(list(INFO_ARTEN))
            | pl.col("name").fill_null("").str.contains(LISTENTITEL.pattern)
        ).get_column("id")
        return b.filter(
            pl.col("hat_bv")
            & (pl.col("section") == "beschlussvorschlag")
            & ~pl.col("id").is_in(raus.to_list())
        ).drop_nulls("betrag")
    return b.filter(
        (pl.col("hat_bv") & (pl.col("section") == "beschlussvorschlag"))
        | (~pl.col("hat_bv") & (pl.col("section") == "sachdarstellung"))
    ).drop_nulls("betrag")


def je_dokument(k: pl.DataFrame) -> pl.DataFrame:
    """Regel 2: A größter Einzelbetrag, B Summe der verschiedenen Beträge, C erster Betrag."""
    k = k.sort("id", "start")
    a = (
        k.sort("id", "betrag", "start", descending=[False, True, False])
        .group_by("id", maintain_order=True)
        .agg(
            pl.col("betrag").first().alias("betrag_a"),
            pl.col("start").first().alias("start_a"),
            pl.col("end").first().alias("end_a"),
            pl.col("attr").first().alias("attr_a"),
            pl.col("section").first().alias("abschnitt"),
        )
    )
    b = k.group_by("id", maintain_order=True).agg(
        pl.col("betrag").unique().sum().alias("betrag_b"), pl.len().alias("n_betraege")
    )
    c = k.group_by("id", maintain_order=True).agg(
        pl.col("betrag").first().alias("betrag_c"),
        pl.col("start").first().alias("start_c"),
        pl.col("end").first().alias("end_c"),
    )
    # Runde 2: Beträge über 100 Mio. € (Extraktionsfehler, Programme): das ganze Dokument bekommt keinen Betrag
    if RUNDE >= 2:
        AUSGESCHLOSSEN["gross"] = a.filter(pl.col("betrag_a") > GRENZE_BETRAG).height
        a = a.filter(pl.col("betrag_a") <= GRENZE_BETRAG)
    return a.join(b, on="id").join(c, on="id").sort("id")


def vorgangsregel(d: Daten, dok: pl.DataFrame, variante: str = "a") -> pl.DataFrame:
    """Regel 3: ein Betrag je Vorgang. Gleiche Beträge zählen einmal; bei Abweichung gilt das letzte
    Dokument mit Beschlussvorschlag (Datum, dann Id), sonst das letzte mit Betrag."""
    spalte = f"betrag_{variante}"
    x = (
        dok.select("id", spalte)
        .join(d.vorgang.select("id", "vorgang"), on="id", how="left")
        .join(d.docs.select("id", "datum", "beschlussvorschlag"), on="id", how="left")
        .with_columns(pl.col("vorgang").fill_null(pl.col("id")))
    )
    x = x.with_columns(pl.col("beschlussvorschlag").fill_null(False))
    verschieden = x.group_by("vorgang").agg(pl.col(spalte).n_unique().alias("n_verschieden"))
    # Rang: Dokumente mit Beschlussvorschlag zuerst, dann nach Datum und Id absteigend
    x = (
        x.join(verschieden, on="vorgang")
        .sort(
            ["vorgang", "beschlussvorschlag", "datum", "id"],
            descending=[False, True, True, True],
            nulls_last=True,
        )
        .group_by("vorgang", maintain_order=True)
        .agg(
            pl.col("id").first().alias("id"),
            pl.col(spalte).first().alias("betrag"),
            pl.col("n_verschieden").first(),
            pl.len().alias("n_dokumente"),
            pl.col("datum").first().alias("datum"),
        )
    )
    return x


def orte(d: Daten) -> pl.DataFrame:
    """Regel 4: Wahlbezirke je Dokument (handelt_von), Anteil nach Erwähnungen; Klasse des Orts."""
    s = (
        d.stelle.filter(pl.col("handelt_von"))
        .group_by("id", "wahlkreis_id")
        .agg(pl.col("erwaehnungen").sum())
    )
    n = s.group_by("id").agg(pl.len().alias("n_wb"), pl.col("erwaehnungen").sum().alias("n_erw"))
    s = s.join(n, on="id").with_columns((pl.col("erwaehnungen") / pl.col("n_erw")).alias("anteil"))
    return s.with_columns(
        pl.when(pl.col("n_wb") > GESAMTSTAEDTISCH)
        .then(pl.lit("gesamtstaedtisch"))
        .otherwise(pl.lit("wahlbezirk"))
        .alias("ortsklasse")
    )


def ortsklasse_je_dokument(d: Daten) -> pl.DataFrame:
    s = orte(d)
    return s.group_by("id").agg(pl.col("n_wb").first(), pl.col("ortsklasse").first())


def zuordnungen(
    d: Daten, vg: pl.DataFrame, nur_beschlossen: bool = False
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Betrag je Wahlbezirk (aufgeteilt nach Erwähnungen) und je Ortsklasse; liefert (je_wb, klassen)."""
    o = orte(d)
    x = vg.join(ortsklasse_je_dokument(d), on="id", how="left").with_columns(
        pl.col("ortsklasse").fill_null("ohne_ort")
    )
    if nur_beschlossen:
        assert d.beschlusslage is not None
        ok = d.beschlusslage.filter(pl.col("klasse").is_in(["beschlossen", "geaendert"])).select(
            "id"
        )
        x = x.join(ok, on="id", how="semi")
    klassen = x.group_by("ortsklasse").agg(
        pl.len().alias("vorgaenge"), pl.col("betrag").sum().alias("summe")
    )
    je_wb = (
        x.filter(pl.col("ortsklasse") == "wahlbezirk")
        .join(o.filter(pl.col("ortsklasse") == "wahlbezirk"), on="id")
        .with_columns((pl.col("betrag") * pl.col("anteil")).alias("betrag_wb"))
        .group_by("wahlkreis_id")
        .agg(
            pl.col("betrag_wb").sum().alias("summe"),
            pl.col("anteil").sum().alias("vorgaenge"),
        )
        .sort("wahlkreis_id")
    )
    return je_wb, klassen


# --- Teil a ---------------------------------------------------------------------------------------
def dokumentart(t: str | None) -> str:
    if t in {
        "Beschlussvorlage",
        "Informationsvorlage",
        "Bezirksvertretung Beschlussvorlage",
        "Bezirksvertretung Informationsvorlage",
        "Bedarfsbeschluss",
        "A+F Beschluss",
    }:
        return t
    if t is None:
        return "ohne Art"
    if t.startswith("Antrag") or t.startswith("Haushaltsantrag"):
        return "Antrag (alle Fraktionen)"
    if t.startswith("Anfrage") or t.startswith("zAnfrage"):
        return "Anfrage (alle Fraktionen)"
    return "übrige"


def bezirksmittel_merker(d: Daten, ziel: pl.DataFrame, spalte: str = "start_a") -> pl.DataFrame:
    """Merker je Dokument: Verfügungsmittel der Bezirksvertretung (Regel `BEZIRKSMITTEL`), im Fenster
    um den Betrag oder im Beschlussvorschlag. Liest den Rohtext; nur für die Dokumente von `ziel`."""
    ids = ziel.get_column("id").to_list()
    mit = d.docs.filter(pl.col("id").is_in(ids)).select("id", "file_name")
    roh = pl.read_parquet(d.text_store, columns=["name", "text"]).rename({"name": "file_name"})
    bv = (
        d.abschnitte.filter(
            (pl.col("kind") == "abschnitt") & (pl.col("section") == "beschlussvorschlag")
        )
        .group_by("id")
        .agg(pl.col("start").min().alias("bv_start"), pl.col("end").max().alias("bv_end"))
    )
    x = (
        ziel.select("id", spalte, spalte.replace("start", "end"))
        .join(mit, on="id")
        .join(roh, on="file_name", how="left")
        .join(bv, on="id", how="left")
    )
    treffer = []
    for r in x.iter_rows(named=True):
        t = r["text"] or ""
        s, e = r[spalte], r[spalte.replace("start", "end")]
        fenster = t[max(0, s - FENSTER_MITTEL) : e + FENSTER_MITTEL]
        beschl = t[r["bv_start"] : r["bv_end"]] if r["bv_start"] is not None else ""
        treffer.append(bool(BEZIRKSMITTEL.search(fenster) or BEZIRKSMITTEL.search(beschl)))
    return pl.DataFrame({"id": x.get_column("id"), "bezirksmittel": treffer})


def teil_a(profil: str) -> dict[str, pl.DataFrame]:
    print(f"\n## Teil a: Umfang ({profil})")
    d = Daten(profil)
    k = kandidaten(d)
    dok = je_dokument(k)
    if RUNDE >= 2:
        print(
            f"  Runde 2: wegen eines Betrags über 100 Mio. € ohne Betrag {fmt(AUSGESCHLOSSEN['gross'], 0)} Dokumente"
        )
    n_docs = d.docs.height
    n_text = d.docs.join(
        pl.read_parquet(d.text_store, columns=["name"]).rename({"name": "file_name"}),
        on="file_name",
        how="semi",
    ).height
    print(f"  Dokumente im Korpus {fmt(n_docs, 0)}, davon mit Rohtext {fmt(n_text, 0)}")
    alle_betraege = d.kennungen.filter(pl.col("kind") == "betrag")
    print(
        f"  Betragsspannen insgesamt {fmt(alle_betraege.height, 0)} in "
        f"{fmt(alle_betraege['id'].n_unique(), 0)} Dokumenten; Kandidaten nach Regel 1 "
        f"{fmt(k.height, 0)} in {fmt(dok.height, 0)} Dokumenten "
        f"({pct(dok.height, n_docs)} der Dokumente, {pct(dok.height, n_text)} der mit Rohtext)"
    )
    bv = d.hat_bv_abschnitt()
    ohne_betrag_im_bv = len(
        bv
        - set(
            d.kennungen.filter(
                (pl.col("kind") == "betrag") & (pl.col("section") == "beschlussvorschlag")
            )
            .get_column("id")
            .to_list()
        )
    )
    print(
        f"  Dokumente mit Beschlussvorschlag-Abschnitt {fmt(len(bv), 0)}, davon ohne Betrag darin "
        f"{fmt(ohne_betrag_im_bv, 0)} (nach Regel 1 ohne Betrag, kein Rückfall auf die Sachdarstellung)"
    )
    print(
        "  Abschnitt des gewählten Betrags: "
        + ", ".join(f"{a} {fmt(n, 0)}" for a, n in dok.group_by("abschnitt").len().iter_rows())
    )
    print(
        "  gewählter Betrag mit attr: "
        + ", ".join(
            f"{a if a else 'ohne'} {fmt(n, 0)}" for a, n in dok.group_by("attr_a").len().iter_rows()
        )
    )
    print(
        f"  Summe der Beträge je Dokument (A) {eur(dok['betrag_a'].sum())}, B {eur(dok['betrag_b'].sum())}, "
        f"C {eur(dok['betrag_c'].sum())}; Median A {eur(dok['betrag_a'].median() or 0)}, "
        f"Maximum A {eur(dok['betrag_a'].max() or 0)}"
    )
    ueber = dok.filter(pl.col("betrag_a") > 1e9)
    print(
        f"  Beträge über 1 Mrd. € (A): {fmt(ueber.height, 0)} Dokumente mit zusammen {eur(ueber['betrag_a'].sum())}; "
        f"Summe A ohne sie {eur(dok['betrag_a'].sum() - ueber['betrag_a'].sum())}; "
        f"über 100 Mio. €: {fmt(dok.filter(pl.col('betrag_a') > 1e8).height, 0)} Dokumente"
    )
    gross = dok.sort("betrag_a", descending=True).head(5)
    print("  die fünf größten Beträge A: " + ", ".join(eur(x) for x in gross["betrag_a"]))
    # Ort
    ok = ortsklasse_je_dokument(d)
    x = dok.join(ok, on="id", how="left").with_columns(
        pl.col("ortsklasse").fill_null("ohne_ort"), pl.col("n_wb").fill_null(0)
    )
    if profil == PROFIL:
        mit_ort = x.filter(pl.col("n_wb") > 0).height
        ein = x.filter(pl.col("n_wb") == 1).height
        zwei_fuenf = x.filter(pl.col("n_wb").is_between(2, GESAMTSTAEDTISCH)).height
        stadt = x.filter(pl.col("n_wb") > GESAMTSTAEDTISCH).height
        print(
            f"  Dokumente mit Betrag: mit Ort (handelt_von) {fmt(mit_ort, 0)} ({pct(mit_ort, dok.height)}), "
            f"mit genau einem Wahlbezirk {fmt(ein, 0)} ({pct(ein, dok.height)}), mit 2 bis 5 {fmt(zwei_fuenf, 0)}, "
            f"gesamtstädtisch (> 5) {fmt(stadt, 0)}, ohne Ort {fmt(dok.height - mit_ort, 0)}"
        )
    # je Dokumentart
    x = x.join(d.docs.select("id", "paper_type"), on="id").with_columns(
        pl.col("paper_type").map_elements(dokumentart, return_dtype=pl.String).alias("art")
    )
    docs_art = d.docs.with_columns(
        pl.col("paper_type").map_elements(dokumentart, return_dtype=pl.String).alias("art")
    )
    n_art = dict(docs_art.group_by("art").len().iter_rows())
    print(
        "  je Dokumentart: Dokumente | mit Betrag (Anteil) | mit Betrag und Ort | Summe A | davon Ort 1 WB"
    )
    for art, n in sorted(n_art.items(), key=lambda t: -t[1]):
        s = x.filter(pl.col("art") == art)
        print(
            f"    {art:40s} {fmt(n, 0):>8s} | {fmt(s.height, 0):>6s} ({pct(s.height, n):>7s}) | "
            f"{fmt(s.filter(pl.col('n_wb') > 0).height, 0):>6s} | {eur(s['betrag_a'].sum()):>14s} | "
            f"{fmt(s.filter(pl.col('n_wb') == 1).height, 0):>6s}"
        )
    # Summen in € je Jahr der Hauptperiode (Datum des Dokuments)
    je_jahr = (
        dok.join(d.docs.select("id", "datum"), on="id")
        .with_columns(pl.col("datum").dt.year().alias("jahr"))
        .group_by("jahr")
        .agg(pl.len().alias("dokumente"), pl.col("betrag_a").sum().alias("summe"))
        .sort("jahr")
    )
    print(
        "  je Jahr (vor der Vorgangsregel): "
        + "; ".join(f"{j}: {fmt(n, 0)} Dok., {eur(s)}" for j, n, s in je_jahr.iter_rows())
    )
    # Bezirksmittel (Antwort 2)
    mitt = bezirksmittel_merker(d, dok)
    dok2 = dok.join(mitt, on="id")
    bm = dok2.filter(pl.col("bezirksmittel"))
    bm = bm.join(d.docs.select("id", "paper_type"), on="id")
    print(
        f"  Verfügungsmittel der Bezirksvertretungen (Regel BEZIRKSMITTEL): {fmt(bm.height, 0)} Dokumente mit Betrag "
        f"({pct(bm.height, dok.height)}), Summe A {eur(bm['betrag_a'].sum())} "
        f"({pct(bm['betrag_a'].sum(), dok.filter(pl.col('betrag_a') <= 1e9)['betrag_a'].sum())} der Summe ohne Beträge über 1 Mrd. €); davon in Bezirksvertretungs-Vorlagen "
        f"{fmt(bm.filter(pl.col('paper_type').str.starts_with('Bezirksvertretung')).height, 0)}"
    )
    return {"dok": dok, "x": x, "bm": dok2.select("id", "bezirksmittel")}


# --- Teil b ---------------------------------------------------------------------------------------
def teil_b(profil: str) -> pl.DataFrame:
    print(f"\n## Teil b: Vorgänge ({profil})")
    d = Daten(profil)
    dok = je_dokument(kandidaten(d))
    vg = vorgangsregel(d, dok, "a")
    n_vor = vg.height
    print(
        f"  Dokumente mit Betrag {fmt(dok.height, 0)} -> Vorgänge mit Betrag {fmt(n_vor, 0)}: "
        f"Faktor Anzahl {fmt(dok.height / n_vor, 3)}; Summe vorher {eur(dok['betrag_a'].sum())}, "
        f"nachher {eur(vg['betrag'].sum())}: Faktor Summe {fmt(dok['betrag_a'].sum() / vg['betrag'].sum(), 3)}"
    )
    mehr = vg.filter(pl.col("n_dokumente") > 1)
    print(
        f"  Vorgänge mit mehr als einem Dokument mit Betrag: {fmt(mehr.height, 0)}; davon mit abweichenden Beträgen "
        f"{fmt(mehr.filter(pl.col('n_verschieden') > 1).height, 0)} (Regel: letztes Dokument mit Beschlussvorschlag)"
    )
    if profil == PROFIL:
        for v in "bc":
            vv = vorgangsregel(d, je_dokument(kandidaten(d)), v)
            print(
                f"  Variante {v.upper()}: {fmt(vv.height, 0)} Vorgänge, Summe {eur(vv['betrag'].sum())}"
            )
        je_wb, klassen = zuordnungen(d, vg)
        print("  Vorgänge nach Ort (A, nach Regel 3): Klasse | Vorgänge | Summe")
        gesamt = vg["betrag"].sum()
        for kl, n, s in klassen.sort("ortsklasse").iter_rows():
            print(f"    {kl:18s} {fmt(n, 0):>6s} | {eur(s):>14s} ({pct(s, gesamt)})")
        print(
            f"  je Wahlbezirk zugeordnet: {je_wb.height} Wahlbezirke, Summe {eur(je_wb['summe'].sum())}; "
            f"Median je Wahlbezirk {eur(je_wb['summe'].median() or 0)}, Spanne "
            f"{eur(je_wb['summe'].min() or 0)} bis {eur(je_wb['summe'].max() or 0)}"
        )
        nur_bs, kl2 = zuordnungen(d, vg, nur_beschlossen=True)
        print(
            f"  nur beschlossene Vorgänge (Beschlusslage 26: beschlossen oder geändert): "
            f"Summe zugeordnet {eur(nur_bs['summe'].sum())} ({pct(nur_bs['summe'].sum(), je_wb['summe'].sum())})"
        )
    return vg


# --- Stichprobe (Teil c, Vorbereitung) ----------------------------------------------------------
def gremiengruppe(art: str | None, gremien: list[str] | None) -> str:
    if art is not None and art.startswith("Bezirksvertretung"):
        return "bv"
    if gremien and any(g == "Rat" for g in gremien):
        return "rat"
    return "fach"


def teil_stichprobe() -> None:
    """Grundgesamtheit der Zuordnungen (Dokument, Betrag) mit Ort von 1 bis 5 Wahlbezirken, nach der
    Vorgangsregel; Schichten Gremiengruppe × Ortsart, dazu die Schicht der Bezirksmittel-Regel."""
    print("\n## Stichprobe: Grundgesamtheit der Zuordnungen")
    d = Daten(PROFIL)
    dok = je_dokument(kandidaten(d))
    vg = vorgangsregel(d, dok, "a")
    o = ortsklasse_je_dokument(d)
    z = vg.join(o, on="id").filter(pl.col("ortsklasse") == "wahlbezirk")
    z = z.join(dok.select("id", "start_a", "end_a", "attr_a", "abschnitt"), on="id")
    z = z.join(d.docs.select("id", "name", "paper_type", "file_name", "gremien"), on="id")
    bplan = set(d.kennungen.filter(pl.col("kind") == "bplan").get_column("id").unique().to_list())
    adr = set(
        pl.read_parquet(d.proc / "adressen_wahlbezirke.parquet").get_column("id").unique().to_list()
    )
    tr = pl.read_parquet(d.proc / "treffer_stellen.parquet").filter(
        pl.col("stelle").is_in(["titel", "betreff", "kern"])
    )
    namen = (
        tr.sort("id", "start")
        .group_by("id", maintain_order=True)
        .agg(pl.col("value").unique(maintain_order=True).head(4).alias("w"))
        .with_columns(pl.col("w").list.join("; ").str.slice(0, 80).alias("orte"))
        .select("id", "orte")
    )
    z = z.join(namen, on="id", how="left").with_columns(pl.col("orte").fill_null("(im Fließtext)"))
    mitt = bezirksmittel_merker(d, z, "start_a")
    z = z.join(mitt, on="id")
    z = z.with_columns(
        pl.struct("paper_type", "gremien")
        .map_elements(
            lambda s: gremiengruppe(s["paper_type"], s["gremien"]), return_dtype=pl.String
        )
        .alias("gremium"),
        pl.col("id")
        .map_elements(
            lambda i: "bplan" if i in bplan else ("adresse" if i in adr else "strasse_stadtteil"),
            return_dtype=pl.String,
        )
        .alias("ortsart"),
    ).with_columns(
        # Runde 2: keine eigene Schicht der Bezirksmittel (Frage 51 bleibt unberührt)
        pl.when(pl.col("bezirksmittel") & pl.lit(RUNDE < 2))
        .then(pl.lit("bezirksmittel"))
        .otherwise(pl.col("gremium") + pl.lit("-") + pl.col("ortsart"))
        .alias("schicht"),
        (pl.col("file_name") + pl.lit("-") + pl.col("start_a").cast(pl.String)).alias("aufgabe"),
        pl.col("id").alias("id_a"),
        pl.col("id").alias("id_b"),
        pl.col("start_a").alias("start"),
        pl.col("end_a").alias("end"),
        pl.col("n_wb").cast(pl.String).alias("zahl_wb"),
    )
    ARBEIT.mkdir(parents=True, exist_ok=True)
    if RUNDE >= 2:
        z = z.filter(~pl.col("aufgabe").is_in(list(BEISPIELE_RUNDE1)))
    z = z.drop("gremien", strict=False)
    z.write_parquet(ARBEIT / "grundgesamtheit.parquet")
    print(f"  Zuordnungen: {fmt(z.height, 0)}; Schichten:")
    for s, n in z.group_by("schicht").len().sort("schicht").iter_rows():
        print(f"    {s:28s} {fmt(n, 0):>6s}")
    print(
        f"  -> {ARBEIT / 'grundgesamtheit.parquet'} (sha256 {sha256(ARBEIT / 'grundgesamtheit.parquet')[:16]}…)"
    )


# --- Teil c ---------------------------------------------------------------------------------------
def teil_c() -> None:
    print("\n## Teil c: Güte der Zuordnung (Kodierung nach validierung/21-geld)")
    labels = pl.read_csv(VALID / "labels.csv", infer_schema=False)
    st = pl.read_csv(VALID / "stichprobe.csv", infer_schema=False).with_columns(
        pl.col("schicht_n").cast(pl.Int64)
    )
    gp = pl.read_parquet(ARBEIT / "grundgesamtheit.parquet").select(
        pl.col("aufgabe").alias("id"),
        "id_a",
        "betrag",
        "n_wb",
        "gremium",
        "ortsart",
        "bezirksmittel",
        "abschnitt",
        pl.col("paper_type").map_elements(dokumentart, return_dtype=pl.String).alias("art"),
        pl.when(pl.col("n_wb") == 1)
        .then(pl.lit("1 Wahlbezirk"))
        .otherwise(pl.lit("2 bis 5"))
        .alias("wb"),
    )
    z = labels.filter(pl.col("frage") == "zusammen").select("id", pl.col("label").alias("zusammen"))
    x = st.join(z, on="id").join(gp, on="id")
    n = x.height
    n_h = x.group_by("schicht").agg(pl.len().alias("m"), pl.col("schicht_n").first().alias("N"))
    x = x.join(n_h, on="schicht").with_columns((pl.col("N") / pl.col("m")).alias("w"))
    guete = json.loads((VALID / "guete.json").read_text(encoding="utf-8"))
    q = guete["fragen"]["zusammen"]
    print(
        f"  n = {n}; α (nominal) der Kodierer A und B für `zusammen` {fmt(q['krippendorff_alpha'])}, "
        f"gleich {q['einig']} von {q['beide']}"
    )

    def praez(df: pl.DataFrame, ignoriere_unklar: bool) -> tuple[float, float, float, float, int]:
        d2 = df.filter(pl.col("zusammen") != "unklar") if ignoriere_unklar else df
        if d2.is_empty():
            return float("nan"), float("nan"), float("nan"), float("nan"), 0
        hit = (d2["zusammen"] == "ja").cast(pl.Float64)
        roh = float(hit.mean() or 0)
        w = d2["w"]
        gew = float((hit * w).sum() / w.sum())
        n_eff = float(w.sum() ** 2 / (w**2).sum())
        lo, hi = wilson(gew * n_eff, n_eff)
        return roh, gew, lo, hi, d2.height

    roh, gew, lo, hi, nn = praez(x, False)
    roh_u, gew_u, lo_u, hi_u, nn_u = praez(x, True)
    wlo, whi = wilson(roh * n, n)
    print(
        f"  Präzision (ja unter allen, unklar zählt als nein): roh {fmt(roh)} (Wilson {fmt(wlo)} bis {fmt(whi)}, n {n}); "
        f"hochgerechnet auf die Grundgesamtheit {fmt(gew)} (Wilson mit n_eff {fmt(lo)} bis {fmt(hi)})"
    )
    print(
        f"  Präzision ohne unklar (ja unter ja und nein, n {nn_u}): roh {fmt(roh_u)}, hochgerechnet {fmt(gew_u)} "
        f"({fmt(lo_u)} bis {fmt(hi_u)})"
    )
    print(f"  Verteilung: {dict(Counter(x['zusammen'].to_list()))}")
    print("  je Schicht: Schicht | n | N | ja | Anteil ja")
    for s in sorted(x["schicht"].unique().to_list()):
        sub = x.filter(pl.col("schicht") == s)
        ja = int((sub["zusammen"] == "ja").sum())
        print(
            f"    {s:28s} {sub.height:3d} | {sub['schicht_n'][0]:6d} | {ja:3d} | {fmt(ja / sub.height, 2)}"
        )
    for dim in ("gremium", "ortsart", "wb", "art", "abschnitt"):
        print(f"  je {dim} (roh):")
        for g in sorted(x[dim].unique().to_list()):
            sub = x.filter(pl.col(dim) == g)
            ja = int((sub["zusammen"] == "ja").sum())
            lo2, hi2 = wilson(ja, sub.height)
            print(
                f"    {g:20s} {ja:3d} von {sub.height:3d} = {fmt(ja / sub.height, 2)} ({fmt(lo2, 2)} bis {fmt(hi2, 2)})"
            )
    # Gegenprüfung der lokalen Kodierer an 20 Fällen (blindes Urteil des Schlichters, vor dem Blick auf A und B)
    gpr = pl.read_csv(VALID / "gegenpruefung.csv", infer_schema=False)
    ab = labels.filter(pl.col("frage").is_in(["zusammen", "bezirksmittel"])).select(
        "id", "frage", "kodierer_a", "kodierer_b", "label"
    )
    print(f"  Gegenprüfung: {gpr.height} Fälle, blind vom Schlichter kodiert")
    for frage in ("zusammen", "bezirksmittel"):
        m = ab.filter(pl.col("frage") == frage).join(
            gpr.select("id", pl.col(frage).alias("blind")), on="id"
        )
        for name, spalte in (("A qwen3.6:27b", "kodierer_a"), ("B gemma4:latest", "kodierer_b")):
            gleich = int((m[spalte] == m["blind"]).sum())
            lo4, hi4 = wilson(gleich, m.height)
            print(
                f"    {frage}: {name} gleich dem Schlichter in {gleich} von {m.height} = {fmt(gleich / m.height, 2)} "
                f"(Wilson {fmt(lo4, 2)} bis {fmt(hi4, 2)})"
                + (
                    " -> unter 0,8: die Zahlen gelten nur mit diesem Vermerk"
                    if gleich / m.height < 0.8
                    else ""
                )
            )
        gleich = int((m["label"] == m["blind"]).sum())
        print(f"    {frage}: Endlabel gleich dem blinden Urteil in {gleich} von {m.height}")
    # Grund
    gr = labels.filter(
        (pl.col("frage") == "grund") & pl.col("label").is_not_null() & (pl.col("label") != "")
    )
    print(f"  Gründe bei nein oder unklar: {dict(Counter(gr['label'].to_list()))}")
    # Euro-gewichtet
    hit = (x["zusammen"] == "ja").cast(pl.Float64)
    print(
        f"  nach Euro gewichtet (Betrag × Gewicht): Anteil der Summe in Fällen mit ja "
        f"{fmt(float((hit * x['betrag'] * x['w']).sum() / (x['betrag'] * x['w']).sum()))}"
    )
    # Bezirksmittel
    bm = labels.filter(pl.col("frage") == "bezirksmittel").select(
        "id", pl.col("label").alias("bm_label")
    )
    y = x.join(bm, on="id")
    tp = int(((y["bm_label"] == "ja") & y["bezirksmittel"]).sum())
    fp = int(((y["bm_label"] != "ja") & y["bezirksmittel"]).sum())
    fn = int(((y["bm_label"] == "ja") & ~y["bezirksmittel"]).sum())
    lo3, hi3 = wilson(tp, tp + fp)
    print(
        f"  Bezirksmittel: Regel positiv {tp + fp}, davon von den Kodierern bestätigt {tp} "
        f"(Präzision {fmt(tp / max(1, tp + fp), 2)}, Wilson {fmt(lo3, 2)} bis {fmt(hi3, 2)}); Kodierer ja bei Regel negativ {fn}"
    )
    ja_bm = (y["bm_label"] == "ja").cast(pl.Float64)
    gesamt_n = float(y["w"].sum())
    print(
        f"  Bezirksmittel hochgerechnet: Anteil der Zuordnungen {fmt(float((ja_bm * y['w']).sum() / y['w'].sum()))} "
        f"(rund {fmt(float((ja_bm * y['w']).sum()), 0)} von {fmt(gesamt_n, 0)}), nach Euro gewichtet "
        f"{fmt(float((ja_bm * y['w'] * y['betrag']).sum() / (y['w'] * y['betrag']).sum()))}; die Regel BEZIRKSMITTEL "
        f"findet davon (gewichtet) {fmt(float((ja_bm * y['w'] * y['bezirksmittel'].cast(pl.Float64)).sum() / (ja_bm * y['w']).sum()))}"
    )
    print(
        f"  Beschlusslage nach Kodierern: {dict(Counter(labels.filter(pl.col('frage') == 'beschlusslage')['label'].to_list()))}"
    )
    kritik = gew >= KRITERIUM_PRAEZISION and q["krippendorff_alpha"] >= KRITERIUM_ALPHA
    print(
        f"  Kriterium (§ 4): Präzision hochgerechnet ≥ {KRITERIUM_PRAEZISION} und α ≥ {KRITERIUM_ALPHA}: "
        f"{'bestanden -> bauen' if kritik else 'nicht bestanden'}"
    )


# --- Teil d ---------------------------------------------------------------------------------------
def haushalt_summen() -> dict[str, float]:
    """Auszahlungen aus Investitionstätigkeit der Stadt je Jahr, Summe über alle Maßnahmen, in €.

    Die Werte der Datei stehen in Euro (Summe 2023: 403 Mio. €), nicht in Tausend. Die Spalten der Jahre
    ab 2025 sind im Entwurf leer; benutzt werden die Ergebnisse 2022 und 2023 (`RE_VJ3`, `RE_VVJ`), der
    Ansatz `ANS_VJ` (Spaltenkopf: 2024; 739 Mio. €, die Pressefolien nennen für 2025 746 Mio. €, die Zuordnung
    des Jahres ist also nicht sicher) und die Gesamtauszahlung aller Maßnahmen über ihre Laufzeit (`GES_E_A`).
    """
    f = HAUSHALT / HAUSHALT_XML
    if not f.exists() or f.stat().st_size != HAUSHALT_BYTES or sha256(f) != HAUSHALT_SHA:
        sys.exit(f"{f} fehlt oder weicht ab; README unter {HAUSHALT} lesen")
    text = f.read_bytes().decode("utf-8-sig")
    text = re.sub(r"^<\?xml[^>]*\?>", "", text)
    wurzel = ET.fromstring(text)
    felder = {
        "RE_VJ3": "2022",
        "RE_VVJ": "2023",
        "ANS_VJ": "2024 (Ansatz)",
        "GES_E_A": "alle Maßnahmen, Laufzeit",
    }
    summen = dict.fromkeys(felder.values(), 0.0)
    n = 0
    for pos in wurzel.iter("position"):
        if (pos.findtext("ROW_NR") or "") != "13":
            continue
        n += 1
        for feld, jahr in felder.items():
            summen[jahr] += abs(float(pos.findtext(feld) or 0.0))
    print(f"  Zeilen „Auszahlungen aus Investitionstätigkeit“ (ROW_NR 13): {n} Maßnahmen")
    return summen


def teil_d() -> None:
    print("\n## Teil d: Größenordnung gegen den Haushalt (Investitionsauszahlungen, Entwurf 2025)")
    h = haushalt_summen()
    print(
        "  Auszahlungen aus Investitionstätigkeit (Summe der Maßnahmen): "
        + "; ".join(f"{j}: {eur(s)}" for j, s in h.items())
    )
    d = Daten(PROFIL)
    dok = je_dokument(kandidaten(d))
    vg = vorgangsregel(d, dok, "a")
    o = ortsklasse_je_dokument(d)
    vg = vg.join(o, on="id", how="left").with_columns(
        pl.col("ortsklasse").fill_null("ohne_ort"), pl.col("datum").dt.year().alias("jahr")
    )
    zug = pl.col("ortsklasse") == "wahlbezirk"
    klein = pl.col("betrag") <= 1e8
    print(
        "  Vorgänge (A, nach Regel 3), Summe der Beträge je Jahr der Vorlage: alle | ohne Beträge über 100 Mio. € | "
        "einem Wahlbezirk zugeordnet | Verhältnis alle / Auszahlungen | ohne Große / Auszahlungen | zugeordnet / Auszahlungen"
    )
    for j in ("2022", "2023", "2024"):
        h_j = h[j] if j in h else h["2024 (Ansatz)"]
        s = vg.filter(pl.col("jahr") == int(j))
        alle, ohne_gross, z = (
            s["betrag"].sum(),
            s.filter(klein)["betrag"].sum(),
            s.filter(zug)["betrag"].sum(),
        )
        print(
            f"    {j}: {eur(alle)} | {eur(ohne_gross)} | {eur(z)} | {fmt(alle / h_j, 1)} | "
            f"{fmt(ohne_gross / h_j, 2)} | {fmt(z / h_j, 2)}"
        )
    s = vg.filter(pl.col("jahr").is_between(2022, 2024))
    ges = h["2022"] + h["2023"] + h["2024 (Ansatz)"]
    print(
        f"  2022 bis 2024 zusammen: Investitionsauszahlungen {eur(ges)}; Betragssumme der Vorgänge {eur(s['betrag'].sum())} "
        f"(Verhältnis {fmt(s['betrag'].sum() / ges, 1)}), ohne Beträge über 100 Mio. € {eur(s.filter(klein)['betrag'].sum())} "
        f"({fmt(s.filter(klein)['betrag'].sum() / ges, 2)}), davon einem Wahlbezirk zugeordnet "
        f"{eur(s.filter(zug)['betrag'].sum())} (Verhältnis {fmt(s.filter(zug)['betrag'].sum() / ges, 2)})"
    )
    print(
        "  Lesehilfe: Beträge in Vorlagen sind Gesamtkosten, Zuschüsse, Einnahmen oder Rahmen, keine "
        "Jahresauszahlungen, und eine Maßnahme läuft über Jahre; nur die Größenordnung zählt."
    )


# --- Teil e und f ---------------------------------------------------------------------------------
def wahlbezirke(d: Daten) -> pl.DataFrame:
    bedarf = pl.read_parquet(d.proc / "wahlbezirke_bedarf.parquet").select(
        "wahlkreis_id", "einwohner_zensus", "stadtbezirk"
    )
    kontext = pl.read_parquet(d.proc / "wahlbezirke_kontext.parquet").select(
        "wahlkreis_id", "hb_score"
    )
    waehler = pl.read_parquet(d.proc / "wahlbezirke_auswertung.parquet").select(
        "wahlkreis_id", "wahlbeteiligung"
    )
    return (
        bedarf.join(kontext, on="wahlkreis_id")
        .join(waehler, on="wahlkreis_id")
        .sort("wahlkreis_id")
    )


def je_einwohner(d: Daten, variante: str, nur_beschlossen: bool = False) -> pl.DataFrame:
    wb = wahlbezirke(d)
    dok = je_dokument(kandidaten(d))
    vg = vorgangsregel(d, dok, variante)
    je_wb, _ = zuordnungen(d, vg, nur_beschlossen)
    return (
        wb.join(je_wb, on="wahlkreis_id", how="left")
        .with_columns(pl.col("summe").fill_null(0.0), pl.col("vorgaenge").fill_null(0.0))
        .with_columns((pl.col("summe") / pl.col("einwohner_zensus")).alias("eur_je_ew"))
    )


def teil_e() -> None:
    print("\n## Teil e: Empfindlichkeit der Rangfolge der Wahlbezirke (Betrag je Einwohner)")
    d = Daten(PROFIL)
    reihen = {
        "A": je_einwohner(d, "a"),
        "B": je_einwohner(d, "b"),
        "C": je_einwohner(d, "c"),
        "A nur beschlossen": je_einwohner(d, "a", nur_beschlossen=True),
    }
    for name, df in reihen.items():
        print(
            f"  {name}: Summe zugeordnet {eur(df['summe'].sum())}, Wahlbezirke ohne Betrag {int((df['summe'] == 0).sum())}, "
            f"Median {fmt(df['eur_je_ew'].median() or 0, 1)} € je Einwohner, Maximum {fmt(df['eur_je_ew'].max() or 0, 1)}"
        )
    for a, b in [("A", "B"), ("A", "C"), ("B", "C"), ("A", "A nur beschlossen")]:
        r = stats.spearmanr(reihen[a]["eur_je_ew"], reihen[b]["eur_je_ew"])
        print(f"  Spearman {a} gegen {b}: ρ = {fmt(r.statistic)} (n = {reihen[a].height})")
    # Zeilenmengen: die zehn Wahlbezirke mit dem größten Betrag je Einwohner unter A und B
    topa = set(reihen["A"].sort("eur_je_ew", descending=True).head(10)["wahlkreis_id"].to_list())
    topb = set(reihen["B"].sort("eur_je_ew", descending=True).head(10)["wahlkreis_id"].to_list())
    print(f"  die zehn obersten Wahlbezirke A und B gemeinsam: {len(topa & topb)} von 10")


def holm(pwerte: list[float]) -> list[float]:
    m = len(pwerte)
    order = sorted(range(m), key=lambda i: pwerte[i])
    adj = [0.0] * m
    laufend = 0.0
    for rang, i in enumerate(order):
        laufend = max(laufend, min(1.0, (m - rang) * pwerte[i]))
        adj[i] = laufend
    return adj


def spearman_test(
    x: np.ndarray, y: np.ndarray, rng: np.random.Generator
) -> tuple[float, float, tuple[float, float]]:
    rx, ry = stats.rankdata(x), stats.rankdata(y)
    rho = float(np.corrcoef(rx, ry)[0, 1])
    perm = np.array([np.corrcoef(rx, rng.permutation(ry))[0, 1] for _ in range(PERMUTATIONEN)])
    p = (1 + int((np.abs(perm) >= abs(rho) - 1e-12).sum())) / (PERMUTATIONEN + 1)
    n = len(x)
    boot = []
    for _ in range(BOOTSTRAP):
        i = rng.integers(0, n, n)
        a, b = stats.rankdata(x[i]), stats.rankdata(y[i])
        if a.std() > 0 and b.std() > 0:
            boot.append(np.corrcoef(a, b)[0, 1])
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return rho, p, (float(lo), float(hi))


def morans_i(werte: np.ndarray, w: np.ndarray, rng: np.random.Generator) -> tuple[float, float]:
    w = w / w.sum(axis=1, keepdims=True)
    z = werte - werte.mean()

    def i_von(v: np.ndarray) -> float:
        return float(len(v) * (v @ w @ v) / (w.sum() * (v @ v)))

    i = i_von(z)
    perm = np.array([i_von(rng.permutation(z)) for _ in range(9_999)])
    return i, (1 + int((perm >= i).sum())) / 10_000


def teil_f() -> None:
    print(
        "\n## Teil f: Hypothesen HG1 und HG2 (explorativ, zweiseitig, Holm über beide, kein Einfluss auf das Bauen)"
    )
    d = Daten(PROFIL)
    df = je_einwohner(d, "a")
    rng = np.random.default_rng(SEED)
    hyp = [
        ("HG1 Betrag je Einwohner ~ sozialer Handlungsbedarf (hb_score)", "hb_score"),
        ("HG2 Betrag je Einwohner ~ Wahlbeteiligung 2025", "wahlbeteiligung"),
    ]
    erg = []
    for name, spalte in hyp:
        erg.append(
            (name, spalte, *spearman_test(df["eur_je_ew"].to_numpy(), df[spalte].to_numpy(), rng))
        )
    ph = holm([e[3] for e in erg])
    for (name, _, rho, p, ci), pholm in zip(erg, ph, strict=True):
        print(
            f"  {name}: ρ = {fmt(rho)} [{fmt(ci[0])}; {fmt(ci[1])}], p = {fmt(p, 4)}, Holm {fmt(pholm, 4)} -> "
            f"{'kein Zusammenhang nachweisbar' if pholm >= ALPHA else ('positiv' if rho > 0 else 'negativ')}"
        )
    # Moran's I der Residuen der Ränge
    modul = lade_modul(BEDARF22, "bedarf22")
    sb = modul.Stimmbezirke(d.root)
    rng2 = np.random.default_rng(SEED + 1)
    for name, spalte in hyp:
        rx = stats.rankdata(df[spalte].to_numpy())
        ry = stats.rankdata(df["eur_je_ew"].to_numpy())
        a = np.column_stack([np.ones_like(rx), rx])
        resid = ry - a @ np.linalg.lstsq(a, ry, rcond=None)[0]
        i, p = morans_i(resid, sb.nachbarn, rng2)
        print(
            f"  Moran's I der Residuen {name.split()[0]}: I = {fmt(i)} (p = {fmt(p, 4)}); E[I] = {fmt(-1 / (df.height - 1))}"
        )
    # Robustheit: absoluter Betrag statt je Einwohner; ohne Wahlbezirke mit Betrag 0
    for name, spalte in hyp:
        r = stats.spearmanr(df["summe"], df[spalte])
        print(
            f"  Robustheit {name.split()[0]} mit der Summe statt je Einwohner: ρ = {fmt(r.statistic)} (p = {fmt(r.pvalue, 4)})"
        )
    r = stats.spearmanr(df["hb_score"], df["wahlbeteiligung"])
    print(f"  zum Vergleich hb_score ~ Wahlbeteiligung: ρ = {fmt(r.statistic)}")


def bestand() -> None:
    print("## Bestand")
    f = HAUSHALT / HAUSHALT_XML
    ok = f.exists() and f.stat().st_size == HAUSHALT_BYTES and sha256(f) == HAUSHALT_SHA
    print(f"  Haushaltsplan-XML {'ok' if ok else 'FEHLT oder ANDERS'}: {f}")
    for profil in (PROFIL, "moenchengladbach"):
        d = Daten(profil)
        print(
            f"  {profil}: {fmt(d.docs.height, 0)} Dokumente, {fmt(d.kennungen.filter(pl.col('kind') == 'betrag').height, 0)} Betragsspannen, "
            f"Stelle {'ja' if d.stelle.height else 'nein'}, Beschlusslage {'ja' if d.beschlusslage is not None else 'nein'}"
        )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--teil",
        default="alle",
        choices=["bestand", "a", "b", "stichprobe", "c", "d", "e", "f", "alle"],
    )
    ap.add_argument("--runde", type=int, default=1, choices=[1, 2])
    args = ap.parse_args()
    runde_setzen(args.runde)
    teil = args.teil
    if teil in ("bestand", "alle"):
        bestand()
    if teil in ("a", "alle"):
        teil_a(PROFIL)
        teil_a("moenchengladbach")
    if teil in ("b", "alle"):
        teil_b(PROFIL)
        teil_b("moenchengladbach")
    if teil == "stichprobe":
        teil_stichprobe()
    if teil in ("c", "alle"):
        teil_c()
    if teil in ("d", "alle"):
        teil_d()
    if teil in ("e", "alle"):
        teil_e()
    if teil in ("f", "alle"):
        teil_f()


if __name__ == "__main__":
    t0 = __import__("time").perf_counter()
    main()
    print(f"\nLaufzeit {fmt(__import__('time').perf_counter() - t0, 1)} s")
