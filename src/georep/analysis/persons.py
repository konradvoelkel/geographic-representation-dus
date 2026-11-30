"""Personen und Mandatstyp (Vorhaben 27): die Regeln der Messung, rein und ohne Dateizugriff.

Nach ``docs/plans/27-personen.md`` (§ 2 bis § 4, § 6 und § 10). Vier Teile:

1. **Mandatsträger** aus den Listen von OParl (``build_members``): wer in Rat oder Bezirksvertretung
   sitzt, mit Zeiträumen und Fraktion. Die Namen stehen nur im Speicher (``Member``); keine
   Funktion dieses Moduls schreibt einen Namen in einen Frame, der eine Datei wird.
2. **Dokument → Person** (``assign``, ``assign_documents``): Titel, Briefkopf und Unterschrift,
   jeder Name nur aus der geschlossenen Liste der Mandatsträger am Datum, nie aus freiem Text.
   Die Regel ist die der Messung (``docs/plans/27-personen-messung.py``, ``zuordnen``), mit einer
   Ausnahme: Titel („Dr.", „Prof.") fallen als **Wörter** weg, nicht als Wortanfang. Die Regel der
   Messung schnitt „Dr" auch aus „Drescher" und „Phil" aus „Philipp", auf beiden Seiten gleich;
   hier steht der Wortvergleich auf beiden Seiten, also bleibt jeder Treffer der Messung ein
   Treffer, und Namen mit solchem Anfang kommen hinzu.
3. **Mandatstyp** (``assign_types``): die Kandidatur eines Ratsmitglieds im Ergebnis der Wahl
   (direkt gewonnen, über die Liste, unbekannt) und die Deckung je Sitz (``coverage``).
4. **Zellenregel** (``small_cell``, ``seat_cells``, ``signer_summary``): keine Zahl für eine Zelle
   mit weniger als ``min_cell`` Personen. Sie gilt hier, in der Berechnung, nicht erst in der Vorlage.
   Eine Null nennt keine Person und bleibt sichtbar; eine Zelle von eins bis vier fällt weg, und
   mit ihr die Gegenzelle (sonst ergäbe die Summe die fehlende Zahl).
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import NamedTuple

import deal
import polars as pl

from georep.settings import Persons

PERSONS_SCHEMA_VERSION = 1  # alle Dateien dieses Moduls; ein Schritt nennt sie aus dieser Konstante
FAR_PAST = date(1900, 1, 1)
FAR_FUTURE = date(2100, 1, 1)

# Rollen eines Gremiums in ``mandate.parquet`` (kein Name, nur die Art)
COUNCIL, DISTRICT, DISTRICT_ANY = "RAT", "BV", "BV0"
WAYS = ("titel", "kopf", "unterschrift")
TYPES = ("direkt", "liste", "unbekannt")

# Wörter, die als Titel zählen und nie Teil eines Namens sind (die Regel der Messung, als Wörter)
TITLE_WORDS = frozenset({"dr", "prof", "dipl", "med", "rer", "nat", "phil", "jur", "ing"})
WORD = re.compile(r"[A-Za-zÄÖÜäöüß]+")


# --- 0. Namen vergleichen ----------------------------------------------------------------------
def norm(text: str) -> str:
    """Kleinschreibung, ß als ss, Akzente weg, nur ASCII-Buchstaben (für Namensvergleiche)."""
    text = unicodedata.normalize("NFKD", text.lower().replace("ß", "ss"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z]", "", text)


def name_words(text: str) -> list[str]:
    """Die Teile eines Namens, durch Leerraum getrennt, ohne Titel („Dr.", „Dipl.-Ing.").

    Ein Bindestrich gehört zum Teil (``Anna-Lena``); ein Teil, der nur aus Titelwörtern besteht, fällt
    weg. Die Teile sind noch nicht normiert.
    """
    out = []
    for part in text.split():
        words = WORD.findall(part)
        if words and all(norm(w) in TITLE_WORDS for w in words):
            continue
        out.append(part)
    return out


def first_name(given: str | None) -> str:
    """Der normierte erste Vorname ohne Titel; Bindestriche fallen beim Normieren weg."""
    words = name_words(given or "")
    return norm(words[0]) if words else ""


# --- 1. Mandatsträger --------------------------------------------------------------------------
class Membership(NamedTuple):
    """Eine Mitgliedschaft aus OParl, auf das Nötige gekürzt."""

    person: str
    organization: (
        str  # Schlüssel der Organisation, etwa ``gr/6`` (``prep.bodies.organization_key``)
    )
    role: str
    start: date | None
    end: date | None


@dataclass(frozen=True)
class PersonRules:
    """Die Regeln aus ``[persons]``, einmal kompiliert; ``from_settings`` ist die einzige Brücke."""

    member_role: re.Pattern[str]
    council_role: re.Pattern[str]
    district_role: re.Pattern[str]
    staff_role: re.Pattern[str]
    title_roles: re.Pattern[str]
    greeting: re.Pattern[str]
    greeting_end: re.Pattern[str]
    head_end: re.Pattern[str]
    window: int
    tolerance: timedelta
    new_member_days: int
    min_cell: int
    fraction_merge: Mapping[str, str]

    @classmethod
    def from_settings(cls, persons: Persons) -> PersonRules:
        return cls(
            member_role=re.compile(persons.member_role),
            council_role=re.compile(persons.council_role),
            district_role=re.compile(persons.district_role),
            staff_role=re.compile(persons.staff_role),
            title_roles=re.compile(persons.title_roles),
            greeting=re.compile(persons.greeting),
            greeting_end=re.compile(persons.greeting_end),
            head_end=re.compile(persons.head_end),
            window=persons.window,
            tolerance=timedelta(days=persons.tolerance_days),
            new_member_days=persons.new_member_days,
            min_cell=persons.min_cell,
            fraction_merge=dict(persons.fraction_merge),
        )


@dataclass(frozen=True)
class Bodies:
    """Welche Organisationen Rat und Bezirksvertretungen sind und welche Fraktionen.

    Alle Schlüssel sind ``organization_key``: ``council`` die Organisationen des Rates, ``districts``
    Organisation → Nummer der Bezirksvertretung, ``fractions`` Organisation → Schlüssel der Fraktion.
    """

    council: frozenset[str]
    districts: Mapping[str, int]
    fractions: Mapping[str, str]


@dataclass(frozen=True)
class Member:
    """Ein Mandatsträger: Kennung, Name (nur Speicher), Zeiträume im Rat und in Bezirksvertretungen.

    ``boards`` trägt je Zeitraum die Nummer der Bezirksvertretung, 0 für eine Rolle, die an keiner
    Nummer hängt (eine Fraktion der Bezirksvertretung). ``fractions`` ist nach Beginn absteigend
    sortiert: die jüngste Mitgliedschaft gilt bei Überlappung.
    """

    person: str
    first: str
    last: str
    council: tuple[tuple[date, date], ...] = ()
    boards: tuple[tuple[int, date, date], ...] = ()
    fractions: tuple[tuple[date, date, str], ...] = ()

    def in_council(self, day: date, tolerance: timedelta = timedelta(0)) -> bool:
        return any(s - tolerance <= day <= e + tolerance for s, e in self.council)

    def active(self, day: date, district: int | None, tolerance: timedelta) -> bool:
        """Mandatsträger am Datum (mit Toleranz): im Rat oder in der genannten Bezirksvertretung."""
        if self.in_council(day, tolerance):
            return True
        return any(
            (district is None or number in (district, 0)) and s - tolerance <= day <= e + tolerance
            for number, s, e in self.boards
        )

    def fraction_on(self, day: date) -> str | None:
        return next((key for s, e, key in self.fractions if s <= day <= e), None)


def _span(m: Membership) -> tuple[date, date]:
    return (m.start or FAR_PAST, m.end or FAR_FUTURE)


def build_members(
    names: Mapping[str, tuple[str | None, str | None]],
    memberships: Iterable[Membership],
    bodies: Bodies,
    rules: PersonRules,
) -> dict[str, Member]:
    """Die Mandatsträger: wer im Rat sitzt (Rolle Mitglied oder Ratsmitglied) oder in einer Bezirks-
    vertretung, nicht die Mitarbeiter der Fraktionen und der Verwaltung.

    ``names`` ist Kennung → (Vorname, Familienname). Eine Mitgliedschaft einer unbekannten Person
    zählt nicht. Die Fraktion einer Person ist die Mitgliedschaft in einer Fraktionsorganisation
    ohne Stabsrolle, zusammengeführt nach ``rules.fraction_merge``.
    """
    ordered = sorted(
        (m for m in memberships if m.person in names and m.organization),
        key=lambda m: (m.person, m.organization, m.start or FAR_PAST, m.end or FAR_FUTURE, m.role),
    )
    council: dict[str, list[tuple[date, date]]] = defaultdict(list)
    boards: dict[str, list[tuple[int, date, date]]] = defaultdict(list)
    fractions: list[Membership] = []
    for m in ordered:
        if m.organization in bodies.fractions and not rules.staff_role.search(m.role):
            fractions.append(m)
        in_council = (
            m.organization in bodies.council and bool(rules.member_role.search(m.role))
        ) or bool(rules.council_role.search(m.role))
        number = bodies.districts.get(m.organization)
        in_board = (number is not None and bool(rules.member_role.search(m.role))) or bool(
            rules.district_role.search(m.role)
        )
        if not (in_council or in_board):
            continue
        start, end = _span(m)
        if in_council:
            council[m.person].append((start, end))
        if in_board:
            boards[m.person].append((number or 0, start, end))
    members: dict[str, Member] = {}
    for person in sorted(set(council) | set(boards)):
        given, family = names[person]
        own = sorted(
            (
                (
                    *_span(m),
                    rules.fraction_merge.get(
                        bodies.fractions[m.organization], bodies.fractions[m.organization]
                    ),
                )
                for m in fractions
                if m.person == person
            ),
            key=lambda t: (t[0], t[1], t[2]),
            reverse=True,
        )
        members[person] = Member(
            person=person,
            first=first_name(given),
            last=norm(family or ""),
            council=tuple(council.get(person, ())),
            boards=tuple(boards.get(person, ())),
            fractions=tuple(own),
        )
    return members


def council_seat(
    member: Member, participants: frozenset[str], begin: date, end: date, new_member_days: int
) -> bool:
    """Ratssitz in der Periode: eine Ratsmitgliedschaft überlappt sie, und die Person nahm an einer
    Ratssitzung der Periode teil oder ihre Mitgliedschaft beginnt in ihr (oder kurz davor).

    Ohne die Teilnahme zählten Mitglieder des alten Rates mit, deren Mitgliedschaft kein Ende trägt
    (``endDate`` ist zu 7 % gefüllt).
    """
    starts = [s for s, e in member.council if s <= end and e >= begin]
    return bool(starts) and (
        member.person in participants or max(starts) >= begin - timedelta(days=new_member_days)
    )


MANDATE_SCHEMA: dict[str, pl.DataType] = {
    "person": pl.String(),
    "gremium": pl.String(),
    "beginn": pl.Date(),
    "ende": pl.Date(),
    "fraktion": pl.String(),
    "ratssitz_periode": pl.Boolean(),
}
NAME_COLUMN_HINTS = ("name", "vorname", "nachname", "given", "family")


def mandate_rows(
    members: Mapping[str, Member],
    participants: frozenset[str],
    begin: date,
    end: date,
    new_member_days: int,
) -> pl.DataFrame:
    """Eine Zeile je Mandat (Person, Gremium): ``mandate.parquet``, **ohne Namen**.

    ``gremium`` ist ``RAT``, ``BV1`` bis ``BV<n>`` oder ``BV`` ohne Nummer. ``beginn`` und ``ende``
    sind das Datum der Mitgliedschaft (offen: leer), ``fraktion`` der Schlüssel am Beginn des
    Mandats, ``ratssitz_periode`` die Regel von ``council_seat`` für die Person (bei jeder Zeile).
    """
    rows: list[dict[str, object]] = []
    for person in sorted(members):
        member = members[person]
        seat = council_seat(member, participants, begin, end, new_member_days)
        spans = [(COUNCIL, s, e) for s, e in member.council] + [
            (f"{DISTRICT}{n}" if n else DISTRICT, s, e) for n, s, e in member.boards
        ]
        for body, s, e in spans:
            rows.append(
                {
                    "person": person,
                    "gremium": body,
                    "beginn": None if s == FAR_PAST else s,
                    "ende": None if e == FAR_FUTURE else e,
                    "fraktion": member.fraction_on(
                        s if s != FAR_PAST else (e if e != FAR_FUTURE else begin)
                    ),
                    "ratssitz_periode": seat,
                }
            )
    frame = pl.DataFrame(rows, schema=MANDATE_SCHEMA)
    return frame.sort("person", "gremium", "beginn", "ende", nulls_last=False, maintain_order=True)


# --- 2. Dokument -> Person ---------------------------------------------------------------------
class Token(NamedTuple):
    word: str  # normiert
    start: int  # Zeichenposition im Text
    end: int


def tokens(text: str, offset: int = 0) -> list[Token]:
    """Die Wörter eines Textes ohne Titel, mit Positionen (``offset`` verschiebt sie)."""
    found = (
        Token(norm(m.group()), m.start() + offset, m.end() + offset) for m in WORD.finditer(text)
    )
    return [t for t in found if t.word and t.word not in TITLE_WORDS]


def name_span(toks: Sequence[Token], first: str, last: str) -> tuple[int, int] | None:
    """Vorname, bis zu zwei weitere Wörter, dann der Nachname (auch über bis zu drei Wörter).

    Gibt die Spanne (Anfang des Vornamens, Ende des Nachnamens) im Text oder ``None``.
    """
    for i, token in enumerate(toks):
        if token.word != first:
            continue
        for j in range(i + 1, min(i + 4, len(toks))):
            for n in range(1, 4):
                if "".join(t.word for t in toks[j : j + n]) == last:
                    return (token.start, toks[min(j + n, len(toks)) - 1].end)
    return None


def has_last_name(toks: Sequence[Token], last: str) -> bool:
    return any(
        "".join(t.word for t in toks[j : j + n]) == last
        for j in range(len(toks))
        for n in range(1, 4)
    )


class Finding(NamedTuple):
    person: str
    way: str  # eines aus WAYS; je Person der erste Weg
    start: (
        int | None
    )  # Spanne des Belegs im Rohtext; ohne Spanne beim Titel (er steht nicht im Text)
    end: int | None


@dataclass(frozen=True)
class Assignment:
    findings: tuple[Finding, ...]  # nach Kennung sortiert, eine je Person
    ambiguous: bool  # zwei Mandatsträger mit demselben Namen am Datum: nicht zugeordnet


def _head(text: str, rules: PersonRules) -> str:
    """Der Briefkopf bis zur Anrede (der Empfänger fällt heraus), höchstens ``window`` Zeichen."""
    found = rules.head_end.search(text, 0, rules.window)
    return text[: found.start() if found else rules.window]


def _signature(text: str, rules: PersonRules) -> tuple[str, int]:
    """Die Unterschrift: nach dem ersten Gruß hinter dem Kopf, vor „f. d. R."; und ihr Anfang."""
    found = rules.greeting.search(text, 80)
    if found is None:
        return "", 0
    region = text[found.end() : found.end() + rules.window]
    end = rules.greeting_end.search(region)
    return (region[: end.start()] if end else region), found.end()


