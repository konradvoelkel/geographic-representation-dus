# Arbeitsregeln für dieses Repo

Aufbau: `docs/architecture.md`. Gründe und verworfene Alternativen: `docs/decisions.md`. Stand und Bekanntes:
`STATUS.md` (STATUS trägt nur den Stand; Verlauf ins CHANGELOG). Der Ausbau in acht Optionen ist
abgeschlossen (`docs/plan-ausbau-2026-10.md`, Supervisor und Unteragenten, 2026-10-12; Pläne und Abnahmen
unter `docs/plans/`, Fragen an Konrad in `docs/plans/fragen.md`, für die Vorverarbeitung 2026-11 in
`docs/plans/fragen-2026-11.md`). Die Vorverarbeitung 2026-11 (`docs/plan-vorverarbeitung-2026-11.md`)
und ihre Phase „Zeigen“ (`docs/plan-zeigen-2026-11.md`) sind am 2026-11-28 abgeschlossen, Bericht in
`docs/plans/bericht-zeigen-2026-11.md`; Stand je Vorhaben in `docs/plans/README.md`, was wartet, in § 10 des
Plans der Phase und im Rückstand. Rückstand für das nächste Vorhaben: `docs/todo.md`. Die Berichtsseite ist gebaut und über
GitHub Pages veröffentlicht (`docs/plan-report-2026-10.md`, abgeschlossen am 2026-10-11). Der Umbau 2026-10 ist
abgeschlossen; sein
Plan liegt historisch unter `docs/development-plan-2026-10.md`, der Befund davor in `docs/baseline-2026-10-10.md`.
Maßstab für Stil und Vorgehen sind die Kapitel Brownfield, Code-Qualität, Testing, Profiling und Design by
Contract des eipy-Skripts.

## Einstieg in eine neue Sitzung

1. `git switch main && git pull`. Gearbeitet wird direkt auf `main`, keine Branches (Konrad, 2026-10-11);
   `main` trägt den letzten Tag (`v0.54.0` am 2026-12-03). Die Ausnahme der acht Ausbau-Branches `feat/NN-name`
   in Worktrees auf xtraspace (Konrad, 2026-10-11) ist mit dem Merge aller acht am 2026-10-12 beendet; Worktrees,
   Venvs und Branches sind entfernt. Die zweite Ausnahme (Konrad, 2026-11-23: Unteragenten auf `feat/NN-name`
   und `fund/FN-name` in Worktrees unter `/media/konrad/xtraspace/georep/worktrees/` für die Vorverarbeitung
   nach `docs/plan-vorverarbeitung-2026-11.md`) ist **am 2026-11-26 beendet**; Worktrees, Venvs und Branches
   sind entfernt. **Dritte Ausnahme (Konrad, 2026-11-27)**: für die Phase „Zeigen“ nach
   `docs/plan-zeigen-2026-11.md` arbeiten Bau-Agenten wieder auf `feat/NN-name` und `fund/VN-name` in Worktrees
   (`scripts/worktree_anlegen.sh`, Wurzel `/media/konrad/xtraspace/georep/worktrees/`), je mit eigenem Venv;
   nur der Supervisor merged nach `main`. **Beendet am 2026-11-28** mit dem Abschluss der Phase; Worktrees,
   Venvs und Branches sind entfernt. Stand je Vorhaben: `docs/plans/README.md`.
2. Auf Konrads Rechner vor allem anderen, weil die Primärplatte voll ist:
   `export UV_PROJECT_ENVIRONMENT=/media/konrad/xtraspace/venvs/georep UV_CACHE_DIR=/media/konrad/xtraspace/uv-cache`;
   `settings.local.toml` (gitignored, vorhanden) zeigt `data_root` und `cache_root` auf `/media/konrad/xtraspace/georep/`;
   die Unterordner kommen vom Profil, nicht von dort — jeder Lauf liegt unter `data_root/<profil>/` und
   `cache_root/<profil>/`, die Hauptperiode seit dem 2026-10-13 unter `duesseldorf/` (Punkt 52), nur
   `http.sqlite` bleibt geteilt. Veröffentlicht wird `data_root/site/`, das `georep publish` füllt.
