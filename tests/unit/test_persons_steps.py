"""Der Beitrag von Vorhaben 27 im Register: Settings, Profile, Schritte, Paket, Abschnitt.

Plan ``docs/plans/27-personen.md``, § 6 und § 10: ``mandates`` und ``signers`` brauchen die lokalen
Listen (``council.enabled``), ``mandate_types`` nur das Wahlpaket; das Paket trägt weder Namen noch
Kennungen.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import polars as pl
import pytest
from pydantic import ValidationError

from georep.analysis.persons import COVERAGE_SCHEMA, PERSONS_SCHEMA_VERSION, has_name_column
from georep.enrich import CONTRIBUTIONS
from georep.enrich.persons import (
    local_enabled,
    package_files,
    person_files,
    person_steps,
    persons_digest,
    types_enabled,
)
from georep.layout import Layout
from georep.report.persons import (
    RULE_CHECK,
    build_persons,
    check_files,
    persons_section_data,
    read_check,
)
from georep.settings import Persons, load_settings
from georep.stores import stored_schema_version
from tests.conftest import REPO
from tests.fakes import FakeSession

NOWHERE = Path("/nonexistent")
HTTP = FakeSession({})
PACKAGE = REPO / "snapshots" / "duesseldorf-wahl" / "external" / "wahl"


def _layout(tmp_path: Path) -> Layout:
    return Layout(tmp_path / "data", tmp_path / "cache", tmp_path / "reference")


@pytest.mark.parametrize(
    ("profile", "enabled", "year", "package"),
    [
        ("duesseldorf", True, 2020, True),
        ("duesseldorf-2025", True, 2025, True),
        ("duesseldorf-2014", True, 0, False),
        ("moenchengladbach", True, 0, False),
    ],
)
def test_die_profile_nach_paragraf_10_punkt_4(
    profile: str, enabled: bool, year: int, package: bool
) -> None:
    persons = load_settings(profile=profile, cwd=NOWHERE).persons
    assert persons.enabled is enabled
    assert persons.election == year
    assert (persons.package is not None) is package
    assert (persons.election_of() is not None) is package


def test_die_vorgabe_ist_aus_und_traegt_die_regeln() -> None:
    from georep.settings import Persons as Model

    off = Model()
    assert not off.enabled and off.min_cell == 5
    assert load_settings(cwd=NOWHERE).persons.window == 400
    with pytest.raises(ValidationError, match="Regeln"):
        Persons(enabled=True)
    with pytest.raises(ValidationError, match="nicht in persons.elections"):
        Persons(election=2020)


def test_die_schalter_der_schritte() -> None:
    settings = load_settings(cwd=NOWHERE)
    assert types_enabled(settings) and not local_enabled(settings)  # council.enabled ist aus
    on = settings.model_copy(
        update={"council": settings.council.model_copy(update={"enabled": True})}
    )
    assert local_enabled(on)
    layout = Layout(Path("/n/d"), Path("/n/c"), Path("/n/r"))
    assert [s.name for s in person_steps(settings, layout, HTTP)] == ["mandate_types"]
    assert [s.name for s in person_steps(on, layout, HTTP)] == [
        "mandates",
        "signers",
        "mandate_types",
    ]
    mg = load_settings(profile="moenchengladbach", cwd=NOWHERE)
    mg_on = mg.model_copy(update={"council": mg.council.model_copy(update={"enabled": True})})
    assert [s.name for s in person_steps(mg_on, layout, HTTP)] == ["mandates", "signers"]


def test_der_beitrag_steht_am_ende_des_registers() -> None:
    assert [c.name for c in CONTRIBUTIONS][-4] == "27-personen"  # 25, 28 und 19 dahinter
    assert CONTRIBUTIONS[-4].sections[0].page == "akteure"


def test_die_schemaversion_kommt_aus_der_konstante() -> None:
    settings = load_settings(cwd=NOWHERE)
    layout = Layout(Path("/n/d"), Path("/n/c"), Path("/n/r"))
    on = settings.model_copy(
        update={"council": settings.council.model_copy(update={"enabled": True})}
    )
    assert {s.schema_version for s in person_steps(on, layout, HTTP)} == {PERSONS_SCHEMA_VERSION}


def test_der_digest_haengt_an_den_regeln_nicht_am_paket() -> None:
    settings = load_settings(cwd=NOWHERE)
    moved = settings.model_copy(
        update={"persons": settings.persons.model_copy(update={"package": Path("woanders")})}
    )
    changed = settings.model_copy(
        update={"persons": settings.persons.model_copy(update={"window": 300})}
    )
    assert persons_digest(moved) == persons_digest(settings) != persons_digest(changed)


def test_der_block_steht_nicht_im_fingerprint() -> None:
    settings = load_settings(cwd=NOWHERE)
    changed = settings.model_copy(
        update={"persons": settings.persons.model_copy(update={"window": 300})}
    )
    assert settings.fingerprint() == changed.fingerprint()


# --- Das Wahlpaket im Repo -------------------------------------------------------------------------
def test_das_paket_hat_keine_kennung_und_keinen_namen() -> None:
    for name in ("ergebnisse", "sitze", "abdeckung"):
        frame = pl.read_parquet(PACKAGE / f"{name}.parquet")
        assert not has_name_column(frame, [])
        for column in frame.columns:
            if frame.schema[column] == pl.String:
                values = frame.get_column(column).to_list()
                assert not any("http" in v or "/" in v for v in values), (name, column)
    parties = pl.read_parquet(PACKAGE / "ergebnisse.parquet")["partei"].unique().to_list()
    assert not any(
        ":" in p for p in parties
    )  # der Name eines Einzelbewerbers steht nicht im Parteifeld
    assert "Einzelbewerber" in parties
    assert pl.read_parquet(PACKAGE / "ergebnisse.parquet").columns == [
        "jahr", "wahlbezirk", "partei", "stimmen", "anteil", "gewonnen", "vorsprung",
    ]  # fmt: skip
    for path in (PACKAGE.parents[1] / "README.md", *PACKAGE.glob("*.parquet")):
        assert b"ris-oparl" not in path.read_bytes()


def test_die_deckung_der_hauptperiode_hat_ihre_luecke() -> None:
    frame = pl.read_parquet(PACKAGE / "abdeckung.parquet")
    rows = {r["jahr"]: r for r in frame.iter_rows(named=True)}
    assert (rows[2020]["bekannt"], rows[2020]["nenner"]) == (62, 94)  # Messdokument § 3.2
    assert (rows[2025]["bekannt"], rows[2025]["nenner"]) == (92, 93)
    assert list(frame.schema) == list(COVERAGE_SCHEMA)


def test_mandate_types_liest_nur_das_paket(tmp_path: Path) -> None:
    settings = load_settings(cwd=NOWHERE)
    layout = _layout(tmp_path)
    (layout.external / "wahl").mkdir(parents=True)
    for path in PACKAGE.glob("*.parquet"):
        (layout.external / "wahl" / path.name).write_bytes(path.read_bytes())
    (step,) = person_steps(settings, layout, HTTP)
    assert step.name == "mandate_types" and set(step.inputs) == set(package_files(layout))
    line = step.run()
    assert "62 von 94" in line
    files = person_files(layout)
    seats = pl.read_parquet(files.seats)
    for row in seats.iter_rows(named=True):
        shown = [v for v in (row["direkt"], row["liste"]) if v is not None]
        assert all(v == 0 or v >= settings.persons.min_cell for v in shown)
        assert (row["direkt"] is None) == (row["liste"] is None)
    assert stored_schema_version(files.seats) == str(PERSONS_SCHEMA_VERSION)
    assert pl.read_parquet(files.coverage).height == 1


# --- Der Abschnitt --------------------------------------------------------------------------------
def test_die_pruefung_ist_die_von_guete_json() -> None:
    settings = load_settings(cwd=NOWHERE)
    check = read_check(settings)
    assert check.same_model and "zwei KI-Kodierern desselben Modells" in check.sentence
    assert check.sentence.endswith("nicht von Menschen")
    quality = json.loads(check_files(settings)[0].read_text(encoding="utf-8"))
    assert (quality["codebuch_version"], quality["einheiten"]) == (
        RULE_CHECK.codebook_version, RULE_CHECK.sample,
    )  # fmt: skip
    assert check.measured  # Düsseldorf Hauptperiode ist der gemessene Datensatz
    assert not read_check(load_settings(profile="duesseldorf-2025", cwd=NOWHERE)).measured


def test_der_abschnitt_nennt_die_luecke_und_h1(tmp_path: Path) -> None:
    from georep.report.pages import PageSection  # noqa: F401  (Beitrag ist am Register angemeldet)

    settings = load_settings(cwd=NOWHERE)
    frame = pl.read_parquet(PACKAGE / "abdeckung.parquet").filter(pl.col("jahr") == 2020)
    seats = pl.DataFrame(
        {"partei": ["CDU", ""], "sitze": [30, 14], "direkt": [30, 0], "liste": [0, 14]}
    )
    model = build_persons(settings, seats, frame, None, read_check(settings))
    assert model.coverage is not None and model.coverage.gap
    assert (model.coverage.known, model.coverage.denominator) == (62, 94)
    assert model.has_package and not model.has_signers and model.missing
    assert [r.label for r in model.seats] == ["CDU", "weitere Parteien"]


def test_ohne_paket_und_listen_sagt_der_abschnitt_was_fehlt(tmp_path: Path) -> None:
    settings = load_settings(profile="duesseldorf-2014", cwd=NOWHERE)
    layout = _layout(tmp_path)
    data = persons_section_data(layout, settings)
    model = data["personen"]
    assert not model.has_package and not model.has_signers  # type: ignore[attr-defined]
    assert len(model.missing) == 2  # type: ignore[attr-defined]


def test_die_festlegung_ist_der_commit_vom_24_november() -> None:
    from georep.report.persons import FIXED, FIXED_ON

    assert (FIXED, FIXED_ON) == ("038699e", dt.date(2026, 11, 24))