def assign(
    title: str,
    text: str,
    day: date,
    district: int | None,
    members: Sequence[Member],
    rules: PersonRules,
) -> Assignment:
    """Die Regel: Name im Titel hinter einer Rollenbezeichnung, voller Name im Absender des
    Briefkopfs (vor der Anrede an Vorsitz oder Bezirksbürgermeister) oder in der Unterschrift (nach
    dem ersten Gruß, vor „f. d. R."). Jeder Name stammt aus ``members``, nie aus dem Text."""
    active = [m for m in members if m.active(day, None, rules.tolerance) and m.first and m.last]
    found: dict[str, Finding] = {}
    in_body = [m for m in active if district is None or m.active(day, district, rules.tolerance)]
    ambiguous = False
    for match in rules.title_roles.finditer(title):
        words = [t.word for t in tokens(match.group(1))]
        wrapped = [Token(w, 0, 0) for w in words[:3]]
        named = [m for m in in_body if has_last_name(wrapped, m.last)]
        if len(named) > 1:
            named = [m for m in named if m.first.split("-")[0] in words] or named
        if len(named) == 1:
            found.setdefault(named[0].person, Finding(named[0].person, "titel", None, None))
        elif len(named) > 1:
            ambiguous = True
    signature, signature_at = _signature(text, rules)
    for way, region, offset in (
        ("kopf", _head(text, rules), 0),
        ("unterschrift", signature, signature_at),
    ):
        if not region.strip():
            continue
        toks = tokens(region, offset)
        glued = region.count(" ") * 15 < len(region)  # pypdf ohne Leerzeichen
        flat = "".join(t.word for t in toks)
        lead = len(region) - len(region.lstrip())
        whole = (offset + lead, offset + len(region.rstrip()))
        hits: list[tuple[Member, tuple[int, int]]] = []
        for m in active:
            first = m.first.split("-")[0]
            span = name_span(toks, first, m.last)
            if span is None and glued and (first + m.last) in flat:
                span = whole
            if span is not None:
                hits.append((m, span))
        names = Counter((m.first.split("-")[0], m.last) for m, _ in hits)
        for m, span in hits:
            if names[(m.first.split("-")[0], m.last)] > 1:
                ambiguous = True
                continue
            found.setdefault(m.person, Finding(m.person, way, span[0], span[1]))
    return Assignment(tuple(found[p] for p in sorted(found)), ambiguous)