3. `uv sync && uv run nox && uv run pytest -m slow`: alles grün ist der Ausgangspunkt, sonst zuerst das klären.
4. Lesen: `STATUS.md` (Stand, Bekanntes), `docs/architecture.md` für den betroffenen Teil, `docs/decisions.md`,
   bevor eine Entscheidung dort umgestoßen wird. Für die Berichtsseite: `docs/plan-report-2026-10.md`, § 8 nennt
   die Reihenfolge; was die Vorhaben der Vorverarbeitung auf der Seite zeigen (Stufe 3), regelt
   `docs/plan-vorverarbeitung-2026-11.md`, § 8. Die Lehren aus dem Umbau stehen unten unter „Commits" und „Arbeitsweise".
5. Push geht per SSH; in nicht-interaktiven Sitzungen hält der Keyring-Agent den Schlüssel:
   `SSH_AUTH_SOCK=/run/user/1000/gcr/ssh git push`. Das gh-Token hat keinen `workflow`-Scope.

## Befehle

```bash
uv sync                      # Umgebung aus uv.lock
uv run nox                   # lint, typecheck, deps, test
uv run pytest -m slow        # Kette über die volle Referenz, Vergleich mit der Arbeit
uv run georep bootstrap && uv run georep run && uv run georep status   # run endet mit der Berichtsseite data/duesseldorf/site/index.html
# alle Profile in der Folge von pages.yml (seit 0.27.0): duesseldorf, duesseldorf-2014, duesseldorf-2025, dann duesseldorf-vergleich (liest beide Perioden), moenchengladbach; nach einem Update mit neuem Paket einmal `georep bootstrap` je Profil
uv run georep profiles       # Stadtprofile im Paket; --profile <slug> waehlt eines (sonst GEOREP_PROFILE, sonst default_profile)
uv run georep publish        # Stadtseiten nach data/site/ zusammentragen (erste Stadt an die Wurzel), vergleich.html bauen
uv run georep paths          # Profil und Pfade als key=wert; Skripte und Workflows lesen sie hier, nie von Hand
uv run georep fetch opendata # der einzige schnelle Netzschritt; alles andere dauert Stunden
GEOREP_COUNCIL__ENABLED=true uv run georep fetch meetings consultations persons   # OParl-Sitzungen, Beratungen, Personen (Fundament F6, Punkt 70); Probe und Lauf in docs/runbook-sitzungen.md
GEOREP_CONTEXT__NEED__FETCH=true uv run georep fetch need_data   # Bedarfsdaten (Vorhaben 22, Punkt 80), rund 105 MB, nur mit dem Schalter; sonst kommen sie aus snapshots/*-bedarf/
uv run georep run --models    # Modellschritte über ollama (Punkt 72); ohne den Schalter heißen sie „Modelle aus"; `georep ml status` zeigt Modelle und Caches. Die GPU ist geteilt: jeder Modelllauf unter `flock /media/konrad/xtraspace/georep/gpu-queue/gpu.lock`
uv run georep search "<frage>"  # lokale Suche (Vorhaben 18, Punkt 77): --method embedding|hybrid|bm25; prüft `ml.gpu_lock` aus settings.local.toml nicht blockierend, bei belegter GPU BM25
uv run georep ml bench <modell> --n 20   # Durchsatz eines Modells; Zahlen nach docs/profiling/README.md
uv run georep summary <drucksache|id>   # Kurzfassung lokal lesen (Vorhaben 20, Punkt 83); der Schritt ist überall aus, einschalten nur für eine Messung mit GEOREP_SUMMARIES__ENABLED=true
uv run georep validate sample|tasks|import|merge|score <vorhaben>   # Validierung mit zwei KI-Kodierern (Fundament F4, docs/validierung.md)
uv run georep --profile <p> pack <ziel>   # Gegenrichtung von bootstrap: aus dem gelaufenen Profil ein Datenpaket ins Repo (Punkt 56); bricht ab, wenn eine Eingabe fehlt oder der Textstore Fremdzeilen traegt; `--consultations`, `--texts` und `--raw-texts` packen nur die Beratungsfolge, den Textstore beziehungsweise den Rohtextstore (Punkte 58, 68, 73), `--attachments`, `--neighbors`, `--outcomes` und `--need` die Pakete der Vorhaben 14, 18, 26 und 22; die Liste aller Pakete steht in docs/technik.md, § 3
uv run ruff check . && uv run ruff format --check .
uv run mypy                  # strict für alles
uv run nox -s bench          # heiße Pfade gegen die gespeicherte Baseline; der erste Lauf legt sie nur an
uv run georep profile index  # echter Schritt unter cProfile; .prof nach docs/profiling/, Zahlen ins README dort
uv run nox -s verify         # crosshair über die reinen Funktionen mit Verträgen, mindestens zehn Minuten; wöchentlich auch in .github/workflows/quality.yml
uv run nox -s mutate         # pytest-gremlins je Modul (MUTATION_SCOPE); `-- fast` sind die acht schnellen, kein Gate
uv tree --frozen --outdated --depth 1 && uv audit --frozen   # was veraltet ist und was eine Sicherheitsmeldung hat; beides liest nur
```

