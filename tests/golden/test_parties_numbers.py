"""Die Urheber-Zuordnung über die volle Referenz: Deckung, Klassen, Parteien, Vollständigkeit.

Diese Zahlen sind keine Werte der Arbeit (sie kennt die Urheber nicht), sondern die Deckung der
Muster aus ``defaults.toml`` über alle 19 108 Dokumente, am 2026-10-12 gemessen (nach der
Stichprobe von 50 Dokumenten, die drei Lücken in den Mustern gezeigt hat). Sie sind Schranken,
keine Gleichheiten: ein neuer ``paperType`` oder eine neue Schreibvariante soll auffallen, ohne dass
jede Verschiebung um ein Dokument den Test rot macht. Der Test, der wirklich eng ist, ist der
letzte: jeder ``paperType``-Wert des Korpus muss den Settings bekannt sein.
"""

from __future__ import annotations

from pathlib import Path

import polars as pl
import pytest

from georep.analysis.parties import (
    ART,
    KLASSEN_SPALTEN,
    PARTEIEN,
    QUELLE,
    Patterns,
    classify_originators,
    documents_per_party,
    originator_figures,
)
from georep.bootstrap import seed_stores_from_legacy, seed_stores_from_native
from georep.layout import Layout
from georep.prep.papers import build_corpus
from georep.settings import Originators, Settings, load_settings
from georep.stores import PaperStore, TextStore
from tests.conftest import within_budget

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def settings() -> Settings:
    return load_settings(cwd=Path("/nonexistent"))


@pytest.fixture(scope="module")
def corpus(reference_root: Path, tmp_path_factory: pytest.TempPathFactory) -> pl.DataFrame:
    import json

    root = tmp_path_factory.mktemp("parties_reference")
    layout = Layout(root / "data", root / "cache", reference_root)
    layout.ensure_dirs()
    items = json.loads(
        (reference_root / "interim" / "paper_with_text.json").read_text(encoding="utf-8")
    )
    seed_stores_from_legacy(layout, items)
    found = build_corpus(PaperStore(layout.papers).load().values(), TextStore(layout.texts))
    assert found.height == 19_108
    return found


@pytest.fixture(scope="module")
def attribution(corpus: pl.DataFrame, settings: Settings) -> pl.DataFrame:
    return classify_originators(corpus, settings.originators)


def test_the_patterns_cover_almost_every_document(attribution: pl.DataFrame) -> None:
    figures = originator_figures(attribution)
    total = attribution.height
    assert sum(figures.values()) == total == 19_108  # die Partition deckt alles ab
    assert figures["unbekannt"] / total <= 0.05  # gemessen 1,7 % (327 Dokumente)
    assert figures["Fraktion"] / total >= 0.35  # gemessen 41,1 % (7 859)
    assert figures["Verwaltung"] / total >= 0.45  # gemessen 52,0 % (9 933)
    assert figures["Eingabe"] == 124  # die beiden Eingabe-paperTypes, 73 + 51
    assert 800 <= figures["Person"] <= 950  # gemessen 865


def test_the_sources_are_used_in_the_planned_proportions(attribution: pl.DataFrame) -> None:
    """Der Server liefert keine Urheberfelder, also ist ``oparl`` leer; der Rest verteilt sich auf
    Typ, Titel und Textkopf (Befund vom 2026-10-09, docs/plans/04-parteien.md § 3.1)."""
    found = dict(attribution.group_by(QUELLE).len().iter_rows())
    assert found.get("oparl", 0) == 0
    assert found["paper_type"] >= 13_000  # gemessen 13 432 (Verwaltung, Eingabe und Typ-Suffix)
    assert found["name"] >= 4_000  # gemessen 4 617
    assert found["text"] >= 500  # gemessen 732: Titel ohne Fraktion, Kopf mit
    assert found[""] <= 1_000  # gemessen 327, dieselben wie „unbekannt"


