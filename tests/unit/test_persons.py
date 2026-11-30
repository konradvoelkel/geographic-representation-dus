"""Personen und Mandatstyp (Vorhaben 27): die Regeln der Messung an erfundenen Namen.

Alle Namen sind erfunden (Plan § 6): „Berta Beispiel", „Carl Muster" und so weiter. Kein Test liest
Personendaten von der Platte.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import polars as pl
import pytest

from georep.analysis.persons import (
    Bodies,
    Candidacy,
    Member,
    Membership,
    PersonRules,
    assign,
    assign_documents,
    assign_types,
    build_members,
    coverage,
    first_name,
    has_name_column,
    mandate_rows,
    name_words,
    norm,
    result_table,
    seat_cells,
    signer_summary,
    small_cell,
)
from georep.settings import load_settings

NOWHERE = Path("/nonexistent")
RULES = PersonRules.from_settings(load_settings(cwd=NOWHERE).persons)
DAY = dt.date(2022, 3, 1)
SPAN = (dt.date(2020, 11, 1), dt.date(2025, 10, 31))


def _member(
    person: str, first: str, last: str, boards: tuple[tuple[int, dt.date, dt.date], ...] = ()
) -> Member:
    return Member(person, norm(first), norm(last), council=(SPAN,), boards=boards)


BERTA = _member("p1", "Berta", "Beispiel")
CARL = _member("p2", "Carl", "Muster")
DORA = _member("p3", "Dora", "Probe")
ALL = [BERTA, CARL, DORA]


def _way(text: str, title: str = "Antrag", members: list[Member] = ALL) -> dict[str, str]:
    result = assign(title, text, DAY, None, members, RULES)
    return {f.person: f.way for f in result.findings}


# --- Namen ----------------------------------------------------------------------------------------
def test_norm_und_titel() -> None:
    assert norm("Müller-Groß") == "mullergross"
    assert name_words("Dr. Anna-Lena Dipl.-Ing. Meier") == ["Anna-Lena", "Meier"]
    assert first_name("Prof. Dr. Philipp") == "philipp"  # „Phil" ist kein Titelanfang mehr
    assert first_name("Dr. Drescher") == "drescher"
    assert first_name(None) == ""


# --- Dokument -> Person: je Weg ------------------------------------------------------------------
def test_titel_hinter_einer_rollenbezeichnung() -> None:
    assert _way("", title="Anfrage des Ratsherrn Muster zur Spielplatzsanierung") == {"p2": "titel"}
    assert _way("", title="Antrag von Frau Beispiel (SPD-Fraktion)") == {"p1": "titel"}
    assert _way("", title="Antrag von Muster") == {}  # ohne Rollenbezeichnung kein Titelweg


def test_briefkopf_ohne_den_empfaenger() -> None:
    text = "Berta Beispiel Fraktion X\nAn den Oberbürgermeister Carl Muster\nBetrifft: Straße"
    assert _way(text) == {"p1": "kopf"}  # Carl Muster steht hinter der Anrede „An"


def test_unterschrift_vor_fdr() -> None:
    text = "x " * 250 + "Mit freundlichen Grüßen Berta Beispiel f. d. R. Carl Muster Anlage 1"
    assert _way(text) == {"p1": "unterschrift"}  # Carl Muster steht hinter „f. d. R."


def test_geklebter_text_ohne_leerzeichen() -> None:
    glued = "x " * 250 + "Mit freundlichen Grüßen" + "BertaBeispielundCarlMuster"
    assert set(_way(glued)) == {"p1", "p2"}


def test_gleicher_name_zweier_personen_ist_mehrdeutig() -> None:
    twin = _member("p9", "Berta", "Beispiel")
    text = "x " * 250 + "Mit freundlichen Grüßen Berta Beispiel"
    result = assign("Antrag", text, DAY, None, [BERTA, twin], RULES)
    assert result.findings == () and result.ambiguous


def test_nur_mandatstraeger_am_datum() -> None:
    gone = Member("p4", "erna", "alt", council=((dt.date(2010, 1, 1), dt.date(2015, 1, 1)),))
    text = "x " * 250 + "Mit freundlichen Grüßen Erna Alt"
    assert _way(text, members=[gone]) == {}


def test_der_beleg_ist_eine_spanne_im_text() -> None:
    text = "x " * 250 + "Mit freundlichen Grüßen Berta Beispiel f. d. R."
    (finding,) = assign("Antrag", text, DAY, None, ALL, RULES).findings
    assert finding.start is not None and finding.end is not None
    assert text[finding.start : finding.end] == "Berta Beispiel"


# --- Tabellen ohne Namen --------------------------------------------------------------------------
def _docs() -> pl.DataFrame:
    text = "x " * 250 + "Mit freundlichen Grüßen Berta Beispiel"
    return pl.DataFrame(
        {
            "id": ["d2", "d1", "d0"],
            "name": ["Antrag", "Anfrage des Ratsherrn Muster", "Antrag"],
            "date": [DAY, DAY, dt.date(2019, 1, 1)],
            "rohtext": [text, None, text],
            "gremium_art": ["rat", "ausschuss", "rat"],
            "stadtbezirk": [None, None, None],
        }
    )


def test_assign_documents_sortiert_und_ohne_namen() -> None:
    members = {m.person: m for m in ALL}
    pairs, status = assign_documents(_docs(), members, RULES, dt.date(2020, 11, 1))
    assert status["id"].to_list() == ["d1", "d2"]  # d0 liegt vor dem Beginn der Ratsperiode
    assert pairs.rows() == [
        ("d1", "p2", "titel", None, None, "rat"),
        ("d2", "p1", "unterschrift", pairs["start"][1], pairs["ende"][1], "rat"),
    ]
    for frame in (pairs, status):
        assert not has_name_column(frame, ["Berta", "Beispiel", "Carl", "Muster"])


def test_mandate_rows_tragen_keinen_namen() -> None:
    frame = mandate_rows({m.person: m for m in ALL}, frozenset({"p1"}), *SPAN, 60)
    assert frame.columns == ["person", "gremium", "beginn", "ende", "fraktion", "ratssitz_periode"]
    assert frame["ratssitz_periode"].to_list() == [
        True,
        True,
        True,
    ]  # alle beginnen vor dem Stichtag
    assert not has_name_column(frame.drop("person"), ["Berta", "Beispiel", "Probe"])


def test_build_members_rollen_und_fraktion() -> None:
    bodies = Bodies(frozenset({"gr/6"}), {"gr/32": 1}, {"gr/44": "CDU"})
    names = {"u1": ("Berta", "Beispiel"), "u2": ("Carl", "Muster"), "u3": ("Dora", "Probe")}
    d = dt.date
    memberships = [
        Membership("u1", "gr/6", "Mitglied", d(2020, 11, 1), None),
        Membership("u1", "gr/44", "Fraktionsmitglied", d(2020, 11, 1), None),
        Membership("u2", "gr/32", "Mitglied", d(2020, 11, 1), None),
        Membership("u2", "gr/6", "beratendes Ratsmitglied", d(2020, 11, 1), None),  # zählt nicht
        Membership("u3", "gr/44", "Fraktion Mitarbeiter/in", d(2020, 11, 1), None),  # Stab
        Membership("u9", "gr/6", "Mitglied", d(2020, 11, 1), None),  # unbekannte Person
    ]
    members = build_members(names, memberships, bodies, RULES)
    assert sorted(members) == ["u1", "u2"]
    assert members["u1"].fraction_on(dt.date(2022, 1, 1)) == "CDU"
    assert members["u2"].boards[0][0] == 1 and not members["u2"].council


# --- Zellenregel ----------------------------------------------------------------------------------
def test_small_cell() -> None:
    assert small_cell(7, 5, 5) == 7
    assert small_cell(7, 4, 5) is None
    assert small_cell(0, 0, 5) == 0  # eine Null nennt niemanden


def test_seat_cells_fasst_zusammen_und_verdeckt_die_gegenzelle() -> None:
    cells = seat_cells({"A": (30, 30), "B": (22, 10), "C": (16, 1), "D": (4, 0), "E": (3, 0)}, 5)
    by = {c.party: c for c in cells}
    assert (by["A"].direct, by["A"].list_) == (30, 0)  # Null bleibt sichtbar
    assert (by["B"].direct, by["B"].list_) == (10, 12)
    assert (by["C"].seats, by["C"].direct, by["C"].list_) == (16, None, None)  # eine Zelle = 1
    assert (by[""].seats, by[""].direct) == (7, 0)  # D und E zusammen


def test_signer_summary_zellenregel() -> None:
    docs = pl.DataFrame({"id": ["a", "b", "c"], "gremium_art": ["rat", "rat", "ausschuss"]})
    status = pl.DataFrame(
        {
            "id": ["a", "b", "c"],
            "n_personen": [1, 2, 1],
            "mehrdeutig": [False] * 3,
            "hat_text": [True] * 3,
        }
    )
    pairs = pl.DataFrame(
        {
            "id": ["a", "b", "b", "c"],
            "person": ["p1", "p1", "p2", "p3"],
            "weg": ["kopf"] * 4,
            "start": [1] * 4,
            "ende": [2] * 4,
            "rolle": ["rat"] * 4,
        }
    )
    summary = signer_summary(docs, status, pairs, 5)
    row = {r["gremium_art"]: r for r in summary.iter_rows(named=True)}
    assert row["rat"]["dokumente"] == 2 and row["rat"]["mit_person"] is None  # zwei Personen < 5
    assert row["alle"]["dokumente"] == 3 and row["alle"]["personen"] is None  # drei Personen < 5


# --- Mandatstyp -----------------------------------------------------------------------------------
def _cand(district: int, party: str, first: str, last: str, won: bool) -> Candidacy:
    return Candidacy(
        2020, district, party, norm(first), norm(last), 100, 40.0, won, 5.0 if won else -5.0
    )


def test_assign_types() -> None:
    candidacies = [
        _cand(1, "X", "Berta", "Beispiel", True),
        _cand(1, "Y", "Carl", "Muster", False),
        _cand(2, "X", "Fritz", "Offen", True),  # ein Gewinner ohne Ratsmitglied
    ]
    erwin = _member("p5", "Fritzi", "Offenbach")  # ähnlich wie der offene Gewinner: unbekannt
    types = assign_types([BERTA, CARL, DORA, erwin], candidacies, *SPAN, 60)
    assert (types["p1"].kind, types["p1"].district) == ("direkt", 1)
    assert (types["p2"].kind, types["p2"].district) == ("liste", 1)
    assert (types["p3"].kind, types["p3"].district) == ("liste", None)  # ohne Kandidatur
    assert types["p5"].kind == "unbekannt"
    cover = coverage(2020, 5, types)
    assert (cover["bekannt"], cover["unbekannt"], cover["eigener_wahlbezirk"]) == (3, 1, 2)
    assert cover["nenner"] == 5


def test_das_ergebnis_je_wahlbezirk_hat_keine_namensspalte() -> None:
    candidacies = [_cand(1, "X", "Berta", "Beispiel", True), _cand(1, "Y", "Carl", "Muster", False)]
    frame = result_table(candidacies)
    assert frame.columns == [
        "jahr",
        "wahlbezirk",
        "partei",
        "stimmen",
        "anteil",
        "gewonnen",
        "vorsprung",
    ]
    assert not has_name_column(frame, ["Berta", "Beispiel", "Carl", "Muster"])
    with pytest.raises(ValueError, match="zweimal"):
        result_table([*candidacies, _cand(1, "X", "Dora", "Probe", False)])


def test_der_name_eines_einzelbewerbers_im_parteifeld_kommt_nicht_ins_paket() -> None:
    from georep.prep.elections import SINGLE, parse_district

    def row(label: str, votes: str, share: str) -> dict[str, object]:
        return {"label": {"labelKurz": label}, "zahl": votes, "prozent": share}

    data = {
        "seitentitel": "Ratswahl - KWB 3",
        "Komponente": {
            "gewaehlte_kandidaten": {"items": [{"label": "Berta Beispiel (X)"}]},
            "tabelle": {
                "zeilen": [
                    row("Berta Beispiel, X", "1.200", "60,0 %"),
                    row("Mai Muster, Mai Muster: Solidarität statt Ausbeutung", "300", "15,0 %"),
                    row("Dr. Carl Probe, Y", "500", "25,0 %"),
                ]
            },
        },
    }
    found = parse_district(2025, data, "test")
    assert {c.party for c in found} == {"X", "Y", SINGLE}
    assert [c.district for c in found] == [3, 3, 3]
    assert [c.won for c in found] == [True, False, False]
    assert not has_name_column(result_table(found), ["Mai", "Muster"])
