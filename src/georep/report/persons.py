"""Der Abschnitt „Personen und Mandatstyp" auf ``akteure.html`` (Vorhaben 27, Stufe 3).

Ein Gast auf der Seite von Vorhaben 15 (``Contribution.sections``), nach ``docs/plans/27-personen.md``,
§ 7 und § 10. **Nur Rollen und Zählungen**, nie eine Person, nie eine Zeile je Person, keine Kennung:

1. *Direkt und über die Liste*: Sitze je Partei und Mandatstyp aus dem amtlichen Ergebnis, nach der
   Zellenregel (die steht in ``analysis.persons.seat_cells``, nicht erst hier), und für wie viele
   Sitze der Mandatstyp bekannt ist; in der Hauptperiode mit der Lücke aus dem Paket (§ 3.2).
2. *Wer zeichnet*: Zählungen je Gremienart, nur wo die lokalen Listen von OParl vorliegen.
3. *H1 ist nicht entscheidbar*, mit der Festlegung (§ 5, § 8): nie „kein Unterschied".

Die Prüfung kommt aus ``validierung/27-personen/guete.json`` (Satz mit den Modellen) und aus
``RULE_CHECK`` (Präzision der Zuordnung, Messdokument § 4.1); ein Test hält die Konstante gegen die
Kodierung. Was einem Profil fehlt, sagt der Abschnitt (Plan der Phase „Zeigen", § 6).
"""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import deal
import polars as pl

from georep.errors import MissingInputError, SchemaError
from georep.layout import Layout
from georep.settings import Settings

HOST = "akteure"
SECTION = "personen"
VALIDATION_PROJECT = "27-personen"
MEASUREMENT = "docs/plans/27-personen.md"
FIXED = "038699e"  # Commit der Festlegung von H1 (§ 8), vor jeder Zuordnung
FIXED_ON = dt.date(2026, 11, 24)
KIND_LABELS = {
    "rat": "Rat",
    "ausschuss": "Ausschüsse",
    "bezirksvertretung": "Bezirksvertretungen",
    "beirat": "Beiräte",
    "unbekannt": "Gremium unbekannt",
    "alle": "alle Gremien",
}


@dataclass(frozen=True)
class RuleCheck:
    """Was ``guete.json`` nicht trägt: die Präzision der Zuordnung Dokument → Person (§ 4.1).

    Paare, die ein Kodierer-Label bestätigt, je Schicht, und gewichtet mit den Schichtgewichten
    (Kish, Wilson-Intervall); dazu die Teststärke des vorab festgelegten Modells (§ 3.6).
    """

    hits: int
    pairs: int
    precision: float
    low: float
    high: float
    council_hits: int
    council_pairs: int
    district_hits: int
    district_pairs: int
    sample: int
    criterion: float
    power: float  # Teststärke bei OR 1,5
    type_one: float  # Anteil p < 0,05 unter H0
    codebook_version: str


RULE_CHECK = RuleCheck(
    hits=194,
    pairs=194,
    precision=1.0,
    low=0.980,
    high=1.0,
    council_hits=96,
    council_pairs=96,
    district_hits=98,
    district_pairs=98,
    sample=150,
    criterion=0.95,
    power=0.466,
    type_one=0.385,
    codebook_version="2026-11-24.1",
)


@dataclass(frozen=True)
class PersonsCheck:
    sentence: str
    same_model: bool
    alpha: float
    rule: RuleCheck
    measured: bool
    measured_datasets: tuple[str, ...]


def check_files(settings: Settings) -> tuple[Path, Path]:
    folder = settings.validation.root / VALIDATION_PROJECT
    return folder / "guete.json", folder / "stichprobe.json"


@deal.raises(MissingInputError, SchemaError)
def read_check(settings: Settings, rule: RuleCheck = RULE_CHECK) -> PersonsCheck:
    """Der Prüfsatz aus ``guete.json`` und ``stichprobe.json``; ``SchemaError`` bei fehlendem Feld
    oder wenn die Dateien eine andere Kodierung beschreiben als ``RULE_CHECK``."""
    from georep.report.actors import _dataset_name, _profile_folders

    quality_path, sample_path = check_files(settings)
    for path in (quality_path, sample_path):
        if not path.is_file():
            raise MissingInputError(f"{path} fehlt; der Abschnitt {SECTION} nennt seine Prüfung")
    quality: dict[str, Any] = json.loads(quality_path.read_text(encoding="utf-8"))
    sample: dict[str, Any] = json.loads(sample_path.read_text(encoding="utf-8"))
    try:
        sentence = str(quality["satz"])
        models = dict(quality["modelle"])
        alpha = float(quality["fragen"]["fragesteller"]["krippendorff_alpha"])
        measured_on = (str(quality["codebuch_version"]), int(quality["einheiten"]))
        profiles = tuple(p.strip() for p in str(sample["profil"]).split(",") if p.strip())
    except (KeyError, TypeError, ValueError) as error:
        raise SchemaError(f"{quality_path} oder {sample_path}: Feld fehlt ({error})") from error
    if measured_on != (rule.codebook_version, rule.sample):
        raise SchemaError(
            f"{quality_path}: Codebuch {measured_on[0]} an {measured_on[1]} Einheiten, RULE_CHECK "
            f"gilt für {rule.codebook_version} an {rule.sample}; die Zuordnung ist nachzurechnen"
        )
    return PersonsCheck(
        sentence=sentence,
        same_model=models.get("kodierer_a") == models.get("kodierer_b"),
        alpha=alpha,
        rule=rule,
        measured=settings.profile in _profile_folders(profiles),
        measured_datasets=tuple(_dataset_name(p) for p in profiles),
    )


