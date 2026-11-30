"""Beitrag von Vorhaben 25: Wahlprogramme und Versprechen, nur Zählungen (Stufe 2 und 3).

Messdokument ``docs/plans/25-versprechen.md``, § 17 (Bauplan, Vorrang vor § 5) und
``docs/decisions.md``, Punkt 105 (Konrad am 2026-11-30: bauen, obwohl α 0,635 unter der vorab
festgelegten Schwelle 0,7 liegt). Zwei Teile, getrennt durch das Urheberrecht:

1. **Außerhalb des Repos** (Skripte ``docs/plans/25-versprechen-*.py``, lokal): aus den Texten der
   Programme und der Vereinbarung ziehen ein Sprachmodell die Zusagen und ein zweites Verfahren die
   Vorgänge, in denen sie auftauchen. Die Texte dürfen nicht ins Repo, darum sind das Skripte, keine
   Schritte.
2. **Im Paket nur Kennungen** (``georep pack --pledges``, ``snapshots/<profil>-versprechen/``): je
   Zusage eine Zeile oder je Zusage und Vorgang eine, mit dem Hash der Zusage, dem Dokument, der
   Partei, dem Politikfeld, dem Vorgang, dem Rang und der Stufe. **Kein Satz, kein Absatz, kein
   Stichwort**: ``check_package`` verweigert jede Zelle, die mehr als ein Wort Text trägt.

Der Schritt ``pledges`` (offline, ohne Modell) liest das Paket, prüft es gegen die Dokumente des
Profils und schreibt zwei Tabellen: ``zusagen_partei`` (je Programm oder Vereinbarung und je Partei
ohne Programm: Zusagen, Zusagen mit einem Vorgang, Paare, Quote) und ``zusagen_feld`` (dasselbe je
Dokument und Politikfeld). „Treffer" heißt, ein Vorgang unter den ersten drei, den die zweite Stufe
als Umsetzung oder Anstoß erkennt; es heißt nie „erfüllt" (Plan § 17, Punkt 4).

Die Pfade gehören diesem Modul (Synergien 2026-11, § 2.1): wer die Tabellen liest, nimmt sie aus
``pledge_files``.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

import deal
import polars as pl

from georep.enrich import Contribution
from georep.enrich.policy_areas import CC_BY_NC_SA, LICENSE_NOTE
from georep.errors import SchemaError
from georep.http import Transport
from georep.io import write_parquet
from georep.layout import Layout
from georep.pipeline import Step
from georep.report.pages import Page, PageLicense
from georep.report.tables import PublishedTable, TableCheck
from georep.settings import POLICY_AREA_CODES, PledgeDocument, Pledges, Settings

PLEDGES_SCHEMA_VERSION = (
    1  # erhöhen, wenn sich Spalten oder Typen des Pakets oder der Tabellen ändern
)
PACKAGE_DIR = "versprechen"  # unter ``external/``, im Layout wie im Paket
PACKAGE_FILES = ("zusagen.parquet", "dokumente.parquet")
STAGE = (
    "ja"  # ``stufe`` eines Treffers: die zweite Stufe sagte ``ja`` (teilweise gibt es dort nicht)
)
PROGRAMME = "programm"
AGREEMENT = "vereinbarung"
MAX_WORDS = 1  # eine Zelle des Pakets trägt höchstens ein Wort (kein Leerraum)
MAX_CELL = 80  # und höchstens so viele Zeichen: die längste Kennung ist eine OParl-Adresse
EXAMPLES = 3

PLEDGES_SCHEMA = {
    "zusage": pl.String,  # die ersten zwölf Stellen von SHA-256 der lokalen Zusagekennung
    "dokument": pl.String,
    "partei": pl.String,
    "politikfeld": pl.String,
    "vorgang": pl.String,
    "rang": pl.Int64,
    "stufe": pl.String,
}
DOCUMENTS_SCHEMA = {
    "dokument": pl.String,
    "partei": pl.String,
    "art": pl.String,
    "jahr": pl.Int64,
    "absaetze": pl.Int64,
    "zusagen": pl.Int64,
}
PARTY_SCHEMA = {
    "partei": pl.String,
    "name": pl.String,
    "dokument": pl.String,
    "art": pl.String,
    "jahr": pl.Int64,
    "programm_gefunden": pl.Boolean,
    "absaetze": pl.Int64,
    "zusagen": pl.Int64,
    "mit_treffer": pl.Int64,
    "paare": pl.Int64,
    "vorgaenge": pl.Int64,
    "quote": pl.Float64,
}
FIELD_SCHEMA = {
    "dokument": pl.String,
    "partei": pl.String,
    "politikfeld": pl.String,
    "zusagen": pl.Int64,
    "mit_treffer": pl.Int64,
    "quote": pl.Float64,
}
HASH_LENGTH = 12


class PledgeFiles(NamedTuple):
    package: tuple[
        Path, ...
    ]  # die Kopie des Pakets (``zusagen``, ``dokumente``), die ``bootstrap`` anlegt
    parties: Path  # ``zusagen_partei.parquet``
    fields: Path  # ``zusagen_feld.parquet``


def pledge_files(layout: Layout) -> PledgeFiles:
    """Das Paket unter ``external/``, die beiden Tabellen unter ``processed/``."""
    return PledgeFiles(
        tuple(layout.external / PACKAGE_DIR / name for name in PACKAGE_FILES),
        layout.processed / "zusagen_partei.parquet",
        layout.processed / "zusagen_feld.parquet",
    )


def pledge_hash(pledge_id: str) -> str:
    """Die Kennung einer Zusage im Paket: kein Text, nicht umkehrbar ohne die lokalen Skripte."""
    return hashlib.sha256(pledge_id.encode("utf-8")).hexdigest()[:HASH_LENGTH]


def pledges_enabled(settings: Settings) -> bool:
    """Der Schalter des Schritts, der Tabellen und der Seite: ``pledges.enabled``."""
    return settings.pledges.enabled


def pledges_digest(settings: Settings) -> str:
    """Kurzer Hash des Blocks ``[pledges]``; ``Step.extra`` (der Block steht nicht im Fingerprint)."""
    payload = settings.pledges.model_dump(mode="json", exclude={"package"})
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]


def _examples(values: Sequence[str]) -> str:
    shown = ", ".join(repr(v) for v in sorted(set(values))[:EXAMPLES])
    return f"{len(set(values))}, etwa {shown}" if values else "0"


def words_in_cell(value: str) -> int:
    """Wörter einer Zelle, durch Leerraum getrennt; die Prüfung ist die Grenze zwischen Kennung und Text."""
    return len(value.split())


def text_columns(frame: pl.DataFrame) -> list[str]:
    """Die Spalten des Pakets, die einen Text tragen könnten, damit ``check_package`` sie prüft."""
    return [name for name, dtype in frame.schema.items() if dtype == pl.String]


def has_text(frame: pl.DataFrame) -> bool:
    """Trägt irgendeine Zelle mehr als ein Wort oder mehr als ``MAX_CELL`` Zeichen?"""
    for name in text_columns(frame):
        for value in frame.get_column(name).drop_nulls().to_list():
            if words_in_cell(value) > MAX_WORDS or len(value) > MAX_CELL:
                return True
    return False


@deal.raises(SchemaError)
@deal.ensure(
    lambda pledges, documents, rules, result: not has_text(result[0]) and not has_text(result[1]),
    message="keine Zelle des Pakets trägt mehr als ein Wort",
)
def check_package(
    pledges: pl.DataFrame, documents: pl.DataFrame, rules: Pledges
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Das Paket gegen die Dokumente des Profils prüfen; beide Frames sortiert zurückgeben.

    ``SchemaError``, wenn Spalten oder Typen andere sind, eine Zelle Text trägt (mehr als ein Wort),
    ein Dokument fremd ist oder fehlt, eine Partei nicht zum Dokument passt, ein Politikfeld nicht
    aus ``POLICY_AREA_CODES`` ist, Rang und Vorgang nicht zusammenpassen (ein Rang ohne Vorgang, ein
    Rang über ``top_rank``, ein Vorgang ohne Stufe ``ja``), ein Paar aus Zusage und Rang oder
    Vorgang doppelt steht oder die Zahl der Zusagen in ``dokumente`` nicht die des Pakets ist.
    Jede Meldung nennt Zahl und Beispiele.
    """
    if dict(pledges.schema) != PLEDGES_SCHEMA:
        raise SchemaError(f"Zusagen: Spalten {dict(pledges.schema)}, erwartet {PLEDGES_SCHEMA}")
    if dict(documents.schema) != DOCUMENTS_SCHEMA:
        raise SchemaError(
            f"Dokumente: Spalten {dict(documents.schema)}, erwartet {DOCUMENTS_SCHEMA}"
        )
    for name, frame in (("Zusagen", pledges), ("Dokumente", documents)):
        if has_text(frame):
            raise SchemaError(
                f"{name}: eine Zelle trägt Text (mehr als ein Wort); das Paket hat nur Kennungen"
            )
    known = {d.key: d for d in rules.documents}
    found = set(pledges.get_column("dokument").to_list())
    foreign = sorted(found - set(known))
    if foreign:
        raise SchemaError(
            f"Zusagen: fremde Dokumente {_examples(foreign)}; erwartet {sorted(known)}"
        )
    listed = documents.get_column("dokument").to_list()
    if sorted(listed) != sorted(known):
        raise SchemaError(f"Dokumente: {sorted(listed)}, erwartet genau {sorted(known)}")
    wrong = [
        d
        for d, party, kind, year in documents.select(
            "dokument", "partei", "art", "jahr"
        ).iter_rows()
        if (known[d].party, known[d].kind, known[d].year) != (party, kind, year)
    ]
    if wrong:
        raise SchemaError(
            f"Dokumente: Partei, Art oder Jahr weichen von den Settings ab: {_examples(wrong)}"
        )
    mismatched = [
        z
        for z, d, party in pledges.select("zusage", "dokument", "partei").iter_rows()
        if known[d].party != party
    ]
    if mismatched:
        raise SchemaError(f"Zusagen: Partei passt nicht zum Dokument bei {_examples(mismatched)}")
    codes = set(pledges.get_column("politikfeld").unique().to_list()) - set(POLICY_AREA_CODES)
    if codes:
        raise SchemaError(
            f"Zusagen: fremde Politikfelder {sorted(codes)}; erlaubt sind {POLICY_AREA_CODES}"
        )
    bad = pledges.filter(
        pl.when(pl.col("vorgang") == "")
        .then(pl.col("rang").is_not_null() | (pl.col("stufe") != ""))
        .otherwise(
            pl.col("rang").is_null()
            | ~pl.col("rang").is_between(1, rules.top_rank)
            | (pl.col("stufe") != STAGE)
        )
    )
    if bad.height:
        raise SchemaError(
            f"Zusagen: Rang, Vorgang und Stufe passen nicht zusammen bei "
            f"{_examples(bad.get_column('zusage').to_list())}"
        )
    for keys in (["zusage", "rang"], ["zusage", "vorgang"]):
        matched = pledges.filter(pl.col("vorgang") != "")
        twice = matched.filter(matched.select(keys).is_duplicated())
        if twice.height:
            raise SchemaError(
                f"Zusagen: {'/'.join(keys)} doppelt bei {_examples(twice.get_column('zusage').to_list())}"
            )
    empty = pledges.filter(pl.col("vorgang") == "")
    both = set(empty.get_column("zusage").to_list()) & set(
        pledges.filter(pl.col("vorgang") != "").get_column("zusage").to_list()
    )
    if both:
        raise SchemaError(
            f"Zusagen: eine Zeile ohne Vorgang neben einer mit, bei {_examples(sorted(both))}"
        )
    per_doc = {
        d: int(n)
        for d, n in pledges.group_by("dokument").agg(pl.col("zusage").n_unique()).iter_rows()
    }
    stated = {d: int(n) for d, n in documents.select("dokument", "zusagen").iter_rows()}
    off = [d for d in known if per_doc.get(d, 0) != stated[d]]
    if off:
        raise SchemaError(f"Dokumente: Zahl der Zusagen weicht vom Paket ab: {_examples(off)}")
    twice_id = (
        pledges.group_by("zusage").agg(pl.col("dokument").n_unique()).filter(pl.col("dokument") > 1)
    )
    if twice_id.height:
        raise SchemaError(
            f"Zusagen: eine Kennung in zwei Dokumenten: {_examples(twice_id.get_column('zusage').to_list())}"
        )
    return (
        pledges.sort("dokument", "zusage", "rang", nulls_last=True),
        documents.sort("dokument"),
    )


