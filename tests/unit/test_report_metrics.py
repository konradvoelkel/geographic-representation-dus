"""Die normierten Kennzahlen auf der Seite (Punkt 46): Modell, Karte, Tabelle, Kernzahlen."""

from __future__ import annotations

import re
from dataclasses import replace

import deal
import polars as pl
import pytest

from georep.analysis.hits import DISTRICT, RATE
from georep.analysis.scaling import CITY_MEAN, DEVIATION, PER_1000, PER_TERM, TERM_COUNT
from georep.errors import SchemaError
from georep.layout import Layout
from georep.prep.voters import ELIGIBLE_TOTAL
from georep.report.model import DistrictMetrics, ReportModel, with_metrics
from georep.report.render import Visuals, render_report
from georep.report.start import BIAS_R
from georep.search.index import HITS


def _frame(rows: list[tuple[int, float, float]]) -> pl.DataFrame:
    return pl.DataFrame(
        {
            DISTRICT: [r[0] for r in rows],
            HITS: [0 for _ in rows],
            TERM_COUNT: [0 for _ in rows],
            PER_TERM: [r[1] for r in rows],
            RATE: [0.0 for _ in rows],
            PER_1000: [0.0 for _ in rows],
            CITY_MEAN: [0.06 for _ in rows],
            DEVIATION: [r[2] for r in rows],
        }
    )


def test_every_row_gets_its_metrics(mini_model: ReportModel) -> None:
    for row in mini_model.districts:
        assert row.metrics is not None
        assert row.metrics.per_term == pytest.approx(row.hits / row.terms_total)
        assert row.metrics.per_1000 == pytest.approx(row.rate * 1000.0)
        assert row.metrics.deviation == pytest.approx(row.rate / row.metrics.city_mean - 1.0)


def test_a_district_missing_from_the_metrics_is_a_schema_error(mini_model: ReportModel) -> None:
    with pytest.raises(SchemaError, match="Kennzahlen"):
        with_metrics(mini_model.districts, _frame([(999, 1.0, 0.0)]))


def test_the_metrics_frame_needs_its_columns(mini_model: ReportModel) -> None:
    with pytest.raises(deal.PreContractError):
        with_metrics(mini_model.districts, pl.DataFrame({DISTRICT: [1]}))


def test_the_metrics_of_a_row_are_a_frozen_record() -> None:
    found = DistrictMetrics(per_term=2.0, per_1000=6.0, city_mean=0.006, deviation=0.5)
    with pytest.raises(Exception):  # noqa: B017 -- dataclasses.FrozenInstanceError
        found.per_term = 3.0  # type: ignore[misc]


def test_the_map_offers_the_three_new_normalisations(mini_page: str) -> None:
    for value, label in (
        ("treffer", "Treffer absolut"),
        ("jebegriff", "Treffer je Begriff"),
        ("abweichung", "Abweichung vom Stadtmittel"),
    ):
        assert f'value="{value}"' in mini_page
        assert label in mini_page
        assert f'id="legend-{value}"' in mini_page
    # Die divergierende Variante nennt ihre Rampe, die beiden sequenziellen nicht
    assert 'value="abweichung" data-scale="d"' in mini_page
    assert 'value="jebegriff" data-scale' not in mini_page


def test_every_district_shape_carries_the_new_classes(
    mini_page: str, mini_model: ReportModel
) -> None:
    for value in ("treffer", "jebegriff", "abweichung"):
        found = re.findall(rf'data-class-{value}="(\d)"', mini_page)
        assert len(found) == len(mini_model.districts), value
        assert all(digit in "01234" for digit in found)


def test_the_district_table_mirrors_the_chosen_metric(mini_page: str) -> None:
    """Die Spalte der Trefferquote zeigt, wonach die Karte gerade eingefärbt ist."""
    table = mini_page.split('<table id="districts"', 1)[1].split("</table>", 1)[0]
    head = table.split("</thead>", 1)[0]
    assert 'data-text-jebegriff="Treffer je Begriff"' in head
    assert 'data-text-abweichung="vom Stadtmittel"' in head
    rows = len(re.findall(r"<tr id=\"bezirk-", table))
    for value in ("treffer", "jebegriff", "abweichung"):
        assert len(re.findall(rf"data-text-{value}=", table)) == rows + 1  # Kopf und je Zeile
        assert len(re.findall(rf"data-value-{value}=", table)) == rows
    # Die Standardvariante traegt keine Attribute: sie steht als Text und Sortierwert in der
    # Zelle, und das JavaScript stellt sie wieder her (Review-Befund 22).
    assert "data-text-rate=" not in table and "data-value-rate=" not in table
    assert ">Trefferquote</th>" in head


def test_the_key_figures_name_the_hits_per_term(mini_page: str) -> None:
    kernzahlen = mini_page.split('<section id="kernzahlen">', 1)[1].split("</section>", 1)[0]
    assert "Treffer je Begriff" in kernzahlen
    assert "Spannweite" in kernzahlen


def test_the_legends_explain_the_fixed_boundaries(mini_page: str) -> None:
    block = mini_page.split('id="legend-abweichung"', 1)[1].split("</div>", 1)[0]
    assert "Stadtmittel" in block
    assert "%" in block