def test_every_party_has_documents_and_cooperations_are_visible(
    attribution: pl.DataFrame, settings: Settings
) -> None:
    per_party = documents_per_party(
        attribution, (*settings.originators.parties, *settings.originators.groups)
    )
    # Gemessen: GRUENE 2307, CDU 2139, SPD 2106, FDP 879, Die_Linke 792, AfD 183, T_FW 452,
    # PARTEI 281, VOLT 14. Jede Partei und Gruppe stellt Dokumente, die AfD am wenigsten; nur das
    # BSW nicht, es sitzt erst seit der Wahl 2025 im Rat (Punkt 103).
    assert per_party.pop("BSW") == 0
    assert all(count > 0 for count in per_party.values())
    assert per_party["GRUENE"] >= per_party["CDU"] >= per_party["AfD"]
    assert 100 <= per_party["AfD"] <= 300
    multiple = attribution.filter(pl.col(PARTEIEN).list.len() >= 2)
    assert 1_000 <= multiple.height <= 1_400  # gemessen 1 168 Kooperationspapiere
    pairs = dict(multiple.group_by(pl.col(PARTEIEN).list.join("+")).len().iter_rows())
    assert pairs["CDU+GRUENE"] >= 700  # gemessen 844: die Kooperation der Periode


def test_every_paper_type_of_the_corpus_is_known_to_the_settings(
    attribution: pl.DataFrame, reference_root: Path, settings: Settings
) -> None:
    """Ein neuer ``paperType`` darf nicht stillschweigend in „unbekannt" verschwinden.

    Jeder Wert ist Verwaltung, Eingabe oder beginnt mit einem Antragspräfix; die Fehlermeldung
    nennt die Werte, damit ein Lauf nach einem Vollabruf sagt, was in die Settings gehört.
    """
    import json

    items = json.loads(
        (reference_root / "interim" / "paper_with_text.json").read_text(encoding="utf-8")
    )
    patterns = Patterns.from_settings(settings.originators)
    unknown = sorted(
        {
            typ
            for item in items
            if (typ := (item.get("paperType") or ""))
            and typ not in patterns.admin_types
            and typ not in patterns.citizen_types
            # Punkt 59: eine Art kann auch nur die Klasse nennen (hier keine, Mönchengladbach alle)
            and typ not in patterns.fraction_types
            and typ not in patterns.person_types
            and not any(typ.lower().startswith(p) for p in patterns.motion_prefixes)
        }
    )
    assert unknown == [], f"paperType-Werte ohne Regel in [originators]: {unknown}"
    # Und: in der Klasse „unbekannt" steckt kein Verwaltungstyp mehr
    types = set(
        attribution.filter(pl.col(ART) == "unbekannt")
        .join(
            pl.DataFrame(
                {
                    "id": [i["id"] for i in items],
                    "paper_type": [i.get("paperType") or "" for i in items],
                }
            ),
            on="id",
        )
        .get_column("paper_type")
        .to_list()
    )
    assert types <= {"Antrag", "Anfrage", "zAnfrage REP"}, types