PAIR_SCHEMA: dict[str, pl.DataType] = {
    "id": pl.String(),
    "person": pl.String(),
    "weg": pl.String(),
    "start": pl.Int64(),
    "ende": pl.Int64(),
    "rolle": pl.String(),
}
STATUS_SCHEMA: dict[str, pl.DataType] = {
    "id": pl.String(),
    "n_personen": pl.Int64(),
    "mehrdeutig": pl.Boolean(),
    "hat_text": pl.Boolean(),
}


def _unique_sorted(frame: pl.DataFrame, *columns: str) -> bool:
    keys = frame.select(columns).rows()
    return keys == sorted(set(keys))


def _pairs_ok(result: tuple[pl.DataFrame, pl.DataFrame]) -> bool:
    pairs, status = result
    return (
        list(pairs.schema.items()) == list(PAIR_SCHEMA.items())
        and list(status.schema.items()) == list(STATUS_SCHEMA.items())
        and _unique_sorted(pairs, "id", "person")
        and _unique_sorted(status, "id")
        and set(pairs["id"].to_list()) <= set(status["id"].to_list())
    )


@deal.post(
    _pairs_ok,
    message="Paare und Status im Schema, sortiert, eindeutig; jedes Paar hat einen Status",
)
def assign_documents(
    docs: pl.DataFrame,
    members: Mapping[str, Member],
    rules: PersonRules,
    since: date,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Paare (Dokument, Person) und der Status je Dokument.

    ``docs`` trägt ``id``, ``name`` (Titel), ``date``, ``rohtext``, ``gremium_art`` und
    ``stadtbezirk``; gezählt wird, was seit ``since`` (Beginn der Ratsperiode) datiert ist.
    ``rolle`` eines Paares ist ``rat``, wenn die Person am Datum im Rat sitzt (mit Toleranz), sonst
    ``bv``. Ein Dokument ohne Datum fällt weg. Die Spanne eines Titels ist leer.
    """
    candidates = sorted(members.values(), key=lambda m: m.person)
    pairs: list[dict[str, object]] = []
    status: list[dict[str, object]] = []
    for row in docs.sort("id").iter_rows(named=True):
        day = row["date"]
        if day is None or day < since:
            continue
        district = row["stadtbezirk"] if row["gremium_art"] == "bezirksvertretung" else None
        text = row["rohtext"] or ""
        result = assign(row["name"] or "", text, day, district, candidates, rules)
        status.append(
            {
                "id": row["id"],
                "n_personen": len(result.findings),
                "mehrdeutig": result.ambiguous,
                "hat_text": bool(text),
            }
        )
        for finding in result.findings:
            member = members[finding.person]
            pairs.append(
                {
                    "id": row["id"],
                    "person": finding.person,
                    "weg": finding.way,
                    "start": finding.start,
                    "ende": finding.end,
                    "rolle": "rat" if member.in_council(day, rules.tolerance) else "bv",
                }
            )
    return (
        pl.DataFrame(pairs, schema=PAIR_SCHEMA).sort("id", "person"),
        pl.DataFrame(status, schema=STATUS_SCHEMA).sort("id"),
    )


# --- 3. Zellenregel und Zählungen --------------------------------------------------------------
@deal.post(lambda result: result is None or result >= 0)
def small_cell(count: int, persons: int, minimum: int) -> int | None:
    """``count``, wenn die Zelle genug Personen trägt; sonst ``None``.

    ``persons`` sind die verschiedenen Personen hinter der Zelle. Eine Zelle ohne Person
    (``persons == 0``) bleibt sichtbar: eine Null nennt niemanden.
    """
    return count if persons == 0 or persons >= minimum else None


GROUPS = ("rat", "ausschuss", "bezirksvertretung", "beirat", "unbekannt")
SUMMARY_SCHEMA: dict[str, pl.DataType] = {
    "gremium_art": pl.String(),
    "dokumente": pl.Int64(),
    "mit_person": pl.Int64(),
    "eine": pl.Int64(),
    "zwei": pl.Int64(),
    "drei_plus": pl.Int64(),
    "paare_rat": pl.Int64(),
    "paare_bv": pl.Int64(),
    "personen": pl.Int64(),
}
ALL = "alle"


def _summary_row(
    kind: str, docs: pl.DataFrame, pairs: pl.DataFrame, minimum: int
) -> dict[str, object]:
    n = docs.get_column("n_personen")
    by_role = {r: pairs.filter(pl.col("rolle") == r) for r in ("rat", "bv")}
    persons = pairs.get_column("person").n_unique()
    roles_ok = all(
        by_role[r].get_column("person").n_unique() >= minimum or by_role[r].is_empty()
        for r in by_role
    )
    row: dict[str, object] = {
        "gremium_art": kind,
        "dokumente": docs.height,
        "mit_person": int((n > 0).sum()),
        "eine": int((n == 1).sum()),
        "zwei": int((n == 2).sum()),
        "drei_plus": int((n >= 3).sum()),
        "paare_rat": by_role["rat"].height if roles_ok else None,
        "paare_bv": by_role["bv"].height if roles_ok else None,
        "personen": persons,
    }
    if 0 < persons < minimum:  # Zellenregel: alles, was an den Personen hängt, fällt weg
        for key in ("mit_person", "eine", "zwei", "drei_plus", "paare_rat", "paare_bv", "personen"):
            row[key] = None
    return row


def signer_summary(
    docs: pl.DataFrame, status: pl.DataFrame, pairs: pl.DataFrame, minimum: int
) -> pl.DataFrame:
    """Die Zählung je Gremienart: Dokumente, mit Person, mit einer, zwei, drei und mehr Personen,
    Paare von Ratsmitgliedern und Bezirksvertretern (``unterzeichner_gremien.parquet``).

    ``docs`` ist ``id`` und ``gremium_art`` der politischen Dokumente der Periode, ``status`` und
    ``pairs`` kommen aus ``assign_documents``. Die letzte Zeile ``alle`` fasst zusammen. Trägt eine
    Zelle weniger als ``minimum`` verschiedene Personen (aber mindestens eine), sind alle Zahlen,
    die an Personen hängen, leer; bleibt eine der beiden Rollen unter ``minimum``, sind beide leer.
    """
    joined = docs.select("id", "gremium_art").join(status, on="id", how="inner")
    with_kind = pairs.join(docs.select("id", "gremium_art"), on="id", how="inner")
    rows = [
        _summary_row(
            kind,
            joined.filter(pl.col("gremium_art") == kind),
            with_kind.filter(pl.col("gremium_art") == kind),
            minimum,
        )
        for kind in GROUPS
        if joined.filter(pl.col("gremium_art") == kind).height
    ]
    rows.append(_summary_row(ALL, joined, with_kind, minimum))
    return pl.DataFrame(rows, schema=SUMMARY_SCHEMA)


class SeatCell(NamedTuple):
    party: str  # leer: die zusammengefassten kleinen Parteien
    seats: int | None
    direct: int | None
    list_: int | None


def seat_cells(
    seats: Mapping[str, tuple[int, int]], minimum: int, pooled: str = ""
) -> list[SeatCell]:
    """Sitze je Partei und Mandatstyp aus dem amtlichen Ergebnis, nach der Zellenregel.

    ``seats`` ist Partei → (Sitze, davon direkt gewonnen). Eine Partei mit weniger als ``minimum``
    Sitzen steht nicht einzeln, sondern in der Zeile ``pooled`` (Schlüssel leer). Ist eine der beiden
    Zellen direkt oder Liste eine Zahl von eins bis ``minimum - 1``, fehlen beide (die Summe nennte
    sonst die fehlende); die Zeile behält ihre Sitze. Die Folge: nach Sitzen absteigend, dann Name,
    die zusammengefassten zuletzt.
    """
    own = {p: v for p, v in seats.items() if v[0] >= minimum}
    rest = [v for p, v in seats.items() if p not in own]
    rows = [(p, *own[p]) for p in sorted(own, key=lambda p: (-own[p][0], p))]
    if rest:
        rows.append((pooled, sum(v[0] for v in rest), sum(v[1] for v in rest)))
    cells: list[SeatCell] = []
    for party, total, direct in rows:
        listed = total - direct
        hidden = any(0 < n < minimum for n in (direct, listed))
        seats_cell = total if total >= minimum else None
        cells.append(
            SeatCell(
                party,
                seats_cell,
                None if hidden or seats_cell is None else direct,
                None if hidden or seats_cell is None else listed,
            )
        )
    return cells


# --- 4. Mandatstyp je Ratsmitglied -------------------------------------------------------------
@dataclass(frozen=True)
class Candidacy:
    """Eine Kandidatur im Wahlbezirk; die Namen stehen nur im Speicher und nie im Paket."""

    year: int
    district: int  # Wahlbezirk
    party: str
    first: str  # erstes Wort des Vornamens, normiert
    last: str  # normiert
    votes: int
    share: float  # Prozent
    won: bool
    lead: float  # Punkte vor dem Zweiten (Gewinner) oder Rückstand auf den Ersten (negativ)


@dataclass(frozen=True)
class MemberType:
    person: str
    kind: str  # eines aus TYPES
    district: int | None  # der gewonnene Wahlbezirk oder der, in dem die Person kandidiert hat
    party: str | None
    source: str  # name | nachname | ohne_kandidatur | mehrdeutig
    successor: bool  # Ratssitz erst nach dem Beginn der Periode (Nachrücker)


def assign_types(
    seated: Sequence[Member],
    candidacies: Sequence[Candidacy],
    begin: date,
    end: date,
    new_days: int,
) -> dict[str, MemberType]:
    """Ordnet jedem Ratsmitglied der Periode seine Kandidatur zu: Vor- und Nachname, sonst der
    Nachname mit gleichem Anfangsbuchstaben des Vornamens. Gewonnen heißt direkt, verloren Liste mit
    eigenem Wahlbezirk. Ohne Kandidatur: Liste ohne eigenen Wahlbezirk, **außer** ein nicht
    zugeordneter Gewinner könnte dieselbe Person sein (derselbe Vorname oder ein Nachname mit
    denselben vier Anfangsbuchstaben): dann unbekannt."""
    full: dict[tuple[str, str], list[Candidacy]] = defaultdict(list)
    family: dict[str, list[Candidacy]] = defaultdict(list)
    for c in candidacies:
        full[(c.first, c.last)].append(c)
        family[c.last].append(c)
    hits: dict[str, tuple[Candidacy | None, str]] = {}
    for m in sorted(seated, key=lambda x: x.person):
        short = m.first.split("-")[0] if m.first else ""
        found = full.get((m.first, m.last), []) or full.get((short, m.last), [])
        if len(found) == 1:
            hits[m.person] = (found[0], "name")
        elif len(found) > 1:
            hits[m.person] = (None, "mehrdeutig")
        else:
            same = [c for c in family.get(m.last, []) if c.first[:1] == m.first[:1]]
            hits[m.person] = (same[0], "nachname") if len(same) == 1 else (None, "ohne_kandidatur")
    taken = {(c.district, c.party) for c, _ in hits.values() if c is not None}
    open_winners = [c for c in candidacies if c.won and (c.district, c.party) not in taken]
    out: dict[str, MemberType] = {}
    for m in seated:
        chosen, source = hits[m.person]
        starts = [s for s, e in m.council if s <= end and e >= begin]
        successor = bool(starts) and (min(starts) - begin).days > new_days
        if chosen is not None:
            out[m.person] = MemberType(
                m.person,
                "direkt" if chosen.won else "liste",
                chosen.district,
                chosen.party,
                source,
                successor,
            )
            continue
        suspect = any(w.last[:4] == m.last[:4] or w.first == m.first for w in open_winners)
        kind = "unbekannt" if (suspect or source == "mehrdeutig") else "liste"
        out[m.person] = MemberType(m.person, kind, None, None, source, successor)
    return out


COVERAGE_SCHEMA: dict[str, pl.DataType] = {
    "jahr": pl.Int64(),
    "sitze": pl.Int64(),
    "nachruecker": pl.Int64(),
    "nenner": pl.Int64(),
    "ratsmitglieder": pl.Int64(),
    "direkt": pl.Int64(),
    "liste": pl.Int64(),
    "unbekannt": pl.Int64(),
    "bekannt": pl.Int64(),
    "eigener_wahlbezirk": pl.Int64(),
}


def coverage(year: int, seats: int, types: Mapping[str, MemberType]) -> dict[str, int]:
    """Die Deckung je Sitz (§ 3.2): Nenner sind die Sitze der Wahl plus die Nachrücker, die OParl
    kennt, mindestens die Zahl der Ratsmitglieder; bekannt heißt direkt oder Liste.

    Nur Zahlen: das Wahlpaket trägt davon nichts, was an einer Person hängt.
    """
    kinds = Counter(t.kind for t in types.values())
    successors = sum(1 for t in types.values() if t.successor)
    known = kinds["direkt"] + kinds["liste"]
    own_district = sum(1 for t in types.values() if t.kind in ("direkt", "liste") and t.district)
    return {
        "jahr": year,
        "sitze": seats,
        "nachruecker": successors,
        "nenner": max(seats + successors, len(types)),
        "ratsmitglieder": len(types),
        "direkt": kinds["direkt"],
        "liste": kinds["liste"],
        "unbekannt": kinds["unbekannt"],
        "bekannt": known,
        "eigener_wahlbezirk": own_district,
    }


# --- 5. Das Wahlpaket --------------------------------------------------------------------------
RESULT_SCHEMA: dict[str, pl.DataType] = {
    "jahr": pl.Int64(),
    "wahlbezirk": pl.Int64(),
    "partei": pl.String(),
    "stimmen": pl.Int64(),
    "anteil": pl.Float64(),
    "gewonnen": pl.Boolean(),
    "vorsprung": pl.Float64(),
}
SEATS_SCHEMA: dict[str, pl.DataType] = {
    "jahr": pl.Int64(),
    "partei": pl.String(),
    "sitze": pl.Int64(),
    "direkt": pl.Int64(),
}


def result_table(candidacies: Iterable[Candidacy]) -> pl.DataFrame:
    """Stimmen je Wahlbezirk und Partei, **ohne Namen und ohne Kennung** (Paket § 10, Punkt 1).

    Zwei Bewerber derselben Partei im selben Wahlbezirk gibt es nicht; die Schlüssel (Jahr,
    Wahlbezirk, Partei) sind eindeutig, sonst ``ValueError``.
    """
    rows = [
        {
            "jahr": c.year,
            "wahlbezirk": c.district,
            "partei": c.party,
            "stimmen": c.votes,
            "anteil": c.share,
            "gewonnen": c.won,
            "vorsprung": c.lead,
        }
        for c in candidacies
    ]
    frame = pl.DataFrame(rows, schema=RESULT_SCHEMA).sort("jahr", "wahlbezirk", "partei")
    if frame.select(pl.struct("jahr", "wahlbezirk", "partei").is_duplicated().any()).item():
        raise ValueError("Stimmen je Wahlbezirk: eine Partei steht zweimal in einem Wahlbezirk")
    return frame


def seats_table(
    year: int, seats: Mapping[str, int], candidacies: Iterable[Candidacy]
) -> pl.DataFrame:
    """Sitze je Partei aus dem amtlichen Ergebnis, dazu die direkt gewonnenen (Zählung der Gewinner)."""
    direct = Counter(c.party for c in candidacies if c.won)
    parties = sorted(set(seats) | set(direct), key=lambda p: (-seats.get(p, 0), p))
    rows = [
        {"jahr": year, "partei": p, "sitze": seats.get(p, 0), "direkt": direct.get(p, 0)}
        for p in parties
    ]
    return pl.DataFrame(rows, schema=SEATS_SCHEMA)


def has_name_column(frame: pl.DataFrame, names: Iterable[str]) -> bool:
    """Ob eine Spalte den Namen einer Person trägt: ein Spaltenname mit ``name``, oder ein Wert, der
    einer der ``names`` (normiert) ist. Die Nachbedingung „keine Spalte enthält einen Namen"."""
    wanted = {norm(n) for n in names if norm(n)}
    for column in frame.columns:
        if any(hint in column.lower() for hint in NAME_COLUMN_HINTS):
            return True
        if frame.schema[column] == pl.String:
            values = {norm(v) for v in frame.get_column(column).drop_nulls().unique().to_list()}
            if values & wanted:
                return True
    return False
