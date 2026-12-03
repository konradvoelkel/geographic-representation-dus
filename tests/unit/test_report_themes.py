"""Vorhaben 19, Stufe 3: die Unterseite ``themen.html`` und die Downloads der Politikfelder.

Messdokument ``docs/plans/19-politikfelder.md``, § 7 mit § 10. Die Bausteine an erfundenen Tabellen,
die Prüfung aus ``guete.json`` gegen die Konstanten der Messung, die echte Seite der Mini-Fixture mit
Lizenz oben und im Fuß, die Linkblöcke, die Downloads mit Lizenzzeile und Spalten, und dass keine
andere veröffentlichte Datei die Codes trägt (Entscheidung 2026-12-03: unsere Ausgaben mit Codes
als Spaltenwerten stehen unter CC0, das Codebuch und die Zahlen des CAP unter dessen Bedingungen).
"""

from __future__ import annotations

import datetime as dt
import json
import math
import re
import shutil
from dataclasses import replace
from pathlib import Path

import polars as pl
import pytest

from georep.enrich.policy_areas import CODES, NO_AREA, PAGE, TABLES
from georep.errors import SchemaError
from georep.layout import Layout
from georep.report.model import ReportModel
from georep.report.pages import page_frame, render_page
from georep.report.render import CC0, Visuals, render_report
from georep.report.themes import (
    BUNDESTAG_QUERIES,
    BUNDESTAG_SOURCE,
    BUNDESTAG_TOTAL,
    CAP_ATTRIBUTION,
    LOW_CONFIDENCE,
    MEASURED,
    MIN_DOCUMENTS,
    PERIOD_CHECKS,
    ThemesInputs,
    build_themes,
    read_check,
    repository_links,
    share_rows,
)
from georep.settings import Settings, load_settings

REPO = Path(__file__).resolve().parents[2]
NOWHERE = Path("/nonexistent")
CAP_LICENSE = (
    "https://creativecommons.org/licenses/by-nc-sa/4.0/deed.de"  # die Bedingungen des CAP selbst
)


def _settings(profile: str) -> Settings:
    return load_settings(cwd=NOWHERE, profile=profile)


# --- Die Prüfung ------------------------------------------------------------------------------------
def test_the_check_reads_guete_json_and_matches_the_measured_constants() -> None:
    check = read_check(_settings("duesseldorf"))
    assert round(check.macro_f1, 3) == MEASURED.macro_f1 == 0.704
    assert round(check.accuracy, 3) == 0.837
    assert check.units == MEASURED.units == 300 and check.agreed == 285
    assert "nicht von Menschen" in check.sentence and check.same_model
    assert MEASURED.interval == (0.620, 0.807) and MEASURED.bundestag_f1 == 0.688
    # die schwächsten Felder und die häufigste Verwechslung kommen aus guete.json (§ 4.4)
    assert [name for name, _ in check.weakest] == ["Gesundheit", "Ordnung"]
    assert check.confusion == ("Kultur", "Soziales", 3, 27)


@pytest.mark.parametrize(
    ("profile", "status"),
    [
        ("duesseldorf", "gemessen"),
        ("duesseldorf-vergleich", "gemessen"),
        ("duesseldorf-2014", "periode"),
        ("duesseldorf-2025", "periode"),
        ("moenchengladbach", "explorativ"),
    ],
)
def test_only_the_dataset_of_the_sample_is_measured(profile: str, status: str) -> None:
    check = read_check(_settings(profile))
    assert check.status == status
    assert check.measured_dataset == "Düsseldorf, Wahlperiode 2020 bis 2025"


def _wilson(correct: int, units: int) -> tuple[float, float]:
    z = 1.959964
    p = correct / units
    centre = (p + z * z / (2 * units)) / (1 + z * z / units)
    half = z * math.sqrt(p * (1 - p) / units + z * z / (4 * units * units)) / (1 + z * z / units)
    return centre - half, centre + half


@pytest.mark.parametrize("profile", ["2014-2020", "2025"])
def test_the_period_checks_match_the_sonnet_sample(profile: str) -> None:
    """Umfang und Wilson-Grenzen aus der Stichprobe im Repo; Makro-F1 braucht Vorhersagen (lokal)."""
    folder = REPO / "validierung" / "19-politikfelder"
    rows = (folder / "labels-perioden-sonnet.csv").read_text(encoding="utf-8").splitlines()[1:]
    ids = [r.split(",")[0] for r in rows if r.split(",")[1:3] == [profile, "politikfeld"]]
    check = PERIOD_CHECKS[profile]
    assert len(ids) == len(set(ids)) == check.units == 100
    low, high = _wilson(check.correct, check.units)
    assert (round(low, 2), round(high, 2)) == check.accuracy_interval
    assert check.macro_f1 < check.threshold == 0.70