Settings: `src/georep/defaults.toml` ist die stadtneutrale Quelle, `src/georep/profiles/<slug>.toml` die
Stadt (Endpunkte, Spalten, Ausschlussliste, Quellen mit Lizenz); rechnerspezifisches (Pfade auf xtraspace)
gehört in `settings.local.toml`, nie in die Defaults. Neue Parameter bekommen dort einen Kommentar mit dem
Warum. Kein Stadtwort im Code: `tests/unit/test_report_city.py` prüft das mit einem grep-Test.

Bei Konrad liegen Umgebung und Cache auf xtraspace: `UV_PROJECT_ENVIRONMENT` und `UV_CACHE_DIR`
setzen (siehe `FORK-NOTES.md`), sonst legt uv `.venv` im Repo an.

## Nie

- `georep fetch` ohne Not auf dem vollen Datensatz: Metadaten und 19108 PDFs dauern Stunden. `fetch opendata` ist der einzige schnelle Netzschritt.
- In `reference/` schreiben. `Layout.guard_writable` verweigert es; Tests arbeiten in `tmp_path` mit `Layout(tmp/data, tmp/cache, mini_root)`.
- In `context/` schreiben oder die Dateien formatieren: Portaldateien, unverändert gespeichert, mit SHA-256 im README. `Layout.guard_writable` verweigert das Schreiben, die pre-commit-Hooks lassen den Ordner aus.
- In `snapshots/` schreiben, außer mit `georep pack`: die eingefrorenen Eingaben der Perioden (`2014-2020`, `2025`), wie `reference/` nur lesbar. `Layout.guard_writable` verweigert jeden Pfad darunter, die pre-commit-Hooks lassen den Ordner aus, und Größe wie SHA-256 jeder Datei stehen im README daneben (Punkt 56). Dasselbe gilt für `reference/moenchengladbach/`.
- `pre-commit run --all-files` über `reference/` oder `tests/fixtures/`.
- pandas, geopandas, osmnx: die nox-Session `deps` verbietet sie im Lockfile. Tabellen sind Polars, Dateien Parquet, Geometrie shapely und pyproj; alles ist typisiert und besteht `mypy --strict`.
- Netztests in CI. Der OParl-Server braucht 85 s pro Seite; Netztests tragen den Marker `network` und laufen nur von Hand. Netz in Unit-Tests kommt über das `Transport`-Protokoll aus `georep.http` und die Fake-Session in `tests/fakes.py` mit den aufgezeichneten Antworten in `tests/fixtures/http/`; OParl-JSON wird mit `georep.oparl` geparst, nie mit `.get()`-Ketten.
- Die Dateien unter `tests/fixtures/mini/expected/` neu erzeugen: sie sind der Golden Master aus dem Altcode (Tag `v0.2.0`), siehe `tests/fixtures/mini/README.md`.
- `deal.pure` oder `deal.has()` auf rekursive Funktionen oder in heiße Schleifen: der Patcher ist nicht reentrant und patcht prozessweit. `deal.inv` auf Stores, deren Methoden je Dokument laufen.

## Commits

- Eine Refactoring-Sorte pro Commit. Formatierung und Modernisierung sind je ein eigener Commit und stehen in `.git-blame-ignore-revs`. Keine inhaltliche Änderung fährt mit.
- Betreff im Imperativ, rund 50 Zeichen, kein Punkt; der Body sagt, warum, mit Datum und Fehlertext, wenn es einen gab.
- Nach jedem Commit `uv run nox`. Wird der Golden Master rot, war es kein Refactoring: zurücknehmen und bewusst entscheiden.
- Verhaltensänderungen zuerst mit rotem Test, dann die Änderung. **Test und Änderung gehen in einen
  Commit, wenn der Body den roten Lauf mit Exit-Code und Testnamen belegt** (Entscheidung vom
  2026-10-13; so gilt beides zugleich: der rote Test zuerst und jeder Commit auf `main` allein grün —
  ein eigener Commit nur für den roten Test wäre ein roter Commit auf `main`). Das ist die Praxis seit
  dem 2026-10-12, und ein Review darf sie nicht als Verstoß werten.