def _quote(count: int, whole: int, minimum: int) -> float | None:
    """Anteil, nur wenn die Zelle mindestens ``minimum`` Zusagen hat (Zellenregel)."""
    return count / whole if whole >= minimum and whole > 0 else None


def _per_pledge(pledges: pl.DataFrame) -> pl.DataFrame:
    """Eine Zeile je Zusage: Dokument, Partei, Feld, Zahl ihrer Vorgänge."""
    return (
        pledges.group_by("zusage")
        .agg(
            pl.col("dokument").first(),
            pl.col("partei").first(),
            pl.col("politikfeld").first(),
            (pl.col("vorgang") != "").sum().alias("paare"),
        )
        .sort("zusage")
    )


def _counts(pledges: pl.DataFrame, rules: Pledges) -> pl.DataFrame:
    """Je Dokument: Zusagen, Zusagen mit Treffer, Paare, verschiedene Vorgänge."""
    each = _per_pledge(pledges)
    docs = each.group_by("dokument").agg(
        pl.len().alias("zusagen"),
        (pl.col("paare") > 0).sum().alias("mit_treffer"),
        pl.col("paare").sum().alias("paare"),
    )
    cases = (
        pledges.filter(pl.col("vorgang") != "")
        .group_by("dokument")
        .agg(pl.col("vorgang").n_unique().alias("vorgaenge"))
    )
    return docs.join(cases, on="dokument", how="left").with_columns(
        pl.col("vorgaenge").fill_null(0)
    )


