"""Schrittregister: jeder Schritt kennt Eingaben, Ausgaben und seine Schema-Version.

Ein Stamp neben der ersten Ausgabe hält fest, womit sie entstand: Hashes der Eingaben,
Fingerprint der Settings, Code-Version, Schema-Version. Stimmt alles, ist der Schritt aktuell
und wird übersprungen; ``force`` erzwingt, ``dry_run`` plant nur. Jeder Lauf nennt, was er getan
hat und warum (docs/architecture.md, „Pipeline" und „Sicherheit").
"""

from __future__ import annotations

import datetime as dt
import json
import time
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import polars as pl

from georep import __version__
from georep.analysis.bodies import documents_by_body, hits_by_body
from georep.analysis.bodies import summary as bodies_summary
from georep.analysis.cosponsors import CosponsorRules, unite_parties
from georep.analysis.hits import DISTRICT, hits_by_district, join_voters
from georep.analysis.ols import model_frame, model_terms, models_table
from georep.analysis.parties import (
    classify_originators,
    originator_figures,
    originators_by_district,
    party_hits,
    read_organizations,
)
from georep.analysis.periods import compare_periods, delta_regression
from georep.analysis.scaling import district_metrics
from georep.analysis.scaling import summary as metrics_summary
from georep.analysis.timeline import WITH_TEXT, district_months, monthly_series
from georep.council import (
    COUNCIL_SCHEMA_VERSION,
    council_digest,
    council_files,
    run_consultations,
    run_meetings,
    run_persons,
)
from georep.crosswalk import (
    COVERAGE,
    SHARE,
    SOURCE,
    TARGET,
    area_shares,
    assign_by_point,
    district_weights,
    transfer_counts,
)
from georep.errors import GeorepError, MissingInputError, ModelError, SchemaError
from georep.geo import (
    Area,
    PrecinctIndex,
    read_area_names,
    read_areas,
    read_canonical_precincts,
    read_precincts,
)
from georep.http import DeferredTransport, Transport
from georep.io import digest, write_bytes, write_json, write_parquet
from georep.layout import Layout
from georep.ml.base import ModelStamp
from georep.prep.bodies import (
    BODIES_SCHEMA_VERSION,
    CONSULTATION,
    BodyRules,
    classify_papers,
    merge_consultations,
)
from georep.prep.bodies import summary as papers_bodies_summary
from georep.prep.context import (
    CONTEXT_SCHEMA_VERSION,
    MISSING_SUFFIX,
    aggregate_context,
    district_variables,
    named_weights,
    precinct_table,
    read_context_table,
)
from georep.prep.extract import extract_missing
from georep.prep.papers import CORPUS_SCHEMA_VERSION, build_corpus, documents_with_text
from georep.prep.pois import (
    clean_pois,
    drop_city_facilities,
    pois_by_district,
    read_pois_json,
)
from georep.prep.precincts import canonical_precincts, district_names_from_csv, read_source
from georep.prep.raw_texts import extract_raw_missing
from georep.prep.streetpoints import (
    GEBREF_CRS,
    STREET_POINTS_SCHEMA_VERSION,
    described,
    fresh,
    label_points,
    normalize_street,
    read_house_points,
    street_point_files,
    street_points,
    street_points_digest,
    to_crs,
)
from georep.prep.streets import directory_agreement, read_streets_json, streets_by_district
from georep.prep.voters import (
    ELIGIBLE_TOTAL,
    PRECINCT,
    SOURCE_DISTRICT,
    VOTERS,
    aggregate_voters,
    check_postal_total,
    count_columns,
    district_results,
    district_units,
    precinct_counts,
    read_results_csv,
    spread_postal,
    with_shares,
)
from georep.records import PaperRecord
from georep.report.build import (
    COLUMNS_NAME,
    MAP_NAME,
    SCHEMA_NAME,
    build_site,
    current_commit,
    report_fingerprint,
)
from georep.report.dialog import contributed_dialog_files
from georep.report.geometry import district_shapes
from georep.report.pages import Page, build_page, page_inputs, pages_for, sections_for
from georep.report.places import places_check_files
from georep.report.tables import contributed_check_files, contributed_table_files

# Punkt 45: nur die zwei Zahlen, nicht die Modelle -- ``analysis.topics`` und
# ``analysis.committees`` bringen sklearn mit und werden erst im Schritt importiert.
from georep.schema import (
    ASSIGNMENT_SCHEMA_VERSION,
    TOPICS_SCHEMA_VERSION,
    stop_words_digest,
)
from georep.search.dictionary import all_terms, build_dictionary
from georep.search.index import build_index
from georep.settings import Settings, archive_name
from georep.sources import cached_session
from georep.sources.oparl import (
    fetch_organizations,
    fetch_papers,
    read_progress,
    write_progress,
)
from georep.sources.opendata import fetch_csv, fetch_districts_file, fetch_geojson, fetch_zip
from georep.sources.overpass import fetch_streets_per_precinct
from georep.sources.pdfs import PdfStore
from georep.sources.wiki import fetch_geosearch_pois, fetch_sparql_pois, sparql_query
from georep.stores import RAW_TEXT_SCHEMA_VERSION, PaperStore, RawTextStore, TextStore, UpsertReport

Status = Literal["ausgeführt", "übersprungen", "geplant", "fehlgeschlagen"]
# Option 04, Punkt 46: drei Spalten relativ zum Mittel aller Parteien; 3: parteien ist die
# Vereinigung aus Dokumentart, Titel und Briefkopf (docs/todo.md, Punkt 9; Punkt 103)
PARTIES_SCHEMA = 3
METRICS_SCHEMA = 1  # Punkt 46: Schema-Version von wahlbezirke_kennzahlen.parquet


def _class_shares(figures: dict[str, int], total: int) -> list[tuple[str, float]]:
    """Die Urheberklassen mit Anteil, stärkste zuerst; leere Klassen bleiben draußen."""
    found = [(art, count / total) for art, count in figures.items() if count and total]
    return sorted(found, key=lambda pair: pair[1], reverse=True)


@dataclass(frozen=True)
class Step:
    name: str
    inputs: tuple[Path, ...]
    outputs: tuple[Path, ...]
    run: Callable[[], str]
    schema_version: int = 1
    network: bool = False
    # Punkt 53: ein Zusatz, der nur diesen Schritt betrifft, als kurzer Hash. Der
    # Settings-Fingerprint ist global und lässt ``[report]`` aus, weil der Block nur die Anzeige
    # betrifft -- für die Parquet-Dateien ist das richtig, für ``index.html`` nicht. Und keine
    # Datei des Pakets steht im Stamp: eine geänderte Vorlage machte ihn nicht ungültig. Der
    # Schritt ``report`` füllt das Feld (``report.build.report_fingerprint``); für jeden anderen
    # bleibt es leer, und ein alter Stamp ohne das Feld bleibt damit gültig.
    extra: str = ""
    # Fundament F5: ein Schritt mit lokalem Modell läuft nur mit ``--models``, wie ein Netzschritt
    # nur mit ``--online``; ohne Schalter kommt sein Ergebnis aus einem Paket. Der Wert ist das
    # Modell im Schritt (``georep.ml.base.ModelUse``): seine Kennung (Name, Digest, Prompt-Version,
    # Optionen) wird erst gefragt, wenn der Schritt laufen darf, denn den Digest kennt nur der
    # Server. Sie steht lesbar im Stamp samt den offenen Eingaben des Laufs; eine andere Kennung
    # oder ein Teillauf macht den Schritt veraltet.
    models: ModelStamp | None = None
    # Fundament F1, Review M1: Eingaben, die fehlen dürfen. Ihr Hash steht im Stamp wie der jeder
    # Eingabe, eine fehlende als ``MISSING``; taucht sie auf oder verschwindet sie, ist der Stamp
    # veraltet. Eine Bedingung beim Bauen des Registers (``if path.exists()``) ginge nicht: legt ein
    # früherer Schritt die Datei im selben Lauf an, fehlte sie im Stamp, und der zweite Lauf
    # rechnete den Schritt noch einmal.
    optional: tuple[Path, ...] = ()

    @property
    def stamp_path(self) -> Path:
        first = self.outputs[0]
        return first.with_name(first.name + ".stamp.json")


@dataclass(frozen=True)
class Outcome:
    step: str
    status: Status
    reason: str
    seconds: float = 0.0

    def line(self) -> str:
        took = f" ({self.seconds:.1f} s)" if self.status == "ausgeführt" else ""
        return f"{self.step:<12} {self.status:<13} {self.reason}{took}"


class UnknownStepError(GeorepError):
    """Ein angeforderter Schrittname existiert nicht."""


MISSING = "fehlt"  # der Eintrag einer fehlenden optionalen Eingabe im Stamp