@dataclass(frozen=True)
class SeatRow:
    label: str
    seats: int | None
    direct: int | None
    listed: int | None


@dataclass(frozen=True)
class CoverageRow:
    year: int
    seats: int
    denominator: int
    members: int
    direct: int
    listed: int
    unknown: int
    known: int
    own_district: int

    @property
    def share(self) -> float:
        return self.known / self.denominator if self.denominator else 0.0

    @property
    def gap(self) -> bool:
        """Unter 90 % (das Kriterium des Messdokuments): die Seite nennt die Lücke."""
        return self.share < 0.9


@dataclass(frozen=True)
class SignerRow:
    label: str
    documents: int
    with_person: int | None
    one: int | None
    two: int | None
    three_plus: int | None
    pairs_council: int | None
    pairs_district: int | None
    persons: int | None


@dataclass(frozen=True)
class PersonsModel:
    check: PersonsCheck
    period: str
    seats: tuple[SeatRow, ...]
    coverage: CoverageRow | None
    signers: tuple[SignerRow, ...]
    min_cell: int
    has_package: bool
    has_signers: bool
    missing: tuple[str, ...]

    @property
    def explorative(self) -> bool:
        return not self.check.measured


def _missing(settings: Settings, package: bool, signers: bool) -> tuple[str, ...]:
    lines = []
    if not package:
        lines.append(
            "Mandatstyp: für diese Periode liegt kein amtliches Ergebnis mit Bewerbern vor "
            "(2014 gibt es keines online, Frage 27.2), also kein Wahlpaket."
            if not settings.persons.election
            else "Mandatstyp: das Wahlpaket fehlt."
        )
    if not signers:
        lines.append(
            "Unterzeichner: die Zuordnung braucht die Listen der Personen aus OParl, und die "
            "bleiben lokal; die Zählungen dazu stehen nur in einem lokalen Lauf, nicht auf dieser Seite."
        )
    return tuple(lines)


def build_persons(
    settings: Settings,
    seats: pl.DataFrame | None,
    coverage: pl.DataFrame | None,
    summary: pl.DataFrame | None,
    check: PersonsCheck,
) -> PersonsModel:
    from georep.report.model import period_info

    seat_rows = (
        tuple(
            SeatRow(r["partei"] or "weitere Parteien", r["sitze"], r["direkt"], r["liste"])
            for r in seats.iter_rows(named=True)
        )
        if seats is not None
        else ()
    )
    cover = None
    if coverage is not None and coverage.height:
        r = coverage.row(0, named=True)
        cover = CoverageRow(
            r["jahr"], r["sitze"], r["nenner"], r["ratsmitglieder"], r["direkt"], r["liste"],
            r["unbekannt"], r["bekannt"], r["eigener_wahlbezirk"],
        )  # fmt: skip
    signer_rows = (
        tuple(
            SignerRow(
                KIND_LABELS.get(r["gremium_art"], r["gremium_art"]),
                r["dokumente"],
                r["mit_person"],
                r["eine"],
                r["zwei"],
                r["drei_plus"],
                r["paare_rat"],
                r["paare_bv"],
                r["personen"],
            )
            for r in summary.iter_rows(named=True)
        )  # fmt: skip
        if summary is not None
        else ()
    )
    return PersonsModel(
        check=check,
        period=period_info(settings).title,
        seats=seat_rows,
        coverage=cover,
        signers=signer_rows,
        min_cell=settings.persons.min_cell,
        has_package=seats is not None,
        has_signers=summary is not None,
        missing=_missing(settings, seats is not None, summary is not None),
    )


def _files(layout: Layout, settings: Settings) -> tuple[tuple[Path, ...], tuple[Path, ...]]:
    from georep.enrich.persons import local_enabled, person_files, types_enabled

    files = person_files(layout)
    package = (files.seats, files.coverage) if types_enabled(settings) else ()
    signers = (files.summary,) if local_enabled(settings) else ()
    return package, signers


def persons_section_inputs(layout: Layout, settings: Settings) -> tuple[Path, ...]:
    package, signers = _files(layout, settings)
    return (*package, *signers, *check_files(settings))


def persons_section_data(layout: Layout, settings: Settings) -> Mapping[str, object]:
    """``PageSection.data``: der Schlüssel ``personen`` steht immer da."""
    package, signers = _files(layout, settings)
    seats = coverage = summary = None
    if package:
        seats, coverage = (pl.read_parquet(p) for p in package)
    if signers:
        summary = pl.read_parquet(signers[0])
    model = build_persons(settings, seats, coverage, summary, read_check(settings))
    return {
        "personen": model,
        "urls": repository_links(settings),
        "fixed": FIXED,
        "fixed_on": FIXED_ON,
    }


def repository_links(settings: Settings) -> dict[str, str]:
    from georep.report.render import REPOSITORY

    folder = settings.validation.root.name
    return {
        "measurement": f"{REPOSITORY}/blob/main/{MEASUREMENT}",
        "check": f"{REPOSITORY}/blob/main/{folder}/{VALIDATION_PROJECT}/README.md",
        "check_folder": f"{folder}/{VALIDATION_PROJECT}",
        "commit": f"{REPOSITORY}/commit/{FIXED}",
    }


def persons_section_links(layout: Layout, settings: Settings) -> frozenset[str]:
    links = repository_links(settings)
    return frozenset(v for k, v in links.items() if k != "check_folder")