def _check_party_rows(
    pledges: pl.DataFrame, documents: pl.DataFrame, rules: Pledges, result: pl.DataFrame
) -> bool:
    return (
        dict(result.schema) == PARTY_SCHEMA
        and result.filter(pl.col("programm_gefunden")).height == len(rules.documents)
        and result.height
        == len(rules.documents) + sum(1 for p in rules.parties if not _has_document(rules, p.key))
    )


def _has_document(rules: Pledges, party: str) -> bool:
    return any(d.party == party for d in rules.documents)


@deal.ensure(_check_party_rows, message="eine Zeile je Dokument und je Partei ohne Programm")
def party_table(pledges: pl.DataFrame, documents: pl.DataFrame, rules: Pledges) -> pl.DataFrame:
    """Je Partei in der Folge der Settings eine Zeile je Programm; dann die Vereinbarungen; dann die Parteien ohne Programm.

    Alle Parteien gleich: eine ohne Programm trägt ``programm_gefunden = false`` und leere Zahlen
    (nicht null Zusagen: ohne Programm gibt es keine Aussage über Zusagen). Die Quote ist leer,
    wo weniger als ``min_cell`` Zusagen stehen. Die Folge: Programme in der Folge von
    ``rules.parties``, Vereinbarungen, Parteien ohne Programm in der Folge von ``rules.parties``.
    """
    counts = {row["dokument"]: row for row in _counts(pledges, rules).iter_rows(named=True)}
    stated = {row["dokument"]: row for row in documents.iter_rows(named=True)}
    names = {p.key: p.label for p in rules.parties}
    rows: list[tuple[object, ...]] = []

    def document_row(doc: PledgeDocument) -> tuple[object, ...]:
        c = counts.get(doc.key, {"zusagen": 0, "mit_treffer": 0, "paare": 0, "vorgaenge": 0})
        return (
            doc.party,
            names.get(doc.party, doc.label),
            doc.key,
            doc.kind,
            doc.year,
            True,
            int(stated[doc.key]["absaetze"]),
            int(c["zusagen"]),
            int(c["mit_treffer"]),
            int(c["paare"]),
            int(c["vorgaenge"]),
            _quote(int(c["mit_treffer"]), int(c["zusagen"]), rules.min_cell),
        )

    by_party = {d.party: d for d in rules.documents if d.kind == PROGRAMME}
    for party in rules.parties:
        if party.key in by_party:
            rows.append(document_row(by_party[party.key]))
    rows.extend(document_row(d) for d in rules.documents if d.kind == AGREEMENT)
    for party in rules.parties:
        if party.key not in by_party:
            rows.append(
                (party.key, party.label, "", "", None, False, None, None, None, None, None, None)
            )
    return pl.DataFrame(rows, schema=PARTY_SCHEMA, orient="row")


