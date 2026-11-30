"""Eigenschaften von Vorhaben 25: kein Text im Paket, keine Programmsätze auf Seite und im Paket, Zählungen.

Bauplan ``docs/plans/25-versprechen.md``, § 17, Punkt 7. Die Programme dürfen nicht ins Repo
(Urheberrecht): die Eigenschaft „kein Absatz erscheint im Paket oder auf der Seite" gilt hier an
erfundenen Texten; die Prüfung an den echten Programmen läuft lokal (``docs/decisions.md``).
"""

from __future__ import annotations

import datetime as dt
import tempfile
from pathlib import Path

import polars as pl
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from georep.enrich.pledges import (
    DOCUMENTS_SCHEMA,
    PLEDGES_SCHEMA,
    check_package,
    field_table,
    has_text,
    party_table,
    words_in_cell,
)
from georep.enrich.pledges import PAGE as PLEDGES_PAGE
from georep.errors import SchemaError
from georep.layout import Layout
from georep.pack import pack_pledges
from georep.report.pages import page_frame, render_page
from georep.report.pledges import build_pledges, page_data, pledges_links, read_check
from georep.settings import POLICY_AREA_CODES, load_settings

SETTINGS = load_settings(cwd=Path("/nonexistent"))
RULES = SETTINGS.pledges
SOURCES = {d.source: d for d in RULES.documents}
# erfundene Wörter aus Buchstaben, die in keiner Vorlage vorkommen
WORD = st.text("qxjzwyv", min_size=6, max_size=10)
SENTENCE = st.lists(WORD, min_size=9, max_size=16).map(" ".join)
WORDS_IN = 8  # so viele Wörter am Stück gelten als ein wörtlicher Auszug (Plan § 17, Punkt 8)


def _windows(text: str) -> list[str]:
    words = text.split()
    return [" ".join(words[i : i + WORDS_IN]) for i in range(len(words) - WORDS_IN + 1)]


@st.composite
def pledge_rows(draw: st.DrawFn) -> list[tuple[str, str, str, int, list[int]]]:
    """Erfundene Zusagen: (Kennung, lokale Dokumentkennung, Feld, Zahl der Absätze, Ränge mit Treffer)."""
    out = []
    for i in range(draw(st.integers(0, 14))):
        source = draw(st.sampled_from(sorted(SOURCES)))
        field = draw(st.sampled_from(POLICY_AREA_CODES))
        ranks = draw(st.lists(st.sampled_from([1, 2, 3]), unique=True, max_size=3))
        out.append((f"{source}-s{i:03d}-01-z1", source, field, 3, sorted(ranks)))
    return out


def _frames(rows: list[tuple[str, str, str, int, list[int]]]) -> tuple[pl.DataFrame, pl.DataFrame]:
    from georep.enrich.pledges import pledge_hash

    body: list[tuple[str, str, str, str, str, int | None, str]] = []
    counts: dict[str, int] = {}
    for zid, source, field, _, ranks in rows:
        doc = SOURCES[source]
        h = pledge_hash(zid)
        counts[doc.key] = counts.get(doc.key, 0) + 1
        if not ranks:
            body.append((h, doc.key, doc.party, field, "", None, ""))
        for r in ranks:
            body.append(
                (h, doc.key, doc.party, field, f"https://example.invalid/vo/{zid}/{r}", r, "ja")
            )
    frame = pl.DataFrame(body, schema=PLEDGES_SCHEMA, orient="row")
    docs = pl.DataFrame(
        [(d.key, d.party, d.kind, d.year, 5, counts.get(d.key, 0)) for d in RULES.documents],
        schema=DOCUMENTS_SCHEMA,
        orient="row",
    )
    return frame, docs


@given(rows=pledge_rows())
@settings(max_examples=60, deadline=None)
def test_zusagen_je_partei_und_feld_summieren_sich_zur_gesamtzahl(
    rows: list[tuple[str, str, str, int, list[int]]],
) -> None:
    frame, docs = check_package(*_frames(rows), RULES)
    parties = party_table(frame, docs, RULES)
    fields = field_table(frame, RULES)
    total = len(rows)
    assert (
        int(parties.get_column("zusagen").sum() or 0)
        == total
        == int(fields.get_column("zusagen").sum())
    )
    assert int(parties.get_column("mit_treffer").sum() or 0) == sum(
        1 for *_, ranks in rows if ranks
    )
    assert int(parties.get_column("paare").sum() or 0) == sum(len(r[4]) for r in rows)