@pytest.mark.parametrize(
    ("profile", "f1"), [("duesseldorf-2014", "0,667"), ("duesseldorf-2025", "0,564")]
)
def test_the_other_periods_say_what_was_measured(profile: str, f1: str) -> None:
    settings = _settings(profile)
    check = read_check(settings)
    assert check.status == "periode" and check.period_check is not None
    areas = _areas(["10"] * 3)
    ids = areas.get_column("id").to_list()
    bodies = pl.DataFrame({"id": ids, "gremium_art": ["rat"] * 3})
    results = pl.DataFrame({"wahlkreis_id": [1], "paper_ids": [ids]})
    model = build_themes(
        ThemesInputs(areas, bodies, None, results, {1: "Nord"}), settings, check, {}
    )
    data = {
        "themen": model,
        "urls": repository_links(settings),
        "min_documents": MIN_DOCUMENTS,
        "low_confidence": LOW_CONFIDENCE,
        "bundestag_source": BUNDESTAG_SOURCE,
        "bundestag_total": BUNDESTAG_TOTAL,
        "attribution": CAP_ATTRIBUTION,
    }
    frame = page_frame(settings, now=dt.datetime(2026, 12, 3, tzinfo=dt.UTC), commit=None)
    html = render_page(frame, PAGE, data, frozenset(repository_links(settings).values()))
    text = re.sub(r"<[^>]+>", "", html)
    assert "angenommen, nicht gemessen" not in text
    assert f"Makro-F1 {f1}" in text and "Sonnet-Kodierer" in text and "Wilson" in text
    assert "unter der vorab festgelegten Schwelle von 0,70" in text
    assert "kein menschliches Gold" in text and "Zweitkodierung mit Krippendorffs α" in text
    assert "erfüllt" not in text


@pytest.mark.parametrize(
    ("field", "value"),
    [("codebuch_version", "2026-12-01.2"), ("einheiten", 299), ("makro", 0.75)],
)
def test_a_new_coding_stops_the_page_until_the_constants_follow(
    tmp_path: Path, field: str, value: object
) -> None:
    source = REPO / "validierung" / "19-politikfelder"
    folder = tmp_path / "19-politikfelder"
    shutil.copytree(source, folder)
    quality = json.loads((folder / "guete.json").read_text(encoding="utf-8"))
    if field == "makro":
        quality["fragen"]["politikfeld"]["verfahren"]["makro"]["f1"] = value
    elif field == "einheiten":
        quality["fragen"]["politikfeld"]["n"] = value
    else:
        quality[field] = value
    (folder / "guete.json").write_text(json.dumps(quality), encoding="utf-8")
    settings = _settings("duesseldorf")
    moved = settings.model_copy(
        update={"validation": settings.validation.model_copy(update={"root": tmp_path})}
    )
    with pytest.raises(SchemaError, match="MEASURED"):
        read_check(moved)


def test_the_bundestag_counts_are_the_queries_of_the_german_project() -> None:
    assert sum(BUNDESTAG_QUERIES.values()) == BUNDESTAG_TOTAL == 10033
    assert set(BUNDESTAG_QUERIES) == set(CODES) - {NO_AREA}


# --- Bausteine an erfundenen Tabellen ----------------------------------------------------------------
def _areas(fields: list[str]) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "id": [f"d{n:03d}" for n in range(len(fields))],
            "politikfeld": fields,
            "wahrscheinlichkeit": [0.9 if f else None for f in fields],
            "abgeschnitten": [n % 2 == 0 if f else None for n, f in enumerate(fields)],
        }
    )


def test_share_rows_count_a_joint_motion_for_every_fraction() -> None:
    areas = _areas(["10"] * 20 + ["14"] * 20 + [""] * 2)
    ids = areas.get_column("id").to_list()
    keyed = pl.DataFrame(
        {
            "id": ids[:40] + ids[:10] + ids[40:],
            "schluessel": ["A"] * 40 + ["B"] * 10 + ["A", "A"],
        }
    )
    rows = share_rows(areas, keyed, ["10", "14"], {"A": "Partei A"}, MIN_DOCUMENTS)
    assert [(r.key, r.label, r.documents, r.undetermined) for r in rows] == [
        ("A", "Partei A", 40, 2),
        ("B", "B", 10, 0),
    ]
    assert rows[0].shares == (0.5, 0.5) and rows[0].top == "Verkehr"
    assert rows[1].shares is None  # unter 30 Dokumenten mit Feld keine Verteilung