def _check_field_rows(pledges: pl.DataFrame, rules: Pledges, result: pl.DataFrame) -> bool:
    return dict(result.schema) == FIELD_SCHEMA and result.height == len(rules.documents) * len(
        POLICY_AREA_CODES
    )


@deal.ensure(_check_field_rows, message="je Dokument alle Politikfelder, auch mit null Zusagen")
def field_table(pledges: pl.DataFrame, rules: Pledges) -> pl.DataFrame:
    """Je Dokument (Folge der Settings) und Politikfeld (Folge ``POLICY_AREA_CODES``) die Zahlen.

    Alle 22 Codes stehen da, auch mit null Zusagen, damit die Tabelle zwischen Dokumenten
    vergleichbar bleibt. Die Quote ist leer, wo weniger als ``min_cell`` Zusagen stehen.
    """
    each = _per_pledge(pledges)
    counted = {
        (d, f): (int(n), int(hit))
        for d, f, n, hit in each.group_by("dokument", "politikfeld")
        .agg(pl.len(), (pl.col("paare") > 0).sum().alias("hit"))
        .iter_rows()
    }
    rows = []
    for doc in rules.documents:
        for code in POLICY_AREA_CODES:
            n, hit = counted.get((doc.key, code), (0, 0))
            rows.append((doc.key, doc.party, code, n, hit, _quote(hit, n, rules.min_cell)))
    return pl.DataFrame(rows, schema=FIELD_SCHEMA, orient="row")


