"""Die Unterseite ``versprechen.html``: Wahlprogramme und Versprechen (Vorhaben 25, Stufe 3).

Bauplan ``docs/plans/25-versprechen.md``, § 17 (Vorrang vor § 5), Entscheidung ``docs/decisions.md``,
Punkt 105. Nur Zählungen, nur die Hauptperiode, nur vorläufig:

1. *Je Partei*: Programm gefunden ja oder nein, Zusagen, Zusagen mit einem Vorgang unter Rang 1 bis 3,
   Quote; die Kooperationsvereinbarung getrennt. **Für alle Parteien dieselbe Darstellung**; eine
   Partei ohne Programm heißt „kein Programm gefunden", nie „keine Zusagen".
2. *Je Politikfeld*: dieselben Zahlen, Programme zusammen und die Vereinbarung getrennt.
3. *Wie geprüft und was die Zahlen nicht sagen*: der Satz aus ``guete.json`` der Umbaurunde und,
   weil α unter der vorab festgelegten Schwelle liegt, der Vermerk der Ausnahme vorweg.

Die Seite sagt „taucht auf", nie „erfüllt" oder „gehalten". Sie zeigt keinen Satz, keinen Absatz und
kein Stichwort der Programme; das Paket trägt nur Kennungen (``enrich.pledges.check_package``).

**Die Prüfung** kommt aus ``validierung/25-versprechen-2/guete.json`` (Einheiten, Einigkeit, α, κ,
Modelle, Satz) und, was die Datei nicht trägt, aus ``MEASURED``: Präzision, Extraktion, Kontrollpaare,
Erfüllung und Recall (Messdokument §§ 10, 11 und 16). ``read_check`` bricht ab, wenn die Datei eine
andere Kodierung beschreibt. **Die Ausnahme**: ``alpha_genuegt = false`` zeigt der Generator sonst nie;
trägt ``guete.json`` das Feld ``ausnahme``, zeigt er die Zahlen **mit** dem Satz „α … unter der vorab
festgelegten Schwelle …, gebaut auf Entscheidung von Konrad am 2026-11-30 (Punkt 105)" davor. Ohne das
Feld bricht ``read_check`` ab, die Seite zeigte die Zahlen nie ohne Vermerk.

Rein bis auf ``read_check``, ``read_tables`` und ``pledges_data``, die Dateien lesen; kein Stadtwort im
Code: Parteien, Dokumente und Namen kommen aus den Settings.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import deal
import polars as pl

from georep.errors import MissingInputError, SchemaError
from georep.layout import Layout
from georep.settings import POLICY_AREA_CODES, Settings

PAGE_NAME = "versprechen"
MEASUREMENT = "docs/plans/25-versprechen.md"
DECISION = "docs/decisions.md"
QUESTION = "zuordnung"
EXCEPTION_KEY = "ausnahme"  # Feld in guete.json: warum die Zahlen trotz α unter der Schwelle stehen


@dataclass(frozen=True)
class MeasuredCheck:
    """Was die Messung sagt und ``guete.json`` nicht trägt (Messdokument §§ 10, 11 und 16).

    Alle Intervalle sind die der Messskripte (Wilson, bei hochgerechneten Zahlen mit Kishs n_eff);
    der Recall und die Erfüllung stammen aus der ersten Runde und wurden nicht wiederholt. ``read_check``
    bricht ab, wenn ``guete.json`` eine andere Kodierung beschreibt: sonst stünde ein neuer Satz neben
    alten Zahlen (Muster ``RULE_CHECK`` in ``report.actors``, Punkt 88).
    """

    codebook_version: str = "2"
    units: int = 109
    alpha_threshold: float = 0.7  # vorab festgelegt (Messdokument § 4 mit § 9)
    precision: float = 0.977  # Umbaurunde, mild, hochgerechnet (§ 16)
    precision_interval: tuple[float, float] = (0.892, 0.995)
    precision_strict: float = 0.744  # „teilweise" halb
    precision_strict_interval: tuple[float, float] = (0.611, 0.843)
    sample: int = 89  # reguläre Paare der Stichprobe
    sample_hits: int = 88  # davon mit Endlabel ja oder teilweise
    controls: int = 20
    controls_yes: int = 0
    extraction: float = 0.869  # Präzision der Extraktion, hochgerechnet (§ 11, Teil b)
    extraction_interval: tuple[float, float] = (0.773, 0.928)
    extraction_sample: int = 100
    extraction_hits: int = 88
    fulfilment_alpha: float = 0.588  # Erfüllung, Teil d: nie auf der Seite (§ 4)
    recall_hits: int = 6
    recall_of: int = 9
    recall_interval: tuple[float, float] = (0.354, 0.879)
    motions: int = 30  # Anträge der Kooperationspartner im Test des Recalls
    motions_with_pledge: int = 9


MEASURED = MeasuredCheck()


@dataclass(frozen=True)
class Check:
    """Was ``guete.json`` sagt, mit dem Vermerk der Ausnahme."""

    sentence: str  # ``satz``: Modelle, Einheiten, „nicht von Menschen"
    models: tuple[str, str, str]  # Kodierer A, Kodierer B, Schlichtung
    units: int
    agreed: int
    alpha: float
    kappa: float
    alpha_ok: bool  # ``alpha_genuegt`` in guete.json
    exception: str  # Wert von ``ausnahme``; leer, wenn α genügt
    threshold: float

    @property
    def same_model(self) -> bool:
        return self.models[0] == self.models[1]

    @property
    def below(self) -> bool:
        """α liegt unter der vorab festgelegten Schwelle der Messung."""
        return self.alpha < self.threshold


def check_files(settings: Settings) -> tuple[Path, Path]:
    """``guete.json`` und ``stichprobe.json`` der Prüfung im Repo."""
    folder = settings.validation.root / settings.pledges.validation
    return (folder / "guete.json", folder / "stichprobe.json")


@deal.raises(MissingInputError, SchemaError)
def read_check(settings: Settings, measured: MeasuredCheck = MEASURED) -> Check:
    """Die Prüfung aus ``guete.json``; ``SchemaError`` bei anderer Kodierung oder fehlender Ausnahme.

    Genügt α nicht (``alpha_genuegt`` falsch), muss ``ausnahme`` einen Entscheidungspunkt nennen:
    ohne ihn zeigt die Seite keine Zahl der Prüfung, und das ist hier ein Fehler beim Bau.
    """
    quality_path, _ = check_files(settings)
    if not quality_path.is_file():
        raise MissingInputError(
            f"{quality_path} fehlt; die Seite {PAGE_NAME}.html nennt ihre Prüfung"
        )
    quality: dict[str, Any] = json.loads(quality_path.read_text(encoding="utf-8"))
    try:
        entry = dict(quality["fragen"][QUESTION])
        models = dict(quality["modelle"])
        version = str(quality["codebuch_version"])
        units = int(entry["n"])
        alpha_ok = bool(entry["alpha_genuegt"])
        exception = str(quality.get(EXCEPTION_KEY, ""))
        check = Check(
            sentence=str(quality["satz"]),
            models=(
                str(models["kodierer_a"]),
                str(models["kodierer_b"]),
                str(models["schlichtung"]),
            ),
            units=units,
            agreed=int(entry["einig"]),
            alpha=float(entry["krippendorff_alpha"]),
            kappa=float(entry["cohen_kappa"]),
            alpha_ok=alpha_ok,
            exception=exception,
            threshold=measured.alpha_threshold,
        )
    except (KeyError, TypeError, ValueError) as error:
        raise SchemaError(f"{quality_path}: Feld fehlt ({error})") from error
    if (version, units) != (measured.codebook_version, measured.units):
        raise SchemaError(
            f"{quality_path}: Codebuch {version}, {units} Einheiten; die Konstanten der Messung "
            f"(MEASURED) sagen {measured.codebook_version}, {measured.units}. Nach einer neuen "
            "Kodierung beide nachziehen"
        )
    if check.below and not exception:
        raise SchemaError(
            f"{quality_path}: α {check.alpha:.3f} liegt unter {measured.alpha_threshold}, und das "
            f"Feld {EXCEPTION_KEY} nennt den Entscheidungspunkt nicht; die Seite zeigt die Zahlen "
            "nie ohne diesen Vermerk"
        )
    return check


def exception_sentence(check: Check, decided_on: str = "2026-11-30") -> str:
    """Der Satz vor den Zahlen: α unter der Schwelle und warum die Seite trotzdem steht.

    Leer, wenn α genügt. „Konrad" steht hier wie in Punkt 105: die Entscheidung ist eine Person.
    """
    if not check.exception:
        return ""
    from georep.report.model import format_de

    number = check.exception.removeprefix("Punkt ").strip()
    return (
        f"α {format_de(check.alpha, 3)} unter der vorab festgelegten Schwelle "
        f"{format_de(check.threshold, 1)}; gebaut auf Entscheidung von Konrad am {decided_on} "
        f"(Punkt {number})"
    )


def table_sentence(settings: Settings, license_note: str = "Lizenz CC0 1.0") -> str:
    """Der Satz unter den Downloads: Lizenz, Vorläufigkeit, Ausnahme, Prüfsatz.

    ``license_note`` ist der Satzanfang zur Lizenz: CC0 für ``zusagen_partei``, CC BY-NC-SA für
    ``zusagen_feld`` (Codes des CAP, Frage 37).
    """
    check = read_check(settings)
    lead = exception_sentence(check)
    return (
        f"{license_note}; Zählungen, kein Text aus den Programmen. "
        + (f"{lead.rstrip('.')}. " if lead else "")
        + "Die Zusagen zog ein lokales Sprachmodell aus den Programmen, die Zuordnung zu Vorgängen "
        f"ist {check.sentence}. „Treffer“ heißt: ein Vorgang taucht auf, nicht: die Zusage ist "
        "erfüllt. Mehr auf versprechen.html."
    )


# --- Zeilen der Seite -----------------------------------------------------------------------------
@dataclass(frozen=True)
class PartyRow:
    """Eine Zeile der Tabelle je Partei; ``found`` falsch heißt „kein Programm gefunden"."""

    party: str
    name: str
    found: bool
    document: str
    label: str  # Name des Dokuments auf der Seite
    year: int | None
    paragraphs: int | None
    pledges: int | None
    hits: int | None
    pairs: int | None
    procedures: int | None
    quote: float | None  # leer unter ``min_cell``


