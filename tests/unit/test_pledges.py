"""Der Beitrag von Vorhaben 25 im Register: Settings, Paket, Schritt, Tabellen, Seite, Prüfsatz.

Bauplan ``docs/plans/25-versprechen.md``, § 17, Punkte 2 bis 7. Die Daten sind erfunden
(``tests/fixtures/mini/external/versprechen/``): kein Satz und kein Absatz eines Programms steht hier.
"""

from __future__ import annotations

import datetime as dt
import json
import shutil
from pathlib import Path

import polars as pl
import pytest
from pydantic import ValidationError

from georep.enrich import CONTRIBUTIONS
from georep.enrich.pledges import (
    DOCUMENTS_SCHEMA,
    PACKAGE_FILES,
    PLEDGES_SCHEMA,
    PLEDGES_SCHEMA_VERSION,
    check_package,
    field_table,
    has_text,
    party_table,
    pledge_files,
    pledge_hash,
    pledge_steps,
    pledges_digest,
    words_in_cell,
)
from georep.errors import MissingInputError, SchemaError
from georep.layout import Layout
from georep.pack import PackError, pack_pledges, pledge_frames
from georep.pipeline import run_pipeline
from georep.report.pages import page_frame, render_page
from georep.report.pledges import (
    MEASURED,
    PledgesModel,
    build_pledges,
    check_files,
    exception_sentence,
    pledges_data,
    pledges_links,
    read_check,
    table_sentence,
)
from georep.settings import PledgeDocument, PledgeParty, Pledges, Settings, load_settings
from georep.stores import stored_schema_version
from tests.conftest import MINI, REPO
from tests.fakes import FakeSession

NOWHERE = Path("/nonexistent")
HTTP = FakeSession({})
FIXTURE = MINI / "external" / "versprechen"


def _settings() -> Settings:
    return load_settings(cwd=NOWHERE)


def _package() -> tuple[pl.DataFrame, pl.DataFrame]:
    return pl.read_parquet(FIXTURE / "zusagen.parquet"), pl.read_parquet(
        FIXTURE / "dokumente.parquet"
    )


def _model(settings: Settings | None = None) -> PledgesModel:
    settings = settings or _settings()
    frame, docs = check_package(*_package(), settings.pledges)
    return build_pledges(
        party_table(frame, docs, settings.pledges),
        field_table(frame, settings.pledges),
        settings,
        read_check(settings),
    )


# --- Settings und Register -----------------------------------------------------------------------
@pytest.mark.parametrize(
    ("profile", "enabled", "documents"),
    [
        ("duesseldorf", True, 8),
        ("duesseldorf-2014", False, 8),
        ("duesseldorf-2025", False, 8),
        ("duesseldorf-vergleich", True, 8),  # ist die Hauptperiode mit einem Schritt mehr
        ("moenchengladbach", False, 0),
    ],
)
def test_nur_die_hauptperiode_schaltet_den_beitrag_ein(
    profile: str, enabled: bool, documents: int
) -> None:
    pledges = load_settings(profile=profile, cwd=NOWHERE).pledges
    assert pledges.enabled is enabled and len(pledges.documents) == documents
    assert pledges.top_rank == 3 and pledges.min_cell == 5


def test_die_vorgabe_ist_aus_und_ein_eingeschalteter_block_braucht_seine_teile() -> None:
    assert not Pledges().enabled
    with pytest.raises(ValidationError, match="braucht package"):
        Pledges(enabled=True)
    with pytest.raises(ValidationError, match="nennt die Partei"):
        Pledges(
            parties=[PledgeParty(key="A", label="A")],
            documents=[
                PledgeDocument(
                    key="a-1", source="a1", party="B", kind="programm", year=2020, label="x"
                )
            ],
        )
    with pytest.raises(ValidationError, match="Vereinbarung ohne"):
        Pledges(
            parties=[PledgeParty(key="A", label="A")],
            documents=[
                PledgeDocument(
                    key="a-1", source="a1", party="", kind="programm", year=2020, label="x"
                )
            ],
        )


