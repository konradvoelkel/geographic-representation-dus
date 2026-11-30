"""Eigenschaften von Vorhaben 27: keine Spalte trägt einen Namen, die Zellenregel, Invarianz.

Plan ``docs/plans/27-personen.md``, § 6 und § 10, Punkt 2.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import polars as pl
from hypothesis import given, settings
from hypothesis import strategies as st

from georep.analysis.persons import (
    Member,
    PersonRules,
    assign,
    assign_documents,
    has_name_column,
    norm,
    seat_cells,
    signer_summary,
    small_cell,
)
from georep.settings import load_settings

RULES = PersonRules.from_settings(load_settings(cwd=Path("/nonexistent")).persons)
DAY = dt.date(2022, 3, 1)
SPAN = (dt.date(2020, 11, 1), dt.date(2025, 10, 31))
# erfundene, nicht ganz kurze Namen aus Buchstaben, die kein Textbaustein der Regeln sind
FIRST = st.text("bcdfghklmnprstvz", min_size=5, max_size=8)
LAST = st.text("bcdfghklmnprstvz", min_size=6, max_size=9)
NAMES = st.lists(st.tuples(FIRST, LAST), min_size=1, max_size=5, unique=True)


def _members(names: list[tuple[str, str]]) -> list[Member]:
    return [Member(f"p{i}", norm(f), norm(la), council=(SPAN,)) for i, (f, la) in enumerate(names)]


@given(names=NAMES, noise=st.text("xyw ", max_size=30))
@settings(max_examples=60)
def test_keine_ausgabespalte_traegt_einen_namen(names: list[tuple[str, str]], noise: str) -> None:
    members = _members(names)
    text = f"{noise} " * 30 + "Mit freundlichen Grüßen " + f"{names[0][0]} {names[0][1]}"
    docs = pl.DataFrame(
        {
            "id": ["d"],
            "name": [f"Antrag von Frau {names[0][1]}"],
            "date": [DAY],
            "rohtext": [text],
            "gremium_art": ["rat"],
            "stadtbezirk": [None],
        },
        schema_overrides={"stadtbezirk": pl.Int64},
    )
    pairs, status = assign_documents(docs, {m.person: m for m in members}, RULES, SPAN[0])
    flat = [n for pair in names for n in pair]
    assert pairs.height >= 1
    for frame in (pairs.drop("person"), status):
        assert not has_name_column(frame, flat)


@given(names=NAMES, seed=st.integers(0, 2**32))
@settings(max_examples=60)
def test_die_zuordnung_haengt_nicht_an_der_reihenfolge(
    names: list[tuple[str, str]], seed: int
) -> None:
    import random

    members = _members(names)
    shuffled = members.copy()
    random.Random(seed).shuffle(shuffled)
    first, last = names[-1]
    text = "x " * 250 + f"Mit freundlichen Grüßen {first} {last}"
    a = assign("Antrag", text, DAY, None, members, RULES)
    b = assign("Antrag", text, DAY, None, shuffled, RULES)
    assert a == b


@given(names=NAMES)
@settings(max_examples=60)
def test_ein_empfaenger_hinter_der_anrede_wird_nie_zugeordnet(names: list[tuple[str, str]]) -> None:
    members = _members(names)
    first, last = names[0]
    text = f"Absender X Y\nAn den Oberbürgermeister {first} {last}\nBetrifft: Straße"
    assert assign("Antrag", text, DAY, None, members, RULES).findings == ()


@given(
    seats=st.dictionaries(
        st.text("ABCDEFG", min_size=1, max_size=2),
        st.integers(0, 40).flatmap(lambda total: st.tuples(st.just(total), st.integers(0, total))),
        max_size=8,
    ),
    minimum=st.integers(2, 8),
)
def test_seat_cells_zeigt_nie_eine_kleine_zelle(
    seats: dict[str, tuple[int, int]], minimum: int
) -> None:
    for cell in seat_cells(seats, minimum):
        shown = [v for v in (cell.seats, cell.direct, cell.list_) if v is not None]
        assert all(v == 0 or v >= minimum for v in shown)
        assert (cell.direct is None) == (cell.list_ is None)  # nie eine Zelle allein
        if cell.direct is not None and cell.list_ is not None and cell.seats is not None:
            assert cell.direct + cell.list_ == cell.seats


@given(count=st.integers(0, 100), persons=st.integers(0, 100), minimum=st.integers(2, 8))
def test_small_cell(count: int, persons: int, minimum: int) -> None:
    shown = small_cell(count, persons, minimum)
    assert shown is None or shown == count
    assert (shown is not None) == (persons == 0 or persons >= minimum)


@given(
    persons=st.lists(st.integers(0, 12), min_size=1, max_size=20),
    minimum=st.integers(2, 8),
)
def test_signer_summary_zellenregel(persons: list[int], minimum: int) -> None:
    """In jeder Zeile ist jede Zahl, die an Personen hängt, leer oder trägt mindestens ``minimum``."""
    ids = [f"d{i}" for i in range(len(persons))]
    docs = pl.DataFrame({"id": ids, "gremium_art": ["rat"] * len(ids)})
    status = pl.DataFrame(
        {
            "id": ids,
            "n_personen": [1 if n else 0 for n in persons],
            "mehrdeutig": [False] * len(ids),
            "hat_text": [True] * len(ids),
        }
    )
    pairs = pl.DataFrame(
        {
            "id": [i for i, n in zip(ids, persons, strict=True) if n],
            "person": [f"p{n}" for n in persons if n],
            "weg": ["kopf"] * sum(1 for n in persons if n),
            "start": [1] * sum(1 for n in persons if n),
            "ende": [2] * sum(1 for n in persons if n),
            "rolle": ["rat"] * sum(1 for n in persons if n),
        },
        schema={
            "id": pl.String,
            "person": pl.String,
            "weg": pl.String,
            "start": pl.Int64,
            "ende": pl.Int64,
            "rolle": pl.String,
        },
    )
    for row in signer_summary(docs, status, pairs, minimum).iter_rows(named=True):
        if row["personen"] is not None:
            assert row["personen"] == 0 or row["personen"] >= minimum
        else:
            assert row["mit_person"] is None and row["paare_rat"] is None