def pledge_steps(settings: Settings, layout: Layout, http: Transport) -> list[Step]:
    """Der Schritt ``pledges``, wenn das Profil ihn einschaltet; offline, ``http`` bleibt ungenutzt."""
    if not pledges_enabled(settings):
        return []
    files = pledge_files(layout)

    def pledges() -> str:
        frame, documents = check_package(
            pl.read_parquet(files.package[0]), pl.read_parquet(files.package[1]), settings.pledges
        )
        parties = party_table(frame, documents, settings.pledges)
        write_parquet(parties, files.parties, schema_version=PLEDGES_SCHEMA_VERSION)
        fields = field_table(frame, settings.pledges)
        write_parquet(fields, files.fields, schema_version=PLEDGES_SCHEMA_VERSION)
        total = int(parties.get_column("zusagen").sum())
        hit = int(parties.get_column("mit_treffer").sum())
        without = parties.filter(~pl.col("programm_gefunden")).height
        return (
            f"{documents.height} Dokumente, {total} Zusagen, {hit} mit Treffer unter Rang 1 bis "
            f"{settings.pledges.top_rank}; {without} Parteien ohne Programm"
        )

    return [
        Step(
            "pledges",
            files.package,
            (files.parties, files.fields),
            pledges,
            PLEDGES_SCHEMA_VERSION,
            extra=pledges_digest(settings),
        )
    ]


# --- Stufe 3 (§ 17, Punkte 4 bis 6): Tabellen und Seite ---------------------------------------------
_COUNT = "Zusagen"
LICENSE_CC0 = "Lizenz CC0 1.0"


def _check_files(settings: Settings) -> tuple[Path, ...]:
    from georep.report.pledges import check_files

    return check_files(settings)


def _check_sentence(settings: Settings) -> str:
    """Der Satz unter den Downloads: was die Zahlen sind und wie vorläufig, aus ``guete.json``."""
    from georep.report.pledges import table_sentence

    return table_sentence(settings, LICENSE_CC0)


def _check_sentence_codes(settings: Settings) -> str:
    """Wie ``_check_sentence``, aber mit der Lizenz der CAP-Codes (Frage 37)."""
    from georep.report.pledges import table_sentence

    return table_sentence(settings, LICENSE_NOTE)