def test_der_beitrag_steht_im_register_und_baut_schritt_tabellen_und_seite() -> None:
    contribution = next(c for c in CONTRIBUTIONS if c.name == "25-versprechen")
    # 28 und 19 bleiben die letzten beiden (Plan der Phase „Zeigen“, § 10 Punkt 3), 25 steht davor
    assert [c.name for c in CONTRIBUTIONS][-3:] == [
        "25-versprechen",
        "28-abstimmungen",
        "19-politikfelder",
    ]
    assert [t.name for t in contribution.tables] == ["zusagen_partei", "zusagen_feld"]
    assert [p.name for p in contribution.pages] == ["versprechen"]
    layout = Layout(Path("/n/d"), Path("/n/c"), Path("/n/r"))
    steps = pledge_steps(_settings(), layout, HTTP)
    assert [s.name for s in steps] == ["pledges"]
    assert steps[0].schema_version == PLEDGES_SCHEMA_VERSION
    assert pledge_steps(load_settings(profile="duesseldorf-2025", cwd=NOWHERE), layout, HTTP) == []


def test_der_digest_haengt_an_den_regeln_nicht_am_paket() -> None:
    settings = _settings()
    moved = settings.model_copy(
        update={"pledges": settings.pledges.model_copy(update={"package": Path("woanders")})}
    )
    changed = settings.model_copy(
        update={"pledges": settings.pledges.model_copy(update={"min_cell": 6})}
    )
    assert pledges_digest(settings) == pledges_digest(moved) != pledges_digest(changed)


# --- Das Paket: kein Text --------------------------------------------------------------------------
def test_die_fixture_ist_ein_gueltiges_paket_ohne_text() -> None:
    frame, docs = check_package(*_package(), _settings().pledges)
    assert dict(frame.schema) == PLEDGES_SCHEMA and dict(docs.schema) == DOCUMENTS_SCHEMA
    assert not has_text(frame) and not has_text(docs)
    assert frame.get_column("zusage").str.len_chars().unique().to_list() == [12]


@pytest.mark.parametrize(
    "column", ["zusage", "dokument", "partei", "politikfeld", "vorgang", "stufe"]
)
def test_eine_zelle_mit_text_bricht_ab(column: str) -> None:
    frame, docs = _package()
    first = frame.get_column(column)[0]
    frame = frame.with_columns(
        pl.when(pl.int_range(pl.len()) == 0)
        .then(pl.lit("die Stadt baut zehn neue Kitas"))
        .otherwise(pl.col(column))
        .alias(column)
    )
    assert first != "die Stadt baut zehn neue Kitas"
    with pytest.raises(SchemaError):
        check_package(frame, docs, _settings().pledges)


def test_wortzaehlung_trennt_kennung_und_text() -> None:
    assert words_in_cell("cdu-2020") == 1
    assert words_in_cell("zwei Worte") == 2
    assert words_in_cell("") == 0


def test_eine_lange_zelle_ohne_leerzeichen_bricht_auch_ab() -> None:
    frame, docs = _package()
    frame = frame.with_columns(pl.lit("x" * 200).alias("zusage"))
    with pytest.raises(SchemaError, match="Text"):
        check_package(frame, docs, _settings().pledges)


def _check_fails(frame: pl.DataFrame, docs: pl.DataFrame, match: str) -> None:
    with pytest.raises(SchemaError, match=match):
        check_package(frame, docs, _settings().pledges)


def test_ein_fremdes_dokument_eine_falsche_partei_und_ein_fremdes_feld_brechen_ab() -> None:
    frame, docs = _package()
    _check_fails(
        frame.with_columns(pl.col("dokument").replace({"cdu-2020": "fremd-2020"})),
        docs,
        "fremde Dokumente",
    )
    _check_fails(
        frame.with_columns(pl.col("partei").replace({"CDU": "SPD"})), docs, "Partei passt nicht"
    )
    _check_fails(
        frame.with_columns(pl.col("politikfeld").replace({"7": "11"})), docs, "fremde Politikfelder"
    )


def test_rang_vorgang_und_stufe_gehoeren_zusammen() -> None:
    frame, docs = _package()
    over = frame.with_columns(
        pl.when(pl.col("rang") == 3).then(4).otherwise(pl.col("rang")).alias("rang")
    )
    _check_fails(over, docs, "Rang, Vorgang und Stufe")
    no_stage = frame.with_columns(
        pl.when(pl.col("rang") == 1).then(pl.lit("")).otherwise(pl.col("stufe")).alias("stufe")
    )
    _check_fails(no_stage, docs, "Rang, Vorgang und Stufe")
    empty_with_rank = frame.with_columns(
        pl.when(pl.col("rang") == 1).then(pl.lit("")).otherwise(pl.col("vorgang")).alias("vorgang")
    )
    _check_fails(empty_with_rank, docs, "Rang, Vorgang und Stufe")