@given(rows=pledge_rows())
@settings(max_examples=60, deadline=None)
def test_die_trefferquote_liegt_zwischen_null_und_eins(
    rows: list[tuple[str, str, str, int, list[int]]],
) -> None:
    frame, docs = check_package(*_frames(rows), RULES)
    for table in (party_table(frame, docs, RULES), field_table(frame, RULES)):
        for row in table.iter_rows(named=True):
            quote = row["quote"]
            assert quote is None or 0.0 <= quote <= 1.0
            if row.get("zusagen") is not None and row["zusagen"] < RULES.min_cell:
                assert quote is None
            if row.get("zusagen"):
                assert row["mit_treffer"] <= row["zusagen"]


@given(
    rows=pledge_rows(),
    word=st.text("abcdefg", min_size=1, max_size=5),
    column=st.sampled_from(["zusage", "dokument", "partei", "vorgang", "stufe"]),
)
@settings(max_examples=60, deadline=None)
def test_keine_paketspalte_traegt_mehr_als_ein_wort_text(
    rows: list[tuple[str, str, str, int, list[int]]], word: str, column: str
) -> None:
    frame, docs = _frames(rows)
    assert not has_text(frame) and not has_text(docs)
    if frame.height:
        spoiled = frame.with_columns(
            pl.when(pl.int_range(pl.len()) == 0)
            .then(pl.col(column) + f" {word} {word}")
            .otherwise(pl.col(column))
            .alias(column)
        )
        assert has_text(spoiled) and words_in_cell(spoiled.get_column(column)[0]) >= 2
        try:
            check_package(spoiled, docs, RULES)
        except SchemaError:
            return
        raise AssertionError("ein Paket mit Text in einer Zelle wurde angenommen")


@given(
    sentences=st.lists(SENTENCE, min_size=3, max_size=6),
    paragraphs=st.lists(SENTENCE, min_size=2, max_size=4),
)
@settings(max_examples=25, deadline=None, suppress_health_check=[HealthCheck.too_slow])
def test_kein_satz_und_kein_absatz_steht_in_paket_oder_seite(
    sentences: list[str], paragraphs: list[str]
) -> None:
    with tempfile.TemporaryDirectory() as raw:
        tmp = Path(raw)
        source = tmp / "messdaten"
        source.mkdir()
        ids = [f"cdu20-s{i:03d}-01-z1" for i in range(len(sentences))]
        pl.DataFrame(
            {
                "zusage_id": ids,
                "dok": ["cdu20"] * len(ids),
                "politikfeld": ["7"] * len(ids),
                "satz": sentences,
            }
        ).write_parquet(source / "zusagen.parquet")
        pl.DataFrame({"dok": ["cdu20"] * len(paragraphs), "text": paragraphs}).write_parquet(
            source / "absaetze.parquet"
        )
        pairs = [(z, r) for z in ids for r in (1, 2, 3)]
        cand = pl.DataFrame(
            {
                "zusage_id": [z for z, _ in pairs],
                "rang": [r for _, r in pairs],
                "vorgang": [f"https://example.invalid/vo/{i}" for i in range(len(pairs))],
                "dok_id": [f"https://example.invalid/dok/{i}" for i in range(len(pairs))],
                "score": [0.1] * len(pairs),
            }
        )
        cand.write_parquet(source / "kandidaten2.parquet")
        cand.select("zusage_id", "dok_id").with_columns(
            pl.Series("umsetzung_ja", [i % 4 == 0 for i in range(len(pairs))])
        ).write_parquet(source / "stufe2_alle.parquet")
        layout = Layout(tmp / "data", tmp / "cache", tmp / "reference", "duesseldorf")
        target = tmp / "paket"
        pack_pledges(layout, SETTINGS, target, source=source, today=dt.date(2026, 11, 30))
        folder = target / "external" / "versprechen"
        package = b"".join(p.read_bytes() for p in sorted(folder.iterdir()))
        frame = pl.read_parquet(folder / "zusagen.parquet")
        docs = pl.read_parquet(folder / "dokumente.parquet")
        model = build_pledges(
            party_table(frame, docs, RULES),
            field_table(frame, RULES),
            SETTINGS,
            read_check(SETTINGS),
        )
        page = render_page(
            page_frame(SETTINGS, now=dt.datetime(2026, 11, 30, tzinfo=dt.UTC), commit=None),
            PLEDGES_PAGE,
            page_data(model, SETTINGS),
            pledges_links(layout, SETTINGS),
        )
        for text in (*sentences, *paragraphs):
            for window in _windows(text):
                assert window.encode() not in package
                assert window not in page
            for word in text.split():
                assert word.encode() not in package