# zusagen_partei trägt keinen Code und bleibt CC0; zusagen_feld trägt die Hauptthemen des CAP.
_PARTY_DOCS: dict[str, tuple[str, str]] = {
    "partei": (
        "Schlüssel der Partei oder Wählergruppe aus dem Stadtprofil; leer bei der Vereinbarung",
        "",
    ),
    "name": ("Name der Partei oder Wählergruppe, bei der Vereinbarung ihr Titel", ""),
    "dokument": ("Kennung des Programms oder der Vereinbarung; leer: kein Programm gefunden", ""),
    "art": ("programm oder vereinbarung; leer: kein Programm gefunden", ""),
    "jahr": ("Jahr des Programms oder der Vereinbarung; leer: kein Programm gefunden", ""),
    "programm_gefunden": (
        "ein Programm oder eine Vereinbarung liegt vor (false: kein Programm gefunden, keine Aussage über Zusagen)",
        "",
    ),
    "absaetze": (
        "Absätze des Dokuments, die nach den Regeln der Messung in Betracht kamen",
        "Absätze",
    ),
    "zusagen": (
        "Zusagen, die ein lokales Sprachmodell aus dem Dokument zog; leer ohne Programm",
        _COUNT,
    ),
    "mit_treffer": (
        "Zusagen, zu denen unter den ersten Vorgängen (Rang 1 bis 3) mindestens einer auftaucht, den "
        "die zweite Stufe als Umsetzung oder Anstoß erkennt; nicht: erfüllt",
        _COUNT,
    ),
    "paare": ("Paare aus Zusage und Vorgang mit Treffer", "Paare"),
    "vorgaenge": ("verschiedene Vorgänge (Vorhaben 14) unter den Treffern", "Vorgänge"),
    "quote": ("mit_treffer durch zusagen; leer unter pledges.min_cell Zusagen", "Anteil 0 bis 1"),
}
_FIELD_DOCS: dict[str, tuple[str, str]] = {
    "dokument": ("Kennung des Programms oder der Vereinbarung", ""),
    "partei": ("Schlüssel der Partei; leer bei der Vereinbarung", ""),
    "politikfeld": (
        "Hauptthema nach dem CAP, 1 bis 10, 12 bis 21, 23 oder 99, vom Extraktionsmodell der Zusage",
        "",
    ),
    "zusagen": ("Zusagen des Dokuments in diesem Feld", _COUNT),
    "mit_treffer": ("davon mit Treffer unter Rang 1 bis 3", _COUNT),
    "quote": ("mit_treffer durch zusagen; leer unter pledges.min_cell Zusagen", "Anteil 0 bis 1"),
}

TABLES = (
    PublishedTable(
        "zusagen_partei",
        lambda layout: pledge_files(layout).parties,
        "Zusagen aus Wahlprogrammen und der Vereinbarung je Partei, mit der Zahl, zu denen ein Vorgang "
        "auftaucht (Zählungen, kein Text, vorläufig)",
        _PARTY_DOCS,
        enabled=pledges_enabled,
        check=TableCheck(files=_check_files, sentence=_check_sentence),
    ),
    PublishedTable(
        "zusagen_feld",
        lambda layout: pledge_files(layout).fields,
        "Zusagen je Dokument und Politikfeld, mit der Zahl, zu denen ein Vorgang auftaucht "
        f"(Zählungen, kein Text, vorläufig); {LICENSE_NOTE}",
        _FIELD_DOCS,
        enabled=pledges_enabled,
        check=TableCheck(files=_check_files, sentence=_check_sentence_codes),
    ),
)


def _page_inputs(layout: Layout, settings: Settings) -> tuple[Path, ...]:
    from georep.report.pledges import pledges_inputs

    return pledges_inputs(layout, settings)


def _page_data(layout: Layout, settings: Settings) -> dict[str, object]:
    from georep.report.pledges import pledges_data

    return dict(pledges_data(layout, settings))


def _page_links(layout: Layout, settings: Settings) -> frozenset[str]:
    from georep.report.pledges import pledges_links

    return pledges_links(layout, settings)


PAGE = Page(
    "versprechen",
    "Wahlprogramme und Versprechen",
    "Wie viele Zusagen die Wahlprogramme 2020 und die Kooperationsvereinbarung nennen und zu wie "
    "vielen ein Vorgang im Rat auftaucht, nur Zählungen und vorläufig.",
    inputs=_page_inputs,
    data=_page_data,
    enabled=pledges_enabled,
    links=_page_links,
    # Frage 37: Codes des CAP und alles, was aus ihnen abgeleitet ist, stehen unter CC BY-NC-SA 4.0;
    # hier die Tabelle je Politikfeld und ihr Download, der Rest der Seite ist CC0
    license=PageLicense(
        what="Tabelle je Politikfeld und ihr Download (zusagen_feld)",
        name="CC BY-NC-SA 4.0",
        url=CC_BY_NC_SA,
        attribution="Codes nach dem Comparative Agendas Project; German Policy Agendas Project, "
        "Breunig, Guinaudeau und Schnatterer 2021",
        scope="der Tabelle der Zusagen je Politikfeld",
        label="Versprechen",
    ),
)

CONTRIBUTION = Contribution("25-versprechen", steps=pledge_steps, tables=TABLES, pages=(PAGE,))