@dataclass(frozen=True)
class FieldRow:
    """Eine Zeile je Politikfeld: Programme zusammen, Vereinbarung getrennt."""

    code: str
    name: str
    programmes: int
    programmes_hits: int
    programmes_quote: float | None
    agreement: int
    agreement_hits: int
    agreement_quote: float | None


@dataclass(frozen=True)
class PledgesModel:
    """Alles, was die Vorlage braucht."""

    programmes: tuple[PartyRow, ...]  # Parteien in der Folge der Settings, mit und ohne Programm
    agreements: tuple[PartyRow, ...]
    fields: tuple[FieldRow, ...]
    pledges: int  # alle Zusagen
    hits: int  # Zusagen mit Treffer
    pairs: int  # Paare mit Treffer
    candidate_pairs: int  # Paare, die die zweite Stufe prüfte (Zusagen mal ``top_rank``)
    top_rank: int
    min_cell: int
    with_programme: int  # Parteien mit Programm
    without_programme: int
    check: Check
    measured: MeasuredCheck
    exception: str

    @property
    def quote(self) -> float:
        return self.hits / self.pledges if self.pledges else 0.0


def _row(record: Mapping[str, Any], labels: Mapping[str, str]) -> PartyRow:
    return PartyRow(
        party=record["partei"],
        name=record["name"],
        found=bool(record["programm_gefunden"]),
        document=record["dokument"],
        label=labels.get(record["dokument"], ""),
        year=record["jahr"],
        paragraphs=record["absaetze"],
        pledges=record["zusagen"],
        hits=record["mit_treffer"],
        pairs=record["paare"],
        procedures=record["vorgaenge"],
        quote=record["quote"],
    )