- Eine Eigenschaft, die für alle Eingaben gilt, wird ein hypothesis-Test in `tests/property/`, kein Beispieltest; wer den Matcher ersetzt, misst sich an `tests/property/oracle_matcher.py`. Snapshots (`syrupy`) nur für kleine, stabile Ausgaben und nie blind mit `--snapshot-update` erneuern.
- Direkt auf `main`: nach jedem Commit `uv run nox`, dann Push; CI über die Actions-REST-API prüfen (`gh run list` liefert für dieses Repo leer). Tag bei Versionssprung; Versionen stehen in `pyproject.toml`, `src/georep/__init__.py` und `uv.lock` (`uv lock`), jede mit einer Zeile im `CHANGELOG.md`. So hat Konrad es am 2026-10-11 angewiesen.
- Prüfschritte in Skripten nie hinter eine Pipe stellen (`uv run pytest | tail`): die Pipe frisst den Exit-Code, und am 2026-10-11 landeten so zwei rote Commits. Erst der Befehl allein, dann die Ausgabe ansehen.
- Abhängigkeiten je Name heben (`uv lock --upgrade-package <name>`), eine Sorte je Commit, nie ein nacktes
  `uv lock --upgrade` als erster Schritt. Was Zahlen rechnet (polars, numpy, scipy, scikit-learn, shapely, pyproj),
  bekommt einen A/B-Bau aller Seiten aus den Datenpaketen gegen den alten Stand, pydantic einen Vergleich der
  Fingerprints. pypdf steht auf genau einer Version (`pypdf==7.1.0`): der Extraktorname trägt sie, eine neue
  kommt erst nach einer Messung an den lokalen PDFs, und danach werden die Pakete neu gepackt
  (`docs/decisions.md`, Punkte 66 und 67, 2026-11-16). Ein
  Release, das jünger als ein Tag ist, bleibt liegen. `verify`, `alone` und `mutate` sieht der Push-CI nicht:
  wer hypothesis, crosshair oder pytest-gremlins hebt, fährt sie von Hand.
- Entscheidungspunkte in `docs/decisions.md` bekommen ihre Nummer beim Merge, nicht auf dem Branch: parallel
  laufende Branches vergeben sonst dieselbe Nummer, und `feat/esri-identify` musste seinen Punkt zweimal
  umnummerieren (59, 62, 65 am 2026-10-14).

## Arbeitsweise, gelernt im Umbau 2026-10