def test_the_partition_holds_in_all_41_districts_and_the_party_sums_match(
    reference_root: Path, settings: Settings, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """Die Kette auf der Referenz: in jedem der 41 Wahlbezirke summieren die fünf Urheberklassen
    zu ``anzahl_treffer``, und die Treffer je Partei stimmen mit der Messung vom 2026-10-12."""
    from georep.analysis.parties import originators_by_district, party_correlations
    from georep.bootstrap import bootstrap_from_settings
    from georep.pipeline import build_steps, run_pipeline

    root = tmp_path_factory.mktemp("parties_chain")
    layout = Layout(root / "data", root / "cache", reference_root)
    bootstrap_from_settings(layout, settings)
    offline = [s.name for s in build_steps(settings, layout) if not s.network and s.models is None]
    outcomes = run_pipeline(build_steps(settings, layout), settings, offline)
    assert all(o.status == "ausgeführt" for o in outcomes)

    attribution = pl.read_parquet(layout.document_originators)
    results = pl.read_parquet(layout.results)
    by_district = pl.read_parquet(layout.district_originators)
    assert attribution.height == 19_108 and by_district.height == 41
    assert by_district.equals(originators_by_district(results, attribution))
    for row in by_district.iter_rows(named=True):
        assert sum(row[c] for c in KLASSEN_SPALTEN) == row["anzahl_treffer"], row["wahlkreis_id"]
    assert (
        by_district.get_column("anzahl_treffer").sum() == results.get_column("anzahl_treffer").sum()
    )

    table = pl.read_parquet(layout.party_results)
    assert table.height == 41 * len(settings.originators.parties)
    per_party = dict(table.group_by("partei").agg(pl.col("anzahl_treffer").sum()).iter_rows())
    # Gemessen am 2026-10-12: GRUENE 3408, CDU 2913, SPD 2278, FDP 973, Die_Linke 480, AfD 71
    assert per_party["GRUENE"] >= per_party["CDU"] >= per_party["SPD"] >= per_party["FDP"]
    assert per_party["FDP"] >= per_party["Die_Linke"] >= per_party["AfD"]
    assert 50 <= per_party["AfD"] <= 150

    # Wahlbezirk 11 hatte keinen Wahlvorschlag von Die Linke: n = 40 statt 41
    linke = table.filter(pl.col("partei") == "Die_Linke")
    assert linke.filter(~pl.col("angetreten")).get_column("wahlkreis_id").to_list() == [11]
    by_key = {c.key: c for c in party_correlations(table)}
    assert by_key["Die_Linke"].n == 40 and all(c.n in (40, 41) for c in by_key.values())
    # Unter Bonferroni (0,05/6 = 0,008) bleibt nur die FDP; gemessen r = +0,448, p = 0,0033
    significant = [k for k, c in by_key.items() if c.p is not None and c.p < 0.05 / 6]
    assert significant == ["FDP"], {k: (c.r, c.p) for k, c in by_key.items()}


def test_two_runs_write_the_same_party_tables(
    reference_root: Path, settings: Settings, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """Byteidentisch: der Schritt hängt nur von Korpus, Auswertung, Wählern und Settings ab."""
    from georep.bootstrap import bootstrap_from_settings
    from georep.pipeline import build_steps, run_pipeline

    roots = []
    for name in ("a", "b"):
        root = tmp_path_factory.mktemp(f"parties_twice_{name}")
        layout = Layout(root / "data", root / "cache", reference_root)
        bootstrap_from_settings(layout, settings)
        steps = build_steps(settings, layout)
        run_pipeline(steps, settings, [s.name for s in steps if not s.network and s.models is None])
        roots.append(layout)
    for attribute in ("document_originators", "district_originators", "party_results"):
        a, b = (getattr(layout, attribute) for layout in roots)
        assert a.read_bytes() == b.read_bytes(), attribute


def test_the_page_carries_the_section_within_the_budget(
    reference_root: Path, settings: Settings, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """Auf der vollen Referenz: der Abschnitt steht auf der Seite, und sie bleibt unter dem Budget."""
    from georep.bootstrap import bootstrap_from_settings
    from georep.pipeline import build_steps, run_pipeline
    from georep.report.dialog import shown_dialogs
    from georep.report.tables import published

    root = tmp_path_factory.mktemp("parties_site")
    layout = Layout(root / "data", root / "cache", reference_root)
    bootstrap_from_settings(layout, settings)
    steps = build_steps(settings, layout)
    run_pipeline(steps, settings, [s.name for s in steps if not s.network and s.models is None])
    page = layout.site_details.read_text(encoding="utf-8")
    assert '<section id="parteien">' in page
    assert page.count('<path id="pm-') == 41  # die Flächen einmal in <defs>
    assert page.count('<use href="#pm-') == 41 * len(settings.originators.parties)
    # Punkt 46: die Zellen tragen die q-Klasse ihrer Stufe (im Rahmen als Tönung definiert)
    assert sum(page.count(f'class="num q{k}"') for k in range(5)) == 41 * len(
        settings.originators.parties
    )
    # Punkt 50: 0 schaltet die Prüfung ab, darum über den Helfer
    assert within_budget(layout.site_details.stat().st_size, settings.report.page_budget_bytes)
    # Die drei neuen Tabellen stehen als Parquet und CSV zum Download
    names = {p.name for p in layout.site_data.iterdir()}
    for table in ("dokumente_urheber", "wahlbezirke_urheber", "wahlbezirke_parteien"):
        assert {f"{table}.parquet", f"{table}.csv"} <= names
    # Je Tabelle Parquet und CSV, dazu GeoJSON, Schema, Dokumentliste, summary.json (Option 01);
    # Vorhaben 11 und 12: der Kopf ohne CSV, beide nur mit den Settings (gemessen, mit Rohtext);
    # dazu je Dialog-Haken seine Datei (Vorarbeit V2)
    files = {n for t in published(layout, settings) for n in t.download_names(layout)}
    assert files <= names and len(names) == len(files) + 6 + len(shown_dialogs(layout, settings))


# --- Punkt 60: die Urheber der Wahlperiode 2014 bis 2020 ----------------------------------------
#
# Dieselben Muster über eine Periode mit anderer Taxonomie. Die Zahlen sind am 2026-10-14 am Paket
# gemessen und eingefroren; „vorher" heißt: ohne die drei Einträge, die diese Periode gebraucht hat
# (``Verwaltungsvorlage``, ``Bezirksvertretung Eingabe nach 24Go``, der Marker des alten
# Vorlagenkopfs). Der Test rechnet nur, er baut die Kette nicht nach.
PERIOD_PACKAGE = Path(__file__).resolve().parents[2] / "snapshots" / "2014-2020"
PERIOD_ADMIN_TYPE = "Verwaltungsvorlage"
PERIOD_CITIZEN_TYPE = "Bezirksvertretung Eingabe nach 24Go"
# Stand der Texte: pypdf 7.1.0 seit dem 2026-11-16 (docs/decisions.md, Punkt 67). Mit den Texten aus
# 6.20.0 standen hier 7 008 Fraktionsdokumente und 12 418 unbekannte; sechs Köpfe, in denen ein
# Leerzeichen mitten im Wort stand, liest der neue Extraktor als Fraktion. ``PERIOD_AFTER``, die
# Zuordnung mit dem heutigen Profil, ist dieselbe geblieben.
PERIOD_BEFORE = {
    "Verwaltung": 2_285,
    "Fraktion": 7_014,
    "Person": 486,
    "Eingabe": 18,
    "unbekannt": 12_412,  # 55,9 % der 22 215 Dokumente
}
PERIOD_AFTER = {
    # Punkt 62: 47 der 8 337 Verwaltungsvorlagen tragen ihren eigenen Fraktionsbriefkopf und
    # zählen darum als Fraktion; vor der Korrektur standen hier 10 622 und 8 768.
    "Verwaltung": 10_575,  # 2 285 + 8 337 Verwaltungsvorlagen − 47 mit eigenem Briefkopf
    "Fraktion": 8_815,
    "Person": 449,  # 28 waren Verwaltungsvorlagen mit einem Mandatsträger im Titel
    "Eingabe": 20,
    "unbekannt": 2_356,  # 10,6 %
}


def _without_the_old_form(originators: Originators) -> Originators:
    """Dieselben Settings ohne die drei Einträge für die ältere Vorlagenform (Punkt 60)."""
    assert [m for m in originators.letterhead_markers if "rsd" in m]
    assert PERIOD_ADMIN_TYPE in originators.admin_types
    assert PERIOD_CITIZEN_TYPE in originators.citizen_types
    return originators.model_copy(
        update={
            "admin_types": [t for t in originators.admin_types if t != PERIOD_ADMIN_TYPE],
            "citizen_types": [t for t in originators.citizen_types if t != PERIOD_CITIZEN_TYPE],
            "letterhead_markers": [],
        }
    )


@pytest.fixture(scope="module")
def period_corpus(tmp_path_factory: pytest.TempPathFactory) -> pl.DataFrame:
    """Der Korpus des Pakets der Wahlperiode 2014 bis 2020, wie ``bootstrap`` ihn aufbaut."""
    root = tmp_path_factory.mktemp("parties_period")
    layout = Layout(root / "data", root / "cache", PERIOD_PACKAGE)
    layout.ensure_dirs()
    seed_stores_from_native(layout, layout.reference_view())
    found = build_corpus(PaperStore(layout.papers).load().values(), TextStore(layout.texts))
    assert found.height == 22_215
    return found


def test_the_older_document_types_and_form_sheet_name_the_originators(
    period_corpus: pl.DataFrame, settings: Settings
) -> None:
    """„Urheber unbekannt" fällt in der Periode 2014 bis 2020 von 55,9 % auf 10,6 %.

    Zwei Dokumentarten und ein Briefkopf tun das: ``Verwaltungsvorlage`` ist die Art, unter der
    jene Periode jede Vorlage der Verwaltung führte (8 337 Dokumente), und der Vorlagenkopf
    („rsd vorlage x öffentlich nicht öffentlich  cdu-fraktion  der bezirksvertretung 8 …") nennt
    den Urheber zwischen der Formularzeile und dem Gremium.
    """
    before = classify_originators(period_corpus, _without_the_old_form(settings.originators))
    after = classify_originators(period_corpus, settings.originators)
    assert originator_figures(before) == PERIOD_BEFORE
    assert originator_figures(after) == PERIOD_AFTER
    assert PERIOD_BEFORE["unbekannt"] / 22_215 > 0.55
    assert PERIOD_AFTER["unbekannt"] / 22_215 < 0.11
    # Was offen bleibt, ist offen und keine stille Fehlklasse: zwei Antragsarten ohne Fraktion im
    # Titel und 2 122 Vorlagen aus der Politik, deren Kopf das Wort „fraktion" nicht trägt.
    types = dict(
        period_corpus.select("id", "paper_type")
        .join(after.filter(pl.col(ART) == "unbekannt"), on="id")
        .group_by("paper_type")
        .len()
        .iter_rows()
    )
    assert types == {
        "Vorlage aus der Politik": 2_122,
        "Antrag": 135,
        "Anfrage": 96,
        "zAnfrage Piraten": 3,
    }
    # Die Schreibweisen der Parteien reichen für diese Periode: keine neue war nötig, und jede
    # Partei mit Stimmenspalte stellt Dokumente (die AfD saß damals als Einzelmandat).
    per_party = documents_per_party(after, settings.originators.parties)
    assert all(count > 0 for count in per_party.values())
    assert per_party["CDU"] == 3_647 and per_party["AfD"] == 13


def test_an_own_letterhead_beats_the_document_type_but_a_citation_does_not(
    period_corpus: pl.DataFrame, settings: Settings
) -> None:
    """Punkt 62: 47 Anträge liegen unter ``Verwaltungsvorlage`` und tragen ihren Briefkopf.

    Die Dokumentart sagt, wie das System die Vorlage geführt hat, der Briefkopf sagt, wer sie
    geschrieben hat -- und bei diesen 47 widersprechen sich beide. Die Bedingung, unter der der
    Kopf gewinnen darf, ist die zweite Hälfte dieses Tests: die Formularzeile trifft **keine** der
    163 Verwaltungsvorlagen, die einen Fraktionsantrag nur zitieren, keine der beiden Eingaben
    nach § 24 GO NRW und keines der 28 Dokumente mit einem Mandatsträger im Titel.
    """
    marker = settings.originators.letterhead_markers[0]
    head = pl.col("text").str.slice(0, settings.originators.text_head_chars)
    admin = period_corpus.filter(pl.col("paper_type") == PERIOD_ADMIN_TYPE)
    assert admin.height == 8_337
    own = admin.filter(head.str.contains(marker))
    assert own.height == 47

    after = classify_originators(period_corpus, settings.originators)
    mine = own.select("id").join(after, on="id")
    assert set(mine.get_column(ART).to_list()) == {"Fraktion"}
    # 39 der 47 nennen auch ihre Partei: der Kopf steht zwischen Formularzeile und Gremium. Die
    # übrigen acht sagen „interfraktioneller antrag" und nennen keine -- eine Fraktion ohne Partei.
    assert mine.filter(pl.col(PARTEIEN).list.len() > 0).height == 39

    # Die Gegenprobe: ohne den Briefkopf sind es dieselben 8 337 minus 47 Verwaltungsvorlagen,
    # und die Zitate bleiben Verwaltung -- sie tragen die Formularzeile nicht.
    rest = admin.join(own.select("id"), on="id", how="anti").select("id").join(after, on="id")
    assert rest.height == 8_337 - 47
    assert set(rest.get_column(ART).to_list()) == {"Verwaltung"}
    before = classify_originators(period_corpus, _without_the_old_form(settings.originators))
    cited = (
        admin.join(own.select("id"), on="id", how="anti")
        .select("id")
        .join(before, on="id")
        .filter(pl.col(ART) == "Fraktion")
    )
    # 163 mit den Texten aus pypdf 7.1.0; mit denen aus 6.20.0 waren es 161 (Punkt 67)
    assert cited.height == 163  # die Zitate, die vor Punkt 60 als Fraktion galten


def test_the_older_form_leaves_the_other_two_periods_byte_identical(
    corpus: pl.DataFrame, settings: Settings
) -> None:
    """Punkt 60: der Anker des alten Vorlagenkopfs trifft die Hauptperiode kein einziges Mal.

    Das ist die Zusage, mit der das Muster im Stadtprofil stehen darf statt in einem
    Periodenprofil: der Text der Hauptperiode beginnt hinter „betrifft", die Formularzeile liegt
    also davor und ist weggeschnitten. Geprüft wird nicht der Anker, sondern das Ergebnis — die
    Zuordnung aller 19 108 Dokumente ist mit und ohne die drei Einträge dieselbe Tabelle.
    """
    before = classify_originators(corpus, _without_the_old_form(settings.originators))
    after = classify_originators(corpus, settings.originators)
    assert before.equals(after)
    assert not corpus.filter(
        pl.col("text")
        .str.slice(0, settings.originators.text_head_chars)
        .str.contains(r"rsd\s*vorlage\s*x?\s*öffentlich\s*nicht\s*öffentlich")
    ).height
    # Und die beiden Dokumentarten der alten Periode kommen hier nicht vor
    types = set(corpus.get_column("paper_type").unique().to_list())
    assert PERIOD_ADMIN_TYPE not in types and PERIOD_CITIZEN_TYPE not in types


# --- Punkt 59, 63 und 64: die Urheber Mönchengladbachs über ihr Paket --------------------------
#
# Dieselbe Art Golden Master wie PERIOD_BEFORE/PERIOD_AFTER oben, nur für die zweite Stadt: dort
# entscheidet die **Dokumentart** die Klasse, und die Partei steht im Titel oder im Briefkopf. Die
# Zahlen sind am 2026-10-14 gemessen und eingefroren (Review-Befund 6); ändert eine Liste oder ein
# Muster sie, ist das eine Entscheidung.
CITY_PACKAGE = Path(__file__).resolve().parents[2] / "reference" / "moenchengladbach"
CITY_DOCUMENTS = 2_895
CITY_CLASSES = {
    "Verwaltung": 2_278,  # 14 Dokumentarten der Verwaltung und ihrer Betriebe
    "Fraktion": 581,  # „3 - Fraktionsantrag"
    "Person": 36,  # „6.1 - Mitgliederantrag"
    "Eingabe": 0,  # diese Stadt führt keine Eingabe-Dokumentart
    "unbekannt": 0,  # alle 16 Dokumentarten sind zugeordnet
}
CITY_SOURCES = {"paper_type": 2_656, "name": 142, "text": 97}
CITY_PARTIES_NAMED = 239  # von den 581 Fraktionsanträgen
CITY_PER_PARTY = {"CDU": 107, "SPD": 79, "GRUENE": 82, "FDP": 78, "Die_Linke": 34, "AfD": 5}


@pytest.fixture(scope="module")
def city_corpus(tmp_path_factory: pytest.TempPathFactory) -> pl.DataFrame:
    """Der Korpus des Pakets der zweiten Stadt, wie ``bootstrap`` ihn aufbaut."""
    root = tmp_path_factory.mktemp("parties_city")
    layout = Layout(root / "data", root / "cache", CITY_PACKAGE)
    layout.ensure_dirs()
    seed_stores_from_native(layout, layout.reference_view())
    found = build_corpus(PaperStore(layout.papers).load().values(), TextStore(layout.texts))
    assert found.height == CITY_DOCUMENTS
    return found


def test_the_document_type_decides_every_class_of_the_second_city(
    city_corpus: pl.DataFrame,
) -> None:
    """Alle 16 Dokumentarten sind zugeordnet, „Urheber unbekannt" ist 0,0 %.

    Die Partei bleibt die offene Zahl: 239 der 581 Fraktionsanträge nennen eine, 314 der übrigen
    tragen gar keinen Text und 28 einen Briefkopf ohne Namen.
    """
    settings = load_settings(profile="moenchengladbach", cwd=Path("/nonexistent"))
    originators = settings.originators
    found = classify_originators(city_corpus, originators)
    assert originator_figures(found) == CITY_CLASSES
    assert dict(found.group_by(QUELLE).len().iter_rows()) == CITY_SOURCES
    assert documents_per_party(found, originators.parties) == CITY_PER_PARTY

    # Jede Dokumentart des Pakets steht in genau einer der vier Listen
    patterns = Patterns.from_settings(originators)
    types = set(city_corpus.get_column("paper_type").unique().to_list())
    assert len(types) == 16
    assert types <= (
        patterns.admin_types
        | patterns.citizen_types
        | patterns.fraction_types
        | patterns.person_types
    )

    motions = city_corpus.select("id", "text").join(
        found.filter(pl.col(ART) == "Fraktion"), on="id"
    )
    assert motions.height == CITY_CLASSES["Fraktion"]
    named = motions.filter(pl.col(PARTEIEN).list.len() > 0)
    assert named.height == CITY_PARTIES_NAMED
    rest = motions.filter(pl.col(PARTEIEN).list.len() == 0)
    without_text = rest.filter(pl.col("text").str.len_chars() == 0)
    assert (without_text.height, rest.height - without_text.height) == (314, 28)
    # Und umgekehrt: 390 Fraktionsanträge haben keinen Text, 76 davon nennen die Partei im Titel
    no_text = motions.filter(pl.col("text").str.len_chars() == 0)
    assert no_text.height == 390
    assert no_text.filter(pl.col(PARTEIEN).list.len() > 0).height == 76