def test_the_model_splits_council_and_district_bodies() -> None:
    fields = ["10", "10", "14", "20", "", "99", "23"]
    areas = _areas(fields)
    ids = areas.get_column("id").to_list()
    bodies = pl.DataFrame(
        {
            "id": ids,
            "gremium_art": ["rat", "ausschuss", "bezirksvertretung", "bezirksvertretung", "rat",
                            "beirat", "unbekannt"],
        }
    )  # fmt: skip
    results = pl.DataFrame(
        {"wahlkreis_id": [1, 2], "paper_ids": [[ids[0], ids[2]], [ids[2], ids[4]]]}
    )
    check = read_check(_settings("duesseldorf"))
    model = build_themes(
        ThemesInputs(areas, bodies, None, results, {1: "Nord", 2: "Süd"}),
        _settings("duesseldorf"),
        check,
        {},
    )
    assert model.documents == 7 and model.with_area == 6 and model.undetermined == 1
    assert model.no_area == 1 and model.areas[-1].code == NO_AREA  # 99 zuletzt
    council, district, rest = model.groups
    assert (council.documents, council.with_area, council.undetermined) == (3, 2, 1)
    assert (district.documents, district.with_area) == (2, 2)
    assert (rest.documents, rest.with_area, rest.no_area) == (2, 2, 1)
    traffic = next(a for a in model.areas if a.code == "10")
    assert traffic.council_share == 1.0 and traffic.district_share == 0.0
    assert traffic.total == 2 and traffic.bundestag_share == 800 / 10033
    assert model.fractions is None
    assert [(d.label, d.documents, d.undetermined) for d in model.districts] == [
        ("1 Nord", 2, 0),
        ("2 Süd", 1, 1),
    ]
    assert model.district_documents == 2
    # die Balken beziehen sich auf den größten Anteil ihrer Tabelle
    assert model.bar_max == 1.0  # Verkehr in Rat und Ausschüssen: 2 von 2
    assert model.bundestag_max == 2 / 6  # Verkehr in dieser Periode, vor jedem Anteil im Bundestag


# --- Die Seite der Mini-Fixture -----------------------------------------------------------------------
@pytest.fixture(scope="module")
def page(mini_run: Layout) -> str:
    return (mini_run.site / "themen.html").read_text(encoding="utf-8")


def test_the_page_says_what_is_cc0_and_what_stays_under_the_cap_terms(page: str) -> None:
    main, footer = page.split("<footer>")
    lizenz = re.search(r'<p class="lizenz">.*?</p>', main)
    assert lizenz is not None and main.index('<p class="lizenz">') < main.index(
        '<section id="ueberblick">'
    )
    text = lizenz.group(0)
    assert f'<a href="{CC0}">CC0 1.0</a>' in text and "Zuordnungen" in text
    assert f'<a href="{CAP_LICENSE}">CC BY-NC-SA 4.0</a>' in text and "Vergleichswerte" in text
    assert "comparativeagendas.net" in text and "Breunig" in text  # Namensnennung bleibt
    # die Vergleichswerte des CAP tragen ihre Quelle und Lizenz am Ort
    bundestag = main.split('<section id="bundestag">')[1].split("</p>")[0]
    assert "CC BY-NC-SA 4.0" in bundestag and "Datensätze des CAP" in bundestag
    # der Fuß ist der gewöhnliche CC0-Fuß: keine Seitenlizenz mehr
    assert footer.startswith("\n<p>Ergebnisse: <a href=")
    assert "BY-NC-SA" not in footer and "Übrige Ergebnisse" not in footer


def test_every_page_has_the_plain_cc0_footer(mini_run: Layout) -> None:
    pages = ("akteure", "bedarf", "vorgaenge", "zeit", "spalten", "themen", "versprechen")
    for name in pages:
        footer = (mini_run.site / f"{name}.html").read_text(encoding="utf-8").split("<footer>")[1]
        assert footer.startswith("\n<p>Ergebnisse: <a href="), name
        assert "BY-NC-SA" not in footer, name


def test_the_page_has_its_sections_and_names_the_check(page: str) -> None:
    for anchor in ("ueberblick", "pruefung", "perioden", "fraktionen", "wahlbezirke", "bundestag",
                   "methode"):  # fmt: skip
        assert page.count(f'id="{anchor}"') == 1, anchor
    assert "(explorativ)" not in page  # die Hauptperiode ist gemessen
    assert "geprüft von zwei KI-Kodierern desselben Modells" in page
    assert "Makro-F1 0,704 (95 % 0,620 bis 0,807)" in page
    assert "Makro-F1 0,688" in page and "Destillation" in page
    assert "ökologischer Fehlschluss" in page
    assert "Anfragen des Bundestags 1976 bis 2005" in page
    assert len(page.encode("utf-8")) < 500_000


def test_the_link_blocks_lead_to_the_page(mini_run: Layout) -> None:
    for page in (mini_run.site / "index.html", mini_run.site_details):
        assert 'href="themen.html"' in page.read_text(encoding="utf-8"), page.name