- `set -e` greift in der zsh dieser Umgebung nicht zuverlässig; jede Prüfung bekommt eine eigene Exit-Code-Abfrage (`cmd || exit 1`).
- Textersetzungen im Code auf den Wortlaut aufsetzen, den Ruff zuletzt formatiert hat (vorher `grep -n`), sonst scheitern Anker, und eine halb angewandte Änderung bleibt liegen. Nach `ruff format` ändern sich Umbrüche.
- `ruff format` muss auch `noxfile.py` und andere Python-Dateien außerhalb von `src` und `tests` einschließen (`ruff format .`).
- Ein Golden-Master-Vergleich über Labels oder Namen muss die Eindeutigkeit prüfen (Wikidata: „Itter" ist Stadtteil und Bach, ein Objekt kann zwei Koordinaten haben); über URL oder ID vergleichen.
- Wenn die Laufzeit einer Suite sich plötzlich vervielfacht, ist meist ein neuer I/O-Pfad schuld (19108 Dateien mit fsync kosteten 143 s); erst messen, dann die Struktur ändern.
- mutmut 3 forkt und blockiert mit Polars (`docs/mutation-2026-10-11.md`); Polars-Threads nicht nur für ein Werkzeug drosseln.
- `.gitignore` kennt keine Kommentare hinter dem Muster; git liest sie als Teil des Musters, und die Zeile ignoriert nichts (so lagen `/data/` und `mutants/` bis 2026-10-11 offen). Kommentare auf eigene Zeilen, danach `git check-ignore -v`.
- Ein Test darf nicht von der Laufzeit abhängen: ob ein Funktionsname in einer Top-N-Profiltabelle steht, wechselt unter xdist von Lauf zu Lauf (rot am 2026-10-11). Den äußersten Frame oder die Sortierzeile prüfen.
- pytest-benchmark: `--benchmark-compare-fail` ohne gespeicherten Lauf ist ein Bedienfehler (Exit 4); die nox-Session `bench` prüft `.benchmarks/` vorher. Die CPU-Taktfrequenz schwankt zwischen Läufen, darum ist die `machine_info`-Warnung gefiltert. Eine Schwelle erst nach gemessenem Rauschen setzen: 10 % im Minimum schlugen bei 1-ms-Polars-Stufen ohne Codeänderung an (12,7 %), 20 % liegen über allem Gemessenen. Bei Fremdlast schlagen alle Polars-Benches zugleich um das Vier- bis Fünffache an (2026-10-15, `tracker-miner-fs` auf vier Kernen): dann den Baseline-Commit in einem eigenen Worktree gegen dieselbe Baseline messen; zeigt er dieselben Ausreißer, ist es die Maschine, und der verfälschte Lauf fliegt aus `.benchmarks/`.
- Messungen stehen datiert in `docs/profiling/README.md`, `.prof`-Dateien und `.benchmarks/` bleiben lokal. Ein Profil des echten Schritts (`georep profile`) vor jedem Nachbau; cProfile verdreifacht die Zeit reiner Python-Bibliotheken (pypdf), die Verteilung stimmt trotzdem.
- `georep fetch pdfs --limit N` schreibt `pdf_limit` in den Settings-Fingerprint des Stamps; `status` zeigt `pdfs` danach als „offen: Settings geändert". Das ist richtig, nicht kaputt. Umgekehrt gilt ein zweiter Aufruf mit demselben `--limit` als aktuell und holt nichts: wer in Blöcken abruft, ruft jeden Block mit `--force` auf (`--limit` zählt neue PDFs je Lauf) und schließt ohne `--limit` ab (2026-11-17, ein Abrufskript lief ohne `--force` nach dem ersten Block in den Abschluss).
- deal (Phase 6): `deal.raises` vergleicht exakte Typen, keine Unterklassen (`requests.RequestException` deckt `HTTPError` nicht ab); darum wandeln Fetcher Netzfehler in `NetworkError`. `deal.has()`/`deal.pure` patchen `socket.socket` und `sys.stdout` prozessweit und sind nicht reentrant: rekursive Funktionen bekommen `deal.safe`, sonst bleibt der Patch stehen (2026-10-11, `deep_merge`). Das mypy-Plugin `deal.mypy` modelliert `result` in `ensure` als positionalen Parameter; Validatoren mit optionalen Argumenten werden benannte Funktionen und stehen vor dem ganzen Decorator-Stapel, nie dazwischen. Prädikate für Verträge liegen in `georep.contracts`.
- `deal.cases` läuft ohne Beispiel-Datenbank: ein Gegenbeispiel kann im nächsten Lauf fehlen, hypothesis druckt den Reproduktions-Blob. `check_types=False`, weil typeguard nicht installiert ist. `nox -s verify` (crosshair) braucht mindestens zehn Minuten (37 Ziele, elf Minuten gemessen 2026-10-15; drei Minuten waren es bei zehn Zielen; am 2026-11-26 sind es 62 Ziele, die Laufzeit ist seitdem nicht gemessen); „Not confirmed" ist kein Befund.
- `except OSError, TimeoutExpired:` ohne Klammern ist seit Python 3.14 gültig (PEP 758), und `ruff format` schreibt
  es so; das System-`python3` ist 3.12 und meldet dafür einen Syntaxfehler. Prüfungen laufen nur über `uv run`
  (am 2026-10-12 hielt ein Agent die Form für kaputt und „reparierte" sie).
- Commit-Messages in der zsh nicht mit deutschen Anführungszeichen „…" schreiben: das schließende Zeichen ist ein ASCII-`"` und beendet den String (2026-10-11, nichts wurde ausgeführt).

Arbeitsregeln, die bis zum 2026-10-13 in `STATUS.md` unter „Bekannt" standen und dort als Fakten
über das System gelesen wurden (`docs/absicherung-2026-10.md`, § 4). Die Zahlen und Befunde dazu
bleiben in `STATUS.md` und in den datierten Dokumenten unter `docs/`.

- **Ein Join legt die Zeilenfolge nicht fest, auch ein linker nicht**: nach dem Join sortieren (oder `maintain_order=True`), alles aus demselben Frame lesen, die Folge als Nachbedingung festschreiben -- sonst wechselt ein letztes Bit von Lauf zu Lauf (2026-10-13).
- **Jeder `Step` bekommt seine Schema-Version aus der Konstante des Moduls, das die Datei schreibt**: ohne sie bleibt er bei 1, und `stamp_mismatch` meldet „Schema geändert" nie (`tests/unit/test_pipeline_steps.py`, 2026-10-13).
- **Ein Test prüft die Stelle, die er meint, nicht das ganze Dokument**: ein `data-value` enthält „2025" zufällig, der Literaturabschnitt zitiert fremde Jahre (`without_literature` in `tests/conftest.py`), und ein Markup-Anker darf das schließende `>` nicht mitnehmen (2026-10-13).
- **Eine Abschnittsvorlage, die an einem Modellteil hängt, beginnt mit `{% if model.… %}`**; ein `{% from … import %}` davor macht den Abschnitt für `test_report_render.py` zur Pflicht (2026-10-13).
- **Eine CSS-Klasse, die ein Umschalter tauscht, bedeutet auf jeder Fläche dasselbe** und steht darum im Rahmen, nicht im Abschnitts-CSS (2026-10-13, mit headless Chrome gefunden, nicht von einem Test).
- **Einen neuen Test einmal allein starten**, oder `uv run nox -s alone` für die ganze Suite (2026-10-12).
- **Nach einem Rebase die `def`-Zahlen je Datei vergleichen**: beim Merge der acht Optionen endeten an rund zwölf Stellen beide Konfliktseiten mitten in einer Funktion (2026-10-12).
- **Überlebende Mutanten in Vertrags-Lambdas werden nicht nachgezogen** (`docs/decisions.md`, Punkt 12); „äquivalent" dagegen will nachgerechnet werden — eine falsche Behauptung stand am 2026-10-12 schon in einer Notiz.
- **Mutationsziele je Modul messen**, nie alles in einer Sitzung: `nox -s mutate -- <schlüssel>` nimmt die Testdateien des Moduls aus `MUTATION_SCOPE`, denn ohne Abdeckungsdaten läuft jeder Mutant gegen **alle** übergebenen Tests (`docs/mutation-2026-10-13.md`). `analysis/topics.py` bleibt draußen: NMF je Mutant.
- **Golden-Master-Tests über das Themenmodell prüfen Invarianten, nicht Zahlen**: es ist nur je Rechner und je Thread-Zahl reproduzierbar (2026-10-12).
  Dasselbe gilt für alles, was an den Klassen des Ausschussklassifikators hängt (Punkt 45): der Solver
  hält je Rechner an anderer Stelle an, auf dem CI-Rechner lag ein Dokument in einem anderen Ausschuss,
  und lokal war der Test in jeder Thread-Einstellung grün (2026-11-26, `test_need_numbers.py`, Punkt 80).
- **`pytest.approx` über Zeilentupel ist kein Toleranzvergleich**: bis pytest 9.1 fiel es je Tupel still auf
  exakte Gleichheit zurück, seit 9.2 ist es ein TypeError. Schlüssel exakt, Zahlen als flache Liste unter
  `approx` (2026-11-15, `test_crosswalk_areas.py`).
- **Die zsh dieser Umgebung zerlegt `$VAR` nicht in Wörter und expandiert `--include=*.py` als Glob**: Listen
  als Array oder in einem bash-Skript, Muster in Anführungszeichen (2026-11-15, zwei verlorene Läufe).
- **Bau-Agenten bekommen je einen eigenen Unterordner im Scratchpad**: sie teilen das der Sitzung, und am
  2026-11-27 überschrieb ein Agent die Skripte eines anderen. Eine Warteschleife wartet auf einen
  Exit-Code, den der Lauf selbst in seine Datei schreibt, nie auf „passed“: bei `pytest -q` steht das Wort
  nicht da, und drei solche Schleifen liefen bis zu 23 Stunden (2026-11-28).
- **Eine Zahl in einem Test rundet wie die Seite**: `format_de` setzt U+202F als Tausendertrenner und ein Komma als Dezimaltrenner, eine Erwartung mit `"2.000"` ist also rot (2026-10-13).
