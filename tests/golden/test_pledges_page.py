"""Die Zahlen von ``versprechen.html`` aus dem Paket im Repo (Vorhaben 25, Stufe 2 und 3).

Die Tabellen entstehen wie in ``georep run`` (``bootstrap`` aus den Paketen, dann die Schritte
``pledges`` und ``page_versprechen``). Die Zahl der Zusagen und der Absätze je Dokument stammt aus
der Extraktion der Messung (``docs/plans/25-versprechen.md``, § 10) und steht fest; die Treffer sind
das Ergebnis der zweiten Stufe auf allen Paaren (``docs/plans/25-versprechen-stufe2-alle.py``).
Die Seite bleibt unter 80 KB (§ 17, Punkt 4) und trägt für jede Partei dieselbe Darstellung.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import polars as pl
import pytest

from georep.bootstrap import bootstrap_from_settings
from georep.enrich.pledges import PAGE, has_text, pledge_files
from georep.layout import Layout
from georep.pipeline import build_steps, run_pipeline
from georep.report.pages import page_frame, render_page
from georep.report.pledges import PledgesModel, pledges_data, pledges_links
from georep.settings import Settings, load_settings

pytestmark = pytest.mark.slow

NOWHERE = Path("/nonexistent")
PAGE_BUDGET = 80_000
# Zusagen und Absätze je Dokument aus der Extraktion (Messdokument § 10, Teil a)
PLEDGES = {
    "cdu-2020": 503,
    "spd-2020": 536,
    "gruene-2020": 716,
    "fdp-2020": 490,
    "linke-2020": 169,
    "volt-2020": 238,
    "tierschutz-2020": 17,
    "koop-2021": 889,
}
PARAGRAPHS = {
    "cdu-2020": 256,
    "spd-2020": 289,
    "gruene-2020": 445,
    "fdp-2020": 229,
    "linke-2020": 92,
    "volt-2020": 158,
    "tierschutz-2020": 31,
    "koop-2021": 494,
}


@pytest.fixture(scope="module")
def dataset(tmp_path_factory: pytest.TempPathFactory) -> tuple[Settings, Layout]:
    root = tmp_path_factory.mktemp("pledges_page")
    settings = load_settings(profile="duesseldorf", cwd=NOWHERE).model_copy(
        update={"data_root": root / "data", "cache_root": root / "cache"}
    )
    layout = Layout.from_settings(settings)
    bootstrap_from_settings(layout, settings)
    outcomes = run_pipeline(
        build_steps(settings, layout), settings, ["pledges", "page_versprechen"]
    )
    assert all(o.status != "fehlgeschlagen" for o in outcomes), [o.line() for o in outcomes]
    return settings, layout


def test_the_package_carries_no_text_and_the_extraction_counts(
    dataset: tuple[Settings, Layout],
) -> None:
    _, layout = dataset
    frame = pl.read_parquet(pledge_files(layout).package[0])
    docs = pl.read_parquet(pledge_files(layout).package[1])
    assert not has_text(frame) and not has_text(docs)
    each = frame.group_by("dokument").agg(pl.col("zusage").n_unique().alias("n")).sort("dokument")
    assert dict(each.iter_rows()) == dict(sorted(PLEDGES.items()))
    assert dict(docs.select("dokument", "absaetze").iter_rows()) == PARAGRAPHS
    assert frame.get_column("zusage").n_unique() == 3_558
    # ein Treffer ist ein Vorgang unter Rang 1 bis 3: höchstens drei je Zusage
    per = frame.filter(pl.col("vorgang") != "").group_by("zusage").len()
    assert per.is_empty() or int(per.get_column("len").max()) <= 3  # type: ignore[arg-type]


def test_the_model_counts_all_ten_thousand_pairs_and_names_four_parties_without_program(
    dataset: tuple[Settings, Layout],
) -> None:
    settings, layout = dataset
    model = pledges_data(layout, settings)["versprechen"]
    assert isinstance(model, PledgesModel)
    assert (model.pledges, model.candidate_pairs) == (3_558, 10_674)
    assert (model.with_programme, model.without_programme) == (7, 4)
    assert [r.name for r in model.programmes if not r.found] == [
        "AfD",
        "Freie Wähler",
        "Die PARTEI",
        "Klimaliste",
    ]
    assert 0 < model.hits <= model.pairs <= model.candidate_pairs
    assert 0.0 < model.quote < 0.5
    assert sum(r.pledges or 0 for r in (*model.programmes, *model.agreements)) == 3_558
    assert model.check.exception == "Punkt 105" and not model.check.alpha_ok


def test_the_page_stays_under_its_budget_and_says_it_for_every_party(
    dataset: tuple[Settings, Layout],
) -> None:
    settings, layout = dataset
    page = render_page(
        page_frame(settings, now=dt.datetime(2026, 11, 30, tzinfo=dt.UTC), commit=None),
        PAGE,
        pledges_data(layout, settings),
        pledges_links(layout, settings),
    )
    assert len(page.encode("utf-8")) < PAGE_BUDGET
    assert page.count('<td colspan="7">kein Programm gefunden') == 4
    assert page.index("α 0,635 unter der vorab festgelegten Schwelle 0,7") < page.index(
        'id="parteien"'
    )
    built = (layout.site / "versprechen.html").read_text(encoding="utf-8")
    assert len(built.encode("utf-8")) < PAGE_BUDGET
    # Entscheidung 2026-12-03: Zählungen mit Codes als Spaltenwerten sind CC0, die Seite zeigt keine
    # Zahl des CAP selbst; die Namensnennung des CAP bleibt
    assert "NC-SA" not in page and "NC-SA" not in built
    assert "<code>zusagen_feld</code>: CC0" in page and "Comparative Agendas Project" in page