def _consistent(
    parties: pl.DataFrame,
    fields: pl.DataFrame,
    settings: Settings,
    check: Check,
    result: PledgesModel,
) -> bool:
    shown = sum(r.pledges or 0 for r in (*result.programmes, *result.agreements))
    by_field = sum(f.programmes + f.agreement for f in result.fields)
    return shown == result.pledges == by_field and all(
        r.quote is None or 0.0 <= r.quote <= 1.0 for r in (*result.programmes, *result.agreements)
    )


@deal.ensure(_consistent, message="Zusagen je Partei und je Feld summieren sich zur Gesamtzahl")
def build_pledges(
    parties: pl.DataFrame,
    fields: pl.DataFrame,
    settings: Settings,
    check: Check,
    measured: MeasuredCheck = MEASURED,
) -> PledgesModel:
    """Das Modell der Seite aus den beiden Tabellen des Schritts ``pledges``.

    Die Folge steht fest: Parteien in der Folge von ``pledges.parties``, Vereinbarungen, Felder in der
    Folge von ``POLICY_AREA_CODES`` ohne Felder, in denen kein Dokument eine Zusage hat. Die Quote
    einer Zeile unter ``min_cell`` Zusagen ist leer, auch die der Summen.
    """
    from georep.enrich.policy_areas import NAMES

    rules = settings.pledges
    labels = {d.key: d.label for d in rules.documents}
    rows = [_row(r, labels) for r in parties.iter_rows(named=True)]
    agreements = tuple(r for r in rows if r.found and not r.party)
    programmes = tuple(r for r in rows if r.party or not r.found)
    kinds = {d.key: d.kind for d in rules.documents}
    pledge_rows = fields.filter(pl.col("zusagen") > 0)
    shown_codes = [c for c in POLICY_AREA_CODES if c in set(pledge_rows.get_column("politikfeld"))]

    def sums(code: str, kind: str) -> tuple[int, int]:
        part = fields.filter(
            (pl.col("politikfeld") == code) & (pl.col("dokument").replace_strict(kinds) == kind)
        )
        return int(part.get_column("zusagen").sum()), int(part.get_column("mit_treffer").sum())

    def quote(hit: int, whole: int) -> float | None:
        return hit / whole if whole >= rules.min_cell else None

    field_rows = []
    for code in shown_codes:
        n_p, h_p = sums(code, "programm")
        n_a, h_a = sums(code, "vereinbarung")
        field_rows.append(
            FieldRow(code, NAMES[code], n_p, h_p, quote(h_p, n_p), n_a, h_a, quote(h_a, n_a))
        )
    total = int(parties.get_column("zusagen").sum())
    return PledgesModel(
        programmes=programmes,
        agreements=agreements,
        fields=tuple(field_rows),
        pledges=total,
        hits=int(parties.get_column("mit_treffer").sum()),
        pairs=int(parties.get_column("paare").sum()),
        candidate_pairs=total * rules.top_rank,
        top_rank=rules.top_rank,
        min_cell=rules.min_cell,
        with_programme=sum(1 for r in programmes if r.found),
        without_programme=sum(1 for r in programmes if not r.found),
        check=check,
        measured=measured,
        exception=exception_sentence(check),
    )