def test_die_zahl_der_zusagen_in_dokumente_muss_stimmen() -> None:
    frame, docs = _package()
    docs = docs.with_columns(pl.col("zusagen") + 1)
    with pytest.raises(SchemaError, match="Zahl der Zusagen"):
        check_package(frame, docs, _settings().pledges)


def test_doppelte_raenge_und_eine_zeile_ohne_vorgang_neben_einer_mit_brechen_ab() -> None:
    frame, docs = _package()
    one = frame.filter(pl.col("vorgang") != "").head(1)
    twice = pl.concat(
        [frame, one.with_columns(pl.lit("https://example.invalid/vo/99").alias("vorgang"))]
    )
    docs2 = docs.with_columns(docs.get_column("zusagen"))
    with pytest.raises(SchemaError, match="doppelt"):
        check_package(twice, docs2, _settings().pledges)
    empty = one.with_columns(
        pl.lit("").alias("vorgang"),
        pl.lit(None, dtype=pl.Int64).alias("rang"),
        pl.lit("").alias("stufe"),
    )
    with pytest.raises(SchemaError, match="neben einer mit"):
        check_package(pl.concat([frame, empty]), docs, _settings().pledges)


# --- Die Zählungen -----------------------------------------------------------------------------------
def test_zusagen_je_partei_summieren_sich_zur_gesamtzahl() -> None:
    settings = _settings()
    frame, docs = check_package(*_package(), settings.pledges)
    parties = party_table(frame, docs, settings.pledges)
    fields = field_table(frame, settings.pledges)
    total = frame.get_column("zusage").n_unique()
    assert (
        int(parties.get_column("zusagen").sum())
        == total
        == int(fields.get_column("zusagen").sum())
        == 25
    )
    assert int(parties.get_column("mit_treffer").sum()) == int(
        fields.get_column("mit_treffer").sum()
    )
    assert int(parties.get_column("paare").sum()) == frame.filter(pl.col("vorgang") != "").height


def test_die_tabelle_je_partei_ist_fuer_alle_gleich_gebaut() -> None:
    settings = _settings()
    frame, docs = check_package(*_package(), settings.pledges)
    parties = party_table(frame, docs, settings.pledges)
    rows = parties.to_dicts()
    programmes = [r for r in rows if r["programm_gefunden"] and r["art"] == "programm"]
    agreement = [r for r in rows if r["art"] == "vereinbarung"]
    missing = [r for r in rows if not r["programm_gefunden"]]
    assert len(programmes) == 7 and len(agreement) == 1
    assert [r["partei"] for r in missing] == ["AfD", "FW", "PARTEI", "KLIMALISTE"]
    for row in missing:  # ohne Programm keine Zahl, nicht null Zusagen
        assert all(row[c] is None for c in ("absaetze", "zusagen", "mit_treffer", "paare", "quote"))
        assert row["dokument"] == "" and row["art"] == ""
    # die Folge: Programme in der Folge der Settings, die Vereinbarung, dann die ohne Programm
    assert [r["partei"] for r in rows][:7] == [
        "CDU",
        "SPD",
        "GRUENE",
        "FDP",
        "Die_Linke",
        "VOLT",
        "TIERSCHUTZ",
    ]
    assert rows[7]["dokument"] == "koop-2021" and rows[7]["partei"] == ""


def test_die_trefferquote_liegt_zwischen_null_und_eins_und_die_zelle_unter_fuenf_hat_keine() -> (
    None
):
    settings = _settings()
    frame, docs = check_package(*_package(), settings.pledges)
    parties = party_table(frame, docs, settings.pledges)
    for row in parties.filter(pl.col("zusagen").is_not_null()).iter_rows(named=True):
        assert row["mit_treffer"] <= row["zusagen"]
        if row["zusagen"] < settings.pledges.min_cell:
            assert row["quote"] is None
        else:
            assert row["quote"] == pytest.approx(row["mit_treffer"] / row["zusagen"])
            assert 0.0 <= row["quote"] <= 1.0
    fields = field_table(frame, settings.pledges)
    assert fields.height == 8 * 22  # je Dokument alle Felder, auch mit null
    for row in fields.iter_rows(named=True):
        assert (row["quote"] is None) == (row["zusagen"] < settings.pledges.min_cell)