def test_the_downloads_carry_the_license_and_their_columns(
    mini_run: Layout, mini_page: str
) -> None:
    data = mini_run.site / "data"
    assert (data / "politikfelder.parquet").is_file()
    assert not (data / "politikfelder.csv").exists()  # je Dokument nur Parquet (Rückstand 35)
    assert (data / "politikfelder_anteile.parquet").is_file()
    assert (data / "politikfelder_anteile.csv").is_file()
    rows = re.findall(r'<tr><td><a href="data/(politikfelder[^"]*)">.*?</tr>', mini_page)
    assert sorted(rows) == [
        "politikfelder.parquet",
        "politikfelder_anteile.csv",
        "politikfelder_anteile.parquet",
    ]
    for line in re.findall(r'<tr><td><a href="data/politikfelder[^"]*">.*?</tr>', mini_page):
        assert "Lizenz CC0 1.0" in line and "NC-SA" not in line and "nicht CC0" not in line
    assert "<code>politikfelder</code>: Lizenz CC0 1.0" in mini_page
    columns = (mini_run.site / "spalten.html").read_text(encoding="utf-8")
    assert columns.count('<section id="politikfelder">') == 1
    assert columns.count('<section id="politikfelder_anteile">') == 1
    schema = json.loads((data / "schema.json").read_text(encoding="utf-8"))
    assert {"politikfelder", "politikfelder_anteile"} <= set(schema["tables"])
    assert [t.name for t in TABLES] == ["politikfelder", "politikfelder_anteile"]


def test_no_other_published_file_carries_the_codes(mini_run: Layout) -> None:
    """Entscheidung 2026-12-03: unsere Ausgaben mit Codes als Spaltenwerten sind CC0, keine trägt NC-SA."""
    own = {"politikfelder.parquet", "politikfelder_anteile.parquet", "politikfelder_anteile.csv"}
    # Vorhaben 25: die Tabelle der Zusagen je Politikfeld trägt ebenfalls Codes (zusagen_feld)
    own |= {"zusagen_feld.parquet", "zusagen_feld.csv"}
    for path in sorted((mini_run.site / "data").rglob("*")):
        if not path.is_file() or path.name in own:
            continue
        if path.suffix == ".parquet":
            assert "politikfeld" not in pl.read_parquet_schema(path), path.name
        elif path.suffix in {".csv", ".json", ".geojson"} and path.name != "schema.json":
            assert "politikfeld" not in path.read_text(encoding="utf-8"), path.name


def test_our_outputs_with_codes_say_cc0_and_none_says_nc_sa(
    mini_run: Layout, mini_page: str
) -> None:
    schema = (mini_run.site / "data" / "schema.json").read_text(encoding="utf-8")
    columns = (mini_run.site / "spalten.html").read_text(encoding="utf-8")
    for name, text in (("details.html", mini_page), ("schema.json", schema),
                       ("spalten.html", columns)):  # fmt: skip
        assert "NC-SA" not in text, name
        assert "nicht CC0" not in text, name
    assert "Lizenz CC0 1.0" in mini_page and "Comparative Agendas Project" in mini_page
    # die Seiten, die CAP-Zahlen zeigen, nennen deren Bedingungen am Ort
    themes = (mini_run.site / "themen.html").read_text(encoding="utf-8")
    assert themes.count("CC BY-NC-SA 4.0") == 2  # Absatz oben und Bundestag-Abschnitt


def test_the_codebook_stays_under_the_cap_terms_with_a_note_in_its_head() -> None:
    head = (REPO / "validierung/19-politikfelder/codebuch.toml").read_text(encoding="utf-8")
    head = head.split("\nproject =")[0]
    assert "unter CC BY-NC-SA 4.0" in head and "Bearbeitung" in head
    assert "2026-12-03" in head and "CC0" in head  # was daneben nicht gilt


# --- Der Fuß von details.html und der Startseite nennt keine Ausnahme mehr (2026-12-03) --------------
PLAIN = f'<p>Ergebnisse: <a href="{CC0}">CC0 1.0</a>; Quelltext:'


def test_the_footer_of_details_and_start_is_plain_cc0(mini_run: Layout) -> None:
    for page in (mini_run.site_details, mini_run.site / "index.html"):
        footer = page.read_text(encoding="utf-8").split("<footer>")[1]
        assert footer.startswith(f"\n{PLAIN}"), page.name
        assert "außer" not in footer.split("</p>")[0] and "NC-SA" not in footer, page.name


def test_without_policy_areas_the_footer_stays_as_it_was(
    mini_model: ReportModel, mini_visuals: Visuals
) -> None:
    pages = tuple(p for p in mini_model.pages if p.href != "themen.html")
    footer = render_report(replace(mini_model, pages=pages), mini_visuals).split("<footer>")[1]
    assert footer.startswith(f'\n<p>Ergebnisse: <a href="{CC0}">CC0 1.0</a>; Quelltext:')
    assert "BY-NC-SA" not in footer