# --- Punkt 46: die zweite Regression neben Tabelle 5 ----------------------------------------------


def test_the_model_carries_a_second_regression(mini_model: ReportModel) -> None:
    """Dieselbe Rechnung mit x = Treffer je Begriff; Tabelle 5 selbst bleibt unberührt."""
    second = mini_model.per_term_regression
    assert second is not None and mini_model.regression is not None
    assert second.all.n == mini_model.regression.all.n
    assert -1.0 <= second.all.r <= 1.0 and 0.0 <= second.all.p <= 1.0
    # Die beiden sind verschiedene Rechnungen: dieselbe Zielgröße, eine andere Kennzahl
    assert second.all.slope != mini_model.regression.all.slope


def test_the_section_shows_both_regressions(mini_page: str) -> None:
    block = mini_page.split('<section id="zusammenhang">', 1)[1].split("</section>", 1)[0]
    assert "Tabelle 5 der Arbeit" in block  # unverändert
    assert "Treffer je Begriff" in block
    assert "Wörterbuch" in block
    assert block.count("<table") == 2  # Tabelle 5 und die zweite Regression daneben


def test_without_the_metrics_step_the_second_regression_is_absent(
    mini_model: ReportModel, mini_visuals: Visuals
) -> None:
    """Der Block hängt am Modellfeld; ohne den Schritt ``metrics`` steht er nicht da."""
    page = render_report(replace(mini_model, per_term_regression=None), mini_visuals)
    block = page.split('<section id="zusammenhang">', 1)[1].split("</section>", 1)[0]
    assert "Tabelle 5 der Arbeit" in block and block.count("<table") == 1
    assert "je Begriff im Wörterbuch" not in block


# --- Review-Befund 4: der Absatz in „Methode und Grenzen" rechnet, statt Zahlen zu behaupten ------


def test_the_bias_is_measured_not_written(mini_model: ReportModel, mini_run: Layout) -> None:
    bias = mini_model.bias
    assert bias is not None
    metrics = pl.read_parquet(mini_run.district_metrics)
    results = pl.read_parquet(mini_run.results)
    assert bias.districts == metrics.height
    assert bias.terms_min == int(metrics.get_column(TERM_COUNT).min())  # type: ignore[arg-type]
    assert bias.terms_max == int(metrics.get_column(TERM_COUNT).max())  # type: ignore[arg-type]
    for value in (bias.hits_terms, bias.hits_eligible, bias.per_term_terms):
        assert -1.0 <= value <= 1.0
    # Gegen scipy nachgerechnet, mit den Spalten, die auch die Seite nennt
    from scipy.stats import pearsonr

    joined = metrics.join(results.select(DISTRICT, ELIGIBLE_TOTAL), on=DISTRICT, how="inner")
    assert bias.hits_terms == pytest.approx(
        pearsonr(joined.get_column(HITS).to_list(), joined.get_column(TERM_COUNT).to_list())[0]
    )


def test_the_method_section_explains_the_dictionary_size(mini_page: str) -> None:
    block = mini_page.split('<section id="methode">', 1)[1].split("</section>", 1)[0]
    assert "Zur Größe des Wörterbuchs" in block
    assert "Treffer je Begriff" in block
    assert "Gegenproben" in block  # keine der beiden Kennzahlen ist die richtige


def _method(page: str) -> str:
    return page.split('<section id="methode">', 1)[1].split("</section>", 1)[0]


def test_a_weak_correlation_does_not_blame_the_dictionary(
    mini_model: ReportModel, mini_visuals: Visuals
) -> None:
    """Punkt 38: unter ``BIAS_R`` sagt der Absatz nur, wie stark die Korrelation ist.

    Mönchengladbach hat r = 0,18 und las bis zum 2026-11-28, die Trefferzahl hänge „vor allem“ am
    Wörterbuch; die Kurzfassung der Startseite nennt die Verzerrung erst ab ``BIAS_R``.
    """
    assert mini_model.bias is not None
    weak = replace(mini_model, bias=replace(mini_model.bias, hits_terms=0.18))
    block = _method(render_report(weak, mini_visuals))
    assert "Zur Größe des Wörterbuchs" in block
    assert "<em>r</em> = 0,18" in block
    assert "<em>r</em> = 0,5" in block  # die Grenze steht da, aus start.BIAS_R
    assert "hängt vor allem daran" not in block
    assert "vor allem ein großes Wörterbuch" not in block


def test_a_strong_correlation_names_the_dictionary_first(
    mini_model: ReportModel, mini_visuals: Visuals
) -> None:
    assert mini_model.bias is not None
    strong = replace(mini_model, bias=replace(mini_model.bias, hits_terms=BIAS_R))
    block = _method(render_report(strong, mini_visuals))
    assert "hängt vor allem daran" in block
    assert "Gegenproben" in block


def test_without_the_metrics_step_the_method_keeps_quiet(
    mini_model: ReportModel, mini_visuals: Visuals
) -> None:
    page = render_report(replace(mini_model, bias=None), mini_visuals)
    assert "Zur Größe des Wörterbuchs" not in page