def test_cdu_hat_vier_von_sechs_zusagen_mit_treffer() -> None:
    settings = _settings()
    frame, docs = check_package(*_package(), settings.pledges)
    cdu = (
        party_table(frame, docs, settings.pledges)
        .filter(pl.col("dokument") == "cdu-2020")
        .row(0, named=True)
    )
    # 6 Zusagen; Treffer bei der 1., 3. und 5.; Paare 1 + 2 + 1; vier verschiedene Vorgänge
    assert (cdu["zusagen"], cdu["mit_treffer"], cdu["paare"], cdu["vorgaenge"]) == (6, 3, 4, 4)
    assert cdu["quote"] == pytest.approx(0.5)


# --- Der Schritt -------------------------------------------------------------------------------------
def _layout_with_package(tmp_path: Path) -> Layout:
    layout = Layout(tmp_path / "data", tmp_path / "cache", tmp_path / "reference", "duesseldorf")
    layout.ensure_dirs()
    for source, name in zip(pledge_files(layout).package, PACKAGE_FILES, strict=True):
        source.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(FIXTURE / name, source)
    return layout


def test_der_schritt_schreibt_die_tabellen_mit_der_version_der_konstante(tmp_path: Path) -> None:
    layout = _layout_with_package(tmp_path)
    (step,) = pledge_steps(_settings(), layout, HTTP)
    summary = step.run()
    assert "25 Zusagen" in summary and "4 Parteien ohne Programm" in summary
    files = pledge_files(layout)
    for path in (files.parties, files.fields):
        assert stored_schema_version(path) == str(PLEDGES_SCHEMA_VERSION)
    assert pl.read_parquet(files.parties).height == 8 + 4


def test_ohne_paket_nennt_der_schritt_die_fehlende_eingabe(tmp_path: Path) -> None:
    layout = Layout(tmp_path / "data", tmp_path / "cache", tmp_path / "reference", "duesseldorf")
    layout.ensure_dirs()
    steps = pledge_steps(_settings(), layout, HTTP)
    with pytest.raises(MissingInputError, match="zusagen.parquet"):
        run_pipeline(steps, _settings())


# --- Die Prüfung: guete.json mit Ausnahme --------------------------------------------------------------
def test_der_pruefsatz_nennt_die_ausnahme_vor_den_zahlen() -> None:
    settings = _settings()
    check = read_check(settings)
    assert check.exception == "Punkt 105" and not check.alpha_ok and check.below
    assert (check.units, check.agreed) == (109, 84)
    assert exception_sentence(check) == (
        "α 0,635 unter der vorab festgelegten Schwelle 0,7; gebaut auf Entscheidung von Konrad "
        "am 2026-11-30 (Punkt 105)"
    )
    sentence = table_sentence(settings)
    assert sentence.index("α 0,635") < sentence.index("lokales Sprachmodell")
    assert "erfüllt" in sentence and "CC0" in sentence


def _guete_in(tmp_path: Path, settings: Settings, mutate: dict[str, object]) -> Settings:
    folder = tmp_path / "validierung" / settings.pledges.validation
    folder.mkdir(parents=True)
    source = check_files(settings)[0]
    quality = json.loads(source.read_text(encoding="utf-8"))
    quality.pop("ausnahme", None)
    quality.update(mutate)
    (folder / "guete.json").write_text(json.dumps(quality), encoding="utf-8")
    shutil.copyfile(check_files(settings)[1], folder / "stichprobe.json")
    return settings.model_copy(
        update={
            "validation": settings.validation.model_copy(update={"root": tmp_path / "validierung"})
        }
    )


def test_ohne_das_feld_ausnahme_zeigt_die_seite_keine_zahlen(tmp_path: Path) -> None:
    moved = _guete_in(tmp_path, _settings(), {})
    with pytest.raises(SchemaError, match="ausnahme"):
        read_check(moved)


def test_genuegt_alpha_braucht_es_keine_ausnahme(tmp_path: Path) -> None:
    settings = _settings()
    quality = json.loads(check_files(settings)[0].read_text(encoding="utf-8"))
    quality["fragen"]["zuordnung"].update({"alpha_genuegt": True, "krippendorff_alpha": 0.81})
    moved = _guete_in(tmp_path, settings, {"fragen": quality["fragen"]})
    check = read_check(moved)
    assert check.alpha_ok and not check.below and exception_sentence(check) == ""


