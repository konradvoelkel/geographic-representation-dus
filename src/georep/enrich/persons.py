"""Beitrag von Vorhaben 27: Personen und Mandatstyp (Stufe 2 und 3, ohne die Prüfung von H1).

Nach ``docs/plans/27-personen.md``, § 6, § 7 und § 10. Drei offline Schritte hinter 15 und 26:

* ``mandates`` liest die lokalen Listen von OParl (``raw/persons.jsonl``, ``memberships.jsonl``,
  ``meetings.jsonl``; Netzlauf von F6) und schreibt ``processed/mandate.parquet``: wer wann in Rat
  oder Bezirksvertretung sitzt. **Keine Namen.**
* ``signers`` ordnet politischen Dokumenten ihre Unterzeichner zu (Titel, Briefkopf, Unterschrift,
  Namen nur im Speicher) und schreibt ``dokumente_personen.parquet`` (Paare mit Kennung, bleibt
  lokal), ``dokumente_personen_status.parquet`` (``n_personen`` je Dokument) und
  ``unterzeichner_gremien.parquet`` (Zählungen je Gremienart mit der Zellenregel).
* ``mandate_types`` liest nur das Wahlpaket (``snapshots/<stadt>-wahl/``, ``georep pack
  --elections``) und schreibt die Sitze je Partei und Mandatstyp und die Deckung je Sitz
  (``mandatstyp_sitze.parquet``, ``mandatstyp_deckung.parquet``). Das Paket trägt weder Namen noch
  Kennungen; den Abgleich von Namen und Kandidaturen macht ``pack`` lokal (§ 10, Punkt 1).

``mandates`` und ``signers`` brauchen ``council.enabled`` und die lokalen Listen und laufen auf Pages
nicht; ``mandate_types`` läuft überall, wo das Profil ein Wahlpaket nennt. Dazu vier veröffentlichte
Tabellen und ein Abschnitt auf ``akteure.html`` (``report.persons``). Die Regeln stehen in
``analysis.persons``; die Pfade gehören diesem Modul.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path
from typing import NamedTuple

import polars as pl

from georep.analysis.persons import (
    COVERAGE_SCHEMA,
    FAR_FUTURE,
    PERSONS_SCHEMA_VERSION,
    Bodies,
    Member,
    Membership,
    PersonRules,
    assign_documents,
    build_members,
    mandate_rows,
    seat_cells,
    signer_summary,
)
from georep.council import JsonlStore, council_files
from georep.enrich import Contribution
from georep.enrich.identifiers import raw_text_frame
from georep.errors import MissingInputError
from georep.http import Transport
from georep.io import write_parquet
from georep.layout import Layout
from georep.oparl import OparlMeeting, OparlMembership, OparlPerson
from georep.pipeline import Step
from georep.prep.bodies import BodyRules, kind_of_code, organization_key
from georep.report.pages import PageSection
from georep.report.persons import (
    HOST,
    SECTION,
    persons_section_data,
    persons_section_inputs,
    persons_section_links,
)
from georep.report.tables import PublishedTable
from georep.settings import Settings

PACKAGE_DIR = "wahl"  # unter external/: die Kopie des Wahlpakets
PACKAGE_FILES = ("ergebnisse.parquet", "sitze.parquet", "abdeckung.parquet")


class PersonFiles(NamedTuple):
    mandates: Path
    pairs: Path
    status: Path
    summary: Path
    seats: Path
    coverage: Path


def person_files(layout: Layout) -> PersonFiles:
    """Die Pfade des Vorhabens; sie gehören dem Modul, nicht ``Layout`` (Synergie, § 2.1)."""
    return PersonFiles(
        mandates=layout.processed / "mandate.parquet",
        pairs=layout.processed / "dokumente_personen.parquet",
        status=layout.processed / "dokumente_personen_status.parquet",
        summary=layout.processed / "unterzeichner_gremien.parquet",
        seats=layout.processed / "mandatstyp_sitze.parquet",
        coverage=layout.processed / "mandatstyp_deckung.parquet",
    )


def package_files(layout: Layout) -> tuple[Path, ...]:
    """Die Kopie des Wahlpakets unter ``external/wahl/`` (``bootstrap`` schreibt sie)."""
    return tuple(layout.external / PACKAGE_DIR / name for name in PACKAGE_FILES)


def local_enabled(settings: Settings) -> bool:
    """``mandates`` und ``signers``: der Schalter und die lokalen Listen aus F6 (``council.enabled``)."""
    return settings.persons.enabled and settings.council.enabled


def types_enabled(settings: Settings) -> bool:
    """``mandate_types``: der Schalter und ein Wahlpaket für die Wahl dieses Profils."""
    return (
        settings.persons.enabled
        and settings.persons.package is not None
        and settings.persons.election_of() is not None
    )


def persons_digest(settings: Settings) -> str:
    """Kurzer Hash des Blocks ``[persons]``; ``Step.extra`` (der Block steht nicht im Fingerprint)."""
    payload = settings.persons.model_dump(mode="json", exclude={"package"})
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]


def since_of(settings: Settings) -> dt.date:
    """Der erste Tag, ab dem ein Dokument zählt: Beginn der Ratsperiode, sonst der der Periode."""
    return settings.persons.since or settings.period.start


def council_period(settings: Settings) -> tuple[dt.date, dt.date]:
    """Beginn und Ende der Ratsperiode: die der Wahl des Profils, sonst Beginn der Periode bis offen."""
    election = settings.persons.election_of()
    if election is not None:
        return election.begin, election.end
    return since_of(settings), settings.period.end or FAR_FUTURE


def body_organizations(settings: Settings) -> Bodies:
    """Rat, Bezirksvertretungen und Fraktionen als Organisationsschlüssel, aus den Settings."""
    rules = BodyRules.from_settings(settings.bodies)
    council: set[str] = set()
    districts: dict[str, int] = {}
    for key, code in rules.organizations.items():
        kind = kind_of_code(code, rules)
        if kind == "rat":
            council.add(organization_key(key))
        elif code.startswith(rules.district_body) and code[len(rules.district_body) :].isdigit():
            districts[organization_key(key)] = int(code[len(rules.district_body) :])
    fractions = {
        organization_key(org): party.key
        for party in (*settings.originators.parties, *settings.originators.groups)
        for org in party.organizations
    }
    return Bodies(frozenset(council), districts, fractions)


class OparlLists(NamedTuple):
    members: dict[str, Member]
    participants: frozenset[str]


def read_members(
    settings: Settings, layout: Layout, period: tuple[dt.date, dt.date] | None = None
) -> OparlLists:
    """Mandatsträger und Teilnehmer der Ratssitzungen der Ratsperiode aus den lokalen Listen.

    Die Namen verlassen diese Funktion nur in ``Member`` (Speicher). ``period`` ersetzt die
    Ratsperiode des Profils (``pack --elections`` liest mehrere).
    """
    files = council_files(layout)
    for path in (files.persons, files.memberships, files.meetings):
        if not path.is_file():
            raise MissingInputError(f"{path} fehlt; Netzlauf von F6 (docs/runbook-sitzungen.md)")
    bodies = body_organizations(settings)
    rules = PersonRules.from_settings(settings.persons)
    people = JsonlStore(files.persons, OparlPerson).load()
    names = {url: (p.given_name, p.family_name) for url, p in people.items()}
    memberships = [
        Membership(
            m.person, organization_key(m.organization), m.role or "", m.start_date, m.end_date
        )
        for m in JsonlStore(files.memberships, OparlMembership).load().values()
        if m.person and m.organization
    ]
    members = build_members(names, memberships, bodies, rules)
    begin, end = period or council_period(settings)
    participants: set[str] = set()
    for meeting in JsonlStore(files.meetings, OparlMeeting).load().values():
        if (
            meeting.start
            and begin <= meeting.start.date() <= end
            and any(organization_key(o) in bodies.council for o in meeting.organization)
        ):
            participants.update(meeting.participant)
    return OparlLists(members, frozenset(participants))


def person_steps(settings: Settings, layout: Layout, http: Transport) -> list[Step]:
    """Die Schritte ``mandates``, ``signers`` (lokal) und ``mandate_types`` (mit Wahlpaket)."""
    files = person_files(layout)
    council = council_files(layout)
    extra = persons_digest(settings)
    steps: list[Step] = []
    if local_enabled(settings):
        rules = PersonRules.from_settings(settings.persons)

        def mandates() -> str:
            lists = read_members(settings, layout)
            begin, end = council_period(settings)
            frame = mandate_rows(
                lists.members, lists.participants, begin, end, rules.new_member_days
            )
            write_parquet(frame, files.mandates, schema_version=PERSONS_SCHEMA_VERSION)
            seated = frame.filter(pl.col("ratssitz_periode")).get_column("person").n_unique()
            return f"{frame.height} Mandate von {len(lists.members)} Personen, {seated} Ratssitze"

        steps.append(
            Step(
                "mandates",
                (council.persons, council.memberships, council.meetings),
                (files.mandates,),
                mandates,
                PERSONS_SCHEMA_VERSION,
                extra=extra,
            )
        )

        def signers() -> str:
            lists = read_members(settings, layout)
            corpus = pl.read_parquet(layout.corpus, columns=["id", "name", "date", "file_name"])
            bodies = pl.read_parquet(
                layout.papers_bodies, columns=["id", "gremium_art", "stadtbezirk"]
            )
            origin = pl.read_parquet(layout.document_originators, columns=["id", "urheber_art"])
            texts, _ = raw_text_frame(layout.raw_texts)
            docs = (
                corpus.join(bodies, on="id", how="left")
                .join(origin, on="id", how="left")
                .join(
                    texts.select(
                        pl.col("name").alias("file_name"), pl.col("text").alias("rohtext")
                    ),
                    on="file_name",
                    how="left",
                )
                .filter(pl.col("urheber_art").is_in(["Fraktion", "Person"]))
            )
            since = since_of(settings)
            pairs, status = assign_documents(docs, lists.members, rules, since)
            write_parquet(pairs, files.pairs, schema_version=PERSONS_SCHEMA_VERSION)
            write_parquet(status, files.status, schema_version=PERSONS_SCHEMA_VERSION)
            scope = docs.filter(pl.col("date") >= since).select("id", "gremium_art")
            summary = signer_summary(scope, status, pairs, rules.min_cell)
            write_parquet(summary, files.summary, schema_version=PERSONS_SCHEMA_VERSION)
            covered = int((status.get_column("n_personen") > 0).sum())
            return f"{status.height} Dokumente, {covered} mit Person, {pairs.height} Paare"

        steps.append(
            Step(
                "signers",
                (
                    layout.corpus,
                    layout.papers_bodies,
                    layout.document_originators,
                    layout.raw_texts,
                    council.persons,
                    council.memberships,
                ),
                (files.pairs, files.status, files.summary),
                signers,
                PERSONS_SCHEMA_VERSION,
                extra=extra,
            )
        )
    if types_enabled(settings):
        year = settings.persons.election

        def mandate_types() -> str:
            seats = pl.read_parquet(package_files(layout)[1]).filter(pl.col("jahr") == year)
            coverage = pl.read_parquet(package_files(layout)[2]).filter(pl.col("jahr") == year)
            if seats.is_empty() or coverage.height != 1:
                raise MissingInputError(f"das Wahlpaket trägt keine Wahl {year}")
            cells = seat_cells(
                {r["partei"]: (r["sitze"], r["direkt"]) for r in seats.iter_rows(named=True)},
                settings.persons.min_cell,
            )
            table = pl.DataFrame(
                [
                    {"partei": c.party, "sitze": c.seats, "direkt": c.direct, "liste": c.list_}
                    for c in cells
                ],
                schema={
                    "partei": pl.String,
                    "sitze": pl.Int64,
                    "direkt": pl.Int64,
                    "liste": pl.Int64,
                },
            )
            write_parquet(table, files.seats, schema_version=PERSONS_SCHEMA_VERSION)
            write_parquet(
                coverage.select(list(COVERAGE_SCHEMA)),
                files.coverage,
                schema_version=PERSONS_SCHEMA_VERSION,
            )
            row = coverage.row(0, named=True)
            return (
                f"Wahl {year}: Mandatstyp bekannt für {row['bekannt']} von {row['nenner']} Sitzen"
            )

        steps.append(
            Step(
                "mandate_types",
                package_files(layout),
                (files.seats, files.coverage),
                mandate_types,
                PERSONS_SCHEMA_VERSION,
                extra=extra,
            )
        )
    return steps


# --- Stufe 3: Tabellen und der Abschnitt auf akteure.html ---------------------------------------
def _without_person(frame: pl.DataFrame, settings: Settings) -> pl.DataFrame:
    """Die veröffentlichte Sicht von ``mandate``: ohne die Kennung der Person (Plan § 10, Punkt 1)."""
    return frame.drop("person")


TABLES = (
    PublishedTable(
        "mandate",
        lambda layout: person_files(layout).mandates,
        "Mandate in Rat und Bezirksvertretungen mit Zeitraum und Fraktion, ohne Namen und ohne "
        "Kennung der Person",
        {
            "gremium": ("RAT, BV1 bis BV<n> oder BV ohne Nummer", ""),
            "beginn": ("Beginn der Mitgliedschaft; leer: nicht genannt", ""),
            "ende": ("Ende der Mitgliedschaft; leer: offen", ""),
            "fraktion": ("Schlüssel der Fraktion am Beginn aus originators; leer: keine", ""),
            "ratssitz_periode": (
                "die Person hat in der Ratsperiode einen Ratssitz (Teilnahme an einer Ratssitzung "
                "oder Beginn in der Periode)",
                "",
            ),
        },
        optional=True,
        enabled=local_enabled,
        view=_without_person,
    ),
    PublishedTable(
        "n_personen",
        lambda layout: person_files(layout).status,
        "Zahl der Unterzeichner je politischem Dokument der Ratsperiode (Titel, Briefkopf, "
        "Unterschrift), nie ein Paar mit Kennung",
        {
            "id": ("Dokument, die Korpus-ID", ""),
            "n_personen": ("Mandatsträger, die das Verfahren dem Dokument zuordnet", "Personen"),
            "mehrdeutig": ("ein Name trifft zwei Mandatsträger am Datum; keiner zugeordnet", ""),
            "hat_text": ("das Dokument hat einen Rohtext", ""),
        },
        optional=True,
        enabled=local_enabled,
    ),
    PublishedTable(
        "unterzeichner_gremien",
        lambda layout: person_files(layout).summary,
        "Unterzeichner je Gremienart nach der Zellenregel (keine Zahl für weniger als fünf Personen)",
        {
            "gremium_art": ("rat, ausschuss, bezirksvertretung, beirat, unbekannt oder alle", ""),
            "dokumente": ("politische Dokumente der Ratsperiode", "Dokumente"),
            "mit_person": (
                "davon mit mindestens einem Unterzeichner; leer: Zellenregel",
                "Dokumente",
            ),
            "eine": ("davon mit genau einem; leer: Zellenregel", "Dokumente"),
            "zwei": ("davon mit zwei; leer: Zellenregel", "Dokumente"),
            "drei_plus": ("davon mit drei oder mehr; leer: Zellenregel", "Dokumente"),
            "paare_rat": ("Paare Dokument–Unterzeichner, Ratsmitglied; leer: Zellenregel", "Paare"),
            "paare_bv": ("dasselbe, nur Bezirksvertretung; leer: Zellenregel", "Paare"),
            "personen": ("verschiedene Unterzeichner; leer: unter fünf", "Personen"),
        },
        optional=True,
        enabled=local_enabled,
    ),
    PublishedTable(
        "mandatstyp_sitze",
        lambda layout: person_files(layout).seats,
        "Sitze je Partei, direkt gewonnen und über die Liste, aus dem amtlichen Ergebnis der Ratswahl "
        "(Zellenregel: Parteien unter fünf Sitzen zusammengefasst, Zellen von eins bis vier leer)",
        {
            "partei": ("Partei der Wahl; leer: die zusammengefassten kleinen Parteien", ""),
            "sitze": ("Sitze im Rat nach dem Endergebnis", "Sitze"),
            "direkt": ("davon in einem Wahlbezirk gewonnen; leer: Zellenregel", "Sitze"),
            "liste": ("davon über die Reserveliste; leer: Zellenregel", "Sitze"),
        },
        optional=True,
        enabled=types_enabled,
    ),
    PublishedTable(
        "mandatstyp_deckung",
        lambda layout: person_files(layout).coverage,
        "Für wie viele Sitze der Ratsperiode der Mandatstyp bekannt ist (Abgleich der Ratsmitglieder "
        "aus OParl mit den Bewerbern, nur Zählungen)",
        {
            "jahr": ("Jahr der Ratswahl", ""),
            "sitze": ("Sitze der Wahl", "Sitze"),
            "nachruecker": ("Ratsmitglieder, die erst später in den Rat kamen", "Personen"),
            "nenner": ("Sitze plus Nachrücker, mindestens die Zahl der Ratsmitglieder", "Sitze"),
            "ratsmitglieder": ("Ratsmitglieder der Periode, die OParl nennt", "Personen"),
            "direkt": ("davon direkt gewählt", "Personen"),
            "liste": ("davon über die Liste", "Personen"),
            "unbekannt": ("davon ohne sicheren Mandatstyp", "Personen"),
            "bekannt": ("direkt oder Liste", "Personen"),
            "eigener_wahlbezirk": ("davon mit bekanntem eigenem Wahlbezirk", "Personen"),
        },
        optional=True,
        enabled=types_enabled,
    ),
)

SECTIONS = (
    PageSection(
        HOST,
        SECTION,
        20,
        inputs=persons_section_inputs,
        data=persons_section_data,
        links=persons_section_links,
    ),
)

CONTRIBUTION = Contribution("27-personen", steps=person_steps, tables=TABLES, sections=SECTIONS)