def input_key(step: Step, path: Path) -> str:
    """Der Schlüssel einer Eingabe im Stamp: ihr Dateiname, bei zwei gleichnamigen der Pfad.

    Vorhaben 14 (2026-11-24): die Pakete zweier Nachbarperioden heißen beide ``papers.jsonl``,
    und ``compare`` liest zweimal ``wahlbezirke_auswertung.parquet``. Unter einem Schlüssel stand
    nur der Hash der letzten, und eine Änderung an der ersten blieb unbemerkt. Ein eindeutiger
    Name behält seinen Schlüssel, damit jeder andere Stamp gültig bleibt.
    """
    names = [p.name for p in (*step.inputs, *step.optional)]
    return path.name if names.count(path.name) == 1 else str(path)


def input_digests(step: Step) -> dict[str, str]:
    required = {input_key(step, p): digest(p) for p in step.inputs}
    return required | {
        input_key(step, p): digest(p) if p.exists() else MISSING for p in step.optional
    }


def expected_stamp(step: Step, settings: Settings) -> dict[str, object]:
    return {
        "step": step.name,
        "schema_version": step.schema_version,
        "settings": settings.fingerprint(),
        "extra": step.extra,
        "code": __version__,
        "inputs": input_digests(step),
        "outputs": [p.name for p in step.outputs],
    } | ({"models": step.models.stamp()} if step.models is not None else {})


def freshness(step: Step, settings: Settings) -> tuple[bool, str]:
    """(aktuell?, Grund). Prüft Ausgaben, Stamp, Eingaben, dann den Inhalt des Stamps."""
    missing_out = [p.name for p in step.outputs if not p.exists()]
    if missing_out:
        return False, f"Ausgabe fehlt: {', '.join(missing_out)}"
    # Fundament F6, Review 2026-11-23: ein Netzschritt mit offenem Fortschritt neben seiner
    # ersten Ausgabe (``raw/<schritt>.progress.json``, so halten es ``papers`` und die Listen von
    # F6) ist mitten in einem Abruf und nicht aktuell, auch wenn sein Stamp passt.
    pending = step.outputs[0].with_name(f"{step.name}.progress.json")
    if step.network and pending.exists():
        return False, f"Abruf unvollständig: {pending.name}"
    if not step.stamp_path.exists():
        return False, "kein Stamp"
    missing_in = [p.name for p in step.inputs if not p.exists()]
    if missing_in:
        return False, f"Eingabe fehlt: {', '.join(missing_in)}"
    try:
        stamped = json.loads(step.stamp_path.read_text(encoding="utf-8"))
    except ValueError:
        return False, "Stamp unlesbar"
    reason = stamp_mismatch(stamped, step, settings)
    if reason is not None:
        return False, reason
    # F5: ein Modellschritt mit abgewiesenen Eingaben ist aktuell, sagt aber, wie viele es sind.
    found = stamped.get("models")
    rejected = found.get("rejected") if isinstance(found, dict) else 0
    return True, f"aktuell, {rejected} Eingaben abgewiesen" if rejected else "aktuell"


def stamp_mismatch(stamped: dict[str, object], step: Step, settings: Settings) -> str | None:
    """Der erste Grund, aus dem ein gelesener Stamp nicht mehr zu Schritt und Settings passt."""
    if stamped.get("schema_version") != step.schema_version:
        return "Schema geändert"
    if stamped.get("settings") != settings.fingerprint():
        return "Settings geändert"
    # Punkt 53: ``get`` mit Vorgabe, nicht ohne -- ein Stamp von vor diesem Feld ist für jeden
    # Schritt ohne Zusatz weiter gültig, und nur der Schritt ``report`` läuft einmal neu.
    if stamped.get("extra", "") != step.extra:
        # Der Text deckt beide Zusätze: die Vorlagen und Anzeigewerte der Seite (``report``) und
        # die Stoppwortliste des Pakets (``topics``). „Vorlagen oder Anzeige" allein beschrieb die
        # zweite nicht (2026-10-13).
        # Fundament F6: bei einem Netzschritt ist der Zusatz der Hash seiner Abrufregeln
        return (
            "Regeln des Abrufs geändert" if step.network else "Paketdateien oder Anzeige geändert"
        )
    # F5: nur ein Schritt mit Modell hat den Schlüssel; jeder andere Stamp bleibt gültig. Ein
    # Teillauf (``limit``) ist nicht aktuell, auch wenn Modell und Prompt gleich blieben.
    if step.models is not None:
        found = stamped.get("models")
        recorded = found if isinstance(found, dict) else {}
        identity = step.models.identity()
        if {key: recorded.get(key) for key in identity} != identity:
            return "Modell oder Prompt geändert"
        if recorded.get("open"):
            failed = f", davon {recorded['failed']} gescheitert" if recorded.get("failed") else ""
            return f"offen: {recorded['open']} Eingaben{failed}"
        if recorded.get("rejected") and settings.ml.retry_rejected:
            return f"{recorded['rejected']} abgewiesene Eingaben erneut versuchen"
    if stamped.get("code") != __version__:
        return f"Code-Version {stamped.get('code')} -> {__version__}"
    stamped_inputs = stamped.get("inputs")
    known = stamped_inputs if isinstance(stamped_inputs, dict) else {}
    changed = [name for name, value in input_digests(step).items() if known.get(name) != value]
    if changed:
        return f"Eingabe geändert: {', '.join(changed)}"
    return None


def run_step(
    step: Step,
    settings: Settings,
    *,
    force: bool = False,
    dry_run: bool = False,
    online: bool = False,
    models: bool = False,
) -> Outcome:
    if step.network and not online:
        return Outcome(step.name, "übersprungen", "Netz aus; `--online` oder `georep fetch`")
    if step.models is not None:
        if not models:
            return Outcome(step.name, "übersprungen", "Modelle aus; `--models`")
        # F5: die Kennung braucht den Server (Digest). Fehlt er, scheitert der Schritt, nicht
        # der Lauf, und ein Trockenlauf plant ihn trotzdem (Review 2026-11-23, Befund 5).
        try:
            step.models.identity()
        except ModelError as error:
            if dry_run:
                return Outcome(step.name, "geplant", f"Frische unbekannt: {error}")
            return Outcome(step.name, "fehlgeschlagen", str(error))
    fresh, reason = freshness(step, settings)
    if fresh and not force:
        return Outcome(step.name, "übersprungen", reason)
    if force:
        reason = "erzwungen"
    if dry_run:
        # Frühere geplante Schritte erzeugen ihre Ausgaben erst im echten Lauf.
        return Outcome(step.name, "geplant", reason)
    missing = [str(p.resolve()) for p in step.inputs if not p.exists()]
    if missing:
        # Review von Vorhaben 14: ein Paket aus dem Repo (snapshots/, reference/) holt kein
        # bootstrap; es wird relativ zum Arbeitsverzeichnis gelesen, darum der volle Pfad
        raise MissingInputError(
            f"Schritt {step.name}: Eingaben fehlen: {', '.join(missing)}. "
            "Fehlt der Korpus oder die Rohdaten unter data_root, hilft `georep bootstrap`; "
            "ein Paket aus dem Repo liest das Programm relativ zum Arbeitsverzeichnis."
        )
    started = time.perf_counter()
    if step.models is not None:
        # F5: die offenen Eingaben gelten je Lauf und summieren sich in ihm; der Schalter für
        # abgewiesene Eingaben kommt aus den Settings dieses Laufs in die ModelUse.
        step.models.reset(retry_rejected=settings.ml.retry_rejected)
    try:
        summary = step.run()
    except ModelError as error:
        if step.models is None:
            raise
        return Outcome(step.name, "fehlgeschlagen", str(error), time.perf_counter() - started)
    stamp = expected_stamp(step, settings) | {"written": dt.datetime.now(dt.UTC).isoformat()}
    write_json(step.stamp_path, stamp)
    # F5: hielt ein Stapellauf nach zehn neuen Fehlschlägen in Folge an, ist geschrieben, was er
    # hatte, und der Stamp nennt den Rest offen; der Schritt scheitert trotzdem sichtbar.
    recorded = stamp.get("models")
    stopped = recorded.get("stopped") if isinstance(recorded, dict) else ""
    status: Status = "fehlgeschlagen" if stopped else "ausgeführt"
    outcome = Outcome(step.name, status, f"{reason}; {summary}", time.perf_counter() - started)
    return outcome


def select_steps(steps: Sequence[Step], names: Iterable[str] | None) -> list[Step]:
    wanted = list(names or [])
    if not wanted:
        return list(steps)
    known = {s.name: s for s in steps}
    unknown = [n for n in wanted if n not in known]
    if unknown:
        raise UnknownStepError(f"Unbekannte Schritte: {unknown}; bekannt: {list(known)}")
    return [s for s in steps if s.name in wanted]


def run_pipeline(
    steps: Sequence[Step],
    settings: Settings,
    names: Iterable[str] | None = None,
    *,
    force: bool = False,
    dry_run: bool = False,
    online: bool = False,
    models: bool = False,
) -> list[Outcome]:
    return [
        run_step(s, settings, force=force, dry_run=dry_run, online=online, models=models)
        for s in select_steps(steps, names)
    ]


# --- die Schritte ---------------------------------------------------------------------------