def test_eine_andere_kodierung_bricht_die_seite_ab(tmp_path: Path) -> None:
    moved = _guete_in(tmp_path, _settings(), {"codebuch_version": "3", "ausnahme": "Punkt 105"})
    with pytest.raises(SchemaError, match="nachziehen"):
        read_check(moved)


# --- Die Seite --------------------------------------------------------------------------------------
def test_die_seite_zeigt_die_ausnahme_und_fuer_jede_partei_dieselbe_darstellung(
    mini_run: Layout, default_settings: Settings
) -> None:
    from georep.enrich.pledges import PAGE

    page = render_page(
        page_frame(default_settings, now=dt.datetime(2026, 11, 30, tzinfo=dt.UTC), commit=None),
        PAGE,
        pledges_data(mini_run, default_settings),
        pledges_links(mini_run, default_settings),
    )
    assert page.count("kein Programm gefunden") >= 4 + 1  # vier Parteien, dazu der Satz im Text
    for name in ("AfD", "Freie Wähler", "Die PARTEI", "Klimaliste"):
        assert (
            f'<tr class="ohne"><th scope="row">{name}</th><td colspan="7">kein Programm gefunden'
            in page
        )
    assert (
        "α 0,635 unter der vorab festgelegten Schwelle 0,7; gebaut auf Entscheidung von Konrad"
        in page
    )
    assert page.index("α 0,635 unter") < page.index('id="parteien"')
    assert "taucht auf" in page.lower() or "auftaucht" in page
    for verboten in ("ist erfüllt", "wurde erfüllt", "gehalten", "eingehalten"):
        assert verboten not in page
    assert "keine Zusagen" not in page.split("<h2>Je Partei</h2>")[1].split("<h3>")[0].replace(
        "nicht die Aussage, sie habe keine", ""
    ).replace("keine Aussage", "")
    assert len(page.encode("utf-8")) < 80_000


def test_das_modell_der_seite_summiert_und_nennt_nur_zaehlungen(
    mini_run: Layout, default_settings: Settings
) -> None:
    model = pledges_data(mini_run, default_settings)["versprechen"]
    assert isinstance(model, PledgesModel)
    assert model.pledges == 25 and model.hits == 12 and model.candidate_pairs == 75
    assert (model.with_programme, model.without_programme) == (7, 4)
    assert model.quote == pytest.approx(0.48)
    assert sum(f.programmes + f.agreement for f in model.fields) == model.pledges
    assert MEASURED.recall_hits == 6 and MEASURED.recall_of == 9


def test_der_kern_der_seite_haengt_nur_an_den_tabellen_von_25_und_der_pruefung(
    mini_run: Layout, default_settings: Settings
) -> None:
    from georep.report.pledges import pledges_inputs

    files = pledge_files(mini_run)
    assert pledges_inputs(mini_run, default_settings) == (
        files.parties,
        files.fields,
        *check_files(default_settings),
    )


# --- pack ----------------------------------------------------------------------------------------------
def _source(tmp_path: Path, sentence: str = "die Stadt baut ein erfundenes Schwimmbad") -> Path:
    """Messdaten wie unter ``messdaten/25-versprechen``, mit erfundenen Sätzen."""
    folder = tmp_path / "messdaten"
    folder.mkdir()
    pl.DataFrame(
        {
            "zusage_id": ["cdu20-s001-01-z1", "cdu20-s001-02-z1", "spd20-s002-01-z1"],
            "dok": ["cdu20", "cdu20", "spd20"],
            "politikfeld": ["7", "10", "13"],
            "satz": [sentence, "zweiter erfundener Satz hier", "dritter erfundener Satz hier"],
        }
    ).write_parquet(folder / "zusagen.parquet")
    pl.DataFrame({"dok": ["cdu20"] * 4 + ["spd20"] * 2}).write_parquet(folder / "absaetze.parquet")
    pairs = [
        (z, r)
        for z in ("cdu20-s001-01-z1", "cdu20-s001-02-z1", "spd20-s002-01-z1")
        for r in (1, 2, 3)
    ]
    cand = pl.DataFrame(
        {
            "zusage_id": [z for z, _ in pairs],
            "rang": [r for _, r in pairs],
            "vorgang": [f"https://example.invalid/vo/{i}" for i in range(9)],
            "dok_id": [f"https://example.invalid/dok/{i}" for i in range(9)],
            "score": [0.5] * 9,
        }
    )
    cand.write_parquet(folder / "kandidaten2.parquet")
    cand.select("zusage_id", "dok_id").with_columns(
        pl.Series("umsetzung_ja", [True, False, False, False, False, False, False, True, False])
    ).write_parquet(folder / "stufe2_alle.parquet")
    return folder