# --- Dateien, Links, Daten --------------------------------------------------------------------------
def pledges_inputs(layout: Layout, settings: Settings) -> tuple[Path, ...]:
    """Was ``page_versprechen`` liest: die beiden Tabellen von 25 und die Prüfung im Repo."""
    from georep.enrich.pledges import pledge_files

    files = pledge_files(layout)
    return (files.parties, files.fields, *check_files(settings))


def repository_links(settings: Settings) -> dict[str, str]:
    """Messdokument, Entscheidung, Codebuch und Prüfung; Vorlage und Allowlist lesen dieselben."""
    from georep.report.render import REPOSITORY

    folder = settings.validation.root.name
    project = settings.pledges.validation
    from georep.enrich.policy_areas import CC_BY_NC_SA
    from georep.report.themes import CAP_GERMANY, CAP_SITE

    return {
        "license": CC_BY_NC_SA,
        "cap": CAP_SITE,
        "cap_germany": CAP_GERMANY,
        "measurement": f"{REPOSITORY}/blob/main/{MEASUREMENT}",
        "decision": f"{REPOSITORY}/blob/main/{DECISION}",
        "check": f"{REPOSITORY}/blob/main/{folder}/{project}/README.md",
        "codebook": f"{REPOSITORY}/blob/main/{folder}/{project}/codebuch.toml",
    }


def pledges_links(layout: Layout, settings: Settings) -> frozenset[str]:
    return frozenset(repository_links(settings).values())


def read_tables(layout: Layout) -> tuple[pl.DataFrame, pl.DataFrame]:
    from georep.enrich.pledges import pledge_files

    files = pledge_files(layout)
    return pl.read_parquet(files.parties), pl.read_parquet(files.fields)


def page_data(model: PledgesModel, settings: Settings) -> Mapping[str, object]:
    """Was die Vorlage als ``data`` sieht; getrennt vom Lesen der Dateien, damit Tests ohne Datei rendern."""
    return {
        "versprechen": model,
        "urls": repository_links(settings),
        "decision_number": model.check.exception.removeprefix("Punkt ").strip(),
        "check_folder": f"{settings.validation.root.name}/{settings.pledges.validation}",
    }


def pledges_data(layout: Layout, settings: Settings) -> Mapping[str, object]:
    """``Page.data``: die Dateien lesen, das Modell bauen."""
    parties, fields = read_tables(layout)
    return page_data(build_pledges(parties, fields, settings, read_check(settings)), settings)


def party_keys(model: PledgesModel) -> Sequence[str]:
    """Die Schlüssel der Parteien in der Folge der Seite (für Tests)."""
    return [r.party for r in model.programmes]
