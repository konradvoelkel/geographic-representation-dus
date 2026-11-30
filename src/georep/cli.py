"""Kommandozeile: ``georep run|fetch|steps|status|profiles|publish|paths|bootstrap|pack|export|regress|profile|learn-bodies|validate|ml|search|summary|policy-areas``.

``main(argv)`` ist testbar ohne Prozess; Exit-Codes: 0 gut, 1 Domänenfehler (eine Zeile auf
stderr), 2 Bedienfehler (argparse).
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from collections.abc import Sequence
from pathlib import Path

import polars as pl
from loguru import logger

from georep import __version__
from georep.analysis.regression import regress
from georep.bootstrap import bootstrap_from_settings
from georep.contracts import configure as configure_contracts
from georep.enrich import (
    policy_areas_command,  # Vorhaben 19
    summary_command,  # Vorhaben 20
)
from georep.errors import GeorepError, MissingInputError, ModelError
from georep.export import export_csv
from georep.layout import Layout
from georep.learn import learn_bodies
from georep.ml import commands as ml_commands
from georep.pack import (
    pack,
    pack_addresses,
    pack_attachments,
    pack_consultations,
    pack_elections,
    pack_need,
    pack_neighbors,
    pack_outcomes,
    pack_pledges,
    pack_policy_areas,
    pack_raw_texts,
    pack_street_points,
    pack_texts,
)
from georep.pipeline import Outcome, build_steps, freshness, run_step, select_steps
from georep.profiling import profile_step
from georep.report.build import current_commit
from georep.report.model import sensitivity_rows
from georep.report.publish import publish_sites
from georep.search import command as search_command
from georep.settings import Ml, Settings, available_profiles, load_settings, settings_files
from georep.sources.pdfs import PdfStore
from georep.stores import PaperStore, TextStore
from georep.validation.command import add_parser as add_validate_parser
from georep.validation.command import run as run_validate

# `fetch` ohne Namen heißt: alle Netzschritte, dazu die Offline-Schritte, ohne die sie nicht laufen
# (`shapes` liefert die Flächen für streets_osm und pois_wiki) oder die die gerade geholten PDFs
# lesen (`texts`, und seit Fundament F1 `raw_texts`, Review N5): ihr Ergebnis kann ohne die PDFs
# im Cache niemand nachholen.
FETCH_OFFLINE_STEPS = ("shapes", "texts", "raw_texts")


def _setup_logging(level: str) -> None:
    logger.remove()
    logger.add(sys.stderr, level=level, format="<level>{level: <8}</level> {message}")


def _non_negative(text: str) -> int:
    """``--limit`` als Zahl ab 0; eine negative Grenze ist ein Bedienfehler (Review 2026-11-23)."""
    try:
        value = int(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"keine ganze Zahl: {text}") from error
    if value < 0:
        raise argparse.ArgumentTypeError(f"muss nicht negativ sein: {value}")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="georep", description=__doc__.splitlines()[0])
    parser.add_argument(
        "--settings", type=Path, help="zusätzliche TOML-Datei, gewinnt über ./settings*.toml"
    )
    parser.add_argument(
        "--profile",
        help="Stadtprofil aus dem Paket (`georep profiles` listet sie); sonst GEOREP_PROFILE",
    )
    parser.add_argument("--version", action="version", version=f"georep {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="Schritte ausführen, aktuelle überspringen")
    run.add_argument("steps", nargs="*", help="Namen (Standard: alle)")
    run.add_argument("--force", action="store_true", help="auch aktuelle Schritte ausführen")
    run.add_argument("--dry-run", action="store_true", help="nur zeigen, was liefe")
    run.add_argument("--online", action="store_true", help="Netzschritte mitlaufen lassen")
    # Fundament F5: Schritte mit lokalem Modell (ollama) laufen nur mit diesem Schalter
    run.add_argument(
        "--models", action="store_true", help="Schritte mit lokalem Modell mitlaufen lassen"
    )
    run.add_argument(
        "--retry-rejected",
        action="store_true",
        help="mit --models: Eingaben, die das Modell abwies, erneut fragen (ml.retry_rejected)",
    )
    run.add_argument(
        "--limit",
        type=_non_negative,
        help="mit --models: höchstens so viele neue Eingaben je Stapellauf (ml.limit)",
    )

    fetch = sub.add_parser(
        "fetch",
        help="Netzschritte ausführen (opendata, papers, organizations, meetings, consultations, "
        "persons, pdfs, streets_osm, pois_wiki), dazu shapes, texts und raw_texts",
    )
    fetch.add_argument(
        "steps", nargs="*", help="Namen (Standard: alle Netzschritte, shapes, texts und raw_texts)"
    )
    fetch.add_argument("--force", action="store_true", help="auch aktuelle Schritte ausführen")
    # Fundament F6: der Plan eines Abrufs, ohne eine Anfrage; wie `run --dry-run --online`
    fetch.add_argument("--dry-run", action="store_true", help="nur zeigen, was liefe")
    fetch.add_argument("--limit", type=int, help="höchstens so viele neue PDFs in diesem Lauf")
    fetch.add_argument(
        "--max-pages",
        type=int,
        help="höchstens so viele Seiten je Liste; `fetch papers --max-pages 1` ist die Probe, "
        "ob der Server Urheberfelder liefert (rund 90 s), `fetch meetings --max-pages 1` die "
        "Probe der Sitzungsliste (rund 20 s)",
    )

    sub.add_parser("steps", help="Schritte mit Eingaben und Ausgaben")
    sub.add_parser("status", help="Settings, Pfade, Frische jedes Schritts")
    sub.add_parser("profiles", help="Stadtprofile im Paket")

    pub = sub.add_parser("publish", help="Stadtseiten zusammentragen und den Städtevergleich bauen")
    pub.add_argument("--out", type=Path, help="Zielordner (Standard: <data_root>/site)")
    # Punkt 50, Review 2026-10-14: die Zeile nannte eine Überschreitung, der Exit-Code nicht.
    # In Actions ist das Budget eine Zusage und keine Notiz, darum dort gesetzt (pages.yml).
    pub.add_argument(
        "--strict-budget",
        action="store_true",
        help="Exit 1, wenn eine veröffentlichte Seite über report.page_budget_bytes liegt",
    )
    # Option 07: maschinenlesbar für Skripte (deploy/), damit kein Pfad und kein Profilname
    # außerhalb des Pakets ein zweites Mal definiert wird.
    sub.add_parser("paths", help="Profil und Pfade des Layouts als key=wert, eine Zeile je Wert")

    boot = sub.add_parser("bootstrap", help="Referenzdatensatz nach data_root übernehmen")
    boot.add_argument("--force", action="store_true", help="vorhandene Dateien überschreiben")

    # Punkt 56: die Gegenrichtung von bootstrap; das Rezept stand vorher als cp-Zeilen im Runbook
    pack_cmd = sub.add_parser(
        "pack", help="aus dem gelaufenen Profil ein Datenpaket für das Repo schreiben"
    )
    pack_cmd.add_argument("target", type=Path, help="Zielordner, etwa snapshots/2014-2020")
    pack_cmd.add_argument("--force", action="store_true", help="vorhandene Dateien überschreiben")
    # Punkt 58: die zweite Quelle des Gremiums als eigenes, kleines Paket
    only = pack_cmd.add_mutually_exclusive_group()
    only.add_argument(
        "--consultations",
        action="store_true",
        help="nur die Beratungsfolge je Dokument packen (raw/beratungsfolge.parquet) statt der "
        "Eingaben eines Laufs",
    )
    # Punkt 68: die neu gelesenen Texte einer Periode, deren Metadaten aus der Referenz kommen
    only.add_argument(
        "--texts",
        action="store_true",
        help="nur den Textstore packen (cache/text/texts.parquet) statt der Eingaben eines Laufs",
    )
    # Fundament F1: der Rohtext für eine Kette ohne PDFs
    only.add_argument(
        "--raw-texts",
        action="store_true",
        help="nur den Rohtextstore packen (cache/text/rohtexte.parquet) statt der Eingaben eines "
        "Laufs",
    )
    # Vorhaben 14: die Anlagen je Drucksache aus dem HTTP-Cache, für Kanten und Antworten
    only.add_argument(
        "--attachments",
        action="store_true",
        help="nur die Anlagen je Drucksache packen (raw/anlagen.parquet), aus dem HTTP-Cache, für "
        "dieses Profil und seine Nachbarperioden",
    )
    # Vorhaben 18: die ähnlichen Dokumente für eine Kette ohne Modell (Pages)
    only.add_argument(
        "--neighbors",
        action="store_true",
        help="nur die ähnlichen Dokumente packen (raw/aehnliche_dokumente_paket.parquet), nach "
        "einem Lauf mit --models; die Vektoren bleiben lokal",
    )
    # Vorhaben 26: die Tabelle Paper x Tagesordnungspunkt aus dem Netzlauf, für Läufe ohne Netz
    only.add_argument(
        "--outcomes",
        action="store_true",
        help="nur die Tabelle Paper x Tagesordnungspunkt packen (raw/tagesordnungspunkte-*.parquet), "
        "aus dem Netzlauf der Sitzungen und Beratungen",
    )
    # Vorhaben 22: die Stadtauszüge der Bedarfsquellen (Synergien 2026-11, Konflikt 11)
    only.add_argument(
        "--need",
        action="store_true",
        help="nur die Stadtauszüge der Bedarfsquellen packen (external/bedarf/) statt der Eingaben "
        "eines Laufs",
    )
    # Startseite: die Straßenpunkte und die Namen der Stadtteile (plan-startseite, § 4.2)
    only.add_argument(
        "--street-points",
        action="store_true",
        help="nur die Straßenpunkte und die Namen der Stadtteile packen (external/startkarte/)",
    )
    # Vorhaben 19: die Politikfelder je Dokument aus dem Klassifikator, der außerhalb läuft
    only.add_argument(
        "--policy-areas",
        action="store_true",
        help="nur die Politikfelder je Dokument packen (processed/politikfelder.parquet), aus der "
        "Vorhersage des Klassifikators (--from)",
    )
    pack_cmd.add_argument(
        "--from",
        dest="source",
        type=Path,
        help="mit --policy-areas: politikfelder.parquet aus 19-politikfelder-training.py "
        "--vorhersage; mit --elections: der Ordner der Ergebnispräsentation (votemanager); mit "
        "--pledges: der Ordner der lokalen Messdaten von Vorhaben 25",
    )
    # Vorhaben 25: das Paket der Zusagen, nur Kennungen und Zählungen, kein Text
    only.add_argument(
        "--pledges",
        action="store_true",
        help="nur das Paket der Zusagen packen (external/versprechen/): Hash der Zusage, Dokument, Partei, "
        "Politikfeld, Vorgang, Rang; kein Satz, kein Absatz, kein Stichwort (--from: messdaten/25-versprechen)",
    )
    # Vorhaben 27: das Wahlpaket, ohne Namen und ohne Kennung
    only.add_argument(
        "--elections",
        action="store_true",
        help="nur das Wahlpaket packen (external/wahl/): Stimmen je Wahlbezirk und Partei, Sitze und "
        "die Deckung des Mandatstyps, ohne Namen und Kennungen (--from: Ergebnispräsentation)",
    )
    # Vorhaben 16: Hausnummer -> Stimm- und Wahlbezirk, aus dem Archiv der Straßenpunkte
    only.add_argument(
        "--addresses",
        action="store_true",
        help="nur das Adresspaket packen (external/adressen/): Straße, Nummer, Zusatz, Stimm- und "
        "Wahlbezirk je Hausnummer aus dem Archiv von street_points, keine Koordinate",
    )

    # Punkt 58: die Abbildung Organisation -> Gremium aus den Daten lernen, nicht raten
    learn = sub.add_parser(
        "learn-bodies",
        help="die Abbildung Organisation -> Gremium aus Beratungsfolge und Drucksachennummer "
        "lernen und als [bodies.organizations] drucken",
    )
    learn.add_argument(
        "--min-documents",
        type=int,
        default=1,
        help="eine Organisation braucht so viele Dokumente mit genau ihr in der Folge (Standard 1)",
    )

    sub.add_parser("export", help="Parquet-Ergebnisse als CSV neben die Parquet-Dateien schreiben")

    reg = sub.add_parser("regress", help="Regression Trefferquote -> Wahlbeteiligung")
    reg.add_argument("--exclude", type=int, nargs="*", default=[], help="Wahlbezirke auslassen")
    reg.add_argument(
        "--varianten",
        action="store_true",
        help="dieselbe Regression je Gewichtungsvariante aus wahlbezirke_gewichtet.parquet",
    )
    reg.add_argument(
        "--controls", action="store_true", help="Tabelle 6: Modelle mit Kontrollvariablen"
    )

    prof = sub.add_parser(
        "profile", help="Schritte erzwungen unter cProfile ausführen; .prof-Datei für snakeviz"
    )
    prof.add_argument("steps", nargs="*", help="Namen (Standard: alle Offline-Schritte)")
    prof.add_argument(
        "--out", type=Path, default=Path("docs/profiling"), help="Verzeichnis der .prof-Dateien"
    )
    prof.add_argument("--top", type=int, default=25, help="Zeilen der Tabelle je Schritt")
    prof.add_argument(
        "--sort", choices=["cumulative", "tottime"], default="cumulative", help="Sortierung"
    )
    prof.add_argument("--online", action="store_true", help="auch Netzschritte profilieren")
    prof.add_argument("--models", action="store_true", help="auch Modellschritte profilieren")
    add_validate_parser(sub)  # Fundament F4
    ml_commands.add_parser(sub)  # Fundament F5: `georep ml status|bench`
    search_command.add_parser(sub)  # Vorhaben 18: `georep search`
    summary_command.add_parser(sub)  # Vorhaben 20: `georep summary`, nur lokal
    policy_areas_command.add_parser(sub)  # Vorhaben 19: `georep policy-areas export <profil>`
    return parser


def _with_fetch_limits(settings: Settings, limit: int | None, max_pages: int | None) -> Settings:
    """``--limit`` und ``--max-pages`` als Settings-Override für einen Lauf.

    Beide zählen zum Fingerprint: ein Lauf mit Grenze hat ein anderes Ergebnis als einer ohne, und
    ``georep status`` soll den betroffenen Schritt danach als „Settings geändert" zeigen.
    """
    update = {
        key: value
        for key, value in (("pdf_limit", limit), ("max_pages", max_pages))
        if value is not None
    }
    if not update:
        return settings
    oparl = settings.sources.oparl.model_copy(update=update)
    sources = settings.sources.model_copy(update={"oparl": oparl})
    return settings.model_copy(update={"sources": sources})


def _with_model_limit(settings: Settings, limit: int) -> Settings:
    """``--limit`` eines Modelllaufs als ``ml.limit``, geprüft wie jeder Wert der Settings.

    ``model_copy`` allein prüft nicht (Review 2026-11-23, Befund 9); ``model_validate`` schon. Im
    Fingerprint steht es nicht: ein Teillauf zeigt sich an den offenen Eingaben im Stamp.
    """
    ml = Ml.model_validate(settings.ml.model_dump() | {"limit": limit})
    return settings.model_copy(update={"ml": ml})


def _cmd_run(args: argparse.Namespace, settings: Settings, layout: Layout) -> int:
    fetching = args.command == "fetch"
    models = getattr(args, "models", False)
    if not fetching and args.limit is not None and not models:
        # Ohne --models begrenzte --limit nichts; ein stiller No-op wäre ein Bedienfehler.
        print("Fehler: --limit gilt nur mit --models (bei `fetch`: PDFs)", file=sys.stderr)
        return 2
    retry = getattr(args, "retry_rejected", False)
    if retry and not models:
        print("Fehler: --retry-rejected gilt nur mit --models", file=sys.stderr)
        return 2
    layout.ensure_dirs()
    PdfStore(layout.pdf_dir).ensure()
    if fetching:
        settings = _with_fetch_limits(settings, args.limit, args.max_pages)
    elif args.limit is not None:
        settings = _with_model_limit(settings, args.limit)
    if retry:
        settings = settings.model_copy(
            update={"ml": settings.ml.model_copy(update={"retry_rejected": True})}
        )
    steps = build_steps(settings, layout)
    default_names = (
        [s.name for s in steps if s.network or s.name in FETCH_OFFLINE_STEPS] if fetching else None
    )
    # Je Schritt eine Zeile, sobald er fertig ist: bricht ein späterer Schritt mit einem
    # Domänenfehler ab, stehen die Zeilen davor schon da (F5, Review 2026-11-23, Befund 5).
    outcomes: list[Outcome] = []
    for step in select_steps(steps, args.steps or default_names):
        outcome = run_step(
            step,
            settings,
            force=args.force,
            dry_run=getattr(args, "dry_run", False),
            online=fetching or args.online,
            models=models,
        )
        print(outcome.line(), flush=True)
        outcomes.append(outcome)
    counts = {
        s: sum(1 for o in outcomes if o.status == s)
        for s in ("ausgeführt", "übersprungen", "geplant", "fehlgeschlagen")
    }
    print(", ".join(f"{n} {s}" for s, n in counts.items() if n))
    return 1 if counts["fehlgeschlagen"] else 0


def _cmd_steps(settings: Settings, layout: Layout) -> int:
    for step in build_steps(settings, layout):
        tag = " [Netz]" if step.network else " [Modell]" if step.models is not None else ""
        names = [p.name for p in step.inputs] + [f"{p.name} (optional)" for p in step.optional]
        print(f"{step.name:<12} <- {', '.join(names) or '(nichts)'}{tag}")
        print(f"{'':<12} -> {', '.join(p.name for p in step.outputs)}")
    return 0


def _cmd_status(args: argparse.Namespace, settings: Settings, layout: Layout) -> int:
    print(
        f"georep {__version__}, Settings-Fingerprint {settings.fingerprint()}, "
        f"Verträge {settings.contracts}"
    )
    files = settings_files(args.settings)
    profile = settings.default_profile
    print(
        f"Settings:   defaults.toml < profiles/{profile}.toml" + "".join(f" < {p}" for p in files)
    )
    period = settings.period
    print(
        f"Periode:    {period.title}, {period.start} bis {period.end or 'offen'}; "
        f"Wahltag {period.election_day}"
    )
    where = (
        f"flach unter {layout.root.resolve()}"
        if not layout.profile
        else f"unter {layout.root.resolve()}"
    )
    print(f"Profil:     {profile} ({settings.city.name}); Daten {where}")
    print(f"cache_root: {layout.cache_root.resolve()}")
    print(f"reference:  {layout.reference_root.resolve()}")
    pdfs = len(list(layout.pdf_dir.glob("*.pdf"))) if layout.pdf_dir.is_dir() else 0
    texts = len(TextStore(layout.texts))
    papers = len(PaperStore(layout.papers).load())
    corpus = (
        pl.scan_parquet(layout.corpus).select(pl.len()).collect().item()
        if layout.corpus.exists()
        else 0
    )
    print(f"Stores:     {papers} Paper, {pdfs} PDFs, {texts} Texte; Korpus: {corpus} Dokumente")
    for step in build_steps(settings, layout):
        try:
            fresh, reason = freshness(step, settings)
            state = "aktuell" if fresh else "offen"
        except ModelError as error:
            # F5: ob ein Modellschritt aktuell ist, weiß nur der Server (Digest). Fehlt er, ist
            # die Frische unbekannt, nicht offen (Review 2026-11-23, Befund 5).
            state, reason = "unbekannt", str(error)
        tag = " [Netz]" if step.network else " [Modell]" if step.models is not None else ""
        print(f"{step.name:<12} {state:<8} {reason}{tag}")
    return 0


def _cmd_profiles(settings: Settings) -> int:
    """Die Paketprofile mit der Stadt, die sie beschreiben; das Standardprofil ist markiert."""
    for name in available_profiles():
        city = load_settings(profile=name, cwd=Path("/nonexistent")).city
        mark = " (Standard)" if name == settings.default_profile else ""
        print(f"{name:<20} {city.name}, AGS {city.ags}{mark}")
    return 0


def _cmd_publish(args: argparse.Namespace, settings: Settings, layout: Layout) -> int:
    """Die Stadtseiten zusammentragen; mit ``--strict-budget`` ist eine zu große Seite ein Fehler.

    Die Zusammenfassung nennt eine Überschreitung immer (Punkt 50). Ob sie den Lauf rot macht,
    entscheidet der Aufrufer: von Hand will man die Seite sehen und die Zahl lesen, in Actions ist
    das Budget eine Zusage (Review 2026-10-14). Die Zeile steht auch im Fehlerfall auf stdout.
    """
    summary = publish_sites(
        settings,
        layout,
        now=dt.datetime.now(dt.UTC),
        commit=current_commit(),
        out=args.out,
    )
    print(summary.line())
    if args.strict_budget and summary.over_budget:
        pages = ", ".join(summary.over_budget)
        report = settings.report
        print(
            f"Fehler: über dem Budget von {report.page_budget_bytes} Byte (Startseite "
            f"{report.start_budget_bytes}, karte.json {report.map_budget_bytes}, "
            f"spalten.html {report.columns_budget_bytes}): {pages}",
            file=sys.stderr,
        )
        return 1
    return 0


def _cmd_paths(settings: Settings, layout: Layout) -> int:
    """Profil und Pfade als ``key=wert``: die eine Quelle für Skripte außerhalb des Pakets.

    Nur ``profile`` darf leer sein (ein von Hand geleerter Ordner, Punkt 52); alle Pfade sind
    absolut, auch wenn es sie noch nicht gibt. ``deploy/bin/georep-monitor.sh`` liest daraus,
    wohin die Seite gehört und wie das Profil heißt, statt beides in der Umgebungsdatei zu
    wiederholen (Option 07). ``base_profile`` ist der Ordner der Hauptperiode derselben Stadt und
    zugleich der Name ihres Profils: damit findet ein Skript, das mit einem Periodenprofil läuft,
    die Hauptseite **dieser** Stadt und nicht die des Standardprofils (Review 2026-10-13).
    """
    entries: dict[str, object] = {
        "profile": layout.profile,
        "base_profile": settings.base_profile,
        "data_root": layout.data_root.resolve(),
        "root": layout.root.resolve(),
        "site": layout.site.resolve(),
        "site_index": layout.site_index.resolve(),
        "cache": layout.cache.resolve(),
        "pdf_dir": layout.pdf_dir.resolve(),
        "pdf_manifest": layout.pdf_manifest.resolve(),
        "text_store": layout.texts.resolve(),
        "raw_text_store": layout.raw_texts.resolve(),  # Fundament F1
        "papers": layout.papers.resolve(),
        "processed": layout.processed.resolve(),
    }
    for key, value in entries.items():
        print(f"{key}={value}")
    return 0


def _cmd_bootstrap(args: argparse.Namespace, settings: Settings, layout: Layout) -> int:
    report = bootstrap_from_settings(layout, settings, force=args.force)
    print(report.summary())
    return 0


def _cmd_pack(args: argparse.Namespace, settings: Settings, layout: Layout) -> int:
    """Das Datenpaket schreiben und die Prüfsummentabelle drucken (Punkt 56).

    Die Tabelle steht immer auf stdout, auch wenn ein vorhandenes README nicht angefasst wurde:
    dann gehört sie von Hand hinein, und nur dort weiß ein Mensch, wo. Mit ``--consultations``
    entsteht statt der Eingaben eines Laufs nur die Beratungsfolge je Dokument (Punkt 58), mit
    ``--texts`` nur der Textstore (Punkt 68), mit ``--raw-texts`` nur der Rohtextstore
    (Fundament F1), mit ``--attachments`` nur die Anlagen je Drucksache (Vorhaben 14), mit ``--neighbors`` nur die
    ähnlichen Dokumente (Vorhaben 18), mit ``--outcomes`` nur die Tabelle Paper ×
    Tagesordnungspunkt (Vorhaben 26), mit ``--need`` nur die Stadtauszüge der Bedarfsquellen
    (Vorhaben 22), mit ``--street-points`` nur die Straßenpunkte und Namen der Stadtteile
    (Startseite), mit ``--addresses`` nur das Adresspaket (Vorhaben 16), mit ``--policy-areas
    --from <datei>`` nur die Politikfelder je Dokument (Vorhaben 19), mit ``--pledges --from <ordner>``
    nur das Paket der Zusagen (Vorhaben 25).
    """
    sourced = args.policy_areas or args.elections or args.pledges
    if sourced or args.source is not None:
        if not (sourced and args.source is not None):
            print(
                "Fehler: --policy-areas, --elections und --pledges brauchen --from, und umgekehrt",
                file=sys.stderr,
            )
            return 2
        packer = (
            pack_elections
            if args.elections
            else pack_pledges
            if args.pledges
            else pack_policy_areas
        )
        report = packer(layout, settings, args.target, source=args.source, force=args.force)
        print(report.line())
        print(report.table(), end="")
        return 0
    write = (
        pack_consultations
        if args.consultations
        else pack_texts
        if args.texts
        else pack_raw_texts
        if args.raw_texts
        else pack_attachments  # Vorhaben 14
        if args.attachments
        else pack_neighbors  # Vorhaben 18
        if args.neighbors
        else pack_outcomes  # Vorhaben 26
        if args.outcomes
        else pack_need
        if args.need
        else pack_street_points  # Startseite
        if args.street_points
        else pack_addresses  # Vorhaben 16
        if args.addresses
        else pack
    )
    report = write(layout, settings, args.target, force=args.force)
    print(report.line())
    print(report.table(), end="")
    return 0


def _cmd_learn_bodies(args: argparse.Namespace, settings: Settings, layout: Layout) -> int:
    """Die Abbildung Organisation -> Gremium drucken, wie sie aus den Daten folgt (Punkt 58).

    Ein Befehl und kein Skript unter ``docs/``, weil er je Stadt läuft, die Pfade aus dem Profil
    nimmt und mit ``--profile`` dieselbe Naht hat wie jeder andere Schritt; ein Skript müsste
    Profil und Layout ein zweites Mal verdrahten. Geschrieben wird nichts: der TOML-Block kommt
    von Hand ins Profil, so wie die Aliastabelle aus Punkt 57.
    """
    report = learn_bodies(layout, settings, min_documents=args.min_documents)
    print(report.text(), end="")
    return 0


def _cmd_export(layout: Layout) -> int:
    written = export_csv(layout)
    for path in written:
        print(path)
    print(f"{len(written)} CSV-Dateien geschrieben")
    return 0


def _cmd_profile(args: argparse.Namespace, settings: Settings, layout: Layout) -> int:
    layout.ensure_dirs()
    PdfStore(layout.pdf_dir).ensure()
    steps = build_steps(settings, layout)
    names = args.steps or [
        s.name for s in steps if not s.network and (s.models is None or args.models)
    ]
    for step in select_steps(steps, names):
        result = profile_step(
            step,
            settings,
            args.out,
            online=args.online,
            models=args.models,
            top=args.top,
            sort=args.sort,
        )
        print(result.outcome.line())
        if result.path is not None:
            print(result.table, end="")
            print(f"Profil: {result.path}; Anzeige: uv run snakeviz {result.path}")
    return 0


def _print_controls(layout: Layout) -> int:
    """Tabelle 6 aus ``processed/regression_kontrollen.parquet``, je Modell und Stichprobe."""
    if not layout.controls.exists():
        raise MissingInputError(
            f"{layout.controls} fehlt; `georep run context controls` rechnet die Modelle."
        )
    table = pl.read_parquet(layout.controls)
    for (model, sample), rows in table.group_by(["modell", "stichprobe"], maintain_order=True):
        first = rows.row(0, named=True)
        print(
            f"{model} ({sample}): n={first['n']}, k={first['k']}, R²={first['r2']:.4f}, "
            f"korrigiert {first['r2_adj']:.4f}, F-p={first['f_p']:.5f}"
        )
        for row in rows.iter_rows(named=True):
            vif = "" if row["vif"] is None else f" VIF={row['vif']:.2f}"
            print(
                f"  {row['term']:<22} {row['koeffizient']:>12.4f} {row['standardfehler']:>10.4f}"
                f" p={row['p']:.5f}{vif}"
            )
    return 0


def _cmd_regress(args: argparse.Namespace, settings: Settings, layout: Layout) -> int:
    if args.controls:
        return _print_controls(layout)
    results = pl.read_parquet(layout.results)
    print("alle:", regress(results).summary())
    exclude = args.exclude or list(settings.analysis.exclude_districts)
    if args.exclude:
        print(f"ohne {args.exclude}:", regress(results, exclude=args.exclude).summary())
    if args.varianten:
        # Option 06: die Sensitivitätstabelle der Berichtsseite als Text, ohne die Seite zu bauen.
        rows = sensitivity_rows(
            pl.read_parquet(layout.weighted),
            results,
            settings.weights,
            exclude,
            settings.topics.k > 0,
            places=settings.places,
        )
        width = max((len(row.name) for row in rows), default=0)
        for row in rows:
            both = [
                f"{name}: {part.summary()}" if part else f"{name}: ohne Streuung"
                for name, part in (
                    ("alle", row.pair.all if row.pair else None),
                    (f"ohne {exclude}", row.pair.without if row.pair else None),
                )
                if part or name == "alle"
            ]
            rho = f", rho={row.rho:.3f}" if row.rho is not None else ""
            print(f"{row.name:<{width}} Summe {row.total:>9.1f}; " + "; ".join(both) + rho)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    profile = args.profile
    if args.command == policy_areas_command.COMMAND:  # Vorhaben 19: das Profil ist ein Argument
        profile = policy_areas_command.profile_of(args)
        if profile is None:
            print(
                f"Fehler: --profile {args.profile} widerspricht {args.areas_profile}",
                file=sys.stderr,
            )
            return 2
    try:
        settings = load_settings(explicit=args.settings, profile=profile)
        _setup_logging(settings.log_level)
        configure_contracts(settings.contracts)
        layout = Layout.from_settings(settings)
        if args.command in ("run", "fetch"):
            return _cmd_run(args, settings, layout)
        if args.command == "steps":
            return _cmd_steps(settings, layout)
        if args.command == "status":
            return _cmd_status(args, settings, layout)
        if args.command == "profiles":
            return _cmd_profiles(settings)
        if args.command == "publish":
            return _cmd_publish(args, settings, layout)
        if args.command == "paths":
            return _cmd_paths(settings, layout)  # Option 07
        if args.command == "bootstrap":
            return _cmd_bootstrap(args, settings, layout)
        if args.command == "pack":
            return _cmd_pack(args, settings, layout)  # Punkt 56
        if args.command == "learn-bodies":
            return _cmd_learn_bodies(args, settings, layout)  # Punkt 58
        if args.command == "export":
            return _cmd_export(layout)
        if args.command == "regress":
            return _cmd_regress(args, settings, layout)
        if args.command == "profile":
            return _cmd_profile(args, settings, layout)
        if args.command == "validate":
            return run_validate(args, settings, layout)  # Fundament F4
        if args.command == "ml":
            return ml_commands.run(args, settings, layout)  # Fundament F5
        if args.command == "search":
            return search_command.run(args, settings, layout)  # Vorhaben 18
        if args.command == "summary":
            return summary_command.run(args, settings, layout)  # Vorhaben 20
        if args.command == policy_areas_command.COMMAND:
            return policy_areas_command.run(args, settings, layout)  # Vorhaben 19
    except (GeorepError, FileNotFoundError) as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