def _pack_layout(tmp_path: Path) -> Layout:
    return Layout(tmp_path / "data", tmp_path / "cache", tmp_path / "reference", "duesseldorf")


def test_pack_schreibt_kennungen_und_zaehlungen_ohne_text(tmp_path: Path) -> None:
    settings = _settings()
    target = tmp_path / "paket"
    report = pack_pledges(
        _pack_layout(tmp_path),
        settings,
        target,
        source=_source(tmp_path),
        today=dt.date(2026, 11, 30),
    )
    frame = pl.read_parquet(target / "external" / "versprechen" / "zusagen.parquet")
    docs = pl.read_parquet(target / "external" / "versprechen" / "dokumente.parquet")
    assert not has_text(frame) and not has_text(docs)
    assert (
        frame.get_column("zusage").n_unique() == 3 and frame.height == 3
    )  # zwei Treffer, eine ohne
    assert pledge_hash("cdu20-s001-01-z1") in frame.get_column("zusage").to_list()
    assert docs.filter(pl.col("dokument") == "cdu-2020").row(0, named=True)["absaetze"] == 4
    assert dict(report.figures)["Zusagen mit Treffer"] == 2
    raw = b"".join(p.read_bytes() for p in (target / "external" / "versprechen").iterdir())
    assert b"Schwimmbad" not in raw and b"erfundener" not in raw
    readme = (target / "README.md").read_text(encoding="utf-8")
    assert (
        "Kein Text" in readme
        and "SHA-256" in readme
        and all(f.sha256 in readme for f in report.files)
    )


def test_pack_bricht_ab_wenn_die_zweite_stufe_nicht_auf_allen_paaren_lief(tmp_path: Path) -> None:
    source = _source(tmp_path)
    pl.read_parquet(source / "stufe2_alle.parquet").head(5).write_parquet(
        source / "stufe2_alle.parquet"
    )
    with pytest.raises(PackError, match="nicht auf allen Paaren"):
        pledge_frames(source, _settings())


def test_pack_bricht_ab_ohne_eine_quelle(tmp_path: Path) -> None:
    source = _source(tmp_path)
    (source / "stufe2_alle.parquet").unlink()
    with pytest.raises(PackError, match="es fehlen"):
        pledge_frames(source, _settings())


def test_pack_bricht_ab_wenn_ein_satz_als_zelle_im_paket_stuende(tmp_path: Path) -> None:
    """Ein Satz, der ein einziges Wort ist, passiert die Wortgrenze; ``pack`` vergleicht ihn zusätzlich."""
    source = _source(tmp_path, sentence="cdu-2020")
    with pytest.raises(PackError, match="Zusagesätze"):
        pack_pledges(_pack_layout(tmp_path), _settings(), tmp_path / "paket", source=source)


def test_das_paket_im_repo_wenn_es_liegt_ist_gueltig() -> None:
    folder = REPO / "snapshots" / "duesseldorf-versprechen" / "external" / "versprechen"
    if not folder.is_dir():
        pytest.skip("das Paket liegt noch nicht im Repo")
    settings = _settings()
    frame, docs = check_package(
        pl.read_parquet(folder / "zusagen.parquet"),
        pl.read_parquet(folder / "dokumente.parquet"),
        settings.pledges,
    )
    assert not has_text(frame) and not has_text(docs)


def test_the_table_with_codes_is_cc0_like_the_other() -> None:
    """Entscheidung 2026-12-03: zusagen_feld steht wie zusagen_partei unter CC0 (Codes als Spaltenwerte)."""
    from georep.enrich.pledges import TABLES as PLEDGE_TABLES
    from georep.enrich.policy_areas import LICENSE_NOTE

    settings = _settings()
    assert "NC-SA" not in table_sentence(settings, LICENSE_NOTE)
    assert "Lizenz CC0 1.0" in table_sentence(settings, LICENSE_NOTE)
    for table in PLEDGE_TABLES:
        assert "NC-SA" not in table.description, table.name
    assert "Lizenz CC0 1.0" in {t.name: t for t in PLEDGE_TABLES}["zusagen_feld"].description