# Option 01: die Eingaben plus das Straßenverzeichnis, wo das Profil eines kennt.
def with_directory(layout: Layout, *inputs: Path) -> tuple[Path, ...]:
    directory = layout.streets_directory
    return (*inputs, *(() if directory is None else (directory,)))


def build_steps(
    settings: Settings,
    layout: Layout,
    http: Transport | None = None,
    *,
    sleep: Callable[[float], None] = time.sleep,
) -> list[Step]:
    """Alle Schritte in Reihenfolge; Netzschritte laufen nur mit ``online``.

    ``http`` ist die Testnaht: ohne Angabe entsteht die gecachte Session erst, wenn ein Netzschritt
    sie braucht.
    """
    columns = settings.columns.results
    oparl = settings.sources.oparl
    council, council_out = settings.council, council_files(layout)  # Fundament F6
    context = settings.context
    # Option 03: ohne context_root im Layout (settings ``context.root = ""``) gibt es die drei
    # Schritte nicht; die Dateinamen und alles Inhaltliche stehen in den Settings.
    with_context = layout.context_root is not None
    session: Transport | None = http
    # Option 02: ein Periodenprofil darf das Wörterbuch der Hauptperiode benutzen; dann liest es
    # deren Rohdaten (Straßen, Orte) und holt selbst nichts aus dem Netz. Die Hauptperiode liegt
    # unter dem Slug ihrer Stadt (Punkt 52), nicht flach.
    own_dictionary = settings.period.dictionary == "own"
    dictionary_source = layout if own_dictionary else layout.for_profile(settings.base_profile)

    def transport() -> Transport:
        nonlocal session
        if session is None:
            session = cached_session(settings, layout.http_cache)
        return session

    def opendata() -> str:
        portal = settings.sources.opendata
        csv = fetch_csv(transport(), portal.results_url, sep=columns.sep)
        write_bytes(layout.results_csv, csv)
        # Option 01: byteweise, wie die Quelle liefert — ein Shapefile-Zip überlebt kein
        # Umschreiben; was daraus wird, entscheidet der Schritt ``shapes``.
        flaechen = fetch_districts_file(
            transport(),
            portal.districts_url,
            fmt=settings.precincts.format,
            min_areas=settings.precincts.min_areas,
        )
        write_bytes(layout.districts_geojson, flaechen)
        done = f"{len(csv)} Bytes Wahlergebnis, {len(flaechen)} Bytes Flächen"
        # --- Option 01: zwei Dateien, die nur manche Städte veröffentlichen
        for url, target, what in (
            (portal.streets_url, layout.streets_directory, "Straßenverzeichnis"),
            (portal.district_names_url, layout.district_names_csv, "Wahlbezirksnamen"),
        ):
            if url and target is not None:
                write_bytes(target, fetch_csv(transport(), url, sep=columns.sep))
                done += f", {what}"
        # --- Option 02: ein Periodenprofil braucht zusätzlich den Zuschnitt seiner Wahlbezirke
        # und ihr Ergebnis (dort stehen die Briefwähler, die kein Stimmbezirk ausweist)
        if portal.district_shapes_url:
            shapes = fetch_geojson(transport(), portal.district_shapes_url)
            write_json(layout.district_shapes_geojson, shapes, indent=None)
            done += f", {len(shapes['features'])} Wahlbezirke"
        if portal.district_results_url:
            per_district = fetch_csv(transport(), portal.district_results_url, sep=columns.sep)
            write_bytes(layout.district_results_csv, per_district)
            done += f", {len(per_district)} Bytes Wahlbezirksergebnis"
        return done

    # --- Option 03: die Fremddaten je Raumeinheit frisch vom Portal (``bootstrap`` nimmt die
    # Kopie im Repo, die beim Bauen ohne Netz reicht)
    def context_data() -> str:
        files = context.files
        table = fetch_csv(transport(), files.table.url, sep=context.table.sep)
        write_bytes(layout.external / files.table.file, table)
        units = fetch_geojson(transport(), files.units.url)
        write_json(layout.external / files.units.file, units, indent=None)
        indicators = fetch_csv(transport(), files.indicators.url, sep=context.table.sep)
        write_bytes(layout.external / files.indicators.file, indicators)
        return (
            f"{len(table)} Bytes Tabelle, {len(units['features'])} {context.units.label}, "
            f"{len(indicators)} Bytes Erläuterungen"
        )

    # --- Option 01: aus der Quellgeometrie die kanonischen Stimmbezirke; alles, was danach
    # Flächen liest, kennt nur noch diese Datei
    def shapes() -> str:
        rules = settings.precincts
        source = read_source(layout.districts_geojson, rules)
        names = (
            district_names_from_csv(layout.district_names_csv, rules, columns)
            if rules.names_from_results and layout.district_names_csv is not None
            else None
        )
        canonical = canonical_precincts(source, rules, names)
        write_json(layout.precincts_geojson, canonical, indent=None)
        districts = {f["properties"]["wahlbezirk"] for f in canonical["features"]}
        return (
            f"{len(canonical['features'])} Stimmbezirke in {len(districts)} Wahlbezirken, "
            f"CRS {source.crs}"
        )

    def papers() -> str:
        store = PaperStore(layout.papers)
        known = store.load()
        since: dt.datetime | None = None
        if known and oparl.incremental:
            newest = max((r.modified for r in known.values() if r.modified), default=None)
            if newest is not None:
                since = newest - dt.timedelta(days=1)
        # --- Option 02: seitenweise speichern und wiederaufnehmen. Der Abruf einer alten Periode
        # dauert Stunden; bricht er ab, darf der nächste Lauf nicht bei first_page beginnen.
        resume = read_progress(layout.papers_progress)
        if resume:
            # Eine Fortsetzung fragt ohne Filter: der next-Link trägt ihn schon, und der Bestand
            # einer Probe (todo 8) oder eines Abbruchs ist kein Stand, von dem aus man aufholt.
            since = None
        pages_done = 0
        # Option 07: die Zahlen der Seiten summieren. Seit Option 02 speichert jede Seite selbst,
        # und ein Upsert am Ende sah darum alles als unverändert: der Lauf meldete immer „0 neu".
        counted = [0, 0, 0]  # neu, aktualisiert, unverändert

        def page_done(kept: list[PaperRecord], next_url: str | None) -> None:
            nonlocal pages_done
            pages_done += 1
            page_report = store.upsert(kept)
            counted[0] += page_report.added
            counted[1] += page_report.updated
            counted[2] += page_report.unchanged
            write_progress(layout.papers_progress, next_url, pages_done)

        records, fetched = fetch_papers(
            transport(),
            oparl.endpoint,
            settings.period,
            delay_s=oparl.delay_s,
            modified_since=since,
            stop_when_older=oparl.stop_when_older,
            max_pages=oparl.max_pages or None,  # Option 04: 0 = alle Seiten
            first_page=oparl.first_page,
            resume_from=resume,
            on_page=page_done,
            sleep=sleep,
        )
        # Option 07: Gelöschte liefert der Server nur zu modified_since; sie fliegen aus dem Store.
        # Die Paper selbst liegen schon drin (jede Seite hat sich gespeichert), darum nur sie.
        removal = store.upsert((), deleted=fetched.deleted_ids)
        added, updated, unchanged = counted
        report = UpsertReport(added, updated, unchanged, removal.total, removal.removed)
        # Der Fortschritt existiert nur, solange ein Abruf unvollständig ist; eine Probe
        # (``--max-pages``) ist der Anfang des Abrufs, ihr Fortschritt bleibt (todo 8, wie F6).
        unfinished = fetched.next_url is not None and not fetched.stopped_early
        if not unfinished:
            layout.papers_progress.unlink(missing_ok=True)
        mode = f"seit {since.date()}" if since else "vollständig"
        resumed = " (fortgesetzt)" if resume else ""
        probe = (
            "; Probe: der nächste Lauf setzt fort, der Bestand ist noch nicht vollständig"
            if unfinished
            else ""
        )
        return f"{mode}{resumed}: {fetched.summary()}; Store {report.summary()}{probe}"

    def pdfs() -> str:
        records = PaperStore(layout.papers).load().values()
        report = PdfStore(layout.pdf_dir).download(
            transport(), records, delay_s=oparl.delay_s, limit=oparl.pdf_limit or None, sleep=sleep
        )
        return report.summary()

    def streets_osm() -> str:
        found = read_canonical_precincts(layout.precincts_geojson, settings.geo.working_crs)
        entries = fetch_streets_per_precinct(
            transport(),
            settings.sources.osm.overpass_endpoint,
            found,
            settings.geo.working_crs,
            tolerance_m=settings.sources.osm.simplify_m,
            query_timeout_s=settings.sources.osm.query_timeout_s,
            retries=settings.sources.osm.retries,
            delay_s=settings.sources.osm.delay_s,
            sleep=sleep,
        )
        write_json(layout.streets, entries, indent=None)
        names = sum(len(e["straßen"]) for e in entries)
        return f"{len(entries)} Stimmbezirke, {names} Straßennamen"

    def pois_wiki() -> str:
        wiki = settings.sources.wikidata
        found = read_canonical_precincts(layout.precincts_geojson, settings.geo.working_crs)
        index = PrecinctIndex(found, settings.geo.working_crs)
        sparql = fetch_sparql_pois(
            transport(), wiki.sparql_endpoint, sparql_query(wiki.entity, wiki.language), index
        )
        geosearch = fetch_geosearch_pois(
            transport(),
            wiki.wikipedia_api,
            found,
            index,
            settings.geo.working_crs,
            limit=wiki.geosearch_limit,
            delay_s=wiki.delay_s,
            sleep=sleep,
        )
        entries = sparql + geosearch
        write_json(layout.pois, entries, indent=None)
        assigned = sum(1 for e in entries if e["wahlkreis_id"] is not None)
        return f"{len(sparql)} per SPARQL, {len(geosearch)} per GeoSearch, {assigned} zugeordnet"

    def texts() -> str:
        store = TextStore(layout.texts)
        names = [r.file_name for r in PaperStore(layout.papers).load().values() if r.file_name]
        report = extract_missing(
            PdfStore(layout.pdf_dir), store, names, settings.search.text_split_marker
        )
        if not layout.texts.exists():
            store.save()
        return report.summary()

    # --- Fundament F1: der Rohtext derselben PDFs; ohne PDFs (CI, Pages) bleibt der Store, den
    # ``bootstrap`` aus einem Paket gelegt hat, oder es entsteht ein leerer
    def raw_texts() -> str:
        store = RawTextStore(layout.raw_texts)
        names = [r.file_name for r in PaperStore(layout.papers).load().values() if r.file_name]
        report = extract_raw_missing(PdfStore(layout.pdf_dir), store, names)
        # Eine Datei mit alter Schema-Version gilt als leer (Review F1, N3); ohne PDFs, die sie
        # neu füllen, wird sie leer in der neuen Version geschrieben, damit ``bootstrap`` ein Paket
        # darüberlegen kann und niemand die alten Zeilen zählt.
        if not layout.raw_texts.exists() or (store.stale and not report.extracted):
            store.save()
        # Review F1, dritte Runde: ohne PDFs ist nichts neu gelesen, nur die Datei geleert
        done = "neu gelesen" if report.extracted else "ohne PDFs leer neu geschrieben"
        stale = f"; {done}, weil {store.stale}" if store.stale else ""
        return report.summary() + stale

    def voters() -> str:
        raw = read_results_csv(layout.results_csv, columns)
        frame = aggregate_voters(raw, columns)
        write_parquet(frame, layout.voters, schema_version=1)
        # --- Option 05: die Zuordnung zu den Stadtbezirken steht in derselben CSV
        units = district_units(raw, columns)
        write_parquet(units, layout.district_units, schema_version=1)
        return f"{frame.height} Wahlbezirke, {units.height} Paare mit Stadtbezirk"

    # --- Option 03: Raumeinheiten auf Wahlbezirke umrechnen und die Variablen mitteln
    def context_step() -> str:
        working = settings.geo.working_crs
        precincts = read_precincts(layout.districts_geojson, settings.columns, working)
        table = precinct_table(precincts, read_results_csv(layout.results_csv, columns), columns)
        units = read_areas(layout.external / context.files.units.file, context.units.key, working)
        shares = area_shares(
            [Area.of(p) for p in precincts],
            units,
            min_coverage=context.min_coverage,
            # Punkt 51: die Schwelle gegen Splitter steht unter [crosswalk] und gilt für beide
            # geometrischen Crosswalks; [context] beschreibt nur die Fremddaten.
            min_share=settings.crosswalk.min_share,
        )
        weights = district_weights(table, shares)
        values = read_context_table(layout.external / context.files.table.file, context)
        joined = aggregate_context(weights, values, context).join(
            district_variables(pl.read_parquet(layout.voters), context), on="wahlkreis_id"
        )
        # Erst alle Variablen in der Reihenfolge der Settings, dann die Fehlgewichte: so liest sich
        # die Tabelle, und die Spaltendoku entsteht aus derselben Liste (report.tables).
        # Sortiert, weil ein Join die Zeilenfolge nicht festlegt und die Datei veröffentlicht wird.
        frame = joined.select(
            "wahlkreis_id",
            *(v.name for v in context.variables),
            *(f"{v.name}{MISSING_SUFFIX}" for v in context.unit_variables()),
        ).sort("wahlkreis_id")
        write_parquet(frame, layout.context_table, schema_version=CONTEXT_SCHEMA_VERSION)
        write_parquet(
            named_weights(weights, values),
            layout.crosswalk,
            schema_version=CONTEXT_SCHEMA_VERSION,
        )
        return (
            f"{frame.height} Wahlbezirke, {len(units)} {context.units.label}, "
            f"{len(context.variables)} Variablen"
        )

    # --- Option 02: Zuordnung der Stimmbezirke eines alten Zuschnitts auf die Wahlbezirke heute
    def precincts() -> str:
        cross = settings.crosswalk
        working = settings.geo.working_crs
        sources = read_areas(layout.districts_geojson, cross.precinct_id, working)
        old = read_areas(layout.district_shapes_geojson, cross.district_id, working)
        names = read_area_names(
            layout.district_shapes_geojson, cross.district_id, cross.district_name
        )
        targets = [
            Area(str(district), shape)
            for district, shape in district_shapes(
                read_precincts(
                    layout.target_view(settings).districts_geojson, settings.columns, working
                ),
                tolerance_m=0.0,
            ).items()
        ]
        home = assign_by_point(sources, old)
        shares = area_shares(
            sources, targets, min_coverage=cross.min_coverage, min_share=cross.min_share
        )
        frame = (
            shares.rename({SOURCE: PRECINCT, SHARE: "anteil", COVERAGE: "abdeckung"})
            # Die Schlüssel des Crosswalks sind Text; die Wahlbezirke sind im ganzen Projekt
            # Int64, und die Reste beim Runden sollen an die numerisch sortierten Bezirke gehen.
            .with_columns(pl.col(TARGET).cast(pl.Int64).alias(DISTRICT))
            .with_columns(
                pl.col(PRECINCT).replace_strict(home, return_dtype=pl.String).alias("_quelle")
            )
            .with_columns(
                pl.col("_quelle").cast(pl.Int64).alias(SOURCE_DISTRICT),
                pl.col("_quelle")
                .replace_strict(names, return_dtype=pl.String)
                .alias("wahlbezirk_quelle_name"),
            )
            .select(
                PRECINCT,
                SOURCE_DISTRICT,
                "wahlbezirk_quelle_name",
                DISTRICT,
                "anteil",
                "abdeckung",
            )
            .sort([PRECINCT, DISTRICT])
        )
        write_parquet(frame, layout.precinct_assignment, schema_version=1)
        split = frame.group_by(PRECINCT).len().filter(pl.col("len") > 1).height
        least = frame.get_column("abdeckung").to_list()
        return (
            f"{len(sources)} Stimmbezirke auf {frame.get_column(DISTRICT).n_unique()} Wahlbezirke, "
            f"{frame.height} Paare, {split} geteilt, Abdeckung ab {min(least):.4f}"
        )

    # --- Option 02: Wähler des alten Zuschnitts über die Zuordnung auf die Wahlbezirke heute
    def voters_transferred() -> str:
        assignment = pl.read_parquet(layout.precinct_assignment)
        found = precinct_counts(read_results_csv(layout.results_csv, columns), columns)
        per_district = district_results(
            read_results_csv(layout.district_results_csv, columns), columns
        )
        counts = count_columns(columns)
        complete = spread_postal(
            found.urn,
            dict(
                zip(
                    assignment.get_column(PRECINCT).to_list(),
                    assignment.get_column(SOURCE_DISTRICT).to_list(),
                    strict=True,
                )
            ),
            per_district,
            counts,
        )
        postal = check_postal_total(
            found.postal,
            VOTERS,
            int(per_district.get_column(VOTERS).sum()) - int(found.urn.get_column(VOTERS).sum()),
        )
        moved = transfer_counts(
            complete.rename({PRECINCT: SOURCE}),
            assignment.select(
                pl.col(PRECINCT).alias(SOURCE),
                pl.col(DISTRICT).alias(TARGET),
                pl.col("anteil").alias(SHARE),
            ),
            counts,
        )
        frame = with_shares(moved.rename({TARGET: DISTRICT}), columns.parties)
        write_parquet(frame, layout.voters, schema_version=1)
        # Option 05 rechnet auf dem Zielzuschnitt: die Zuordnung Wahlbezirk zu Stadtbezirk gilt
        # für beide Perioden und kommt darum aus der Hauptperiode, nicht aus der alten CSV (die
        # Ratswahl 2020 nennt keinen Stadtbezirk).
        write_parquet(
            pl.read_parquet(layout.target_view(settings).district_units),
            layout.district_units,
            schema_version=1,
        )
        return (
            f"{frame.height} Wahlbezirke aus {complete.height} Stimmbezirken, "
            f"{postal} Briefwähler verteilt, "
            f"{int(frame.get_column(ELIGIBLE_TOTAL).sum())} Wahlberechtigte"
        )

    def streets() -> str:
        frame = streets_by_district(
            read_streets_json(dictionary_source.streets), settings.search.common_words
        )
        write_parquet(frame, layout.streets_by_district, schema_version=1)
        line = (
            f"{frame.height} Wahlbezirke, "
            f"{frame.get_column('suchbegriffe').list.len().sum()} Straßennamen"
        )
        # Option 01: wo die Stadt ein Straßenverzeichnis veröffentlicht, misst der Schritt, wie
        # gut die Flächen zum Zuschnitt der Wahl passen; die Seite nennt die Zahl.
        directory = layout.streets_directory
        if directory is not None and directory.is_file():
            agreement = directory_agreement(layout.streets, directory, columns, settings.precincts)
            line += f"; Verzeichnis: {agreement.line()}"
        return line

    def pois() -> str:
        clean = clean_pois(
            read_pois_json(dictionary_source.pois),
            [*settings.search.exclude, *settings.search.common_words],
        )
        # Regel 1 (docs/decisions.md, Punkt 44): Einrichtungen mit Stadtnamen sind keine Orte. Die
        # Regel wirkt auf beide Ausgaben, damit die Karte keine Orte zeigt, die nicht zählen.
        dropped = 0
        if settings.search.city_facilities:
            before = clean.height
            clean = drop_city_facilities(
                clean,
                settings.city.name,
                (settings.city.adjective,),
                settings.search.place_words,
                settings.search.city_facilities_keep,
            )
            dropped = before - clean.height
        grouped = pois_by_district(clean)
        write_parquet(clean, layout.pois_table, schema_version=1)
        write_parquet(grouped, layout.pois_by_district, schema_version=1)
        line = f"{clean.height} Orte in {grouped.height} Wahlbezirken"
        return f"{line}, {dropped} Einrichtungen mit Stadtnamen weg" if dropped else line

    def dictionary() -> str:
        frame = build_dictionary(
            pl.read_parquet(layout.pois_by_district), pl.read_parquet(layout.streets_by_district)
        )
        write_parquet(frame, layout.dictionary, schema_version=1)
        return f"{len(all_terms(frame))} Begriffe in {frame.height} Wahlbezirken"

    # --- Startseite (plan-startseite, § 4.1, § 4.2): Straßenpunkte und Namen der Stadtteile
    street = settings.street_points
    spoints = street_point_files(layout)
    # Dieselben Stimmbezirke wie die Karte der Seite: die der gerechneten Wahlbezirke
    street_precincts = layout.target_view(settings).precincts_geojson

    def street_points_step() -> str:
        now = time.time()
        loaded: list[tuple[Path, str]] = []
        fetched = 0
        wanted = [(street.url, "zip")] + (
            [(street.labels.url, "geojson")] if street.labels.url else []
        )
        for url, kind in wanted:
            target = spoints.archives / archive_name(url)
            if not fresh(target, max_age_s=settings.cache.opendata_s, now=now):
                if fetched and street.delay_s:
                    sleep(street.delay_s)  # eine Anfrage nach der anderen, mit Pause
                content = (
                    fetch_zip(transport(), url)
                    if kind == "zip"
                    else fetch_districts_file(transport(), url, fmt="geojson")
                )
                write_bytes(layout.guard_writable(target), content)
                fetched += 1
            loaded.append((target, url))
        ags = settings.city.ags
        working_crs = settings.geo.working_crs
        houses = to_crs(read_house_points(loaded[0][0], ags), GEBREF_CRS, working_crs)
        names = {
            int(district): frozenset(normalize_street(str(name)) for name in (words or ()))
            for district, words in pl.read_parquet(layout.streets_by_district).iter_rows()
        }
        points = street_points(
            houses, read_canonical_precincts(street_precincts, working_crs), names, street.round_m
        )
        write_parquet(
            points,
            layout.guard_writable(spoints.points),
            schema_version=STREET_POINTS_SCHEMA_VERSION,
        )
        line = (
            f"{len(loaded)} Dateien, {fetched} davon geladen; {houses.height} Hausnummern der "
            f"Gemeinde {ags}, {points.height} von {sum(len(v) for v in names.values())} Straßen je "
            f"Wahlbezirk mit Punkt"
        )
        if street.labels.url:
            collection = json.loads(loaded[1][0].read_text(encoding="utf-8"))
            labels = label_points(collection, street.labels.name, working_crs)
            write_parquet(
                labels,
                layout.guard_writable(spoints.labels),
                schema_version=STREET_POINTS_SCHEMA_VERSION,
            )
            line += f", {labels.height} Namen von Stadtteilen"
        elif spoints.labels.is_file():
            spoints.labels.unlink()  # ohne Quelle beschriftet die Karte die Stadtbezirke
        write_json(
            layout.guard_writable(spoints.sources),
            {
                "ags": ags,
                "raster_m": street.round_m,
                "namen": street.labels.name,
                "dateien": [described(path, url) for path, url in loaded],
            },
        )
        return line

    def corpus() -> str:
        records = PaperStore(layout.papers).load().values()
        frame = build_corpus(records, TextStore(layout.texts))
        write_parquet(frame, layout.corpus, schema_version=CORPUS_SCHEMA_VERSION)
        return f"{frame.height} Dokumente, {documents_with_text(frame)} mit Text"

    def index() -> str:
        terms = all_terms(pl.read_parquet(layout.dictionary))
        corpus = pl.read_parquet(layout.corpus, columns=["id", "text"])
        frame = build_index(corpus, terms)
        write_parquet(frame, layout.index, schema_version=1)
        return f"{frame.height} Begriffe, {int(frame.get_column('anzahl_treffer').sum())} Treffer in {corpus.height} Dokumenten"

    # --- Option 07: Monitoring der laufenden Wahlperiode
    def timeline() -> str:
        meta = (
            pl.scan_parquet(layout.corpus)
            .select("id", "date", (pl.col("text") != "").alias(WITH_TEXT))
            .collect()
        )
        index_frame = pl.read_parquet(layout.index)
        monthly = monthly_series(meta, index_frame)
        write_parquet(monthly, layout.timeline, schema_version=1)
        per_district = district_months(pl.read_parquet(layout.dictionary), index_frame, meta)
        write_parquet(per_district, layout.district_timeline, schema_version=1)
        months = monthly.filter(pl.col("monat").is_not_null()).height
        return f"{months} Monate, {per_district.height} Zeilen je Wahlbezirk und Monat"

    def results() -> str:
        # Regel 2 ändert hier nichts: die Liste der stadtweiten Begriffe baut die Berichtsseite
        # aus demselben Index, gezählt wird weiter alles (docs/decisions.md, Punkt 44b).
        hits = hits_by_district(
            pl.read_parquet(layout.dictionary),
            pl.read_parquet(layout.index),
            settings.search.hide_in_display,
        )
        frame = join_voters(hits, pl.read_parquet(layout.voters), ELIGIBLE_TOTAL)
        write_parquet(frame, layout.results, schema_version=1)
        return (
            f"{frame.height} Wahlbezirke, {int(frame.get_column('anzahl_treffer').sum())} Treffer"
        )

    # --- Punkt 46: die normierten Lesarten derselben Treffer (docs/skalierung-2026-10.md)
    def metrics() -> str:
        frame = district_metrics(
            pl.read_parquet(layout.results), pl.read_parquet(layout.dictionary)
        )
        write_parquet(frame, layout.district_metrics, schema_version=METRICS_SCHEMA)
        return metrics_summary(frame)

    # --- Option 05: Gremium je Dokument aus der Drucksachennummer, dann die Kennzahlen
    # Punkt 58: dazu die Beratungsfolge als zweite Quelle -- aus dem Korpus selbst und, wo der
    # Abruf dieser Periode sie nicht trug, aus dem Paket in ``[bodies].consultations``.
    def bodies() -> str:
        corpus = pl.read_parquet(layout.corpus, columns=["id", "reference", CONSULTATION])
        extra = (
            pl.read_parquet(layout.consultations, columns=["id", CONSULTATION])
            if settings.bodies.consultations is not None
            else None
        )
        frame = classify_papers(
            corpus.select("id", "reference"),
            BodyRules.from_settings(settings.bodies),
            merge_consultations(corpus, extra),
        )
        write_parquet(frame, layout.papers_bodies, schema_version=BODIES_SCHEMA_VERSION)
        return papers_bodies_summary(frame)

    # --- Option 05
    def body_hits() -> str:
        results_frame = pl.read_parquet(layout.results)
        papers_frame = pl.read_parquet(layout.papers_bodies)
        units = pl.read_parquet(layout.district_units)
        districts = hits_by_body(results_frame, papers_frame, units, ELIGIBLE_TOTAL)
        bodies_frame = documents_by_body(papers_frame, results_frame, units)
        write_parquet(districts, layout.district_bodies, schema_version=1)
        write_parquet(bodies_frame, layout.bodies_table, schema_version=1)
        return bodies_summary(districts, bodies_frame)

    # --- Option 06: Themen je Dokument (docs/plans/06-gewichtung.md)
    # Punkt 45: die Gremien je Dokument sind die Saat, darum liest der Schritt sie mit
    def topics() -> str:
        # Erst hier importieren, nicht oben: sklearn kostet rund 0,4 s Importzeit, und nur wer
        # rechnet, soll sie zahlen (``georep status`` lädt build_steps).
        from georep.analysis.topics import TopicRules, dominant_topics, fit_topics

        rules = TopicRules.from_settings(settings)
        model = fit_topics(
            pl.read_parquet(layout.corpus, columns=["id", "text"]),
            settings.topics,
            rules,
            pl.read_parquet(layout.papers_bodies) if rules.seed != "none" else None,
        )
        write_parquet(model.topics, layout.topics, schema_version=TOPICS_SCHEMA_VERSION)
        write_parquet(dominant_topics(model.shares), layout.topic_documents, schema_version=1)
        write_parquet(model.shares, layout.topic_shares, schema_version=1)
        words = int(model.topics.get_column("woerter").list.len().sum())
        seeded = int(model.topics.get_column("gremium").is_not_null().sum())
        return (
            f"{model.topics.height} Themen ({seeded} je Ausschuss gesät), "
            f"{model.shares.height} Dokumente, {words} Wörter in den Beschriftungen"
        )

    # --- Punkt 45: der passende Ausschuss je Dokument (docs/themenmodell-2026-10.md)
    def committees() -> str:
        # Wie bei ``topics``: sklearn erst im Schritt importieren.
        from georep.analysis.committees import assign_committees
        from georep.analysis.committees import summary as assignment_summary
        from georep.analysis.topics import TopicRules

        found = assign_committees(
            pl.read_parquet(layout.corpus, columns=["id", "text"]),
            pl.read_parquet(layout.papers_bodies),
            settings.topics,
            settings.classify,
            TopicRules.from_settings(settings),
        )
        write_parquet(
            found.papers, layout.papers_committee, schema_version=ASSIGNMENT_SCHEMA_VERSION
        )
        write_parquet(found.table, layout.committee_table, schema_version=1)
        return assignment_summary(found)

    # --- Option 06: Gewichtete Trefferquoten
    def weights() -> str:
        from georep.analysis.weights import TypeRules, term_weights, variants
        from georep.enrich.places import position_table  # Vorhaben 16, Punkt 74

        with_text = int(
            pl.scan_parquet(layout.corpus).select((pl.col("text") != "").sum()).collect().item()
        )
        dictionary_frame = pl.read_parquet(layout.dictionary)
        index_frame = pl.read_parquet(layout.index)
        frame = variants(
            dictionary_frame,
            index_frame,
            pl.read_parquet(layout.corpus, columns=["id", "paper_type"]),
            pl.read_parquet(layout.voters),
            ELIGIBLE_TOTAL,
            with_text,
            [
                TypeRules(
                    rule_set.name,
                    rule_set.default,
                    tuple((rule.pattern, rule.weight) for rule in rule_set.rules),
                )
                for rule_set in settings.weights.paper_type
            ],
            settings.weights.combined,
            pl.read_parquet(layout.topic_shares) if settings.topics.k > 0 else None,
            # Vorhaben 16: ortsbezug und stelle, nur wo ``places`` Stellen gefunden hat
            positions=position_table(layout) if settings.places.enabled else None,
            position_weights=settings.places.position_weights,
        )
        write_parquet(frame, layout.weighted, schema_version=1)
        write_parquet(
            term_weights(dictionary_frame, index_frame, with_text),
            layout.term_weights,
            schema_version=1,
        )
        unit = frame.filter(pl.col("variante") == "einheit").get_column("anzahl_treffer_gewichtet")
        return (
            f"{frame.get_column('variante').n_unique()} Varianten, "
            f"{frame.get_column('wahlkreis_id').n_unique()} Wahlbezirke, "
            f"Einheit = {int(unit.sum())} Treffer"
        )

    # --- Option 03: die Modelle von Tabelle 6 über die Kontrollvariablen
    def controls() -> str:
        frame = model_frame(pl.read_parquet(layout.results), pl.read_parquet(layout.context_table))
        table = models_table(frame, settings)
        write_parquet(table, layout.controls, schema_version=1)
        samples = 2 if settings.analysis.exclude_districts else 1
        fitted = table.select("modell", "stichprobe").unique().height
        return (
            f"{fitted} von {len(model_terms(context)) * samples} Modellen geschätzt "
            f"(n = {frame.height})"
        )

    # --- Option 04: Urheber und Parteien
    def organizations() -> str:
        found, pages = fetch_organizations(
            transport(),
            oparl.organizations_endpoint,
            delay_s=oparl.delay_s,
            sleep=sleep,
        )
        write_json(
            layout.organizations,
            [o.model_dump(mode="json", by_alias=True, exclude_none=True) for o in found],
            indent=None,
        )
        fractions = sum(1 for o in found if o.classification == "Fraktion")
        return f"{len(found)} Organisationen auf {pages} Seite(n), {fractions} Fraktionen"

    # --- Option 04
    def parties() -> str:
        corpus_frame = pl.read_parquet(
            layout.corpus,
            columns=["id", "paper_type", "name", "text", "originator_organization"],
        )
        found = read_organizations(layout.organizations)
        # docs/todo.md, Punkt 9: die Klasse aus der ersten Quelle, die Parteien als Vereinigung
        # aus Dokumentart, Autorenteil des Titels und Briefkopf (wie der Schritt cosponsors)
        attribution = unite_parties(
            classify_originators(corpus_frame, settings.originators, found),
            corpus_frame,
            CosponsorRules.from_settings(settings),
        )
        write_parquet(attribution, layout.document_originators, schema_version=PARTIES_SCHEMA)
        results_frame = pl.read_parquet(layout.results)
        write_parquet(
            originators_by_district(results_frame, attribution),
            layout.district_originators,
            schema_version=PARTIES_SCHEMA,
        )
        party_frame = party_hits(
            results_frame,
            attribution,
            pl.read_parquet(layout.voters),
            settings.originators.parties,
            ELIGIBLE_TOTAL,
        )
        write_parquet(party_frame, layout.party_results, schema_version=PARTIES_SCHEMA)
        figures = originator_figures(attribution)
        shares = ", ".join(
            f"{share:.0%} {art}" for art, share in _class_shares(figures, attribution.height)
        )
        return (
            f"{attribution.height} Dokumente: {shares}; "
            f"{party_frame.height} Kennzahlen je Partei und Bezirk"
            + (f"; {len(found)} Organisationen" if found else "")
        )

    # --- Option 02: beide Perioden nebeneinander; nur mit compare.period
    def compare() -> str:
        other = layout.for_profile(settings.compare.period)
        if digest(layout.dictionary) != digest(other.dictionary):
            raise SchemaError(
                "Vergleich setzt dasselbe Wörterbuch voraus: "
                f"{layout.dictionary} und {other.dictionary} unterscheiden sich. "
                'Das Profil der älteren Periode braucht period.dictionary = "base".'
            )
        frame = compare_periods(
            pl.read_parquet(layout.results),
            pl.read_parquet(other.results),
            labels=(settings.compare.label or settings.compare.period, settings.period.title),
        )
        write_parquet(frame, layout.comparison, schema_version=1)
        fit = delta_regression(frame)
        return f"{frame.height} Wahlbezirke in beiden Perioden; Differenzen {fit.summary()}"

    def report() -> str:
        return build_site(
            layout, settings, now=dt.datetime.now(dt.UTC), commit=current_commit()
        ).line()

    # Fundament F2 (docs/plan-vorverarbeitung-2026-11.md, § 7): die Beiträge der Vorhaben stehen
    # unmittelbar vor ``report``, die frühen unmittelbar vor ``weights`` (Nachzug, Synergien
    # 2026-11, Konflikt 6). Import hier, nicht oben: die Beiträge bauen ``Step`` aus diesem
    # Modul, ein Import auf Modulebene wäre ein Kreis. Nachzug (Konflikt 7): sie bekommen
    # ``http``; ohne Angabe eine Session, die erst beim ersten Aufruf entsteht, wie
    # ``transport()`` für die Netzschritte des Kerns.
    from georep.enrich import (
        check_step_order,
        check_unique_names,
        contributed_early_steps,
        contributed_steps,
    )

    contributed_http = http if http is not None else DeferredTransport(transport)
    contributed_early = contributed_early_steps(settings, layout, contributed_http)
    # Vorhaben 16: ``weights`` liest die Stellen des frühen Schritts ``places`` als optionale
    # Eingabe (Punkt 74); ohne Rohtext ist die Datei leer, und die beiden Varianten fehlen
    from georep.enrich.places import places_files

    place_spans = (places_files(layout).spans,) if settings.places.enabled else ()
    contributed = contributed_steps(settings, layout, contributed_http)

    attached = sections_for(settings)  # Vorarbeit V1: Abschnitte fremder Beiträge je Seite

    def page_step(page: Page) -> Step:
        """Fundament F2: eine Unterseite, gebaut hinter ``report`` mit demselben Vorlagen-Hash.

        Vorarbeit V1: mit den Abschnitten fremder Beiträge, deren Eingaben im Stamp mitzählen.
        """
        sections = attached.get(page.name, ())

        def run() -> str:
            return build_page(
                layout,
                settings,
                page,
                sections,
                now=dt.datetime.now(dt.UTC),
                commit=current_commit(),
            )

        return Step(
            f"page_{page.name}",
            page_inputs(layout, settings, page, sections),
            (page.output(layout),),
            run,
            extra=report_fingerprint(settings),
        )

    pages = [page_step(page) for page in pages_for(settings)]

    # --- Option 02: ein Periodenprofil holt zusätzlich den Zuschnitt seiner Wahlbezirke
    opendata_outputs = [layout.results_csv, layout.districts_geojson]
    if settings.sources.opendata.district_shapes_url:
        opendata_outputs.append(layout.district_shapes_geojson)
    if settings.sources.opendata.district_results_url:
        opendata_outputs.append(layout.district_results_csv)
    # --- Option 01: zwei Dateien, die nur manche Städte veröffentlichen
    if settings.sources.opendata.streets_url and layout.streets_directory is not None:
        opendata_outputs.append(layout.streets_directory)
    if settings.sources.opendata.district_names_url and layout.district_names_csv is not None:
        opendata_outputs.append(layout.district_names_csv)
    # Option 01: ohne eigene Wahlbezirke in der Quellgeometrie (ein Periodenprofil mit Crosswalk)
    # gibt es die kanonischen Stimmbezirke nicht; dann fehlt der Schritt und die Kette liest die
    # Datei der Hauptperiode (``target_view``).
    with_shapes = settings.precincts.enabled
    names_input = (
        (layout.district_names_csv,)
        if settings.precincts.names_from_results and layout.district_names_csv is not None
        else ()
    )
    # Option 06: ohne Themenmodell (``topics.k = 0``) fehlt der Schritt und niemand nennt seine
    # Ausgaben als Eingabe; die zwei Tabellen der Themen sind im Register ``optional``.
    with_topics = settings.topics.k > 0
    # Punkt 45: mit Saat liest ``topics`` auch die Gremien je Dokument (``papers_gremien.parquet``)
    seed_inputs = (layout.papers_bodies,) if settings.topics.seed != "none" else ()
    # Punkt 58: die zweite Quelle des Gremiums liegt in einem Paket, nicht im eigenen Abruf
    with_consultations = settings.bodies.consultations is not None
    # Punkt 45: ohne Ausschüsse im Profil gibt es keine Klasse zu lernen (Option 01: Mönchengladbach)
    with_committees = settings.classify.enabled and bool(settings.bodies.committees)
    # Option 01: die Urheber (Option 04) brauchen die Fraktionsnamen der Stadt
    with_parties = bool(settings.originators.parties)
    topic_outputs = (layout.topics, layout.topic_documents, layout.topic_shares)
    context_files = tuple(layout.external / name for name in context.files.names())
    steps = [
        Step("opendata", (), tuple(opendata_outputs), opendata, network=True),
        # --- Option 01: aus der Quellgeometrie der kanonische Stand der Stimmbezirke
        *(
            [
                Step(
                    "shapes",
                    (layout.districts_geojson, *names_input),
                    (layout.precincts_geojson,),
                    shapes,
                )
            ]
            if with_shapes
            else []
        ),
        # --- Option 03
        *(
            [Step("context_data", (), context_files, context_data, network=True)]
            if with_context
            else []
        ),
        Step("papers", (), (layout.papers,), papers, network=True),
        # --- Option 04: eine Seite, rund eine halbe Sekunde; liefert die Abbildung URL zu Partei
        Step("organizations", (), (layout.organizations,), organizations, network=True),
        # --- Fundament F6: Sitzungen mit Tagesordnung, Beratungen, Personen; ohne den Schalter
        # ``council.enabled`` oder ohne Endpunkt im Profil fehlt der Schritt (georep.council,
        # docs/runbook-sitzungen.md)
        *(
            [
                Step(
                    "meetings",
                    (),
                    (council_out.meetings, council_out.agenda_items),
                    lambda: run_meetings(settings, layout, transport(), sleep=sleep),
                    COUNCIL_SCHEMA_VERSION,
                    network=True,
                    extra=council_digest(settings),
                )
            ]
            if council.enabled and council.meetings_endpoint
            else []
        ),
        *(
            [
                Step(
                    "consultations",
                    (),
                    (council_out.consultations,),
                    lambda: run_consultations(settings, layout, transport(), sleep=sleep),
                    COUNCIL_SCHEMA_VERSION,
                    network=True,
                    extra=council_digest(settings),
                )
            ]
            if council.enabled and council.consultations_endpoint
            else []
        ),
        *(
            [
                Step(
                    "persons",
                    (),
                    (council_out.persons, council_out.memberships),
                    lambda: run_persons(settings, layout, transport(), sleep=sleep),
                    COUNCIL_SCHEMA_VERSION,
                    network=True,
                    extra=council_digest(settings),
                )
            ]
            if council.enabled and council.persons_endpoint
            else []
        ),
        Step("pdfs", (layout.papers,), (layout.pdf_manifest,), pdfs, network=True),
        # --- Option 02: mit dem Wörterbuch der Hauptperiode gibt es die beiden Netzschritte nicht
        *(
            [
                # Option 01: beide lesen den kanonischen Stand, nicht die Quelldatei
                Step(
                    "streets_osm",
                    (layout.precincts_geojson,),
                    (layout.streets,),
                    streets_osm,
                    network=True,
                ),
                Step(
                    "pois_wiki",
                    (layout.precincts_geojson,),
                    (layout.pois,),
                    pois_wiki,
                    network=True,
                ),
            ]
            if own_dictionary
            else []
        ),
        Step("texts", (layout.papers, layout.pdf_manifest), (layout.texts,), texts),
        # --- Fundament F1
        Step(
            "raw_texts",
            (layout.papers, layout.pdf_manifest),
            (layout.raw_texts,),
            raw_texts,
            RAW_TEXT_SCHEMA_VERSION,
        ),
        # --- Option 02: der Crosswalk braucht beide Zuschnitte, dann rechnet voters über ihn
        *(
            [
                Step(
                    "precincts",
                    (
                        layout.districts_geojson,
                        layout.district_shapes_geojson,
                        layout.target_view(settings).districts_geojson,
                    ),
                    (layout.precinct_assignment,),
                    precincts,
                ),
                Step(
                    "voters",
                    (
                        layout.results_csv,
                        layout.district_results_csv,
                        layout.precinct_assignment,
                        layout.target_view(settings).district_units,
                    ),
                    (layout.voters, layout.district_units),
                    voters_transferred,
                ),
            ]
            if settings.crosswalk.enabled
            else [
                Step(
                    "voters",
                    (layout.results_csv,),
                    (layout.voters, layout.district_units),  # Option 05: zweite Ausgabe
                    voters,
                )
            ]
        ),
        # --- Option 03
        *(
            [
                Step(
                    "context",
                    (
                        layout.districts_geojson,
                        layout.results_csv,
                        layout.external / context.files.units.file,
                        layout.external / context.files.table.file,
                        layout.voters,
                    ),
                    (layout.context_table, layout.crosswalk),
                    context_step,
                    CONTEXT_SCHEMA_VERSION,
                )
            ]
            if with_context
            else []
        ),
        # Option 01: ``streets`` misst zusätzlich gegen das Straßenverzeichnis, wo es eines gibt
        Step(
            "streets",
            with_directory(layout, dictionary_source.streets),
            (layout.streets_by_district,),
            streets,
        ),
        Step(
            "pois",
            (dictionary_source.pois,),
            (layout.pois_table, layout.pois_by_district),
            pois,
        ),
        Step(
            "dictionary",
            (layout.pois_by_district, layout.streets_by_district),
            (layout.dictionary,),
            dictionary,
        ),
        # --- Startseite: der Netzschritt der Straßenpunkte, nur mit seinem Schalter (wie need_data)
        *(
            [
                Step(
                    "street_points",
                    (street_precincts, layout.streets_by_district),
                    (spoints.points, spoints.sources),
                    street_points_step,
                    STREET_POINTS_SCHEMA_VERSION,
                    network=True,
                    extra=street_points_digest(
                        street.url, street.round_m, street.labels.url, street.labels.name
                    ),
                )
            ]
            if street.fetch
            else []
        ),
        Step(
            "corpus",
            (layout.papers, layout.texts),
            (layout.corpus,),
            corpus,
            CORPUS_SCHEMA_VERSION,
        ),
        # --- Option 05: der Parser der Drucksachennummern steht vor dem Themenmodell, weil
        # Punkt 45 die Gremien als Saat liest (``topics.seed``); er liest nur den Korpus.
        Step(
            "bodies",
            # Punkt 58: das Paket mit der Beratungsfolge ist Eingabe, wo das Profil eines nennt;
            # sein Hash wandert damit in den Stamp.
            (layout.corpus, *((layout.consultations,) if with_consultations else ())),
            (layout.papers_bodies,),
            bodies,
            BODIES_SCHEMA_VERSION,
        ),
        # --- Option 06, mit der Saat aus Punkt 45
        *(
            [
                Step(
                    "topics",
                    (layout.corpus, *seed_inputs),
                    topic_outputs,
                    topics,
                    TOPICS_SCHEMA_VERSION,
                    # Punkt 53: die Stoppwortliste des Pakets prägt das Modell, steht aber in
                    # keinem Eingabe-Hash -- im Fingerprint steht nur ihr Name.
                    extra=stop_words_digest(settings.topics.stop_words),
                )
            ]
            if with_topics
            else []
        ),
        # --- Punkt 45
        *(
            [
                Step(
                    "committees",
                    (layout.corpus, layout.papers_bodies),
                    (layout.papers_committee, layout.committee_table),
                    committees,
                    ASSIGNMENT_SCHEMA_VERSION,
                )
            ]
            if with_committees
            else []
        ),
        Step("index", (layout.dictionary, layout.corpus), (layout.index,), index),
        # --- Option 07: Monitoring der laufenden Wahlperiode
        Step(
            "timeline",
            (layout.corpus, layout.index, layout.dictionary),
            (layout.timeline, layout.district_timeline),
            timeline,
        ),
        Step(
            "results", (layout.dictionary, layout.index, layout.voters), (layout.results,), results
        ),
        # --- Punkt 46
        Step(
            "metrics",
            (layout.results, layout.dictionary),
            (layout.district_metrics,),
            metrics,
            METRICS_SCHEMA,
        ),
        # --- Option 05
        Step(
            "body_hits",
            (layout.results, layout.papers_bodies, layout.district_units),
            (layout.district_bodies, layout.bodies_table),
            body_hits,
        ),
        # --- Fundament F2, Nachzug: frühe Beiträge, deren Ausgaben ``weights`` liest
        *contributed_early,
        # --- Option 06
        Step(
            "weights",
            (layout.dictionary, layout.index, layout.corpus, layout.voters)
            + ((layout.topic_shares,) if with_topics else ()),
            (layout.weighted, layout.term_weights),
            weights,
            optional=place_spans,
        ),
        # --- Option 03
        *(
            [
                Step(
                    "controls",
                    (layout.results, layout.context_table),
                    (layout.controls,),
                    controls,
                )
            ]
            if with_context
            else []
        ),
        # --- Option 04: nach results, weil es dessen paper_ids schneidet; organizations.json ist
        # eine Eingabe nur, wenn der Netzschritt lief (dann wandert ihr Hash in den Stamp).
        # Option 01: ohne Fraktionsnamen im Profil gibt es keine Urheber zu erkennen.
        *(
            [
                Step(
                    "parties",
                    (
                        layout.corpus,
                        layout.results,
                        layout.voters,
                        *((layout.organizations,) if layout.organizations.exists() else ()),
                    ),
                    (
                        layout.document_originators,
                        layout.district_originators,
                        layout.party_results,
                    ),
                    parties,
                    PARTIES_SCHEMA,
                )
            ]
            if with_parties
            else []
        ),
        # --- Option 02: der Vergleich steht vor dem Bericht und wird seine letzte Eingabe
        *(
            [
                Step(
                    "compare",
                    (
                        layout.results,
                        layout.for_profile(settings.compare.period).results,
                        layout.dictionary,
                        layout.for_profile(settings.compare.period).dictionary,
                    ),
                    (layout.comparison,),
                    compare,
                )
            ]
            if settings.compare.period
            else []
        ),
        # --- Fundament F2: Beiträge der Vorverarbeitung 2026-11 (``georep.enrich``)
        *contributed,
        Step(
            "report",
            (
                layout.results,
                layout.dictionary,
                layout.index,
                layout.voters,
                layout.pois_table,
                layout.streets_by_district,
                layout.corpus,
                # Option 02: der gerechnete Zuschnitt, bei einem Crosswalk-Profil der der
                # Hauptperiode (dort liegen Flächen und Namen der Wahlbezirke); Option 01: als
                # kanonischer Stand aus dem Schritt ``shapes``
                layout.target_view(settings).precincts_geojson,
                # Option 01: die Seite nennt die Übereinstimmung mit dem Straßenverzeichnis
                *((layout.streets_directory,) if layout.streets_directory is not None else ()),
                # Option 05; Punkt 58: ``papers_gremien`` nennt die Quelle je Dokument, und der
                # Abschnitt „Gremien" sagt die Anteile der beiden Quellen in einem Satz
                layout.district_bodies,
                layout.bodies_table,
                layout.papers_bodies,
                layout.district_units,
                # Option 06
                layout.weighted,
                layout.term_weights,
                # Option 03: die drei Tabellen und die Definitionen der Indikatoren
                *(
                    (
                        layout.context_table,
                        layout.crosswalk,
                        layout.controls,
                        layout.external / context.files.indicators.file,
                    )
                    if with_context
                    else ()
                ),
                # Option 04; Option 01: nur, wo das Profil Fraktionsnamen mitbringt
                *(
                    (
                        layout.document_originators,
                        layout.district_originators,
                        layout.party_results,
                    )
                    if with_parties
                    else ()
                ),
                # Option 07: die Monatsreihe und ihre Zerlegung je Wahlbezirk
                layout.timeline,
                layout.district_timeline,
                # Punkt 46: die normierten Kennzahlen je Wahlbezirk
                layout.district_metrics,
            )
            + ((layout.topics, layout.topic_documents) if with_topics else ())
            # --- Punkt 45: die Tabelle der passenden Ausschüsse
            + ((layout.committee_table,) if with_committees else ())
            # --- Option 02: der Vergleich und die Zuordnung der älteren Periode
            + (
                (
                    layout.comparison,
                    layout.for_profile(settings.compare.period).precinct_assignment,
                )
                if settings.compare.period
                else ()
            )
            # --- docs/todo.md, Punkt 7, und Fundament F1: „Methode und Grenzen" nennt den
            # Extraktor je Text (der Rohtextstore steht unten unter ``optional``)
            + (layout.texts,)
            # Vorhaben 15, Review N10: die Pflichttabellen der Beiträge (die optionalen unten)
            + contributed_table_files(layout, settings, optional=False)
            # Vorhaben 11 und 12, Stufe 3: guete.json und stichprobe.json der Prüfsätze unter
            # den Downloads; sie liegen im Repo wie die Eingaben von page_akteure
            + contributed_check_files(settings)
            # Vorhaben 16, kleine Stufe 3: der Satz in „Methode und Grenzen" kommt aus beiden
            # guete.json; wie die Prüfsätze oben baut eine neue Kodierung die Seite neu
            + places_check_files(settings)
            # Vorarbeit V2: was die Dialog-Haken lesen; ``report`` schreibt ihre ``data/<name>.json``.
            # Eine Datei, die schon als Tabelle oder Prüfsatz dasteht (14: die Kanten), nur einmal.
            + tuple(
                path
                for path in contributed_dialog_files(layout, settings)
                if path not in contributed_table_files(layout, settings, optional=False)
                and path not in contributed_check_files(settings)
            ),
            # plan-startseite, § 3: der Stamp hängt weiter an der Startseite (erste Ausgabe)
            (
                layout.site_index,
                layout.site_details,
                layout.site_data / SCHEMA_NAME,
                layout.site / MAP_NAME,
                layout.site / COLUMNS_NAME,  # Punkt 36: das Spaltenschema
            ),
            report,
            # Punkt 53: der eine Schritt mit einem Zusatz im Stamp. Die Vorlagen des Pakets und
            # ``[report]`` entscheiden über die Seite, stehen aber in keinem Eingabe-Hash und in
            # keinem Settings-Fingerprint; ohne diesen Hash blieb der Stamp nach einer geänderten
            # Vorlage oder Klassengrenze gültig.
            extra=report_fingerprint(settings),
            # Fundament F1, Review M1: eine Datenwurzel von vor F1 hat keinen Rohtextstore, und
            # ``report`` brach dort als harte Eingabe ab; der Satz über den Rohtext fehlt dann.
            # Vorhaben 15, Stufe 3: die Tabellen der Beiträge, die als Download auf der Seite
            # stehen; ihr Hash zählt im Stamp, eine fehlende bricht nichts ab (``published``
            # lässt eine optionale Tabelle ohne Datei aus), und ``check_step_order`` sieht, dass
            # ihr Schritt vorher läuft.
            optional=(
                layout.raw_texts,
                *contributed_table_files(layout, settings, optional=True),
                # plan-startseite, § 4.2: die Straßenpunkte und Namen der Stadtteile aus dem Paket
                # oder aus street_points; ohne sie liegt eine Straße auf ihren Stimmbezirken
                spoints.points,
                spoints.labels,
            ),
        ),
        # --- Fundament F2: die Unterseiten der Beiträge
        *pages,
    ]
    # Fundament F2: ein Beitrag darf keinen Namen eines anderen Schritts tragen; Review F7, M1:
    # und keine Ausgabe lesen, die erst ein späterer Schritt schreibt, oder eine Datei zweimal
    check_unique_names(steps)
    check_step_order(steps)
    return steps
