# Architektur

Stand 2026-11-26, `v0.32.0`. Diese Datei beschreibt, was das Programm ist und wie es gebaut ist. Warum es so
gebaut ist, steht mit den verworfenen Alternativen in [decisions.md](decisions.md); was sich aus Nutzersicht
geändert hat, in [../CHANGELOG.md](../CHANGELOG.md); der Befund vor dem Umbau in
[baseline-2026-10-10.md](baseline-2026-10-10.md); Messwerte datiert in [profiling/README.md](profiling/README.md).
Der Entwicklungsplan, der zu diesem Stand geführt hat, liegt abgeschlossen unter
[development-plan-2026-10.md](development-plan-2026-10.md).

## Aufgabe

Düsseldorf hat 41 Kommunalwahlbezirke aus 306 Stimmbezirken. Für jeden Wahlbezirk entsteht ein Wörterbuch aus
Straßennamen (OpenStreetMap) und Orten (Wikidata, Wikipedia); die 19 108 Ratsdokumente der Wahlperiode
2020 bis 2025 aus dem Ratsinformationssystem (OParl) werden danach durchsucht; je Bezirk zählt die Menge der
Dokumente mit mindestens einem Treffer, geteilt durch die Wahlberechtigten, als Trefferquote; eine lineare
Regression setzt sie zur Wahlbeteiligung der Kommunalwahl 2025 in Beziehung. Die Ergebnisse der
Bachelorarbeit (Tabelle 5) werden auf alle Stellen reproduziert; der Datensatz der Arbeit liegt eingefroren
unter `reference/`.

## Paket `georep`

Ein Paket, `src/georep/`, vollständig typisiert (`mypy --strict` mit deal-Plugin), Polars für Tabellen,
shapely und pyproj für Geometrie, Parquet für alles Abgeleitete.

| Modul | Aufgabe |
|---|---|
| `settings` | `defaults.toml` (stadtneutral) im Paket, darüber das Profil `profiles/<slug>.toml` (gewählt mit `--profile`, `GEOREP_PROFILE` oder `default_profile`, mit `base` auf einem anderen Profil aufbauend), darüber `settings.toml`, `settings.local.toml`, `--settings`, Umgebung `GEOREP_*`; pydantic-settings, unbekannte Schlüssel sind ein Fehler; `fingerprint()` der ergebnisrelevanten Parameter; `profile` (Ordnername je Stadt oder Periode, nicht im Fingerprint), `period.end` optional mit `election` als Wahltag, `analysis.exclude_districts` (Ausreißer von Tabelle 5), `originators` (Muster und Parteien für den Urheber, Option 04; `admin_types`, `citizen_types` und, seit Punkt 59, `fraction_types` und `person_types` sind die Dokumentarten, die die Klasse allein entscheiden; `letterhead_markers` steht seit Punkt 62 vor ihnen allen), `context` (Fremddaten: Quelle, Lizenz, Dateien, Spaltenform, Ordinalskalen, Variablen, Modelle, Schwellen; der ganze Block fehlt, wo eine Stadt keine hat; `context.need`, Vorhaben 22: Schalter, Paket, die bundes- und landesweiten Archive der Bedarfsquellen mit Namensnennung in `defaults.toml`, Band, Klassen und die vorab festgelegten Hypothesen mit Commit im Stadtprofil), `bodies` (Kürzel und Namen der Gremien; ohne `reference_pattern` tragen die Drucksachennummern keines, `aliases` übersetzt den Kopf einer älteren Nummernform derselben Stadt in ein Kürzel (Punkt 57), und `organizations`, `consultations` und `district_body_names` sind die zweite Quelle: Abbildung OParl-Organisation → Kürzel, das Paket mit der Beratungsfolge je Dokument und die Namen von Bezirksvertretungen ohne Nummer, Punkt 58), `topics` (Themenmodell samt Stoppwortquellen `stop_sources`, Namensfenstern und Saat je Ausschuss, Punkt 45), `classify` (der passende Ausschuss: Mindestzahl je Klasse, Schwelle der Restklasse), `functions` (Vorhaben 15: die Wörter der Ratssprache in `defaults.toml`, im Stadtprofil die Dokumentarten als „funktion/instrument“, die Sammelarten einer alten Vorlagenform mit Textregeln und Briefkopf und die Fraktionen aus mehreren Parteien mit Zeitraum; geprüft gegen `FUNCTION_INSTRUMENTS`), `majorities` (die Ratsmehrheiten der Stadt, stadtweit und nicht unter `functions`: je Zeile Wahlperiode, Parteien, Gültigkeit, Vereinbarung mit Datum und Belege im Korpus; `on(tag)` gibt die Zeile des Tages, `body_kinds` die Gremienarten, in denen sie gilt; 15 legt den Block an, 24 und 28 lesen ihn), `cycles` (Vorhaben 17: Wahljahr ab `year_start_month`, Muster der Haushaltsanträge, die Wörter der Instrumente für S1.5 und der Name des Lexikons in `defaults.toml`; im Stadtprofil die Wahltage `elections` mit Quelle -- nicht `period.election`, das die Wahl für Nenner und Zuschnitt nennt --, im Profil `duesseldorf-vergleich` die Ordner `periods` der Tests über Perioden), `feeds` (Vorhaben 17: Atom-Feed je Wahlbezirk, Zahl der Einträge, Zeitzone; nur die laufende Periode schaltet ihn ein; `timer` sagt, dass ein Timer die Periode fortschreibt, dann entfällt auf `zeit.html` der Satz zum Stand des Schnappschusses -- im Monitor `GEOREP_FEEDS__TIMER=true`; Anzeige, darum nicht im Fingerprint, sondern im Zusatz von `report`), `outcomes` (Vorhaben 26: im Stadtprofil der Wortschatz der Sitzungsleitung, je Wert von `result` Stufe und Klasse, geprüft gegen `OUTCOME_STAGES`, und je Periode das Paket, seit Stufe 3 dazu `answered` und `answered_written`, die Werte, mit denen sie eine Antwort auf eine Anfrage einträgt (geprüft: Werte aus `results`); in `defaults.toml` die Schwellen der Praxiszellen, die Rollen der Folgevorlagen und unter `[outcomes.review]` die Muster des Prüfauftrags, Sprache und keine Stadt), `persons` (Vorhaben 27: in `defaults.toml` die Rollen von Rat und Bezirksvertretung, die Muster von Gruß, Kopfende und Titelrolle, die Fenster und die Zellenregel `min_cell`; im Stadtprofil die Wahlen `[[persons.elections]]`, das Wahlpaket und der Beginn der Ratsperiode; steht nicht im Fingerprint, die Schritte tragen den Block als `extra`), `votes` (Vorhaben 28: in `defaults.toml` die Wortregel aus § 8.1 des Messdokuments, gegen `VOTE_RESULTS` geprüft und gleich der des Messskripts, die Wörter der Form und des Antrags und die Schwellen von H28.2; im Stadtprofil der Schalter, der Commit der Festlegung mit Tag (Anzeige, nicht im Fingerprint), die Fraktion der WZB-Schwelle und die Zeiträume `[[votes.windows]]` ab dem Monat der Vereinbarung; `VoteWindow.within` sagt, in welcher Periode ein Zeitraum rechnet), `pledges` (Vorhaben 25: in `defaults.toml` der Schalter, `top_rank` 3, die Zellenregel `min_cell` und der Ordner der Prüfung; im Stadtprofil das Paket, die Parteien der Tabelle (auch ohne Programm) und die Dokumente mit Kennung im Paket, lokaler Kennung der Skripte, Partei, Art und Jahr; nur die Hauptperiode schaltet ein, die Profile 2014, 2025 und Vergleich bleiben aus; steht nicht im Fingerprint, der Schritt trägt den Block als `extra`), `identifiers` (Vorhaben 12: die Sprache der Kennungen in `defaults.toml`, vier Unterblöcke `plans`, `amounts`, `dates`, `offices` mit Schlüsselwörtern der Bauleitplanung, Einheiten und Faktoren der Beträge, Monaten, Zusätzen und relativen Terminen, Amtswörtern; im Stadtprofil das Nummernformat der Bebauungspläne mit seinen Normalformen, das Kopffeld des federführenden Amts und Einheiten, die die Stadt ohne Verzeichnis nennt; die benannten Gruppen, die der Code liest, prüft das Laden); je Stadt `[city]`, `[precincts]` (Regeln der Quellgeometrie; `format` ist `geojson`, `shapefile-zip` oder `esri-identify`, und `min_areas` ist die Zahl der Flächen, unter der eine Antwort als abgeschnitten gilt), `[columns.results]` (Spalten und Parteien), `[report]` (Quellen mit Lizenz, Notizen), `[publish]` (welche Städte veröffentlicht werden) |
| `layout` | wo was liegt: `data_root`, `cache_root`, `reference_root`, `profile` (Unterordner `data_root/<profil>/` und `cache_root/<profil>/` für PDFs und Texte, HTTP-Cache geteilt; jedes Profil setzt ihn, `Settings.base_profile` nennt den der Hauptperiode einer Stadt), `context_root` (Fremddaten im Repo, Default `None`), die Dateinamen der Quellen aus dem Profil (`districts_file`, `results_file`, `streets_file`, `district_names_file`; leer = diese Stadt veröffentlicht die Datei nicht); `for_profile` wechselt; `guard_writable` verweigert jeden Pfad unter den beiden nur lesbaren Wurzeln |
| `schema` | die Schema-Versionen der zwei Modellausgaben (Themen, passender Ausschuss) -- importfrei, damit `build_steps` sie ohne scikit-learn kennt (Punkt 45) |
| `io` | atomare Schreibvorgänge (Temporärdatei, fsync, `os.replace`), JSON, Parquet mit `schema_version` in den Metadaten, SHA-256 (`digest`) |
| `http` | Session mit Timeout, Retry mit Backoff, User-Agent, requests-cache je Quelle; `Transport`-Protokoll als Testnaht; `DeferredTransport` holt die Session erst beim ersten Aufruf (für die Beiträge, Fundament F2); `network_errors` wandelt requests-Fehler in `NetworkError`; `is_loopback_url` sagt, ob eine Adresse auf diesen Rechner zeigt (der Modellserver, Fundament F5) |
| `errors` | Domänenfehler: `MissingInputError`, `EmptyResultError`, `SchemaError`, `CorruptPdfError`, `FetchError`, `NetworkError`, `ModelError` (Fundament F5: Modell fehlt, Antwort unbrauchbar oder nicht in `ml.timeout_s`) mit den Unterklassen `ModelRejectedError` (der Server wies diese Eingabe ab) und `ModelUnreachableError` (der Server nahm die Verbindung nicht an oder verweigerte den Zugriff) |
| `oparl` | OParl 1.1 als pydantic-Vertrag (`OparlPaper` mit den drei Urheberfeldern und `consultation_organizations`, `OparlFile`, `OparlOrganization`, `PaperPage`, `OrganizationPage`), echte Antworten als Fixtures; Fundament F6: `OparlMeeting` mit Tagesordnung, `OparlAgendaItem`, `OparlConsultation`, `OparlPerson` (ohne Kontaktdaten, `PERSON_PRIVATE_KEYS`), `OparlMembership`, gemeinsame Basis `OparlObject` und der Umschlag `ListPage` für jede Liste; `OparlPaper.consultations` liest die eingebetteten Beratungen typisiert |
| `council` | Fundament F6: die Netzschritte `meetings`, `consultations`, `persons` (`run_*`), ihre Dateien (`council_files`), ein `JsonlStore` je Objektart (letzte Zeile gewinnt, sortiert und atomar gespeichert) und die Fortsetzung über Teildateien und Fortschritt; Runbook `docs/runbook-sitzungen.md` |
| `records` | `PaperRecord`: die Zeile in `raw/papers.jsonl`, aus OParl oder dem Altformat der Arbeit; die vier URL-Listen sind Tupel, weil der Record `frozen` und damit hashbar ist |
| `stores` | `PaperStore` (JSONL, Upsert nach `modified`), `TextStore` (eine Parquet-Datei, Schlüssel Dateiname, Frische über Extraktorname und PDF-Hash), `RawTextStore` (dasselbe für den Rohtext, mit Seitenzahl und den Offsets der Formfeeds im Seitentext, `form_feeds`; `save` prüft einmal je Lauf jede Zeile: Länge, `pages - 1` Seitenwechsel, jeder Offset auf einem Ersatzzeichen; eine Datei mit anderer Schema-Version liest der Store als leer, Fundament F1) |
| `sources/` | reine Fetch-Funktionen über `Transport`: `opendata` (`fetch_csv`, `fetch_districts_file` für GeoJSON, Shapefile-Zip oder die Esri-JSON-Antwort einer ArcGIS-Operation; die URL darf einen Query-String tragen, und eine abgeschnittene Antwort ist ein `FetchError` -- `exceededTransferLimit` des Dienstes oder weniger Flächen als `precincts.min_areas`, Punkt 65), `oparl` (Paper-Seiten; `fetch_objects` für jede andere Liste, F6), `pdfs` (`PdfStore` mit Manifest), `overpass` (Straßen je Polygon), `wiki` (SPARQL, GeoSearch); `opendata.fetch_zip` prüft ein Archiv der Bedarfsquellen (ein Zip mit einer Datei, Vorhaben 22) |
| `geo` | GeoJSON lesen, nach EPSG:25832 projizieren, `make_valid`, `PrecinctIndex` (STRtree), eine Rückprojektion nach lon/lat; `read_canonical_precincts` für den kanonischen Stand (drei feste Eigenschaften), `read_precincts` für eine Quellgeometrie mit Wahlbezirksattributen, `read_areas` für Flächen, die nur eine Kennung tragen |
| `prep/` | `extract` (PDF-Text hinter `PdfTextExtractor`), `raw_texts` (der Rohtext hinter `PdfPageExtractor`: `raw_from_pages` verbindet die Seiten mit `\f` und nennt die Offsets der `\f` in einer Seite, `restore_form_feeds` setzt sie zurück, `flatten` macht daraus genau den Text des Textstores, `extract_raw_missing` ist die Batch-Grenze; Fundament F1. `flatten_with_offsets` liefert denselben Text und je Zeichen seine Stelle im Rohtext, aufsteigend: die Brücke, über die Spannen aus dem kleingeschriebenen Text auf den Rohtext kommen; `split_lines` gibt die Zeilen des Rohtexts mit Positionen, Zeilenumbruch und Seitenwechsel trennen, Vorhaben 11), `papers` (Korpus), `precincts` (jede Quellgeometrie zu `interim/stimmbezirke.geojson`, GeoJSON, Shapefile-Zip über pyshp oder Esri-JSON der ArcGIS-Operation `identify`; dort wandeln `ring_signed_area`, `point_in_ring` und `geometry_from_esri_rings` die Ringe nach GeoJSON -- rein, mit Verträgen und, zusammen mit dem Prädikat `is_ring`, alle vier in `VERIFY_TARGETS`, Punkt 65. Die Nachbedingung vergleicht die Trapezformel über die Quellringe mit der über die Ergebnisringe: sie hält damit fest, dass jeder Ring genau einmal und mit dem richtigen Vorzeichen im Ergebnis steht, nicht dass die Geometrie im Übrigen stimmt), `voters` (auch `district_units`: Wahlbezirk zu Stadtbezirk über den Crosswalk), `streets` (dazu die Übereinstimmung mit dem Straßenverzeichnis der Wahl), `pois`, `bodies` (Gremium je Dokument: `parse_reference` als reine Funktion über `BodyRules`, `classify_papers` als Batch-Grenze; trifft das Muster nicht, übersetzt `bodies.aliases` den Kopf der Nummer, und `_from_code` wendet dieselben zwei Regeln an. Punkt 58: die zweite Quelle ist die Beratungsfolge -- `organization_key` und `resolve_organizations` sind rein und total, `merge_consultations` füllt die Folge des Korpus aus einem Paket auf, und `source_counts` zählt Quelle, Zustimmung, Widerspruch und Mehrdeutigkeit aus der Ausgabe), `context` (Fremddaten je Raumeinheit: Stimmbezirkstabelle, Tabelle der Quelle lesen, gewichtetes Mittel je Wahlbezirk; seit Vorhaben 22 auch die Bedarfsquellen aus Punkten und Gitterzellen: `read_accidents` liest einen Jahrgang des Unfallatlas in jeder seiner drei Formen, `read_grid` das Zensus-Gitter, `read_schools` die Schuldaten mit Sozialindex, `in_period` zählt ganze Monate, und `accidents_by_district`, `grid_by_district`, `schools_by_district`, `attention_by_district` und `need_table` rechnen aus den Anteilen von `crosswalk.point_shares` eine Zeile je Wahlbezirk): Polars-Funktionen Frame zu Frame. `voters` benennt die Zählspalten beim Lesen auf die kanonischen Namen um (`Wahlberechtigte_insgesamt`, `Waehler`, `<Partei>_Stimmen`), damit jede Wahl dasselbe Schema liefert, liest Wahlbezirk und Stadtbezirk aus einer Spalte oder aus der Stimmbezirksnummer und kennt für einen älteren Zuschnitt zusätzlich `precinct_counts`, `district_results` und `spread_postal` (Briefwahl ohne Geometrie); `references` (Vorhaben 14: Drucksachennummern in Normalform nach den Formen des Profils, `find_hits` mit geklebten Kürzeln, Rollen aus der Dokumentart, die Typregel .2 `edge_type`); `chunks` (Vorhaben 18: der Rohtext in Stücke für das Fenster des Einbettungsmodells, Fassung `18-stuecke-1`, das `zerteile` der Messung mit der Stelle jedes Stücks im Rohtext; rein, alle vier Funktionen in `VERIFY_TARGETS`); `structure` (Vorhaben 11: das Regelwerk `struktur-1` über den Mustern aus `[structure]`, `StructureRules`; `analyse_draft` ist der validierte Entwurf `struktur-entwurf-1` des Messskripts, `analyse` zerlegt danach die Abschnitte `kopf_*` in Kopf und Rumpf und lässt keinen Abschnitt der Ebene 1 in einem anderen beginnen; `BodyNames` findet zu einem geschriebenen Gremiennamen sein Kürzel über `BodyRules` aus `[bodies]`, auch im Genitiv; `structure_tables` ist die Batch-Grenze mit Verträgen (je Korpus-ID eine Kopfzeile, Amtsbezeichnung und Unterzeichner nur aus den Listen des Profils); `consultation_agreement` prüft die Kopfzeilen gegen die OParl-Folge, `office_directory` ist das Ämterverzeichnis eines Laufs); `identifiers` (Vorhaben 12: Kennungen und Beträge als Spannen im Rohtext, genau in der validierten Fassung — Bauleitplanung und Betrag nach Fassung 1, Termin und Verwaltungseinheit nach Fassung 2 der Messung, ohne Rolle und ohne Fristfunktion; `IdentifierRules` aus `[identifiers]`, das Ämterverzeichnis je Lauf aus den Kopffeldern des Korpus (`office_directory`, `with_directory`), `find_identifiers` je Text, `identifier_spans` als Batch-Grenze mit den Verträgen F3, Normformen, Formen je Art und keine Überlappung in einer Art außer dem Paar aus einer Amtsnummer und dem Namen dahinter, der sie nach vorn in seine Spanne nimmt (`overlaps_are_allowed`); `iso_date` steht in `VERIFY_TARGETS`), `addresses` (Vorhaben 16: Straße, Nummer und Zusatz je Hausnummer aus demselben GebRef-Archiv wie die Straßenpunkte, ihre Stimmbezirke über `crosswalk.point_shares` mit Band 0, keine Koordinate; das Paket von `georep pack --addresses` und `AddressBook.locate` mit den Stufen des Messskripts) |
| `search/` | `dictionary` (Wörterbuch je Wahlbezirk), `matcher` (`KeywordMatcher`-Protokoll, FlashText), `index` (invertierter Index); Vorhaben 18: `units` (eine Einheit je PDF-Datei mit Rohtext unter der kleinsten Korpus-ID, ihre Stücke), `vectors` (Normieren, Dokumentvektor `18-dokvektor-1`, Maximum je Einheit, `neighbor_table`; die Schemata der Dateien des Beitrags), `stem` (Snowball-Stemmer Deutsch, klassische Fassung, ohne Abhängigkeit), `bm25` (Fassung `18-bm25-1`, Rangfolge mit Gleichständen nach Position, RRF), `query` und `command` (`georep search`); Vorhaben 16: `positions` (die Stelle eines Treffers: jedes Vorkommen über `flatten_with_offsets` auf dem Rohtext, die grobe Stelle aus dem Abschnitt von 11, Listenzeile und Hausnummer dahinter, je (Dokument, Begriff) und je Paar die beste Stelle und Nebenregel C; `FlashTextMatcher.spans` ist derselbe Durchlauf wie `extract` mit Stelle) |
| `analysis/` | `topics` (Themenmodell: TF-IDF und NMF; `TopicRules` trägt die Stoppwörter aus dem Profil und die Saat je Ausschuss, `vectorize` ist die eine Textdarstellung), `committees` (passender Ausschuss je Dokument: logistische Regression mit Restklasse), `hits` (Treffer je Wahlbezirk, Join mit Wählern), `regression` (`scipy.stats.linregress`; `regression_pair` rechnet beide Spalten von Tabelle 5 für jede Kennzahlspalte, Ausreißer aus den Settings; ohne Streuung in x oder y gibt es kein Ergebnis, sondern einen `EmptyResultError`), `periods` (zwei Perioden je Wahlbezirk nebeneinander und die Regression ihrer Änderungen), `timeline` (Dokumente je Monat, stadtweit und je Wahlbezirk; die Nachbedingung prüft gegen `hits_by_district`, Option 07), `functions` (Vorhaben 15: Funktion je Dokument aus Dokumentart, Sammelart, Titel und Textkopf, `FunctionRules` aus `[functions]`, Variante A oder B), `cosponsors` (Vorhaben 15: Antragsteller aus Art, Autorenteil des Titels und Briefkopf, Fraktionen mit Zeitraum, Lager gegen die Ratsmehrheit aus `[majorities]`; `camp` ist rein und steht in `VERIFY_TARGETS`), `practice` (beobachtet gegen erwartet: eine Einheit gegen die Praxis ihrer Schichten, indirekte Standardisierung; ohne Settings, 15 und 14 rechnen damit), `need` (Vorhaben 22: Spearman mit Permutationstest und Perzentil-Bootstrap, Holm, die Robustheit, explorativ die Rechnung innerhalb der Stadtbezirke und Moran's I; die Zufallszahlen in der Folge des Messskripts, darum gleiche Zahlen wie die Messung; Holm, Wortwahl und Spaltenkern aus `hypotheses` mit `strict=True` und `m` gleich der Zahl der vorab festgelegten Hypothesen, die Tabelle hält `check_hypotheses` über den Schlüssel `ROW_KEY`); `procedures` (Vorhaben 14: Nummernverzeichnis, Fundstellen und Spannen, Kanten nach der Rückfallregel, Vorgänge als Wald, Antworten auf Anfragen), `hypotheses` (der gemeinsame Kern der vorab festgelegten Hypothesen: `holm` mit Vertrag nach Holms Schrittregel, die Schwelle mit `<=` oder, mit `strict`, `<`, die Wortwahl `bestätigt`, `nicht bestätigt`, `vorläufig`, die Spalten `hypothese`, `p`, `p_holm`, `ergebnis`, `n`, `festgelegt` vor den Zusatzspalten eines Vorhabens und `check_hypotheses`: die Familie sind die Zeilen mit `p_holm`, eindeutig ist ein Schlüssel, den der Aufrufer nennt, und `m` ist die vorab festgelegte Familiengröße, auch wenn einer Hypothese die Eingabe fehlt; gebaut von 17, genutzt von 22 und später 21, 24, 27), `lexicon` (Vorhaben 17: Lexika als Paketdateien `georep/lexika/<name>.toml` mit Version und Hash, jedes Muster gegen Python `re` und Polars geprüft; Kategorien je Korpus-ID in Titel und Text und im Kopf, die Stellen im Text und ihre Spannen auf dem Rohtext über `flatten_with_offsets`; `VALIDATED` hält die kodierte Präzision je Version), `cycles` (Vorhaben 17: Wahljahr und vollständige Wahljahre einer Periode, Vorwahljahre aus den Wahltagen, Monatstabelle und Haushaltsmonate, die drei exakten Tests -- OLS mit Konstante je Periode, Randomisierung über die Zuordnungen der Haushaltsmonate, Jonckheere-Terpstra -- und die Tabelle der Hypothesen mit Holm; rein, ohne Settings); `outcomes` (Vorhaben 26: die Tabelle „Paper × Tagesordnungspunkt“ aus den OParl-Modellen, der Beratungsverlauf mit Kürzel und Stufe, die Klasse nach der letzten Entscheidung in der Sache, der beantragte Prüfauftrag als beschreibende Spalte, Praxiszellen, Folgevorlage und Antragserfolg über `practice`; das Orakel der Regel steht in `tests/property/oracle_outcomes.py`); `votes` (Vorhaben 28, nur Ebene A: die Wortregel je Eintrag, die Tabelle je Tagesordnungspunkt aus dem Beratungsverlauf von 26 mit der Gremienart der ersten Organisation (`prep.bodies.kind_of_code`), die Zählung je Gremienart, `outcome_mismatches` neben dem Wortschatz von 26, und H28.2: Anträge allein der Opposition aus Option 04, ihr letzter entschiedener Ratsbeschluss im Zeitraum, einseitiger exakter Binomialtest mit Clopper-Pearson, Holm aus `hypotheses` mit `strict=True` und m = 3; H28.1 und H28.3 stehen ohne Ebene B als nicht entscheidbar da, `LEVEL_A` und `LEVEL_B` tragen das Urteil der Messung) |
| `crosswalk` | Umrechnung von Gebietseinheiten auf Wahlbezirke: `unit_weights` wiegt je Wahlbezirk die Einheiten (Stadtbezirk, Stadtteil) mit einer Zählgröße je Stimmbezirk; der Flächen-Crosswalk auf einen anderen Zuschnitt kommt mit `assign_by_point` (Zuordnung innerhalb eines Zuschnitts über den repräsentativen Punkt), `area_shares` (Flächenanteile, auf die Schnittsumme normiert, mit Abdeckung `min_coverage` als Wächter und `min_share` gegen Splitter: ein Schnittstück unter diesem Anteil der Quellfläche stammt aus der Fließkomma-Arithmetik einer geteilten Grenze und fällt vor der Normierung weg, Punkt 51), `target_weights` und `transfer_counts` (additive Zählgrößen übertragen, `largest_remainder` macht sie ganzzahlig ohne die Summe zu ändern); `point_shares` (Vorhaben 22) gibt Punkte zu gleichen Teilen an jede Einheit (Wahlbezirk oder Stimmbezirk), deren Fläche näher als `band_m` liegt -- Band 0 ist Punkt in Fläche, ein Punkt auf einer Grenze wird geteilt; 16 und 21 rufen dieselbe Funktion. Verträge: Anteile je Quelle und Gewichte je Ziel summieren zu 1, Spaltensummen bleiben exakt erhalten, die Anteile eines Punkts summieren zu 1 |
| `pipeline` | Schrittregister: Name, Eingaben, Ausgaben, `run()`, Schema-Version, optionaler Zusatz im Stamp (`extra`: `report` und die Unterseiten), optional die Kennung der Modelle (`models`, Fundament F5: der Schritt läuft nur mit `--models`), optionale Eingaben (`optional`: ihr Hash steht im Stamp, eine fehlende als `fehlt`, ihr Fehlen bricht nichts ab; heute der Rohtextstore für `report`, Fundament F1); Stamps; `run_step`, `run_pipeline`, `build_steps` |
| `enrich` | das Register der Beiträge der Vorverarbeitung 2026-11 (Punkt 69): `CONTRIBUTIONS` ist ein Tupel von `Contribution`-Objekten mit Schritten, veröffentlichten Tabellen, Unterseiten, Abschnitten auf den Unterseiten anderer Beiträge (`sections`, Vorarbeit V1) und Zeilen im Dokumentdialog der Hauptseite (`dialogs`, Vorarbeit V2); `build_steps` setzt die Schritte (`steps`) vor `report`, die frühen (`early_steps`, für Ausgaben, die `weights` liest: 11 `sections` und 16 `places`) unmittelbar vor `weights`, und prüft Namen über alle Schritte auf Dubletten (`DuplicateStepError`); `check_step_order` bricht ab, wenn ein Schritt eine Ausgabe liest (auch optional), die erst ein späterer schreibt (`StepOrderError`), oder wenn zwei Schritte dieselbe Datei schreiben (`DuplicateOutputError`) -- der Kern erfüllt beides in jedem Paketprofil. Ein Vorhaben mit frühen und späten Schritten bleibt ein Beitrag. Die Fabrik der Schritte bekommt `(settings, layout, http)`: `http` ist der `Transport` aus `build_steps` -- in Tests die Fake-Session, sonst ein `DeferredTransport`, der die gecachte Session erst beim ersten Aufruf baut. Ein Vorhaben ändert hier eine Importzeile und einen Eintrag, nicht den Kern. Der erste Beitrag ist `enrich.functions` (Vorhaben 15, Schritte `functions` und `cosponsors`; die Pfade nennt `functions_files`; seit Stufe 3 auch die Downloads `dokumente_funktion` und `dokumente_antragsteller` und die erste Unterseite `akteure.html`, alle hinter `functions_enabled`); Vorhaben 14 trägt `14-vorgaenge` bei (`enrich/procedures`: die Schritte `references` und `procedures` hinter `procedures.enabled`, ihre Pfade in `procedure_files`, die Nachbarperioden aus ihren Paketen; seit Stufe 3 auch die Downloads `vorgang_kanten`, `dokumente_vorgang` (die CSV nur mit Dokumenten in einem Vorgang, `CsvPlan` aus Punkt 89) und `antwortzeiten`, die Unterseite `vorgaenge.html` und der Dialog-Haken `vorgaenge`, alle hinter `procedures_enabled`; `verweise` ist kein Download); Vorhaben 18 `18-einbettungen` (`enrich/embeddings`: `embeddings` mit Modell und `neighbors` offline hinter `embeddings.enabled`, Pfade in `embedding_files`, Prompt-Versionen in `chunk_prompt` und `query_prompt`; seit Stufe 3 der Download `aehnliche_dokumente`, nur als Parquet, und der Dialog-Haken `aehnlich`, beide hinter `similar_enabled` und nur, wo gemessen ist und die Nachbartabelle Zeilen hat); Vorhaben 17 `17-zeit` (`enrich/cycles`: die Schritte `cycles`, `vocabulary`, `cycle_tests` und `feeds`, ihre Pfade in `time_files` und `feed_dir`; seit Stufe 3 auch die Downloads `zeit_monate`, `haushaltsmonate`, `dokumente_bundesvokabular` und, nur mit `cycles.periods`, `zeit_hypothesen`, und die Unterseite `zeit.html` hinter `time_enabled`); Vorhaben 26 trägt `26-beschluesse` bei (`enrich/outcomes`: `council_results` und `outcomes` hinter `outcomes.enabled`, `outcomes` nur mit 14 und den Antragstellern von 15 (`outcomes_built`), ihre Pfade in `outcome_files`, die Quelle des Verlaufs in `read_agenda`; seit Stufe 3 die Downloads `beschlusslage` (Sicht `without_review` ohne den beantragten Prüfauftrag, nur Parquet, mit Prüfsatz), `beratungsverlauf` (nur Parquet) und `antragserfolg`, die beiden aus `outcomes` `optional`; drei Gäste auf `vorgaenge.html` und der Dialog-Haken `beschluesse`, `report/outcomes.py`); Vorhaben 22 `22-bedarf` (`enrich/need`: der Netzschritt `need_data`, nur mit `context.need.fetch`, und `need`; die Pfade nennt `need_files`; seit Stufe 3 auch die Downloads `wahlbezirke_bedarf` und, wo das Profil Hypothesen oder Paare nennt, `bedarf_hypothesen`, und die Unterseite `bedarf.html`, alle hinter `need_enabled`); Vorhaben 11 trägt `11-struktur` bei (`enrich/sections`: der frühe Schritt `sections` hinter `structure.enabled`, seine Pfade in `sections_files`; seit Stufe 3 der Download `dokumente_kopf` als Sicht `head_view` ohne Unterzeichner und ohne Werte mit Namen, nur als Parquet, mit dem Prüfsatz aus `HEAD_CHECK`); Vorhaben 12 trägt `12-kennungen` bei (`enrich/identifiers`: der Schritt `identifiers` hinter `identifiers.enabled`, seine Pfade in `identifiers_files`; seit Stufe 3 der Download `kennungen` als Sicht `spans_view`, die CSV nur mit Bauleitplanung und Beträgen, der Prüfsatz aus `ROUND_1` und `ROUND_2`); Vorhaben 20 `20-kurzfassungen` (`enrich/summaries`: der Modellschritt `summaries` hinter `summaries.enabled` und `structure.enabled`, Ausgaben nur unter `cache_root` in `summaries_files`; die Treueprüfung in `enrich/fidelity`, der Befehl in `enrich/summary_command`); Vorhaben 16 trägt `16-ortsbezug` bei (`enrich/places`: der frühe Schritt `places` hinter `sections` und vor `weights`, nur mit `places.enabled`, seine Pfade in `places_files`; Spannen nach F3 (`treffer_stellen`), je Paar der Suche die Stelle (`dokumente_wahlbezirke_stelle`) und, nur lokal, je Adresse im Text ihr Wahlbezirk (`adressen_wahlbezirke`); `weights` liest die Stellen über `position_table` als optionale Eingabe; der Download `dokumente_wahlbezirke_stelle` nur als Parquet und nur gemessen mit Rohtext); Vorhaben 27 `27-personen` vor 28 (`enrich/persons`: `mandates` und `signers` hinter `persons.enabled` und `council.enabled`, nur mit den lokalen Listen aus F6, und `mandate_types` hinter `persons.enabled` und einem Wahlpaket (`snapshots/<stadt>-wahl/`, `georep pack --elections`, ohne Namen und Kennungen; `bootstrap` kopiert nach `external/wahl/`); die Regeln in `analysis/persons` (Mandatsträger, Dokument → Person über Titel, Briefkopf und Unterschrift, Mandatstyp, Zellenregel), die Downloads `mandate` (ohne Kennung), `n_personen`, `unterzeichner_gremien`, `mandatstyp_sitze` und `mandatstyp_deckung` und der Gast `personen` auf `akteure.html`, `report/persons.py`); Vorhaben 28 `28-abstimmungen` am Ende (`enrich/votes`: der Schritt `votes` hinter `votes.enabled` und `outcomes.enabled`, seine Pfade in `vote_files`, die Zeiträume der Periode in `windows_of`; die Downloads `abstimmungen` (nur Parquet), `abstimmungen_gremien` und, nur mit einem Zeitraum in der Periode (`votes_tested`), `abstimmungen_hypothesen`, alle `optional`; und der erste Gast auf einer fremden Seite, `abstimmungen` auf `akteure.html`); Vorhaben 25 `25-versprechen` ganz am Ende (`enrich/pledges`: der Schritt `pledges` hinter `pledges.enabled`, offline, ohne Modell und ohne Netz; er liest nur das Paket `snapshots/<stadt>-versprechen/` (`georep pack --pledges --from <messdaten>`, `bootstrap` kopiert nach `external/versprechen/`), prüft es mit `check_package` (Schema, Dokumente und Parteien des Profils, Rang, Vorgang und Stufe, **keine Zelle mit mehr als einem Wort**) und schreibt `zusagen_partei` und `zusagen_feld`; die Extraktion der Zusagen und die zweite Stufe laufen als Skripte `docs/plans/25-versprechen-*.py` aus den Programmtexten, die nicht ins Repo dürfen; die Downloads `zusagen_partei` und `zusagen_feld` (CC0, ohne Text) und die Unterseite `versprechen.html`, alle hinter `pledges_enabled`; „taucht auf“, nie „erfüllt“); Vorhaben 19 `19-politikfelder` dahinter, am Ende (`enrich/policy_areas`: der Schritt `policy_areas` hinter `policy_areas.enabled`, offline und ohne Modell, er prüft das Paket mit `check_areas` gegen den Korpus und reicht es weiter; die Pfade nennt `policy_area_files`, die Eingabe des Klassifikators `classifier_input` und der Befehl `georep policy-areas export <profil>` (`enrich/policy_areas_command`); der Klassifikator selbst läuft außerhalb des Pakets im Trainingsskript; die Downloads `politikfelder` (nur Parquet, mit Prüfsatz) und `politikfelder_anteile` und die Unterseite `themen.html`, alle unter CC BY-NC-SA 4.0) |
| `spans` | das gemeinsame Schema für Stellen im Text (Punkt 69): `id`, `start`, `end`, `kind`, `value`, `norm`, `section`, `extractor`; ein Vorhaben darf weitere Spalten **dahinter** tragen (12: `attr`), `sort_spans` behält sie dort, `empty_spans(extra)` legt sie leer an; `check_spans` prüft die acht in Folge und Typ, Grenzen und Zeilenfolge (`id, start, end, kind`, bei Gleichstand die übrigen vier, damit die Folge nicht an der Eingabe hängt) und lässt die weiteren frei, `excerpt` schneidet eine Spanne mit Kontext aus; `section_of` gibt jeder Spanne den Abschnitt der Ebene 1 aus Vorhaben 11, in dem ihr Anfang liegt (Ebene 1: `kind = "abschnitt"` und `section == norm`), `read_span` liest eine Spanne ohne die Zeilen, die ein Muster aus `structure.page_noise` ganz trifft (Seitenkopfzeilen); die Offsets bleiben roh |
| `bootstrap` | kopiert die Referenz nach `data_root` und baut daraus `papers.jsonl` und den Textstore; `bootstrap_from_settings` ist die eine Stelle, an der die Nähte aus den Settings folgen (Kontextdateien, Wörterbuch, leerer Store, Beratungsfolge, Textpaket); `overlay_texts` legt ein Textpaket über den Store der Referenz, wenn es genau ihre Dateien trägt (Punkt 68); `overlay_raw_texts` legt ein Rohtextpaket als Rohtextstore an, wenn es die aktuelle Schema-Version trägt und jeder seiner Namen eine Datei des Datensatzes ist; ein leerer Store oder einer in alter Version am Ziel zählt wie ein fehlender, ein halber wird um die fehlenden Namen ergänzt, wo die Brücke zum Textstore hält (Fundament F1); das Anlagenpaket aus `procedures.attachments` nach `raw/anlagen.parquet`, nur mit eingeschalteten Schritten (Vorhaben 14); `overlay_neighbors` das Nachbarpaket aus `embeddings.neighbors_package` nach `raw/aehnliche_dokumente_paket.parquet`, wenn es die aktuelle Schema-Version trägt und jede ID ein Paper des Datensatzes ist (Vorhaben 18); ebenso die Tabelle „Paper × Tagesordnungspunkt“ aus `outcomes.package` nach `raw/tagesordnungspunkte.parquet`, wobei eine eigene Tabelle des eingefrorenen Datensatzes vor dem Paket gilt wie bei Punkt 58 (Vorhaben 26); mit `context.need.enabled` kopiert er die Stadtauszüge der Bedarfsquellen aus `[context.need].package` nach `external/bedarf/`, die eigenen des Datensatzes zuerst (Vorhaben 22); mit `policy_areas.enabled` das Paket der Politikfelder aus `[policy_areas].package` nach `raw/politikfelder_paket.parquet`, die eigene Datei des Datensatzes zuerst (Vorhaben 19) |
| `pack` | die Gegenrichtung (`georep pack ZIEL`, Punkt 56): schreibt aus einem gelaufenen Profil genau die Eingaben, die `bootstrap` liest, in ein Datenpaket -- mit Prüfsummentabelle und README-Gerüst, und mit zwei Abbrüchen über den Textstore (jede Zeile aus einem Lauf, jeder Name ein Paper). `--consultations` packt stattdessen nur die Beratungsfolge je Dokument als Parquet (Punkt 58), `--texts` nur den Textstore (Punkt 68), `--raw-texts` nur den Rohtextstore (Fundament F1; verweigert einen leeren Store, Namen ohne Paper und jeden Rohtext ohne Brücke zum Textstore -- gleicher PDF-Hash, Extraktor mit `+roh` --, und schreibt ihn mit zstd auf Stufe 19 neu, `RAW_TEXTS_ZSTD_LEVEL`); `--attachments` die Anlagen je Drucksache aus dem HTTP-Cache, nur lesend, für das Profil und seine Nachbarperioden (Vorhaben 14); `--neighbors` nur die ähnlichen Dokumente, wenn sie aus den Dokumentvektoren daneben stammen und diese aus einem vollständigen Lauf, mit Modell, Digest und Prompt-Version im README (Vorhaben 18); `--outcomes` die Tabelle „Paper × Tagesordnungspunkt“ aus dem Netzlauf von F6 für die Korpus-IDs des Laufs, unter dem Dateinamen aus `outcomes.package`, zstd auf Stufe 19; verweigert einen unvollständigen Abruf, einen Eintrag außerhalb des Wortschatzes und eine Tabelle ohne einen einzigen Eintrag (Vorhaben 26); `--need` packt nur die Stadtauszüge der Bedarfsquellen (Vorhaben 22; verweigert ein Profil ohne `context.need.enabled`, fehlende oder leere Auszüge und Auszüge aus anderen Archiven oder einer anderen Gemeinde, als `quellen.json` und die Settings nennen) |
| `learn` | `georep learn-bodies` (Punkt 58): lernt die Abbildung OParl-Organisation → Gremiumskürzel aus den Dokumenten mit eindeutiger Beratungsfolge und bekanntem Kürzel, druckt Katalog, TOML-Block und die Gegenprobe mit der Tabelle des Profils; schreibt nichts |
| `validation/` | Fundament F4 ([validierung.md](validierung.md)): Prüfung einer Messung durch zwei unabhängige KI-Kodierer und einen Schlicht-Agenten. `codebook` (das Codebuch je Vorhaben als TOML unter `validation.root/<vorhaben>/`, geprüft von pydantic: Einheit `document`, `document_pair`, `pair_with_span`, `span`, `query_document` oder `marking`, eine oder mehrere Fragen mit Skala, Optionen, Bedingung `only_if`, `positive`/`ignore` für Treffer, `adjudicate`; dazu Regeln für Stichprobe, Auftrag, Auswertung und die Übernahme vorläufiger Antworten), `sample` (geschichtete Stichprobe ohne Zufallsgenerator: Rang SHA-256 aus Seed und Schlüssel, je Schicht die kleinsten; `allocate` teilt ganzzahlig auf; jede Zeile trägt `schicht_n`), `tasks` (Kodierauftrag je Kodierer mit Ausschnitten und Spannen nach F3, geprüft mit `georep.spans`, unter `validation.coding_root`, nie im Repo), `importer` (vorläufige Antwortdateien oder die Labeldatei einer Messung ins Format von F4), `merge` (zwei Kodierungen je Frage, Auftrag der Schlichtung, dann `labels.csv` mit `id, frage, …`, README und `guete.json` mit dem Modell je Rolle und dem Satz für die Seite; `restate` bringt Satz und Modellfelder der Labels bis 2026-11-26 in diese Form), `measures` (Wilson, Cohens κ, Krippendorffs α, Präzision, Recall, F1, Konfusionsmatrix, nDCG@k mit Gleichständen, geschichteter Anteil mit Wilson bei Kishs n_eff; rein und in reinem Python, gegen scikit-learn und Krippendorff 2011 geprüft), `score` (Übereinstimmung, Treffer je Schicht, in der Stichprobe und für die Grundgesamtheit, Güte eines Verfahrens), `paths`, `command` (der Unterbefehl `validate`, den `cli` mit drei Zeilen einhängt) |
| `contracts` | `configure()` für `settings.contracts` und die Prädikate der deal-Verträge |
| `profiling` | `profile_step`: ein echter Schritt unter cProfile, `.prof` datiert nach `docs/profiling/` |
| `cli` | `georep run, fetch, steps, status, profiles, publish, paths, bootstrap, pack, learn-bodies, export, regress, profile, validate, ml, search, summary`; global `--profile`; `run --models [--limit N]` und `profile --models` für Schritte mit Modell; `main(argv) -> int`; Exit 0, 1 (Domänenfehler), 2 (Bedienung) |
| `ml/` | Fundament F5, lokale Modelle (Abschnitt „Modelle"): `base` (Protokolle `Embedder` und `Generator`, `EmbeddingOptions`, `GenerationOptions`, `Reply`, `ModelUse` für `Step.models` und den Cache-Schlüssel), `ollama` (Backend über HTTP, Fabriken aus `[ml]`), `cache` (inhaltsadressiert, eine SQLite-Datei je Modell unter `cache_root/ml/`), `batch` (fortsetzbarer Stapellauf, `embed_texts`, `generate_texts`), `commands` (`georep ml status`, `georep ml bench`) |
| `export` | Parquet-Ergebnisse als CSV neben die Dateien; `csv_plan` und `write_csv` nutzt auch der Schritt `report` |
| `report/` | die Berichtsseite: `model` (frozen dataclasses aus den Parquet-Ergebnissen, `format_de`, Spaltendoku; mit Fremddaten `controls` und `derived` für die beiden neuen Abschnitte), `geometry` (Wahlbezirke vereinigen und vereinfachen, SVG-Pfade, GeoJSON), `charts` (Quantilklassen, Legende, `nice_ticks`, `Axes`, Choroplethe, Streudiagramm und Added-Variable-Plots als SVG), `documents` (Dokumente mit Treffer ohne Texte, Begriffe als Indizes, für `dokumente.json`), `terms` (Begriffe mit Treffer je Wahlbezirk, für `begriffe.json`, Punkt 49), `render` (Jinja2 mit Autoescape, Allowlist der Links; `sections` liest die Abschnitte aus `templates/sections/`; `render_map` für die Leaflet-Datei, `render_columns` für das Spaltenschema `spalten.html`, Punkt 36), `search` (Sucheinträge je kanonischem Begriff mit Wahlbezirken, Dokumenten und Art, dazu die Faltung als Spiegel des Abschnitts-Skripts), `literature` (die Einträge der Literaturübersicht: stadtneutral aus `literatur.toml` im Paket, stadtspezifisch aus dem Profil), `tables` (Register der veröffentlichten Tabellen: Datei, Beschreibung, Spaltendoku, CSV-Regeln; `all_tables` hängt die Tabellen der Beiträge an, Punkt 69), `pages` (Unterseiten der Beiträge im Rahmen der Hauptseite, je ein Schritt `page_<name>`, Punkt 69), `actors` (Vorhaben 15, Stufe 3: das Modell von `akteure.html` aus einer Zeile je Korpus-ID, der Prüfsatz aus `guete.json` und `RULE_CHECK`), `cycles` (Vorhaben 17, Stufe 3: das Modell von `zeit.html` aus den Tabellen von 17, der Prüfsatz aus `guete.json` und den Labels von F4 gegen `analysis.lexicon.VALIDATED`, die Festlegung der Hypothesen in `PREREGISTRATION`), `downloads` (Vorhaben 11 und 12, Stufe 3: `measured` und `has_extracted_rows` sagen, wo ein Download erscheint, `named` erkennt einen Wert mit Personennamen aus `report.names.person_titles`, `LabelCheck` und `read_quality` bauen den Prüfsatz aus `guete.json` und den Zahlen des Regelwerks), `dialog` (Vorarbeit V2: der allgemeine Haken des Dokumentdialogs, `DialogHook` und das Format von `data/<name>.json`), `similar` (Vorhaben 18, Stufe 3: die Zeilen des Hakens `aehnlich`, der Download `aehnliche_dokumente`, der Satz mit Modell, Lizenz, Quelle und der Präzision@5 aus `NEIGHBORS_CHECK`), `procedures` (Vorhaben 14, Stufe 3: das Modell von `vorgaenge.html`, der Prüfsatz aus drei `guete.json`, die Zeilen des Hakens `vorgaenge`), `need` (Vorhaben 22, Stufe 3: das Modell von `bedarf.html` aus den Tabellen von 22, kleine Karten und Streudiagramme mit dem Stadtbezirk als Schicht, die Prüfung der Klasse aus `guete.json` mit den drei Fällen aus § 4.1 des Messdokuments), `places` (Vorhaben 16, kleine Stufe 3: Beschriftung der Gewichtungen `ortsbezug` und `stelle` mit den beiden F1 der Bestätigung als Konstanten, die ein Test aus den Labels nachrechnet, und der Befund beider Kodierungen für „Methode und Grenzen“ aus ihren `guete.json`), `votes` (Vorhaben 28, Stufe 3: das Modell des Gasts `abstimmungen` auf `akteure.html` aus den Tabellen des Schritts, der Prüfsatz aus `guete.json` und `RULE_CHECK`, nur Fragen mit `alpha_genuegt`), `pledges` (Vorhaben 25, Stufe 3: das Modell von `versprechen.html` aus `zusagen_partei` und `zusagen_feld`, der Prüfsatz aus `guete.json` der Umbaurunde mit dem Feld `ausnahme` (α unter der vorab festgelegten Schwelle: die Zahlen stehen mit dem Satz davor, ohne das Feld bricht der Bau ab) und `MEASURED` für Präzision, Extraktion, Recall und Erfüllung), `themes` (Vorhaben 19, Stufe 3: das Modell von `themen.html` aus `politikfelder.parquet`, Gremien, Antragstellern von 15 und Treffern je Wahlbezirk, der Prüfsatz aus `guete.json` gegen die Konstanten `MEASURED`, die Anfragen des Bundestags als `BUNDESTAG_QUERIES`), `feeds` (Vorhaben 17: der Text eines Atom-Feeds je Wahlbezirk und `atom_problems`, die Prüfung ohne Netz und ohne lxml nach RFC 4287, der Form aus Anhang B und den Regeln des Projekts; rein, ohne Dateien), `build` (der Schritt `report`: Downloads, Schema, `summary.json`, Seiten), `comparison` und `publish` (`georep publish`: die Stadtseiten zusammentragen und `vergleich.html` bauen) |
| `deploy/` (kein Modul) | außerhalb des Pakets: `bin/georep-monitor.sh` und die systemd-Einheiten des wiederkehrenden Laufs; sie sprechen mit `georep` nur über CLI, Settings und Umgebung (Abschnitt Betrieb, Option 07) |

## Pipeline

Einundsechzig Schritte stehen im Register: einunddreißig im Kern (mit `street_points` der Startseite,
Punkt 93, nur mit `street_points.fetch`), die drei der Sitzungen, Beratungen und Personen (`meetings`,
`consultations` und `persons`, nur mit `council.enabled`, Fundament F6), je zwei der Beiträge von
Vorhaben 15, 14, 18, 26 und 22 (davon `need_data` nur mit `context.need.fetch`), vier von 17, je einer
von 11, 12, 16, 20, 28, 19 und 25 (`summaries` nur mit `summaries.enabled`) und die sechs Schritte der
Unterseiten (`page_akteure`, `page_vorgaenge`, `page_zeit`, `page_bedarf`, `page_themen`, `page_versprechen`). Jeder hat
Eingaben, Ausgaben und eine Schema-Version; welche ein Lauf hat, entscheiden die Settings, und
`georep steps` zeigt es. Dies ist die eine Stelle für die Zahl je Profil, nachgezählt am 2026-11-30 mit
`georep steps` auf `v0.50.0` mit Vorhaben 25 (Vorgaben der Profile, ohne die Schalter oben):

| Profil | Schritte | davon Netz | Modell |
|---|---|---|---|
| `duesseldorf` | 52 (mit `mandate_types`, `pledges` und `page_versprechen`) | 7 | 1 (`embeddings`) |
| `duesseldorf-vergleich` | 54 (dazu `compare`, `cycle_tests`; mit `pledges` und `page_versprechen`: es ist die Hauptperiode, sein `report` schreibt die Startseite zuletzt) | 7 | 1 |
| `duesseldorf-2014` | 42 (`precincts` statt `shapes`, ohne `streets_osm`, `pois_wiki`, Fremddaten und `need`) | 4 | 1 |
| `duesseldorf-2025` | 43 (mit `feeds` und `mandate_types`, ohne `streets_osm`, `pois_wiki`, Fremddaten, `topics` und `need`) | 4 | 1 |
| `moenchengladbach` | 41 (ohne Fremddaten, `committees`, `council_results`, `outcomes` und `votes`) | 6 | 1 |

Mit `council.enabled` kommen die drei Ratsschritte dazu (wo das Profil Endpunkte nennt) und, wo `persons.enabled` gilt, `mandates` und `signers` (Vorhaben 27), mit
`context.need.fetch` `need_data` (wo `need` läuft), mit `summaries.enabled` `summaries`. Netzschritte laufen nur mit `--online` oder über
`georep fetch`, Schritte mit lokalem Modell (`Step.models`, Fundament F5) nur mit `--models`; `georep fetch` führt `shapes`, `texts` und `raw_texts` mit, weil die Netzschritte die Flächen
brauchen und die Texte sonst im Cache liegen blieben. Mit
`topics.k = 0` fehlt der Schritt `topics`, und `weights` rechnet ohne Themenvarianten; `bodies` steht
vor `topics`, weil die Saat der Themen die Gremien je Dokument liest (Punkt 45). Den Schritt
`committees` gibt es nur mit `classify.enabled` und Ausschüssen im Profil. Die drei
Schritte der Kontrollvariablen (`context_data`, `context`, `controls`) gibt es nur mit Fremddaten,
also wenn `context.root` gesetzt ist; `parties` nur, wenn das Profil Fraktionsnamen mitbringt
(`[originators]`). Option 02 bringt zwei weitere Profilschritte: `precincts`
mit `crosswalk.enabled` und `compare` mit `compare.period`; mit `period.dictionary = "base"`
entfallen dafür `streets_osm` und `pois_wiki`. Option 01 bringt `shapes`: er entfällt, wo eine
Periode den Zuschnitt einer anderen rechnet (`precincts.enabled = false`). Fundament F6 bringt drei
Netzschritte nach `organizations`, nur mit dem Schalter `council.enabled` (Vorgabe aus) und je einen,
wo das Profil unter `[council]` einen Endpunkt nennt (Düsseldorf und Mönchengladbach: alle drei);
ihre Ausgaben liest bisher nur `council_results` von Vorhaben 26 (unten). Vorhaben 15 bringt als erster Beitrag (`georep.enrich`)
zwei Offline-Schritte vor `report`, `functions` und `cosponsors`, nur mit `functions.enabled` und
Urhebern im Profil (beide Stadtprofile schalten sie ein); Vorhaben 14 dahinter `references` und
`procedures`, nur mit `procedures.enabled` (beide Stadtprofile, alle drei Düsseldorfer Perioden);
Vorhaben 18 dahinter `embeddings` (mit Modell, nur mit `--models`) und `neighbors` (offline), nur
mit `embeddings.enabled` (beide Stadtprofile, alle drei Düsseldorfer Perioden); Vorhaben 17 vier:
`cycles` und `vocabulary` mit `cycles.enabled` (beide Stadtprofile, alle Perioden), `cycle_tests` nur
im Profil `duesseldorf-vergleich`, das die drei Perioden nennt (`cycles.periods`), und `feeds` nur in
der laufenden Periode (`feeds.enabled`). `cycle_tests` liest die Ausgaben der anderen Perioden wie
`compare`: `duesseldorf-2014` und `duesseldorf-2025` laufen vorher, sonst bricht `run` mit dem Pfad
der fehlenden Datei ab. Vorhaben 26 bringt dahinter `council_results` und `outcomes`, nur mit `outcomes.enabled` (die drei
Düsseldorfer Perioden; Mönchengladbach trägt einen anderen Wortschatz und bleibt aus), `outcomes`
nur, wenn auch die Schritte von 14 und 15 da sind. `council_results` ist der erste Offline-Schritt,
der die Ausgaben von F6 liest, als optionale Eingaben neben dem Paket.
Vorhaben 22 bringt zwei weitere dahinter, den Netzschritt `need_data` und `need`, nur mit
`context.need.enabled` (beide Stadtprofile; die Periodenprofile schalten ihn aus, Frage 22.5).
`need_data` steht wie die Ratsschritte zusätzlich hinter einem eigenen Schalter,
`context.need.fetch` (Vorgabe aus, nicht im Fingerprint; für eine Shell
`GEOREP_CONTEXT__NEED__FETCH=true`): ohne ihn lädt ein bloßes `georep fetch` die zehn Archive
nicht, und `need` rechnet aus dem Paket (Review 2026-11-24, N1).
Vorhaben 11 bringt `sections` als **frühen** Schritt (Punkt 74) unmittelbar vor `weights`, nur mit
`structure.enabled` (beide Stadtprofile und alle Perioden): Vorhaben 16 rechnet die Stelle eines
Treffers aus den Abschnitten, und `weights` liest sie. Vorhaben 16 bringt dahinter `places`, ebenfalls
früh, nur mit `places.enabled` (die drei Düsseldorfer Profile; Mönchengladbach bleibt aus): ohne
Rohtext schreibt er keine Spanne und je Paar eine Zeile ohne Stelle, und `weights` rechnet dann keine
Gewichtung nach Stelle. Vorhaben 12 bringt `identifiers` als späten
Schritt vor `report`, nur mit `identifiers.enabled` (beide Stadtprofile, die Perioden erben); ohne
Rohtext schreibt er seine Tabelle leer, statt den Lauf scheitern zu lassen.
Vorhaben 28 bringt `votes` als letzten Beitrag, nur mit `votes.enabled` und dem Beratungsverlauf von 26
(die drei Düsseldorfer Perioden; Mönchengladbach bleibt aus wie 26). Er liest den Beratungsverlauf und,
wo ein vorab festgelegter Zeitraum in der Periode liegt, Korpus und Urheber aus Option 04; kein Netz.

| Schritt | Netz | liest | schreibt |
|---|---|---|---|
| `opendata` | ja | die Quellen des Profils (Wahlergebnis, Flächen, optional Straßenverzeichnis und Wahlbezirksnamen) | `external/` mit den Dateinamen der Quelle |
| `shapes` | nein | die Quellgeometrie (GeoJSON, Shapefile-Zip oder Esri-JSON) und die Regeln aus `[precincts]` (`format` entscheidet, und der Validator prüft, welche Schlüssel zu der Form gehören) | `interim/stimmbezirke.geojson` (drei Eigenschaften, CRS der Quelle) |
| `context_data` | ja | Open-Data-Portal: Tabelle je Raumeinheit, ihre Flächen, die Erläuterung der Indikatoren | `external/` unter den Namen aus `context.files` |
| `papers` | ja | OParl-Liste, neueste zuerst, Abbruch unter dem Periodenbeginn; beim zweiten Mal `modified_since`, `--max-pages` als Probe | `raw/papers.jsonl` |
| `organizations` | ja | OParl-Endpunkt `organizations`: Fraktionen, Ausschüsse, Bezirksvertretungen (Düsseldorf: eine Seite, 58 Objekte, 0,47 s) | `raw/organizations.json` |
| `meetings` | ja | OParl-Liste `meetings` mit eingebetteter Tagesordnung, neueste zuerst; behält Sitzungen ab `period.start` ohne Obergrenze, Abbruch nach der ersten Seite, die mehr als `council.created_margin_days` vor dem Beginn angelegt wurde; immer vollständig (F6) | `raw/meetings.jsonl`, `raw/agenda_items.jsonl` |
| `consultations` | ja | OParl-Liste `consultations`: Paper, Sitzung, Tagesordnungspunkt, Rolle je Beratung; beim zweiten Mal `modified_since` (F6) | `raw/consultations.jsonl` |
| `persons` | ja | OParl-Liste `people` mit eingebetteten Mitgliedschaften, ohne Kontaktdaten; immer vollständig (F6) | `raw/persons.jsonl`, `raw/memberships.jsonl` |
| `pdfs` | ja | Download-URLs der Paper, seriell mit Pause, `--limit` | `cache_root/<profil>/pdf/*.pdf`, `…/pdf/manifest.jsonl` |
| `streets_osm` | ja | Overpass je Stimmbezirkspolygon (aus `interim/stimmbezirke.geojson`) | `raw/streets_per_district.json` |
| `pois_wiki` | ja | Wikidata-SPARQL, Wikipedia-GeoSearch je Stimmbezirk (ebenda) | `raw/wikipedia_dict.json` |
| `texts` | nein | PDFs ohne aktuellen Text | `cache_root/<profil>/text/texts.parquet` |
| `raw_texts` | nein | PDFs ohne aktuellen Rohtext (Fundament F1); ohne PDFs bleibt der Store aus dem Paket oder entsteht leer | `cache_root/<profil>/text/rohtexte.parquet` |
| `precincts` | nein | nur mit `crosswalk.enabled`: eigenes Stimmbezirks-GeoJSON, eigene Wahlbezirksflächen, Stimmbezirke der Hauptperiode als Zielzuschnitt | `processed/stimmbezirke_zuordnung.parquet` |
| `voters` | nein | Wahlergebnis-CSV; mit `crosswalk.enabled` zusätzlich die Wahlbezirks-CSV, die Zuordnung und die Stadtbezirke der Hauptperiode | `processed/wahlbezirke_waehler.parquet`, `processed/wahlbezirke_stadtbezirke.parquet` |
| `context` | nein | Stimmbezirke (Fläche und Wahlberechtigte), Raumeinheiten, Tabelle der Quelle, Wähler | `processed/wahlbezirke_kontext.parquet`, `processed/wahlbezirke_crosswalk.parquet` |
| `streets` | nein | Straßen je Stimmbezirk | `processed/wahlbezirke_strassen.parquet` |
| `pois` | nein | Orte; mit `search.city_facilities` fallen Einrichtungen mit Stadtnamen aus beiden Ausgaben (decisions.md, Punkt 44a) | `processed/wikidata_vis.parquet`, `processed/wikidata_agg.parquet` |
| `dictionary` | nein | Orte und Straßen je Wahlbezirk | `processed/combined_searchdict.parquet` |
| `street_points` | ja | nur mit `street_points.fetch` (Startseite, `docs/plan-startseite-2026-11.md`, § 4.2): die Gebäudereferenzen NRW aus `street_points.url` und, wo das Profil eine Quelle nennt, die Stadtteile aus `street_points.labels.url` nach `cache_root/startkarte/`, eine Datei jünger als `cache.opendata_s` nicht noch einmal; die Stimmbezirke der gerechneten Wahlbezirke, die Straßen je Wahlbezirk | `external/startkarte/` mit `strassenpunkte.parquet` (je Paar Straße und Wahlbezirk des Wörterbuchs der Medoid der Hausnummern der Gemeinde `city.ags`, auf `round_m` gerundet, und ihre Zahl; keine Hausnummer), `stadtteile.parquet` (Name und Punkt auf der Fläche) und `quellen.json`; `georep pack --street-points` packt sie nach `snapshots/<stadt>-strassenpunkte/`, `bootstrap` kopiert das Paket aus `street_points.package` zurück. `[street_points]` steht nicht im Settings-Fingerprint, der Stamp trägt Quelle, Raster und Namen als `extra` |
| `corpus` | nein | Metadaten und Texte | `interim/papers.parquet` |
| `bodies` | nein | Korpus (`id`, `reference`, `consultation_organizations`), dazu `raw/beratungsfolge.parquet`, wo das Profil eines nennt (Punkt 58) | `processed/papers_gremien.parquet` |
| `topics` | nein | Korpus (Texte), mit Saat auch die Gremien je Dokument | `processed/themen.parquet`, `processed/themen_dokumente.parquet`, `interim/themen_anteile.parquet` |
| `committees` | nein | Korpus (Texte), Gremien je Dokument | `processed/papers_ausschuss.parquet`, `processed/ausschuss_zuordnung.parquet` |
| `index` | nein | Wörterbuch, Korpus | `processed/inverted_index.parquet` |
| `timeline` | nein | Korpus, Index, Wörterbuch | `processed/monatsreihe.parquet`, `processed/wahlbezirke_monate.parquet` |
| `results` | nein | Wörterbuch, Index, Wähler | `processed/wahlbezirke_auswertung.parquet` |
| `metrics` | nein | Auswertung, Wörterbuch | `processed/wahlbezirke_kennzahlen.parquet` |
| `body_hits` | nein | Auswertung, Gremien je Dokument, Stadtbezirke | `processed/wahlbezirke_gremien.parquet`, `processed/gremien.parquet` |
| `sections` | nein | nur mit `structure.enabled` (Vorhaben 11): Korpus (`id`, `paper_type`, `file_name`, Beratungsfolge), Rohtextstore, `raw/beratungsfolge.parquet`, wo das Profil eines nennt; ohne Rohtext läuft er und schreibt leere Zeilen | `processed/dokumente_abschnitte.parquet` (Spannen nach F3 auf dem Rohtext: Abschnitte und Kopffelder), `processed/dokumente_kopf.parquet` (Formular, Amt, Amtsbezeichnung, Beratungsfolge mit Kürzel, Sitzung, Briefdatum, Unterzeichnerrolle, Beschlussvorschlag mit Quelle, `rumpf_leer`; eine Zeile je Korpus-ID) |
| `places` | nein | nur mit `places.enabled` (Vorhaben 16): Korpus (`id`, `name`, `file_name`, `text`), Rohtextstore, die Abschnitte aus `sections`, Wörterbuch, Index, Straßen je Wahlbezirk, mit `places.house_numbers` die Kopie des Adresspakets (`external/adressen/adressen.parquet`); ohne Rohtext keine Spanne | `processed/treffer_stellen.parquet` (Spannen nach F3 mit `stelle`, `im_titel`, `listenzeile`, `hausnummer`), `processed/dokumente_wahlbezirke_stelle.parquet` (je Paar der Suche), `processed/adressen_wahlbezirke.parquet` (nur lokal) |
| `weights` | nein | Wörterbuch, Index, Korpus (`id`, `paper_type`), Wähler, Themenanteile; optional die Stellen aus `places` (`treffer_stellen`, Vorhaben 16) für `ortsbezug` und `stelle` | `processed/wahlbezirke_gewichtet.parquet`, `processed/gewichte_begriffe.parquet` |
| `controls` | nein | Auswertung, Kontrollvariablen | `processed/regression_kontrollen.parquet` |
| `parties` | nein | Korpus, Auswertung, Wähler, dazu `raw/organizations.json`, wenn vorhanden | `processed/dokumente_urheber.parquet`, `processed/wahlbezirke_urheber.parquet`, `processed/wahlbezirke_parteien.parquet` |
| `compare` | nein | nur mit `compare.period`: die Auswertung und das Wörterbuch beider Perioden | `processed/wahlbezirke_vergleich.parquet` |
| `functions` | nein | Vorhaben 15: Korpus (`id`, `paper_type`, `name`, `text`), Urheberklasse aus `dokumente_urheber` | `processed/dokumente_funktion.parquet` (`id`, `funktion`, `instrument`, `quelle`, `variante`; eine Zeile je Korpus-ID) |
| `cosponsors` | nein | Vorhaben 15: Korpus (mit `date`), Urheber und `parteien`, Gremienart aus `papers_gremien`; die Fraktionen und Mehrheiten aus den Settings | `processed/dokumente_antragsteller.parquet` (`id`, `antragsteller`, `fraktionen`, `quelle`, `gemeinsam`, `lager`; eine Zeile je Korpus-ID) |
| `references` | nein | nur mit `procedures.enabled` (Vorhaben 14): Korpus, Textstore (Extraktor der Spannen), als optionale Eingabe der Rohtextstore (die Spannen liegen über `flatten_with_offsets` auf dem Rohtext, wo es ihn gibt, sonst auf dem Textstore), `raw/anlagen.parquet`, die Paper der Nachbarperioden aus ihren Paketen (`procedures.related`) | `processed/verweise.parquet` (Spannen nach F3: jede Nummer im Text, auch ohne Ziel), `processed/vorgang_kanten.parquet` (je Paar eine Kante, nennende Drucksache im eigenen Korpus, schwache eingeschlossen) |
| `procedures` | nein | nur mit `procedures.enabled`: Korpus, Gremien je Dokument, die eigenen Kanten, `raw/anlagen.parquet`, Paper und Textstore der Nachbarperioden (Texte nur der Drucksachen, die eine starke Kante haben können) | `processed/dokumente_vorgang.parquet` (Vorgang, Rolle, Tiefe, Größe je Korpus-ID), `processed/antwortzeiten.parquet` (je Anfrage Quelle, Datum und Tage der Antwort, Alter beim Abruf, Praxis des Gremiums) |
| `embeddings` | Modell | nur mit `embeddings.enabled` und `--models` (Vorhaben 18): Korpus (`id`, `name`, `file_name`) und Rohtextstore; je Datei mit Rohtext die Stücke nach `18-stuecke-1`, eingebettet über `embed_texts` und den Modellcache (Prompt `18-stuecke-1`) | nur lokal: `processed/einbettungen_stuecke.parquet` (`datei`, `stueck`, `start`, `end` im Rohtext, `vektor` als `Array(Float32, 768)`, normiert), `processed/einbettungen_dokumente.parquet` (`id`, `datei`, `vektor`: Mittel der ersten drei Stücke, normiert; eine Zeile je Korpus-ID mit Rohtext) |
| `neighbors` | nein | nur mit `embeddings.enabled`: als optionale Eingaben die Dokumentvektoren und die Kopie des Nachbarpakets (`raw/aehnliche_dokumente_paket.parquet`) | `processed/aehnliche_dokumente.parquet` (`id`, `rang` 1 bis 10, `nachbar`, `aehnlichkeit`; zehn Zeilen je Korpus-ID, nie die eigene Datei): aus den Dokumentvektoren, ohne sie aus dem Paket, ohne beides leer |
| `cycles` | nein | Vorhaben 17: Korpus (`id`, `date`, `paper_type`, `name`, `text`), Urheberklasse, Gremienart, Monatsreihe aus `timeline` (je Monat dieselbe Zählung, sonst Abbruch); Periode, Wahltage und Muster aus `[cycles]` | `processed/zeit_monate.parquet` (`monat`, `wahljahr`, `gremium_art`, `urheber_art`, `instrument`, `dokumente`, `mit_text`, `haushaltsantraege`; jede vorkommende Kombination in jedem Monat), `processed/haushaltsmonate.parquet` (je vollständigem Wahljahr der Haushaltsmonat) |
| `vocabulary` | nein | Vorhaben 17: Korpus (`id`, `name`, `text`, `file_name`), das Lexikon aus dem Paket (Version und Hash im Stamp), optional der Rohtextstore | `processed/dokumente_bundesvokabular.parquet` (`id`, `kategorien`, `kopf`, `lexikon`; eine Zeile je Korpus-ID), `processed/bundesvokabular_spannen.parquet` (Spannen nach F3 auf dem Rohtext, `kind = bundesvokabular`, `norm` die Kategorie) |
| `cycle_tests` | nein | Vorhaben 17, nur mit `cycles.periods`: je Periode `zeit_monate`, `haushaltsmonate`, `dokumente_bundesvokabular`, Korpus und Urheber, gleichnamige mit ihrem Pfad im Stamp (`input_key`, Punkt 76) | `processed/zeit_hypothesen.parquet` (Kern aus `analysis.hypotheses`, dazu Rolle, Maß, Test, Statistik, Effekt mit Intervall, Randomisierung, Anteile je Periode, Lexikon, Datenstand; eine Zeile je Haupttest und Sensitivität) |
| `feeds` | nein | Vorhaben 17, nur mit `feeds.enabled`: Korpus, Wörterbuch, Index, optional `raw/papers.jsonl` (OParl `modified`) | `site/feeds/wahlbezirk-NN.xml` (Atom, je Wahlbezirk des Wörterbuchs die neuesten Dokumente sichtbarer Begriffe, ohne Treffer ein leerer Feed mit dem Stand der Daten; Feeds weggefallener Wahlbezirke weg) und als erste Ausgabe die Liste `processed/wahlbezirke_feeds.parquet` |
| `council_results` | nein | nur mit `outcomes.enabled` (Vorhaben 26): Korpus (IDs); optional der Netzlauf von F6 (`raw/meetings.jsonl`, `agenda_items.jsonl`, `consultations.jsonl`, gelesen mit `georep.oparl`) und das Paket in `raw/tagesordnungspunkte.parquet`: der Netzlauf gilt, wo alle drei Dateien liegen, sonst das Paket, ohne beides ein `MissingInputError` | `processed/beratungsverlauf.parquet` (`id`, `beratung`, `top`, `gremium`, `beratung_rolle` (Schema-Version 2; im Paket heißt sie `rolle`), `sitzung`, `nummer`, `ordnung`, `result`, `stufe`; Schlüssel `id`, `beratung`, `top`, eine Zeile mit `top` null je Beratung ohne Punkt; ein Eintrag, den `[outcomes.results]` nicht kennt, bricht ab) |
| `outcomes` | nein | Beratungsverlauf, Korpus (Datum, Dokumentart, Titel, Text), die Kanten von 14 (`vorgang_kanten`, nur starke), die Antragsteller von 15, `papers_gremien`; die Rolle je Dokument mit `prep.references.role_of` (14) | `processed/beschlusslage.parquet` (eine Zeile je Korpus-ID: Rolle des Dokuments `dokument_rolle`, Klasse, grobe Klasse, maßgeblicher Eintrag mit Punkt, Gremium und Datum, Tage, Beratungen, beantragter Prüfauftrag nur bei angenommenen Anträgen, erste Folgevorlage -- je Profil eine Untergrenze (Kanten nur im eigenen Korpus) --, Tragfähigkeit des Eintrags), `processed/antragserfolg.parquet` (je Periode, Gremienart und Fraktion `n`, `angenommen`, `erwartet`, `beob_erw`) |
| `mandates` | nein | nur mit `persons.enabled` und `council.enabled` (Vorhaben 27): `raw/persons.jsonl`, `memberships.jsonl`, `meetings.jsonl` | `processed/mandate.parquet` (`person`, `gremium`, `beginn`, `ende`, `fraktion`, `ratssitz_periode`; keine Namen) |
| `signers` | nein | wie `mandates`, dazu Korpus, Gremien, Urheber und Rohtext | `processed/dokumente_personen.parquet` (Paare mit Kennung, lokal), `dokumente_personen_status.parquet` (`n_personen` je Dokument), `unterzeichner_gremien.parquet` (Zählungen mit Zellenregel) |
| `mandate_types` | nein | nur mit `persons.enabled` und einem Wahlpaket: `external/wahl/*.parquet` | `processed/mandatstyp_sitze.parquet`, `mandatstyp_deckung.parquet` |
| `pledges` | nein | nur mit `pledges.enabled` (Vorhaben 25, nur die Hauptperiode): `external/versprechen/zusagen.parquet` und `dokumente.parquet` (das Paket, kein Text) | `processed/zusagen_partei.parquet` (eine Zeile je Programm oder Vereinbarung und je Partei ohne Programm: `partei`, `name`, `dokument`, `art`, `jahr`, `programm_gefunden`, `absaetze`, `zusagen`, `mit_treffer`, `paare`, `vorgaenge`, `quote`; ohne Programm sind die Zahlen leer, die Quote unter `min_cell` Zusagen auch), `processed/zusagen_feld.parquet` (je Dokument alle 22 Politikfelder: `zusagen`, `mit_treffer`, `quote`) |
| `votes` | nein | nur mit `votes.enabled` und `outcomes.enabled` (Vorhaben 28): Beratungsverlauf von 26; mit einem Zeitraum aus `votes.windows` in der Periode auch Korpus (`paper_type`) und `dokumente_urheber` | `processed/abstimmungen.parquet` (eine Zeile je Tagesordnungspunkt mit Beratung: `top`, `paper`, `sitzung`, `datum`, `gremium` wie 26, `gremium_art`, `nummer`, `result`, `ergebnis`, `geaendert`, `form`, `form_quelle = result`; ein Punkt zweier Beratungen bricht ab), `processed/abstimmungen_gremien.parquet` (je Gremienart Punkte, Beschlüsse, angenommen, abgelehnt, einstimmig, mehrheitlich, ohne Angabe, geändert), `processed/abstimmungen_hypothesen.parquet` (Kern aus `analysis.hypotheses` mit Rechnung, Partei, Entscheidung, Grund, Anteil und Grenzen; leer ohne Zeitraum) |
| `policy_areas` | nein | nur mit `policy_areas.enabled` (Vorhaben 19): die Kopie des Pakets `raw/politikfelder_paket.parquet`, Korpus, `papers_gremien` | `processed/politikfelder.parquet` (eine Zeile je Korpus-ID: `id`, `politikfeld` (Code des CAP oder leer ohne Rohtext), `quelle = klassifikator`, `modell = xlm-roberta-large@<acht Ziffern>`, `prompt` leer, `wahrscheinlichkeit`, `abgeschnitten`; geprüft mit `check_areas`), `processed/politikfelder_anteile.parquet` (je Gremiumsart, zuerst `alle`, jeder Code mit Zahl und Anteilen); der Stamp trägt `chars` und `weights_sha256` als Zusatz |
| `need_data` | ja | Vorhaben 22: die Archive aus `[context.need]` (Unfallatlas je Jahr, Zensus-Gitter, Schuldaten, Sozialindex) nach `cache_root/bedarf/`, eines jünger als `cache.opendata_s` nicht noch einmal; die Stimmbezirke | `external/bedarf/` mit `unfaelle.parquet`, `zensus2022.parquet`, `schulen.parquet` (die Gemeinde aus `city.ags`, Zellen mit Mittelpunkt in einem Stimmbezirk; Unfälle und Schulen ohne Koordinate verworfen und in der Zeile des Laufs gezählt) und `quellen.json` (URL, Bytes, SHA-256, Abrufdatum je Archiv) |
| `need` | nein | Vorhaben 22: die Auszüge, Stimmbezirke, Auswertung, Stadtbezirke; mit Klassen im Profil und `classify.enabled` den passenden Ausschuss, mit Fremddaten und Hypothesen die Kontextvariablen | `processed/wahlbezirke_bedarf.parquet` (eine Zeile je Wahlbezirk: Einwohner, Unfälle mit Band von 20 m, scharf und geteilt, Miete, Schulen und Index, Dokumente und Anteile der Klassen) und, mit Hypothesen oder Paaren im Profil, `processed/bedarf_hypothesen.parquet` (Kern `hypothese`, `p`, `p_holm`, `ergebnis`, `n`, `festgelegt`, dann `deutung` mit den Wörtern aus § 8 des Messdokuments, Rechnung, Maß, Wert, Intervall) |
| `identifiers` | nein | Vorhaben 12: Rohtextstore (`name`, `text`, `extractor`; eine andere Schema-Version gilt als leer), Korpus (`id`, `file_name`), als optionale Eingabe die Abschnitte aus `sections` (11); die Muster aus den Settings | `processed/kennungen.parquet` (Spannen nach F3 mit `attr` dahinter: `bplan`, `fnp`, `betrag`, `termin`, `amt`, `dezernat`; jede Korpus-ID der Datei, `section` aus den Abschnitten von 11) |
| `summaries` | Modell | nur mit `summaries.enabled` (in allen Profilen aus) und `--models` (Vorhaben 20): Korpus, Rohtextstore, die Abschnitte und der Kopf aus `sections` (11); als optionale Eingaben Urheber, Antragsteller, Gremien je Dokument, Wörterbuch und, wo das Profil eines nennt, das Paket der Beratungsfolge | nur unter `cache_root/<profil>/summaries/`: `kurzfassungen.parquet` (je Korpus-ID Text oder Grund), `kurzfassungen_treue.parquet` (Zählung der Treueprüfung); nie unter `data_root`, nie auf der Seite |
| `report` | nein | die Ergebnistabellen, Korpus, die kanonischen Stimmbezirke des gerechneten Zuschnitts (mit Vergleich auch dessen Tabelle), mit Fremddaten auch die drei Tabellen der Kontrollvariablen und die Erläuterung der Indikatoren, mit Straßenverzeichnis auch dieses; der Textstore (Extraktor je Text) und, als optionale Eingabe, der Rohtextstore für die Sätze über Extraktor und Rohtext in „Methode und Grenzen“; der zweite steht nur da, wenn der Store vollständig ist (`complete_raw_texts`); die Tabellen der Beiträge und, für die Prüfsätze unter den Downloads, `guete.json` und `stichprobe.json` aus `validierung/` (Vorhaben 11 und 12), mit `places.enabled` auch die beiden Runden von 16 für den Satz zum Ortsbezug in „Methode und Grenzen“; die Eingaben der Dialog-Haken (Vorarbeit V2) | `site/index.html` (Startseite mit Stamp), `site/details.html` (die Auswertung), `site/karte.html`, `site/spalten.html` (das Spaltenschema, Punkt 36), `site/data/` (Parquet, CSV, `wahlbezirke.geojson`, `schema.json`, `summary.json`, `dokumente.json`, `karte.json` für die Startkarte, je Dialog-Haken `data/<name>.json`, Vorarbeit V2) |

Die Tabelle steht in der Reihenfolge des Registers, also in der Reihenfolge, in der `georep run`
die Schritte plant (`georep steps` zeigt sie für ein Profil). Neben der ersten Ausgabe jedes
Schritts liegt `<datei>.stamp.json` mit den SHA-256-Hashes der Eingaben, dem
Settings-Fingerprint, der Code-Version, der Schema-Version und einem Zusatz, den nur der Schritt
`report` füllt (Punkt 53: ein Hash über die Vorlagendateien des Pakets, `literatur.toml` und
`settings.report` — beides steht in keinem Eingabe-Hash und nicht im globalen Fingerprint). Stimmt alles, ist der Schritt aktuell und wird
übersprungen; sonst läuft er und sagt, warum („Eingabe geändert: texts.parquet", „Code-Version 0.6.0 ->
0.7.0"). `--force` erzwingt, `--dry-run` plant nur. Jeder Lauf druckt je Schritt eine Zeile mit der Anzahl,
auf die er gewirkt hat, und die Sekunden. Laufzeiten je Schritt stehen datiert in
[profiling/README.md](profiling/README.md) und in den Messdokumenten der Vorhaben unter `plans/`.

## Datenhaltung

```
reference/                 der Datensatz der Arbeit; wird nur gelesen (guard_writable)
  moenchengladbach/        das Paket der zweiten Stadt: external/, raw/, cache/text/texts.parquet (Punkt 56)
snapshots/<periode>/       dieselbe Form je weiterer Wahlperiode: 2014-2020 und 2025 (Punkt 56)
snapshots/duesseldorf-beratungsfolge/   nur raw/beratungsfolge.parquet: die Beratungsfolge je Dokument
                           der Hauptperiode, deren Korpus sie nicht trägt (Punkt 58)
snapshots/duesseldorf-rohtexte/   nur cache/text/rohtexte.parquet: der Rohtext der Hauptperiode, damit
                           eine Kette ohne PDFs ihn hat (Fundament F1)
snapshots/<stadt>-anlagen/ nur raw/anlagen.parquet: die Anlagen je Drucksache (Name, Datum) aus dem
                           HTTP-Cache, Düsseldorf mit allen drei Perioden (Vorhaben 14)
snapshots/duesseldorf-aehnlich/   nur raw/aehnliche_dokumente_paket.parquet: die zehn ähnlichen Dokumente
                           je Korpus-ID der Hauptperiode, ohne Vektoren (Vorhaben 18)
snapshots/duesseldorf-beschluesse/   raw/tagesordnungspunkte-<periode>.parquet: je Periode die Tabelle
                           Paper x Tagesordnungspunkt aus dem Netzlauf von F6 (Vorhaben 26)
snapshots/<stadt>-bedarf/  nur external/bedarf/: die Stadtauszüge der Bedarfsquellen (Unfälle, Zensus-Gitter,
                           Schulen, quellen.json) für Düsseldorf und Mönchengladbach (Vorhaben 22)
snapshots/<profil>-politikfelder/   nur processed/politikfelder.parquet: die Vorhersage des Klassifikators
                           je Korpus-ID, je Datensatz, CC0 1.0 (Vorhaben 19, seit 2026-12-03)
context/                   Fremddaten je Raumeinheit mit README (Quelle, Lizenz, Stand, SHA-256); wird nur gelesen
validierung/<vorhaben>/    Fundament F4, je Vorhaben und Runde: codebuch.toml, stichprobe.csv und .json, labels.csv, README.md,
                           guete.json -- Schlüssel, Labels und Zahlen, kein Ratstext (docs/validierung.md)
data_root/                 Standard ./data, gitignored
  <profil>/                ein Ordner je Lauf: jede Stadt unter ihrem Slug, jede Periode unter ihrem
                           Namen (Punkt 52); Standard ohne --profile ist der Slug der Stadt der Arbeit
    external/              Eingaben der Quellen, Dateinamen und Formate der Quelle (CSV, GeoJSON, Shapefile-Zip, Esri-JSON)
    external/bedarf/       Vorhaben 22: die Stadtauszüge aus need_data oder dem Paket (Parquet und quellen.json)
    raw/                   papers.jsonl, organizations.json, beratungsfolge.parquet (Punkt 58),
                           anlagen.parquet (Vorhaben 14), aehnliche_dokumente_paket.parquet (Vorhaben 18),
                           tagesordnungspunkte.parquet (Vorhaben 26), politikfelder_paket.parquet (Vorhaben 19),
                           streets_per_district.json, wikipedia_dict.json; F6: meetings.jsonl,
                           agenda_items.jsonl, consultations.jsonl, persons.jsonl, memberships.jsonl
    interim/               papers.parquet (Korpus: Metadaten plus Text), stimmbezirke.geojson (kanonisch),
                           themen_anteile.parquet (Themenanteile je Dokument, nicht veröffentlicht)
    processed/             die Ergebnistabellen als Parquet (zstd), je mit Stamp; mit Fremddaten drei mehr; dazu stimmbezirke_zuordnung (Profil mit Crosswalk)
                           (nicht veröffentlicht: papers_gremien, papers_ausschuss und wikidata_agg);
                           Vorhaben 14: verweise, vorgang_kanten, dokumente_vorgang, antwortzeiten
                           (veröffentlicht alle außer verweise, dessen Stellen vom Rechner abhängen);
                           Vorhaben 18: aehnliche_dokumente, und nur lokal (nie im Repo, nie auf der
                           Seite) einbettungen_stuecke, einbettungen_dokumente und suche_wortmatrix
                           (die Wortmatrix von `georep search`, Schlüssel in den Metadaten);
                           Vorhaben 26: beratungsverlauf, beschlusslage, antragserfolg;
                           Vorhaben 11: dokumente_abschnitte, dokumente_kopf
    site/                  die Berichtsseite: index.html (Startseite, mit Stamp), details.html (die ganze Auswertung),
                           karte.html (Leaflet), spalten.html (das Spaltenschema) und data/ mit den Download-Dateien
    site/<periode>/        eine Unterseite, wenn eine zweite Wahlperiode gerechnet ist: der Pages-Workflow
                           legt sie hierher, weil der Abschnitt „Zwei Wahlperioden" sie relativ verlinkt
  kodierung/<vorhaben>/    Standard von validation.coding_root (bei Konrad messdaten/kodierung/ auf
                           xtraspace): A/, B/, schlichtung/ mit Auftrag, Codebuch und Antworten; nie im Repo
  site/                    was veröffentlicht wird und was GitHub Pages hochlädt: `georep publish` kopiert
                           die erste Stadt aus publish.cities hierher, jede weitere nach site/<slug>/, und
                           legt vergleich.html daneben
cache_root/                Standard data_root/cache
  <profil>/pdf/            <dateiname>.pdf, manifest.jsonl (URL, SHA-256, Größe, Zeit)
  <profil>/text/texts.parquet   alle Texte mit Extraktorname, PDF-Hash, Herkunft, Zeichenzahl
  <profil>/text/rohtexte.parquet   der Rohtext derselben PDFs (Fundament F1, Schema-Version 2): Groß- und
                           Kleinschreibung, Zeilen, Vorlagenkopf, \f zwischen den Seiten; Seitenzahl,
                           Zeichenzahl, Extraktorname mit Zusatz +roh, PDF-Hash, form_feeds (die
                           Offsets der \f, die eine Seite selbst trug; fast immer leer)
  http.sqlite              requests-cache, von allen Profilen geteilt (der Schlüssel ist die URL);
                           Lebensdauer je Quelle, PDFs nie
  ml/<modell>.sqlite       Modellcache (Fundament F5), eine Datei je Modell, von allen Profilen
                           geteilt; Schlüssel Digest, Prompt-Version, SHA-256 der Eingabe
  bedarf/                  Vorhaben 22: die Archive der Bedarfsquellen, unverändert, von allen Profilen
                           geteilt (bundesweit: dieselbe Datei für jede Stadt); need_data lädt eines erst
                           wieder, wenn es älter ist als cache.opendata_s
```

**Ein Datenpaket ist ein `reference_root`** oder eine einzelne Datei, die ein Profil nennt:
`Layout.reference_view()` liest ein `reference_root` als Datenwurzel mit `cache_root =
<reference_root>/cache`, darum liegt der Textstore eines Pakets unter `cache/text/`. `reference/` ist
der Datensatz der Arbeit im Altformat (`interim/paper_with_text.json`), `reference/moenchengladbach/`,
`snapshots/2014-2020/` und `snapshots/2025/` tragen das eigene Format (`raw/papers.jsonl`,
`cache/text/texts.parquet`), `context/` die Fremddaten; die übrigen Pakete tragen je eine Datei, die
ein Korpus nicht hat (Beratungsfolge, Texte und Rohtext der Hauptperiode, Anlagen, ähnliche
Dokumente, Tagesordnungspunkte, Auszüge der Bedarfsquellen). `bootstrap` übernimmt sie, wo das Profil
sie unter `[bodies]`, `[bootstrap]` oder dem Block seines Vorhabens nennt, die beiden Textpakete nur,
wenn ihre Namen zu den Dateien der Referenz passen. Jedes Paket trägt ein README mit Herkunft,
Lizenz, Abrufdatum, den Zahlen des Laufs und der SHA-256 jeder Datei; `tests/unit/test_data_packages.py`
hält beides zusammen und lässt keine PDFs, Stamps, Manifeste und Caches hinein. Die Liste aller Pakete
mit Größen steht an einer Stelle, in [technik.md](technik.md), § 3. Die Schritte von Vorhaben 14 lesen
außerdem die Pakete der Nachbarperioden (`raw/papers.jsonl` und Textstore, für die Hauptperiode
`reference/raw/paper_objects.json`) nur lesend, ihr Hash steht im Stamp.

Eingaben behalten die Formate der Quellen, weil sie Rohdaten sind; alles Abgeleitete ist Parquet und trägt
`georep.schema_version` in den Metadaten. Append-artige Metadaten (`papers.jsonl`, `manifest.jsonl`) bleiben
JSONL. CSV entsteht nur für Menschen (`georep export`). Zwei Läufe auf denselben Eingaben schreiben
byteidentische Parquet-Dateien: alle Ausgaben sind sortiert, Mengen werden zu sortierten Listen.

## Sicherheit: was „nichts geht kaputt" heißt

1. Unter `reference/` und unter dem `reference_root` eines Profils (`snapshots/<periode>/`) schreibt nichts; `Layout.guard_writable` verweigert jeden Pfad darunter, auch über Symlinks.
2. Jeder Schreibvorgang ist atomar: Temporärdatei im Zielverzeichnis, `fsync`, `os.replace`. Ein Abbruch hinterlässt die alte Datei oder die neue, nie eine halbe.
3. Fehlende Eingaben sind `MissingInputError` vor dem Lauf, leere Ergebnisse `EmptyResultError` vor dem Schreiben, falsche Spalten `SchemaError`.
4. Wiederholung ohne Änderung ist ein No-op und sagt das; `--dry-run` zeigt den Plan.
5. Netz: 180 s Timeout je Aufruf, fünf Wiederholungen mit Backoff bei 429 und 5xx, eine Sekunde Pause zwischen Seiten und Dateien; der PDF-Download isoliert Fehler je Datei und berichtet Zähler; Antworten ohne `%PDF` werden abgewiesen.
6. Domänenfehler (`GeorepError`) werden an genau einer Stelle gefangen, am Rand in `cli.main`, mit einer Zeile auf stderr und Exit 1. Vertragsverletzungen (deal) sind Programmierfehler und laufen durch.
7. Caches sehen, was sie sehen müssen: Stamps tragen Eingabe-Hashes, Settings-Fingerprint, Code- und Schema-Version; der Textstore kennt Extraktorname und PDF-Hash; Parquet-Dateien kennen ihr Schema.

## Netz

Alle Quellen sprechen über das `Transport`-Protokoll (`get`, `post`); `requests.Session` erfüllt es, die
Fake-Session in `tests/fakes.py` auch. `make_session` baut Timeout, Retry, User-Agent und requests-cache
(SQLite) mit Lebensdauer je URL-Muster (`cache_pattern`); PDFs werden nie gecacht, sie gehören in den
PDF-Store. Jeder Fetcher wirft nur `FetchError` (Antwort nicht brauchbar) oder `NetworkError` (nicht
erreichbar, Fehlerstatus nach allen Wiederholungen), gesichert durch `deal.raises`.

Ein Netzschritt eines Beitrags (`Contribution.steps` oder `early_steps`, etwa `need_data` von
Vorhaben 22) bekommt dieselbe Session wie der Kern, über `http` (Fundament F2). Ihre Cache-Regeln
kennen aber nur die Quellen des Kerns (`sources.cached_session`), und eine URL ohne Regel cacht
requests-cache nicht (`expire_after=DO_NOT_CACHE`): ohne eigene Regel holt der Schritt seine
Antworten in jedem Lauf neu. Wer das nicht will, trägt die Regel mit seinem Vorhaben ein oder legt
die Antwort selbst unter `raw/` ab, wie `opendata` (Review F7, N7). `need_data` von Vorhaben 22 tut das Zweite: es legt
seine zehn Archive (rund 105 MB, bundesweit) unverändert unter `cache_root/bedarf/` ab, von allen
Profilen geteilt, und lädt eines erst wieder, wenn es älter ist als `cache.opendata_s` (30 Tage),
eine Datei nach der anderen mit `context.need.delay_s` Pause. Ein Zip prüft
`sources.opendata.fetch_zip`, eine CSV `fetch_csv`; `quellen.json` neben den Auszügen nennt je
Archiv URL, Bytes, SHA-256 und Abrufdatum. Gemessen am 2026-11-24: vier Archive (je Quelle eines)
frisch geladen, gleiche Prüfsummen wie die der Messung; der Schritt schneidet eine Stadt in 3,0
bis 3,6 s aus den Archiven (9,8 s unter Fremdlast), der Schritt `need` rechnet in rund 1 s.

- OParl: Paper-Seiten neueste zuerst, Abbruch, sobald eine Seite nur noch Paper vor dem Periodenbeginn trägt
  (spart 270 von 365 Seiten); beim zweiten Lauf `modified_since` (letztes `modified` minus ein Tag). Nur mit
  diesem Filter liefert der Server gelöschte Paper (`deleted: true`, ohne Datum); sie kommen als
  `FetchReport.deleted_ids` zurück, und `PaperStore.upsert(deleted=…)` nimmt sie aus dem Store
  (Option 07). Jede Seite wird gegen das pydantic-Modell geprüft. Der Server brauchte am 2026-10-09 85 s je Seite.
  `--max-pages N` liest nur die ersten Seiten; der Abrufbericht zählt, wie viele der gesehenen Paper ein
  Urheberfeld tragen, und ist damit die Probe, ob sich am Befund unten etwas geändert hat.
- OParl `organizations`: die Fraktionen, Ausschüsse und Bezirksvertretungen, eine Seite mit 58 Objekten in
  0,47 s (2026-10-11). Der Server der ITK Rheinland setzt `classification` („Fraktion“, „Ausschuss“,
  „Bezirk“, „Gremium“ oder nichts), nie `organizationType`. Der Schritt `parties` bildet daraus
  Organisations-URLs auf Parteien ab; ohne die Datei greifen nur die URL-Endungen aus den Settings.
- OParl `meetings`, `consultations`, `people` (Fundament F6, `docs/runbook-sitzungen.md`): dieselbe
  Mechanik wie die Paper-Seiten in `fetch_objects`, für jede Objektart über ihr Modell; die Listen sind
  nach ID absteigend, 200 Objekte je Seite. Gemessen am 2026-11-23: Sitzungen 15 bis 20 s und 3 bis 4 MB
  je Seite (die Tagesordnung ist eingebettet), Personen 4,7 s, die flachen Listen `agendaitems` und
  `memberships` unter einer Sekunde. Jede Seite geht mit `fsync` in eine Teildatei, danach der
  Fortschritt nach `raw/<schritt>.progress.json` (nächste URL, Zeilen je Teildatei, Löschungen,
  Beginn, Schlüssel aus Endpunkt, `period.start` und Hash von `[council]`); erst ein vollständiger
  Abruf schreibt die Ausgabe, eine Probe mit `--max-pages` ist der Anfang des Abrufs, und
  `freshness` meldet einen Netzschritt mit offenem Fortschritt als „Abruf unvollständig" (das gilt
  auch für `papers`). Eine Fortsetzung kürzt die Teildateien auf die Zeilen des Fortschritts und
  verwirft ihn, wenn er älter als ein Tag ist, eine Teildatei fehlt oder der Schlüssel abweicht.
  Eine Sperre (`fcntl.flock` auf `raw/<schritt>.lock`) lässt jeden Schritt je Ordner `raw/` nur
  einmal laufen. Die Sitzungsliste ist nach Anlage sortiert (`start − created` von −418 bis +447
  Tagen); ihr Abruf endet erst nach einer Seite, die mehr als 500 Tage vor dem Beginn angelegt wurde.
  Eine volle Seite ohne `links.next` ist ein `FetchError`. `[council]` steht nicht im Fingerprint;
  die drei Schritte tragen seinen Hash als `extra`. `modified_since` nur für
  `consultations`: bei Sitzungen und Personen folgt `modified` den eingebetteten Objekten nicht. Der
  Server füllt `result` je Tagesordnungspunkt (96,5 % mit Beratung), nie `resolutionText`,
  `resolutionFile`, `cancelled`; `resultsProtocol` ist ein Nachtrag zur Tagesordnung, die
  Niederschrift eine Anlage. Keine der drei Listen fällt unter eine Cache-Regel.
- Overpass: je Stimmbezirk der Außenring des größten Polygons, um 2 m vereinfacht, als `(poly:"…")`; der
  Filter bildet `network_type="all"` von osmnx nach, mit dem die Daten der Arbeit entstanden. Treue gegen
  die Referenz: `tests/fixtures/http/README.md`. Das Rechenbudget im Kopf der Abfrage (`[timeout:N]`)
  steht als `sources.osm.query_timeout_s` in den Settings und ist 25 s: mit 90 s wiesen am 2026-10-13
  alle vier öffentlichen Instanzen dieselbe Abfrage unter Last mit `504` ab, mit 25 s antwortete sie in
  2 s (Punkt 54). Es ist nicht der Netz-Timeout, der bleibt bei 180 s. Bei `504` und `429` fragt
  `fetch_street_names` bis zu `sources.osm.retries` mal nach (Standard 3, Pause `delay_s`, dann 2×, 4×,
  `sleep` injizierbar), **je Stimmbezirk**: die Retry-Regel der Session erlaubt nur GET und HEAD, die
  Abfrage ist ein POST, und ein einzelner 504 soll nicht die 278 Bezirke danach kosten (Punkt 55).
  Jeder andere Status kommt sofort heraus.
- Wikidata: ein SPARQL für alle Objekte mit Koordinate in der Verwaltungseinheit (P131*) und Artikel in der
  Sprache; Wikipedia-GeoSearch je Stimmbezirks-Bounding-Box, ein Treffer zählt nur für den Bezirk, dessen
  Box abgefragt wurde und der den Punkt enthält (Verhalten der Arbeit).

Ein voller Abruf von Grund auf dauert Stunden (Hochrechnung 2026-10-11: 5,8 h für 19 108 PDFs, 2,8 GB) und
ist an jeder Stelle wiederaufnehmbar.

## Geometrie

Die Stimmbezirke kommen als GeoJSON in EPSG:4647 und werden einmal ins metrische EPSG:25832 projiziert
(`always_xy=True`); ungültige Polygone repariert `make_valid`, Linien ohne Fläche fallen weg, nie
`buffer(0)`. `PrecinctIndex` hält einen STRtree über die 306 Flächen und ordnet Punkte (lon, lat) zu; die
Vorbedingung prüft den Gradbereich, denn vertauschte Koordinaten sind der klassische Fehler. Zurück nach
lon/lat geht es an genau einer Stelle (`to_lonlat`), für Overpass-Polygone und GeoSearch-Boxen. Die Zuordnung
der Arbeit wird für alle 1996 Orte reproduziert.

## Nähte: Matcher und Extraktor

- `search.matcher.KeywordMatcher` (`add_terms`, `extract(text) -> set[str]`), Implementierung
  `FlashTextMatcher` (reines Python, FlashText 2.7). Der Vertrag steht lesbar in
  `tests/property/oracle_matcher.py`: Treffer an Wortgrenzen (ASCII-Buchstaben, Ziffern, Unterstrich;
  Umlaute sind Grenzen), längster Begriff gewinnt, keine Überlappung, das beendende Grenzzeichen ist
  verbraucht, Groß/Klein zählt nicht. Jeder Ersatz muss `tests/property/test_matcher_contract.py` bestehen;
  der Vertrag ist Mengengleichheit, keine Toleranz.
- `prep.extract.PdfTextExtractor` (`name` als Cache-Schlüssel, `extract(path) -> str`), Implementierung
  `PypdfExtractor`. Normalisierung (Zeilenumbrüche weg, kleingeschrieben) und der Schnitt am Marker
  `betrifft` liegen außerhalb. Ein Ersatz muss den Golden Master der vier Fixture-PDFs bestehen oder seine
  Abweichung dokumentieren; pypdf 6.20.0 und 6.21.4 reproduzieren 197 von 200 Texten der Arbeit
  zeichengleich, 7.1.0 nur 123 (`decisions.md`, Punkt 66). Seit dem 2026-11-16 ist 7.1.0 trotzdem der
  Extraktor, auf genau diese Version festgelegt; die Abweichung und ihr Preis stehen in Punkt 67.
- `prep.raw_texts.PdfPageExtractor` (`name`, `pages(path) -> list[str]`), dieselbe Implementierung
  `PypdfExtractor`, deren `extract` die Liste mit `\n` verbindet (Fundament F1). Der Rohtextstore
  hängt am Textstore über eine Eigenschaft für jedes Dokument, ohne Ausnahme: `flatten`
  (Seitenwechsel zu Zeilenumbruch, die `\f` aus dem Text einer Seite an den Offsets in
  `form_feeds` zurück, dann `normalise_text`, dann `after_marker`) ergibt den Text des
  Textstores. Ein Ersatz des Extraktors muss sie für beide Stores zugleich erfüllen
  (`decisions.md`, Punkt 73). `flatten_with_offsets` gibt zum selben Text je Zeichen den Index im
  Rohtext (gleich lang, aufsteigend; zwei gleiche nur, wo ein Zeichen klein zu mehreren wird, wie
  „İ"); eine Spanne `[i, j)` im Textstore ist im Rohtext `[offsets[i], offsets[j - 1] + 1)`. Über
  die Hauptperiode gilt beides ohne Ausnahme (`test_data_packages.py`, slow).

Gemessen (2026-10-11): der Matcher kostet 4,1 s für 5841 Begriffe über 19 108 Dokumente, 3,8 s davon reines
Python in FlashText; die Extraktion 38 ms je PDF, 17 ms je Seite. Kein Flaschenhals rechtfertigt derzeit
einen Ersatz; die Kandidaten stehen in decisions.md.

## Modelle

Fundament F5 (`docs/plan-vorverarbeitung-2026-11.md`, § 7; Gründe in decisions.md, „Lokale Modelle
über ollama"). Drei Vorhaben brauchen ein Modell: Einbettungen (18), Politikfelder (19) und
Kurzfassungen (20). Sie sprechen nicht mit einem Modell, sondern mit einer Naht:

- **Protokolle** in `ml.base`, wie Matcher und Extraktor: `Embedder` (`embed(texts)` liefert eine
  float32-Zeile je Text, dazu `name`, `digest`, `dimension` und `options`, das Fenster `num_ctx` und
  `truncate`) und `Generator` (`generate(prompt, *, system, options)` liefert eine `Reply` mit
  `text` und `truncated`: die Antwort stieß an `num_predict`; dazu `name`, `digest`).
  `GenerationOptions` sind die Optionen, die eine Antwort bestimmen; der Standard ist
  deterministisch (Temperatur 0, fester Seed, `num_ctx`, `num_predict`, `think` aus).
  Deterministisch heißt: je Rechner, Modell und Stapelgröße; über Rechner hinweg rechnet die GPU
  anders.
- **Ein Modell in einem Schritt** ist eine `ModelUse` (`EmbeddingUse(embedder, prompt)`,
  `GenerationUse(generator, prompt, options)`): die eine Quelle für die Kennung im Stamp (Modell,
  Digest, Prompt-Version, Schlüssel der Optionen, bei Einbettungen der des Fensters), für die
  Prompt-Version im Cache-Schlüssel (`prompt_key`) und für das Ergebnis des letzten Laufs (`limit`,
  `open`, `failed`). Der Schritt reicht dieselbe an `Step.models` und an `embed_texts` oder
  `generate_texts`; so laufen Kennung und Schlüssel nicht auseinander.
- **Backend** `ml.ollama`: ein ollama-Server **auf diesem Rechner**, über das `Transport`-Protokoll
  wie jede Quelle. `ml.base_url` muss `localhost` oder eine Loopback-Adresse sein, sonst ist es ein
  Fehler der Settings und des Clients, außer mit `ml.allow_remote = true`; die Session liest keine
  Proxys aus der Umgebung (`trust_env = False`). `/api/tags` liefert den Digest (den SHA-256 des
  Modellmanifests), `/api/show` die Fähigkeiten; `think` geht nur an Modelle mit `thinking`. Vor der
  ersten Arbeit fragt der Client einmal `/api/version`, ohne Wiederholung; fehlt der Server, ist
  jeder weitere Aufruf sofort ein `ModelUnreachableError`, und `client_from_settings` gibt allen
  Schritten eines Prozesses denselben Client, also eine Probe. Einmal erreicht, wird eine abgelehnte
  Verbindung mit Backoff wiederholt (`ml.retries`), ebenso 408, 409, 425, 429 und 5xx (danach ein
  `ModelError`). Nicht wiederholt werden ein Lese-Timeout nach `ml.timeout_s` (ein `ModelError`
  dieses Texts: der Server lief ja), ein 404 (ein fehlendes Modell), 400, 413 und 422 (der Server
  wies die Eingabe ab, `ModelRejectedError`) und 401 und 403 (Zugriff verweigert, eine Frage der
  Konfiguration: `ModelUnreachableError`, der Lauf bricht ab). Der Konstruktor spricht nicht mit dem
  Server: `build_steps` darf Modelle bauen, ohne dass einer läuft.
- **Settings und Stamp**: `[ml]` steht **nicht** im Settings-Fingerprint; eine Änderung dort lässt
  keinen anderen Schritt neu laufen. Was ein Ergebnis bestimmt, steht als Kennung im Stamp des
  Modellschritts, lesbar unter `"models"` samt `limit`, `open`, `failed` und `rejected`; `run_step`
  setzt sie vor jedem Lauf zurück, und die Stapelläufe des Schritts summieren hinein. `run_step`
  fragt die Kennung erst, wenn der Schritt laufen darf, also mit `--models`; eine andere meldet
  `stamp_mismatch` als „Modell oder Prompt geändert", ein Teillauf als „offen: n Eingaben" (davon
  m gescheitert), und der nächste Lauf rechnet weiter. **Abgewiesene Eingaben sind erledigt, nicht
  offen**: der Schritt ist aktuell und sagt es („aktuell, n Eingaben abgewiesen", so auch in
  `georep status`); mit `ml.retry_rejected` (`georep run --models --retry-rejected`) gilt er wieder
  als offen und fragt sie erneut. Ohne `--models` wird der Schritt übersprungen
  wie ein Netzschritt ohne `--online`, und sein Ergebnis kommt aus einem Paket (`georep pack`,
  `bootstrap`): CI und GitHub Pages haben weder GPU noch Modellserver. Fehlt der Server, ist der
  Schritt „fehlgeschlagen", nicht der Lauf: `georep run` druckt jede Zeile, sobald ein Schritt fertig
  ist, und endet mit Exit 1; `--dry-run` plant ihn mit „Frische unbekannt"; `georep status` nennt ihn
  „unbekannt" mit dem Grund. `georep profile --models` profiliert Modellschritte.
- **Cache** `ml.cache` unter `cache_root/ml/`: eine SQLite-Datei je Modell, von allen Profilen
  geteilt. Schlüssel ist (Digest, Prompt-Version samt Schlüssel der Optionen, SHA-256 der Eingabe),
  und die Eingabe ist, was das Modell sieht: bei Einbettungen der Text samt Präfix, bei Generatoren
  System und Prompt zusammen. Ein Stapel ist eine Transaktion (WAL); eine abgeschnittene Antwort
  liegt markiert darin (`truncated`). Die Tabelle `failures` (Schema 3) merkt sich je Eingabe,
  die scheiterte, Art und Grund: `abgewiesen` (vom Modell, erledigt) oder `gescheitert` (Zeit, 5xx,
  offen); ein Wert für dieselbe Eingabe löscht den Eintrag. Öffnen mehrere Läufe dieselbe neue Datei
  zugleich, wiederholt `with_busy_retry` die Vorbereitung, solange SQLite „besetzt" meldet.
  `cache_stats` liest nur (`mode=ro`), überspringt Dateien, die nicht zum Cache gehören, und nennt je
  Zeile die Datei (`CacheStat.path`), deren Name nicht zum Modell passen muss. Einbettungen liegen als
  float32 little endian.
- **Stapellauf** `ml.batch`: `run_batch` rechnet nur, was unter dem Schlüssel fehlt, jede verschiedene
  Eingabe einmal, in Stapeln zu `ml.batch_size`; `limit` (`georep run --models --limit N`) begrenzt
  die neuen Eingaben **je Stapellauf**, also je Aufruf von `embed_texts` oder `generate_texts`, und ein
  Abbruch verliert höchstens den laufenden Stapel. Scheitert ein Stapel, wird er in Einzeltexte
  zerlegt; was dann noch scheitert, steht mit Index und Grund im Bericht, und der Lauf geht weiter:
  eine Abweisung in `BatchReport.rejected` (gemerkt, spätere Läufe überspringen sie, außer mit
  `retry_rejected`, den `run_step` aus `ml.retry_rejected` in die `ModelUse` setzt), jeder andere
  Fehlschlag in `BatchReport.failures` (gemerkt, offen, im nächsten Lauf hinter allem Neuen, damit
  er nicht zuerst `limit` verbraucht). Ein fehlender Server bricht ab. Zehn Eingaben in Folge, die
  in diesem Lauf zum ersten Mal scheitern, halten den Stapellauf an, ohne Ausnahme: der Stapel, in
  dem es geschah, ist gespeichert, der Rest bleibt offen, der Grund steht in `BatchReport.stopped`.
  Der Schritt schreibt, was er hat, sein Stamp nennt den Rest offen, und `run_step` meldet ihn als
  „fehlgeschlagen". Die Abweisungen dieser Serie gelten dann als „gescheitert", nicht als abgewiesen:
  zehn in Folge sagen eher etwas über die Anfrage als über die Texte. Schon bekannte Fehlschläge
  zählen nicht in die Serie. Nach jedem Stapel ein Fortschritt mit Restzeit; `progress_log` schreibt höchstens alle 30 s
  eine Zeile. `embed_texts` und `generate_texts` lesen danach alles aus dem Cache zurück, markieren,
  was fehlt (`present`, `None`) und was abgeschnitten ist (`Generated.truncated`), und tragen das
  Ergebnis in die `ModelUse` ein.
- **Befehle**: `georep ml status` (Server, Modelle aus `[ml]` mit Digest, Grafikspeicher, Cache je
  Modell; Exit 1, wenn etwas fehlt) und `georep ml bench MODELL --n 20` (Sekunden je Dokument, Token
  je Sekunde, Hochrechnung; Zahlen in `docs/profiling/README.md`).
- **Tests** rufen nie ein Modell: `tests/fakes.py` hat `FakeEmbedder` und `FakeGenerator`
  (deterministisch aus dem SHA-256 der Eingabe, mit Abweisung und Abschneiden) und `FakeOllama`,
  einen Server als Tabelle unter `FAKE_URL`, einer Loopback-Adresse ohne Dienst. Ein Rauchtest
  gegen den echten Server trägt den Marker `models` und läuft nur von Hand (`uv run pytest -m models`).

Ein Schritt mit Modell, als Gerüst für die Vorhaben (Namen der Ausgabe und Konstanten sind deren
Sache; `Path`-Eingaben und Schema-Version wie bei jedem Schritt):

```python
client = client_from_settings(settings.ml)  # spricht noch nicht mit dem Server
use = EmbeddingUse(embedder_from_settings(settings.ml, client), PROMPT_VERSION)


def embeddings() -> str:
    texts = ...  # was das Modell sieht, samt Präfix
    with ModelCache(layout.ml_cache, use.name) as cache:
        found = embed_texts(
            use,
            cache,
            texts,
            batch_size=settings.ml.batch_size,
            limit=settings.ml.limit,
            progress=progress_log(),
        )
    ...  # Parquet schreiben, nur Zeilen mit found.present
    return found.report.line()


Step(
    "embeddings",
    (layout.corpus,),
    (out,),
    embeddings,
    EMBEDDINGS_SCHEMA_VERSION,
    models=use,
)
```

Ein Generator geht genauso mit `GenerationUse(generator_from_settings(...), PROMPT_VERSION,
options)` und `generate_texts(use, cache, prompts, system=...)`.

Grenzen, gemessen am 2026-11-23: `nomic-embed-text-v2-moe` liest höchstens 512 Token, ein längerer
Text wird hinten abgeschnitten (Vorhaben 18 zerteilt vorher); `qwen3.6:27b` belegt mit
`num_ctx = 8192` 22,9 GB Grafikspeicher, und ollama hat das Einbettungsmodell daneben verdrängt:
beide passen **nicht** zusammen in 24 GB (`gemma4` belegt 10,8 GB). Durchsatz und Hochrechnung je
Modell stehen in [profiling/README.md](profiling/README.md), „Lokale Modelle auf der RTX 4090".

**Ein Modellschritt: `embeddings`** (Vorhaben 18, `enrich/embeddings.py`, Messdokument
[plans/18-einbettungen.md](plans/18-einbettungen.md)). Er folgt dem Gerüst oben und legt drei
Dinge fest, die andere Modellschritte übernehmen können:

- **Was das Modell sieht, steht in der Prompt-Version.** Die Präfixe `search_document: ` und
  `search_query: ` gehören zum Modell und stehen darum in `[ml.embedding]`, also außerhalb des
  Fingerprints; der Zuschnitt der Stücke steht in `[embeddings]`. Weicht eines von der gemessenen
  Fassung ab, hängt `chunk_prompt` (`query_prompt`) einen Hash an `18-stuecke-1` (`18-anfrage-1`),
  und die Kennung im Stamp ändert sich mit. Mit den gemessenen Werten trifft ein Lauf die Vektoren
  der Messung im Modellcache.
- **Vektoren bleiben lokal, ins Repo kommt nur, was die Seite braucht.** Die Stück- und
  Dokumentvektoren liegen nur unter `processed/` des Rechners mit Modell; `neighbors` rechnet aus
  ihnen die Nachbartabelle, und `georep pack --neighbors` packt nur diese (rund 0,9 MiB). Ohne
  Dokumentvektoren -- auf Pages, in CI, auf einem Rechner ohne `--models`-Lauf -- nimmt `neighbors`
  das Paket, das `bootstrap` nach `raw/` gelegt hat; ohne beides schreibt er eine leere Tabelle mit
  demselben Schema. Ein Offline-Schritt hinter einem Modellschritt liest dessen Ausgabe darum nur
  als optionale Eingabe.
- **Ein Aufruf außerhalb von `run_step`** (`georep search` bettet die Frage ein) setzt
  `use.reset(retry_rejected=…)` selbst (`docs/todo.md`, Punkt 11 c) und prüft, dass Frage und
  Stücke zusammenpassen: Modell, Digest, Prompt-Version der Stücke und Schlüssel der Optionen
  (Stamp von `embeddings`). Ist `ml.gpu_lock` gesetzt, nimmt die Suche die GPU-Sperre nicht
  blockierend (`fcntl.flock` mit `LOCK_NB`) und hält sie für die Frage. Ohne Server, ohne
  Stückvektoren, bei anderem Modell oder gehaltener Sperre sucht `georep search` mit BM25 und sagt
  es in einer Zeile, mit der an der Hauptperiode gemessenen Zahl beider Verfahren.
- **Der Client entsteht erst bei Bedarf** (`enrich.embeddings.DeferredEmbedder`, wie
  `http.DeferredTransport`): `build_steps`, also `run`, `steps` und `status`, baut den Schritt,
  ohne einen `OllamaClient` anzulegen; ein `ml.base_url`, das er verweigert, wird erst ein
  `ModelError`, wenn ein Lauf mit `--models` oder die Suche das Modell wirklich fragt.

`georep search "<frage>" [--method embedding|hybrid|bm25] [--n 10]` (`search/query.py`) sucht
über die Einheiten eines Profils: `embedding` (Vorgabe) nach dem besten Stück, `bm25` über eine
Wortmatrix aus Titel und Rohtext, die der erste Aufruf baut und als
`processed/suche_wortmatrix.parquet` ablegt (Schlüssel aus Fassung, Titellänge, Korpus und
Rohtextstore in den Metadaten), `hybrid` als RRF über die ersten 100 beider Listen. Gemessen an 50
Fragen der Hauptperiode: nDCG@10 0,883, 0,846 und 0,709 (Messdokument § 4.4).

**Ein Generator-Schritt: `summaries`** (Vorhaben 20, `enrich/summaries.py`, Messdokument
[plans/20-kurzfassungen.md](plans/20-kurzfassungen.md), Urteil § 5.3: `gemma4`). Zwei, drei Sätze je
Dokument für den Vorlagenspiegel (Vorhaben 29), **nie veröffentlicht** (Konrad, Frage 6). **In allen
Profilen aus** (`summaries.enabled = false`): die Nachmessung vor dem Stapellauf (§ 5.4) hat
`gemma4` (4 von 50 mit unbelegter Angabe) und `qwen3.6:27b` (5 von 50) bei einer Grenze von 2
verworfen; es gibt keinen Stapellauf. Gebaut und validiert sind die Eingabe Fassung 2 und die
Treueprüfung; für eine spätere Messung schaltet `GEOREP_SUMMARIES__ENABLED=true` den Schritt ein.

- **Ausgaben nur unter `cache_root/<profil>/summaries/`** (`summaries_files`):
  `kurzfassungen.parquet` (je Korpus-ID mit Rohtext `text` oder, wo er fehlt, `grund`:
  `ohne_text`, `offen`, `abgewiesen`; Modell, Digest, Prompt, `abgeschnitten`, Quelle der Eingabe)
  und `kurzfassungen_treue.parquet` (je Kurzfassung die Zählung der Treueprüfung, ohne Text). Unter
  `data_root` liegt nichts davon, also greifen weder `report` noch `publish` noch `pack` sie, und
  kein Paket trägt sie; ohne `--models` wird der Schritt übersprungen und nichts ersetzt ihn.
- **Die Eingabe** (`summary_inputs`, Fassung 2): sechs Kopfzeilen mit der Rolle (`Absender` aus
  Option 04 und 15, `Beratung` aus dem Kopf von 11 mit Qualität, sonst aus der OParl-Folge), dann
  die Abschnitte von 11 in fester Folge im Budget `summaries.budget_chars`. Sie sind
  Positionsspannen; ihren Text liest nur `spans.read_span` mit `structure.page_noise`, keine eigene
  Säuberung. Ohne Kernabschnitt der Rohtext ab dem Ende des Kopfs, ohne Text danach (`rumpf_leer`)
  keine Eingabe. Prompt und Eingabe tragen `PROMPT_VERSION`; eine Änderung trifft den Cache nicht.
- **Die Treueprüfung** (`enrich/fidelity.py`) ist deterministisch: jede Zahl, jedes Datum, jede
  Drucksachennummer (Formen aus `[[procedures.forms]]`) und jeder Name der Kurzfassung gegen ihre
  Eingabe; Klasse e in Fassung 2 zählt nur Namen, keine Substantive. Personennamen (Regel 5)
  stehen daneben als `personennamen`, nicht in `ok`. Falsche Rollen sieht sie nicht; die misst die
  Bewertung durch die Kodier-Agenten (Messdokument § 4, Nachmessung § 5.4).
- **Der Client entsteht erst bei Bedarf** (`DeferredGenerator`, wie `DeferredEmbedder`); das Modell
  steht in `[summaries]`, die Optionen in `[ml.generation]`.
- **Lesen**: `georep summary <drucksache|id>` (Kurzfassung, Modell, Treue und die beanstandeten
  Angaben, nachgerechnet) und `georep summary --body <kürzel> --since <datum> [--html]` (eine Liste
  je Gremium, die HTML-Datei im selben Ordner unter `cache_root`, nie unter `site/`).

## Berichtsseite

**Unterseiten** (Punkt 69): ein Beitrag in `georep.enrich.CONTRIBUTIONS` darf Seiten neben
`index.html` und `details.html` tragen (`report.pages.Page`: Name, Titel, ein Satz, Eingaben, Daten, Schalter, erlaubte
Links). Jede entsteht in einem eigenen Schritt `page_<name>` hinter `report` aus
`templates/pages/<name>.html.j2` (optional mit `<name>.css` und `<name>.js` daneben) im Rahmen
`templates/page.html.j2`, der dieselben Teilvorlagen einbindet wie die Hauptseite
(`templates/frame/style.css.j2` und `templates/frame/script.js.j2`); die Vorlage sieht den Rahmen
als `model` und ihre Daten als `data`. Die Hauptseite nennt die Seiten im Abschnitt `58-weitere`,
der ohne Unterseiten fehlt, und die Startseite in ihrem Linkblock. So bleibt `details.html` im Budget, und kein Vorhaben ändert
`report/model.py`. `Page.links` und `PageSection.links` bekommen `(layout, settings)` wie `inputs`
und `data`: die PDF-Links einer Liste von Dokumenten stehen in den Daten, nicht in den Settings.
Die Tabellen der Beiträge zählen im Stamp von `report` als optionale Eingaben
(`tables.contributed_table_files`): `report` kopiert sie nach `site/data/` und nennt ihre
Prüfsummen.

**Die erste Unterseite: `akteure.html`** (Vorhaben 15, Stufe 3; `report/actors.py`,
`templates/pages/akteure.*`). Fünf Abschnitte, für alle Fraktionen gleich gebaut (dieselben Spalten,
Folge nach Dokumenten, keine Partei in der Vorlage, ein Test prüft das): *Funktionen der Dokumente*
(je Urheberklasse eine gestapelte Leiste als SVG, die Zahlen als Tabelle, die Instrumente);
*Instrumente je Fraktion* (Kontrolle roh und beobachtet gegen erwartet über
`analysis.practice.observed_expected`, Schicht das Gremium, „explorativ", unter 30 Dokumenten kein
Verhältnis; dazu der Abgleich mit der Zählung der Hauptseite aus `parteien`, die seit Punkt 103
dieselbe Vereinigung trägt); *Wer mit
wem* (je Ebene eine Matrix Fraktion × Fraktion, `majorities.body_kinds` und Bezirksvertretungen, ein
eigenes Skript schaltet zwischen ihnen um und lässt ohne JavaScript beide stehen; nur auf der Ebene
der Ratsmehrheit trägt eine Zelle das Lager des Paars am Datum jedes Dokuments); *Konkordanz* (K3
mit Wilson-Intervall und n, die Mehrheiten mit Vereinbarung und Drucksachen, die Dokumente über die
Grenze; ohne `[majorities]` sagt der Abschnitt, was fehlt); *Erklärungen und Appelle* (die Liste,
keine Rangfolge je Fraktion, die Definition wörtlich aus dem Codebuch; die Klasse heißt in den Daten
`erklaerung`, im Codebuch `symbol`, `settings.CODEBOOK_FUNCTIONS` übersetzt). Oben steht der Prüfsatz: Satz und Übereinstimmung der Kodierer aus
`validierung/15-funktion-f4/guete.json`, die Treffer des Regelwerks gegen die Labels aus
`report.actors.RULE_CHECK` (der slow-Test rechnet sie nach). Gemessen ist ein Datensatz, wenn sein
Ordner einer der Profile aus `stichprobe.json` ist (`settings.profile_folder`); sonst heißt jede
Überschrift „explorativ". Die Seite verlinkt die PDF-Dateien ihres Korpus (`actors_links`) und, wenn
Vorhaben 28 ihn anhängt, den Gast `#abstimmungen` (auch im Verzeichnis oben, `{% if "abstimmungen" in guests %}`). Der Gast (`report/votes.py`, `templates/pages/akteure/abstimmungen.html.j2`) zeigt Einstimmig, mehrheitlich, geändert je Gremienart (explorativ) und die Hypothesentabelle von 28 mit Commit und Tag der Festlegung; ohne den Schritt `votes` sagt er nur, was fehlt, ohne Zeitraum, wo die Prüfungen rechnen. `guete.json`, `stichprobe.json` und `codebuch.toml`
sind Eingaben von `page_akteure` und liegen im Repo, nicht im Lauf: `validation.root` ist relativ zum
Arbeitsverzeichnis, `georep run` läuft darum aus der Wurzel des Repos (wie `pages.yml` und
`scripts/ab_bau.sh`). Aus einem anderen Ordner bricht `page_akteure` mit den fehlenden Eingaben ab;
wer dort rechnet, setzt `validation.root` absolut (die Tests in `tests/unit/test_cli.py` tun das).

**Die zweite Unterseite: `zeit.html`** (Vorhaben 17, Stufe 3; `report/cycles.py`,
`templates/pages/zeit.*`), im Muster von `akteure.html`, für alle Fraktionen und Gremien gleich gebaut.
Fünf Abschnitte: *Rhythmus der Ratsarbeit* (je Urheberklasse eine Reihe Monatsbalken als ein SVG-Pfad
mit eigenem Maßstab, die Haushaltsmonate als Band dahinter, die Wahljahre als Linien und darunter als
HTML-Beschriftung; die vollständigen Wahljahre mit ihrer Rolle in H17.1 -- Anlaufjahr, mittleres Jahr,
Vorwahljahr mit Wahltag -- und ihrem Haushaltsmonat; beschreibend S1.6 je Vorwahljahr; der Median je
Kalendermonat ab zwei Wahljahren; die Zahlen je Monat als Tabelle); *Vorab festgelegte Hypothesen*
(aus `zeit_hypothesen` die Familie mit Wort, p, Holm, n und Commit der Festlegung, `HYPOTHESES` trägt
die Sätze, `PREREGISTRATION` Commit und Zeit; H17.2 mit dem Satz zu S2.1, H17.3 mit seiner Gültigkeit;
die übrigen Zeilen ohne Wort; ohne Tabelle sagt `tests_elsewhere`, auf welcher Seite die Tests
stehen oder dass für den Datensatz keine festgelegt sind); *Bundespolitisches Vokabular* (Anteil je
vollständigem Wahljahr und Kategorie mit kleinem Balken je Zeile, „Periode" wie `anteile`, je
Kategorie „richtig k von n" und „nennt die Bundesebene m von k" aus den Labels); *Ereignisspuren*
(explorativ: die Ereigniskategorien des Lexikons je Monat und die Gremien mit den meisten Treffern);
*Neuigkeiten je Wahlbezirk* (nur mit `feeds.enabled`: die Liste aus `wahlbezirke_feeds`, relative
Links auf `feeds/`, der Stand der Daten und, ohne `feeds.timer`, der Satz, dass die Feeds den Stand
des Schnappschusses zeigen; kein Feed-Link auf `index.html`, kein `rel="self"`). Der Prüfsatz kommt aus
`validierung/17-zeit-f4/guete.json`, `stichprobe.csv` und `labels.csv`; weichen die Treffer der Labels
von `VALIDATED` ab, bricht `read_check` mit `SchemaError` ab, und eine Lexikonversion ohne Eintrag
dort zeigt keine Zahl je Kategorie. Ein Datensatz außerhalb der Stichprobe heißt beim Vokabular
„explorativ", die Ereignisspuren heißen es immer. Was einem Profil fehlt (kein Haushaltsmonat, kein
Median bei einem Wahljahr, kein Vorwahljahr einer laufenden Periode, keine Tests), sagt die Seite.
`page_zeit` liest `zeit_hypothesen` nur mit `cycles.periods` und `wahlbezirke_feeds` nur mit
`feeds.enabled`.

**Die dritte Unterseite: `vorgaenge.html`** (Vorhaben 14, Stufe 3; `report/procedures.py`,
`templates/pages/vorgaenge.*`), im Muster von `akteure.html`. Vier Abschnitte: *Antworten je Gremium*
(Anfragen, „Antwort im Ratsinformationssystem gefunden", Median und Q3 der gültig datierten
Antwortzeit mit n, eine Zeile je Gremium ab 30 Anfragen; unter 20 % der Hinweis, dass in der Sitzung
geantwortet wird, bis der Gast `#in-der-sitzung` von 26 ihn ersetzt); *Je Fraktion* (in jedem
Datensatz „explorativ": beobachtet gegen erwartet über `analysis.practice.observed_expected`, Schicht
das Gremium, ab 30 Anfragen und 10 erwarteten Antworten, daneben der Median der Antwortzeit ab 30
datierten, roh und nicht sortierbar; keine rohe Quote, Frage 14); *Ohne gefundene Antwort* (nur in
Gremien mit einer Praxis ab 70 % bei mindestens 30 Anfragen und älter als P90 beim Abruf, als
„Kandidaten"); *Vorgänge* (Zahl, Größen, Typen und Fundstellen der starken Kanten, warum Textverweise
nicht zählen). Der Prüfsatz kommt aus drei `guete.json`: die Prüfstichprobe der Rückfallregel
(`14-vorgaenge-3-f4`, gemessen an der Hauptperiode) trägt die Kennzahl, die Stichproben 1 und 2
(`14-vorgaenge-f4`, `14-vorgaenge-2-f4`) sagen, warum Nummern nur im Text nicht zählen. Ein Datensatz
außerhalb der Prüfstichprobe heißt in jeder Überschrift „explorativ"; ohne Anfragen (die zweite
Stadt) sagen die drei ersten Abschnitte, was fehlt.

Vorhaben 26 hängt drei Gäste an (`report/outcomes.py`, `templates/pages/vorgaenge/`, Rang 30 bis 32),
die das Verzeichnis oben nennt, wo sie stehen: *Beschlusslage je Gremium* (`#beschlusslage`: je
Gremium der Drucksache ab 30 Anträgen angenommen, davon mit Änderungen, abgelehnt, zurückgezogen,
ohne Abstimmung erledigt, offen, ohne Ergebnis, der Median der Tage bei mehr als einer Beratung ab 10;
der Satz zu „ohne Ergebnis" mit der Sitzung, in der die meisten liegen; Anträge einer Praxiszelle
zählen in keinem Anteil und stehen als Fußnote); *Erfolg der Anträge je Fraktion* (`#antragserfolg`,
explorativ in jedem Datensatz: beobachtet gegen erwartet aus `antragserfolg`, summiert über Rat und
Ausschüsse und über die Bezirksvertretungen, mit Poisson-Intervall ab 30 Anträgen und 10 erwarteten,
nach Namen und ohne Sortierung, die Ratsmehrheit der längsten Zeit der Periode aus `[majorities]`
markiert und zusammengefasst); *In der Sitzung beantwortet* (`#in-der-sitzung`, der Name, den 14 als
`SESSION_GUEST` erwartet: je Gremium der Anfragen der Anteil, dessen maßgeblicher Eintrag in
`outcomes.answered` steht, neben den Antworten im System von 14; Wortlaut, keine geprüfte Klasse).
Der Prüfsatz kommt aus `validierung/26-beschluesse/guete.json` (nur `ergebnis`, nur mit
`alpha_genuegt`) und `OUTCOMES_CHECK` (Regel gegen die Labels, der slow-Test rechnet sie nach);
gemessen sind die Profile aus `stichprobe.json` (`profile`, die drei Düsseldorfer Perioden). Der
zweite und der dritte Gast stehen nur, wo `outcomes` gebaut wird; ohne ihn sagt der erste, was fehlt
(die zweite Stadt). Der Haken `beschluesse` schreibt je Antrag ein Wort mit Klasse, Gremium und Tag der
Entscheidung, kein anderes Dokument bekommt eine Zeile.

**Die vierte Unterseite: `bedarf.html`** (Vorhaben 22, Stufe 3; `report/need.py`,
`templates/pages/bedarf.*`), im Muster von `akteure.html`. Vier Abschnitte: *Quellen und Stand*
(je Bedarfsquelle Bereitsteller, Lizenz, Namensnennung mit Veränderungshinweis aus
`NeedAttribution.modified`, Stand, Raumeinheit, Umrechnung, Abdeckung; der Satz zum Randband);
*Bedarf je Wahlbezirk* (kleine Karten mit Quantilklassen, ohne Fremddaten der Schulsozialindex statt
des Handlungsbedarfs, und dieselben Zahlen als sortierbare Tabelle `#districts`; Flächen, Punkte und
Zeilen tragen `data-id`, darum markiert der Rahmen einen Wahlbezirk überall zugleich); *Bedarf und
Nennung* (die vorab festgelegten Tests mit Tag und Commit der Festlegung, `NeedHypothesis.fixed_on`,
je Test ein Streudiagramm mit der Nummer des Stadtbezirks am Mittelpunkt seiner Wahlbezirke statt
einer Farbe je Stadtbezirk, Robustheit, innerhalb der Stadtbezirke und Moran's I; die übrigen Paare
als „explorativ"); *Was das nicht sagt*. Die Klasse „Ordnung und Verkehr" (Frage 22.11) ist an
Dokumenten ohne Ausschussberatung geprüft (`validierung/22-bedarf-ova`); die Seite liest
`guete.json` und wählt den Fall aus § 4.1 des Messdokuments: Präzision mit Prüfsatz, „unscharf" oder,
wie gemessen, keine Präzision und ein Satz, was beobachtet wurde. Namensnennungen und Tag der
Festlegung sind Anzeige: nicht im Fingerprint, aber im Zusatz von `report` und den Unterseiten
(`report_fingerprint`). Ohne Fremddaten, Klassen oder Hypothesen (die zweite Stadt) sagt die Seite,
was fehlt; die Periodenprofile schalten `context.need` ab und haben die Seite nicht.

**Die Unterseite `versprechen.html`** (Vorhaben 25, Stufe 3; `report/pledges.py`,
`templates/pages/versprechen.*`; Bauplan `docs/plans/25-versprechen.md`, § 17), nur Hauptperiode
(`pledges.enabled` nur in `duesseldorf.toml`), höchstens 80 KB, ohne Karte. Drei Abschnitte nach dem
Überblick: *Wie geprüft*, *Je Partei* (eine Zeile je Programm in der Folge von `pledges.parties`, für alle
Parteien gleich gebaut; eine Partei ohne Programm steht mit „kein Programm gefunden“, die Kooperationsvereinbarung
getrennt darunter) und *Je Politikfeld* (Programme zusammen, Vereinbarung getrennt), dann *Was die Zahlen nicht
sagen*. Die Seite sagt „taucht auf“, nie „erfüllt“ oder „gehalten“; sie zeigt keinen Satz, keinen Absatz und kein
Stichwort der Programme, und das Paket trägt nur Hashwerte und Kennungen (`check_package` verweigert jede Zelle mit
mehr als einem Wort; `pack_pledges` vergleicht zusätzlich jeden Zusagesatz der Quelle mit jeder Zelle). **Die
Ausnahme**: `guete.json` der Umbaurunde hat `alpha_genuegt = false` (α 0,635 unter der vorab festgelegten Schwelle
0,7); der Generator zeigt Zahlen einer Kodierung mit zu kleinem α sonst nicht. Hier trägt die Datei das Feld
`ausnahme = "Punkt 105"`, und `read_check` zeigt die Zahlen **mit** dem Satz „α … unter der vorab festgelegten
Schwelle …; gebaut auf Entscheidung von Konrad am 2026-11-30 (Punkt 105)“ vor allem anderen (Seite und Prüfsatz der
Downloads); fehlt das Feld bei α unter der Schwelle, bricht der Bau ab. Präzision, Extraktion, Recall und Erfüllung
stehen als `MEASURED`; `read_check` bricht ab, wenn `guete.json` eine andere Kodierung beschreibt. Ein neuer Lauf von
`georep validate merge` schriebe `guete.json` ohne `ausnahme` neu; das Feld ist dann von Hand zurückzusetzen.

**Die Unterseite `themen.html`** (Vorhaben 19, Stufe 3; `report/themes.py`,
`templates/pages/themen.*`), im Muster von `akteure.html` und `bedarf.html`, ohne Karte. Fünf
Abschnitte: *Politikfelder in dieser Periode* (je Feld eine Zeile mit einem Balken je Gremiengruppe,
Rat und Ausschüsse getrennt von den Bezirksvertretungen, statt einer gestapelten Leiste mit 22
Farben), *Je Fraktion* (die Antragsteller von 15, ein gemeinsamer Antrag für jede beteiligte Fraktion,
ab 30 Dokumenten mit Feld eine Verteilung), *Je Wahlbezirk* (die Treffer der Auswertung, als Tabelle,
mit dem Hinweis auf den ökologischen Fehlschluss), *Vergleich mit dem Bundestag* (abgeleitete
Anteile an den Anfragen 1976 bis 2005) und *Wie die Felder entstehen*. Der Prüfsatz kommt aus
`validierung/19-politikfelder/guete.json`; Intervall und die Prüfung an Bundestagstiteln stehen als
`MEASURED`, und `read_check` bricht ab, wenn `guete.json` eine andere Kodierung beschreibt. Gemessen
ist nur der Ordner der Stichprobe; dieselbe Stadt in einer anderen Periode heißt „nur in … geprüft“,
eine andere Stadt „explorativ“. Die Seite, ihre beiden Tabellen und Downloads stehen mit den
Codes als Spaltenwerten unter CC0 (2026-12-03, ersetzt Frage 37; `Page.license` und die Ausnahme im
Fuß entfielen); der Vermerk oben auf der Seite und beim Vergleich sagt, dass die Vergleichswerte des
CAP selbst und das Codebuch unter den Bedingungen des CAP (CC BY-NC-SA 4.0) bleiben.

**Der Dialog-Haken** (Vorarbeit V2; `report/dialog.py`, `templates/frame/dialog.js.j2`): ein Beitrag
hängt mit `Contribution.dialogs` je Dokument eine Zeile an den Dokumentdialog der Hauptseite
(`DialogHook`: Name, Titel, Eingaben, Zeilen je Korpus-ID, Schalter). `report` schreibt nach
`dokumente.json` je Haken `data/<name>.json` (`write_dialogs`, Format 3: Wörter, die Felder eines
Ziels als Text des Links, eigene Ziele, Zeilen als `{Index in dokumente.json: [[wort], [wort, ziel],
ziel, …]}`; ein Ziel ≥ 0 ist ein Index in `dokumente.json`, < 0 ein Dokument der Datei selbst, eine
bloße Zahl ein Ziel mit dem ersten Wort; mit `list` stehen die Einträge aufklappbar unter dem Titel
statt in einer Zeile), ohne Leerzeichen nach den Trennern. Ein Haken, der an ist, aber in dieser
Datenwurzel nichts zeigt (`DialogHook.shown`), fehlt in `data-extras` und schreibt keine Datei.
Beide Dateien entstehen aus derselben Folge (`documents.document_order`), und `write_dialogs` bricht
ab, wenn die geschriebene `dokumente.json` nicht dazu passt. Die Eingaben der Haken stehen im Stamp
von `report` (`dialog.contributed_dialog_files`); eine abgeschaltete Datei fliegt aus `site/data/`.
`data-extras` am `<dialog>` nennt die Dateien; das Skript lädt jede beim ersten Öffnen einmal
(`loadJson`) und hängt „Titel: Wort Drucksache; …" unter jedes Dokument mit einer Zeile, den Satz
der Datei unter die Liste. Die Erklärung steht als Jinja-Kommentar in der Vorlage, damit das Skript
nur um rund 1,8 KB wächst (samt `data-extras`). `dokumente.json` wächst nicht; ohne Haken trägt der
Dialog kein Attribut. Der erste Haken ist `vorgaenge` (14: die starken Verbindungen je Dokument in
beide Richtungen mit Rolle, `bezug` höchstens fünf), der zweite `aehnlich` (18: die fünf ähnlichsten
je Dokument als Liste zum Aufklappen, nur in der Hauptperiode); 26 (`beschluesse`) hängt sich nur
mit Daten an.

**Abschnitte aus fremden Beiträgen** (Vorarbeit V1, Punkt 86): ein Beitrag hängt mit
`Contribution.sections` einen Abschnitt an die Unterseite eines anderen (`report.pages.PageSection`:
Zielseite, Name, Rang, Eingaben, Daten, Schalter, erlaubte Links), etwa 26 an `vorgaenge.html` von 14
oder 28 an `akteure.html` von 15. Die Vorlage liegt unter `templates/pages/<seite>/<name>.html.j2`,
daneben optional `<name>.css` und `<name>.js`, und beginnt mit `{% if data.… %}`. `sections_for`
sammelt die Abschnitte je Seite und gibt sie in fester Folge zurück: nach dem eigenen Inhalt der
Seite, nach Rang, bei gleichem Rang nach Name, nie nach der Folge des Registers (hypothesis,
`tests/property/test_page_sections_props.py`). Der Rahmen setzt jeden Gast in
`<section id="<name>">` und bindet seine Vorlage mit seinen eigenen Daten als `data` ein, ihr CSS
hinter dem der Seite, ihr JavaScript dahinter, je Datei in einem eigenen `<script>`. Die Vorlage der Seite sieht `guests`,
die Namen ihrer Gäste in diesem Profil, und kann damit auf `#<name>` verlinken oder einen Hinweis
weglassen, den ein Gast ersetzt; jeder Anker steht genau einmal auf der Seite (Nachbedingung). Der
Schritt `page_<name>` liest die Eingaben der Abschnitte mit (`page_inputs`), und die Seite erlaubt
ihre Links. Unabhängig vom Profil ist es ein `SectionError`, wenn ein Ziel keine registrierte Seite
ist oder zwei Abschnitte derselben Seite einen Rang oder Namen teilen (`section_problems`; ein Test
prüft das echte Register), und ein `SchemaError`, wenn unter `templates/pages/` eine Datei ohne
Gegenstück liegt (`check_page_files`: Stil oder Skript ohne Vorlage, Vorlage oder Ordner ohne Eintrag
im Register). Wird die Zielseite in einem Profil nicht gebaut, weil ihr Schalter aus
ist, entfällt der Abschnitt mit einer Zeile im Log und ohne Fehler; ein abgeschalteter Abschnitt
fehlt still.

Der letzte Schritt `report` (`georep.report.build.build_site`) macht aus den Parquet-Ergebnissen die ganze
Auswertung als eine Datei `site/details.html` (`Layout.site_details`, bis `v0.38.0` unter `index.html`) ohne
externe Ressourcen: CSS, JavaScript und beide SVGs inline, nur relative Pfade, Deutsch
mit einer englischen Kurzfassung, hell und dunkel über `prefers-color-scheme`. Zuletzt schreibt er aus
demselben Modell die **Startseite** `site/index.html` (`Layout.site_index`; an ihr hängen weiter Stamp,
Existenzprüfung in `publish`, Monitor und `georep paths`; [plan-startseite-2026-11.md](plan-startseite-2026-11.md)):
`report/start.py` mit `templates/start.html.j2`, Stil und Skript unter `templates/start/`. Sie trägt den
Kopf mit Datenstand, die **Kurzfassung** K1 bis K4 (`summary_sentences`: Umfang, Spreizung mit dem
Vorbehalt der Wörterbuchgröße, die Leitfrage nur über alle Wahlbezirke, die Gremien; jeder Satz aus dem
`ReportModel` und mit einem Link auf den Abschnitt von `details.html`, aus dem seine Zahl stammt; nichts
Exploratives, nichts KI-Kodiertes, keine Partei) und die englische Kurzfassung (Makro `english` in
`macros.html.j2`, auf beiden Seiten). Die **Karte** baut `report/startkarte.py`: je Ort (Begriff,
Wahlbezirk) ein Punkt an der Wikidata-Koordinate im Wahlbezirk, am Punkt aus dem Paket der
Straßenpunkte (Schritt `street_points`), sonst auf der Fläche der Stimmbezirke, die das Straßenverzeichnis
für die Straße nennt, sonst auf der Fläche des Wahlbezirks; die Grundkarte ist inline-SVG in einer
viewBox von 2 000 Breite mit ganzen Zahlen und relativen Schritten (`compact_path`): Wahlbezirke, Grenzen
der Stadtbezirke (Wahlbezirke nach ihrem größten Anteil in `wahlbezirke_stadtbezirke`), Namen der
Stadtteile aus dem Paket oder der Stadtbezirke (`report.start.city_district_names`). `data/karte.json`
(Format 1, mit Downloadzeile) trägt Monate, Gremien, Orte und je Dokument in der Folge von
`dokumente.json` Monat, Gremium und Orte; ein Dokument mit mehr als `report.start.max_places` Orten
trägt seine Wahlbezirke negativ und steht als Zeile unter der Karte. Ohne Skript und aus `file://` steht
die Choroplethe der letzten `report.start.months` Monate bis zum neuesten Dokument, beim Bau gerechnet;
mit Skript zeichnet `templates/start/karte.js` die Kreise (Fläche proportional zur Zahl), den Umschalter
Punkte/Flächen mit denselben Quantilklassen, den Zeitregler, den Filter „Gremium" in zwei Stufen, die
Adresse `#zeitraum=…&gremium=…`, die Abstandssuche im Umkreis von 24 px und den Dialog über
`georep.showDocumentList`. Dialog, Tooltip und Fuß sind Teilvorlagen des Rahmens
(`frame/dialog.html.j2`, `frame/footer.html.j2`), die `report.html.j2` und `start.html.j2` einbinden;
den Fuß der Unterseiten (`frame/page_footer.html.j2`) teilen `page.html.j2` und `spalten.html.j2`.
Ganz oben auf der Startseite steht ein Skript unter 0,5 KB, das jede Adresse mit einem Anker, der kein
Schlüssel der Startseite ist, per `location.replace` auf `details.html` mit demselben Anker umlenkt
(`redirect_script`). Die ids der Startseite beginnen mit `start-` (dazu nur Dialog und Tooltip des
Rahmens, `FRAME_IDS`), ihre Schlüssel in der Adresse heißen `zeitraum` und `gremium`
(`START_PREFIX`, `START_KEYS`); `tests/unit/test_report_start.py` verlangt, dass keiner davon eine id auf
`details.html` ist. `details.html` trägt im Kopf „Zur Startseite", die Unterseiten heißen dort ebenso und
verweisen für Quellen und Lizenzen auf `details.html`, `karte.html` führt „zurück" dorthin. `publish`
setzt die Zeile „Weitere Städte" in beide Seiten (`NEIGHBOUR_PAGES`) und prüft das Budget je Datei
(`_over_budget` mit `page_budgets`: die Startseite gegen `report.start_budget_bytes`, `data/karte.json`
gegen `report.map_budget_bytes`, `spalten.html` gegen `report.columns_budget_bytes`, alles andere gegen
`report.page_budget_bytes`). Die Vorlage
`templates/report.html.j2` ist der Rahmen (Kopf, Fuß, Dialog, Tooltip, Basis-JavaScript); die Abschnitte liegen
als `templates/sections/NN-name.html.j2` in Nummernfolge, je mit optionalem `NN-name.css` und `NN-name.js`, die
der Rahmen in den Stil- und einen eigenen Skriptblock einfügt (`render.sections`; ein `.css` oder `.js` ohne
Vorlage ist ein Fehler). Das Basis-JavaScript bietet `window.georep` (`select(ids, scroll)`,
`showDocuments(terms, title)`, `showDocumentList(indizes, titel, satz[, link])`, `rows`) für die Skripte der Abschnitte. **Lange Tabellen zeigen eine
Vorschau** (Punkt 48): eine Tabelle mit `class="preview"` zeigt Kopf und die ersten
`report.table_preview_rows` Zeilen, und das Makro `more(id, rows, preview)` aus
`templates/macros.html.j2` setzt darunter die Schaltfläche „alle *n* Zeilen zeigen"
(`aria-expanded`, `aria-controls`), die der Tabelle die Klasse `open` gibt. Welche Zeilen sichtbar
sind, entscheidet eine CSS-Regel im Rahmen (`tbody tr:nth-child(n+N)`, dazu `.open` und
`tr.selected`): darum zählt die Vorschau nach dem Sortieren die neue Folge, eine markierte Zeile
klappt von allein auf (`select` setzt `selected`), `@media print` zeigt alles, und ein
`<noscript><style>` im Kopf hebt die Vorschau ohne JavaScript auf. Die Umschalter bedienen
verborgene Zeilen weiter, weil sie im ganzen Dokument suchen. **Umschalter einer Kennzahl** sind ein
gemeinsames Muster (Punkt 46): das Makro `switcher(group, label, variants)` aus `templates/macros.html.j2`
baut ein `fieldset.switcher` mit einem Radio je Variante (das erste ist die Standardansicht und steht auch
ohne JavaScript da), und das Basis-JavaScript tauscht alles, was eine Variante kennt —
`data-class-<variante>` (Stufe der Farbskala, `choropleth(extra_classes=...)` setzt sie je Fläche),
`data-text-<variante>` (angezeigte Zahl oder Spaltenkopf), `data-value-<variante>` (Sortierwert) und die
Legende `#legend-<variante>`. Die **Standardvariante trägt keine Attribute**: sie ist der Zustand, in dem
die Seite ausgeliefert wird, und das JavaScript merkt sich beim Aufbau je beteiligtem Element Klasse, Text
und Sortierwert und stellt sie wieder her. Gesucht wird im ganzen Dokument, nicht im Abschnitt, denn der Umschalter der
Karte färbt auch die Kennzahlspalte der Tabelle je Wahlbezirk; getrennt halten sich die Gruppen dadurch, dass
kein `value` zweimal vorkommt (ein Test hält das fest). Die Skala steht als `data-scale` am Radio: ohne
Angabe die sequenzielle Blau-Rampe `q`, `d` ist die divergierende um das Mittel (orange darunter, neutrales
Grau in der Mitte, blau darüber; aus `color-mix` von `--selected`, `--muted` und `--q2` in `--surface`, also
ohne zweiten Dunkel-Block, mit nachgerechneten Kontrasten im Rahmen). Dieselbe Klasse bedeutet auf beiden
Flächen dasselbe: auf einer SVG-Fläche färbt `q<n>` den `fill` mit der vollen Rampe, in einer Tabellenzelle
denselben Rang als Tönung (`td.q<n>` auf `--p0` bis `--p4`) — die Zellen tragen Zahlen, und die volle Rampe
erreicht in der Mitte keinen Kontrast 4,5; ein Test verlangt darum je Rampe und Stufe beide Regeln.
Die Legenden stehen in einer `aria-live`-Region, und die Legende fester Grenzen entsteht aus den Grenzen
allein (`charts.legend_for`), nicht aus den Daten. Die Karte bietet damit neben der Trefferquote auch Treffer
absolut, Treffer je Begriff im Wörterbuch und die Abweichung vom Stadtmittel (feste Grenzen aus
`[report.diverging]`, keine Quantile: die Abweichung ist eine streng monotone Umrechnung der Quote, und
Quantile ergäben genau deren Klassen); der Abschnitt „Urheber und Parteien" schaltet seine sechs Karten und
seine Parteispalten zwischen Anteil, Abweichung vom Mittel aller Parteien und Verhältnis zum Mittel um. Woher
die Zahlen kommen, steht in `docs/skalierung-2026-10.md`; die Entscheidungen in `docs/decisions.md`,
Punkt 46. „Methode und Grenzen" schließt mit dem Absatz zur Wörterbuchgröße, dessen Korrelationen
`analysis.scaling.dictionary_bias` messen — ohne Streuung entfällt er. Neben Tabelle 5 steht dieselbe Regression mit `x = Treffer je Begriff` (`model.per_term_regression`),
und ihre Deutungssätze entstehen aus den Zahlen, nicht aus festem Text. Die Spalte „ohne
Ausreißer" von Tabelle 5 trägt im Kopf das Wort „explorativ", und unter der Tabelle steht, warum
(Punkt 61): sie ist nach dem Ansehen der Daten entstanden, und dieselbe Spalte der anderen
Wahlperiode steht daneben, sobald das Vergleichsprofil sie kennt (`model.comparison.previous_pair`,
dieselbe Rechnung über deren `results`). Das Urteil dazu hat vier Zweige aus den beiden p-Werten;
der Abschnitt „Zwei Wahlperioden" sagt dasselbe als Satz je Periode über beide Spalten (ein
Jinja-Makro `verdict` mit fünf Zweigen). Die veröffentlichten Tabellen stehen im Register
`report/tables.py` (Datei, Beschreibung, Spaltendoku, CSV-Regeln, `optional` für profilabhängige Tabellen);
daraus entstehen Downloads, `schema.json`, CSV-Dateien und das Spaltenschema. Das steht seit Punkt 36
auf keiner Seite mehr inline, sondern nur auf `spalten.html` (Schritt `report`, `render_columns`): je
Tabelle ein Abschnitt mit ihrem Namen als Anker, aus denselben Zeilen wie `schema.json` (`model.columns`),
darunter Typ, Bedeutung und Einheit; jede Downloadzeile einer Tabelle auf `details.html` verlinkt
`spalten.html#<tabelle>` (`Download.table`), und an der Stelle der früheren Überschrift steht ein Satz mit
Link auf die Seite und auf `schema.json`. Seit Vorhaben 11 und 12
(Stufe 3) kann ein Eintrag mehr: `csv` wählt die Zeilen der CSV (`CsvPlan` mit einem Satz für die
Downloadzeile) oder lässt sie weg, `view` veröffentlicht eine Sicht statt einer Kopie (die Spaltendoku
beschreibt dann die Sicht), `shown` entscheidet an Datei und Settings, ob er erscheint, und `check`
(`TableCheck`) bringt einen Prüfsatz, der als Absatz unter der Download-Tabelle steht; seine Dateien sind
Eingaben von `report` (`contributed_check_files`). Die Seite bleibt unter
`report.page_budget_bytes` (ein slow-Test und `georep publish --strict-budget` prüfen es); ihre
Größe steht datiert in [../STATUS.md](../STATUS.md), „Zahlen". Die beiden Abschnitte der Kontrollvariablen
(`32-kontrollvariablen`, `65-abgeleitete-daten`) stehen in `{% if model.controls %}` beziehungsweise
`{% if model.derived %}` und fehlen ohne sie ganz; ihre Zahlen kommen aus
`processed/regression_kontrollen.parquet`, der Satz zur Deutung entsteht aus p, Vorzeichen, R²-Zuwachs und dem
größten standardisierten Koeffizienten, nicht aus festem Text. Der Abschnitt
`67-literatur` („Literatur und verwandte Arbeiten", zwischen „Abgeleitete Daten" und „Downloads") ist eine
geordnete Liste aus Daten: `report/literature.py` liest die stadtneutralen Einträge aus
`report/literatur.toml` im Paket und stellt die stadtspezifischen aus `[[report.literature]]` des Profils
davor (die Arbeit, auf der die Stadtseite aufsetzt, ist ihr Ursprung und steht oben); jeder Eintrag ist ein
`LiteratureEntry` aus `georep.settings` (Autor, Titel, Jahr, Ort oder Institution, URL mit Abrufdatum oder
DOI, ein Satz zum Beitrag, `pending` für Angaben, die nachzutragen sind). Die URLs kommen über die Daten in
die Allowlist (`render.model_links`), damit keine Zitation eine Konstante mit einem Ortsnamen in den Code
zwingt; `tests/unit/test_report_literature.py` hält die Liste mit dem Abschnitt „Literatur" des README
zusammen, `tests/property/test_literature_props.py` die Rendering-Invariante (jeder Eintrag genau einmal, in
der Reihenfolge der Datei). Reihenfolge: erst die Dateien
unter `site/data/` (die veröffentlichten Tabellen als Parquet kopiert und als CSV mit den Regeln von `georep export`,
`wahlbezirke.geojson` in EPSG:4326, `summary.json`, `schema.json`), dann das Modell (`report.model`: frozen dataclasses, Polars
bis zum Schluss, Zeit und Commit sind Eingaben) mit Größe und SHA-256 jeder Datei, dann die Karte
(`report.geometry`: `unary_union` je Wahlbezirk, um 15 m vereinfacht, Flächensumme bis auf 1 % erhalten, formtreu
aus EPSG:25832 auf eine `viewBox` abgebildet) und das Streudiagramm (`report.charts`), zuletzt die Seite
(`report.render`, Jinja2 mit Autoescape; Nachbedingung: jeder Link nach außen steht in `ALLOWED_LINKS` oder
kommt aus den Settings der Fremddaten, `render.model_links`). Die
Choroplethe hat fünf Quantilklassen (weniger, wenn es weniger verschiedene Werte gibt) in einer Blau-Rampe, die
je Modus getrennt gewählt und mit dem Validator der Skill `dataviz` geprüft ist; der Umschalter auf die
Wahlbeteiligung oder auf den Anteil der eigenen Bezirksvertretung tauscht nur CSS-Klassen über
`data-`-Attribute. Begriffe sind Schaltflächen: ein Klick lädt
`data/dokumente.json` nach (`report.documents`: die Dokumente mit Treffer ohne Texte, neueste zuerst, je Begriff
Indizes; der PDF-Link entsteht aus einem gemeinsamen Präfix) und zeigt die Dokumente in einem `<dialog>` mit
Datum, Titel, Drucksache, Art und Urheber; die Orte der Karte tragen Namen und Wahlbezirk als Datenattribute für den Tooltip und keinen `<title>` — ihre Ebene ist `aria-hidden` und ohne JavaScript nie sichtbar, der Titel erreichte also niemanden (Punkt 50, 73 842 Byte). **Die
Begriffslisten je Wahlbezirk kommen genauso nach** (Punkt 49): sie stehen in
`data/begriffe.json` (`report.terms`, je Wahlbezirk `[Begriff, Dokumente]` absteigend), und
`sections/50-begriffe.js` holt sie beim ersten Aufklappen eines `<details data-terms>`; inline
bleiben die trefferstärksten Begriffe stadtweit, die stadtweiten Begriffe, die fünf häufigsten je
Wahlbezirk und je Wahlbezirk seine Zahl. Beides geht über `georep.loadJson(pfad)`, das je Pfad ein
Versprechen hält (`forget(pfad)` erlaubt einen zweiten Versuch), und scheitert es — aus `file://`
verbietet der Browser `fetch` —, formuliert `georep.offlineNote(was, pfad)` denselben Satz für
beide. Der Klick auf einen Begriff hängt als ein Zuhörer am Dokument, damit auch nachgeladene
Schaltflächen wirken. Der Abschnitt
„Urheber und Parteien“ (`sections/38-parteien`) bringt sechs kleine Karten in einem SVG: die 41 Flächen
stehen einmal in `<defs>`, jedes Panel ist ein `<g transform>` mit 41 `<use>` (`charts.party_maps`), und die
Quantilklassen sind je Partei gerechnet. Seine Tabelle je Wahlbezirk schattiert die Parteispalten nicht mit
der Rampe der Karten, sondern mit fünf Tönungen einer Farbe (`--q2` in `--surface`): die Zellen tragen
Zahlen, und die volle Rampe erreicht in der Mitte in keiner Schriftfarbe den Kontrast 4,5 (nachgerechnet im
Rahmen, wo die Tönung seit Punkt 46 steht). Der Abschnitt `15-suche` ist ein Suchfeld nach dem
Combobox-Muster der WAI-ARIA Authoring Practices: `report/search.py` baut je kanonischem Begriff einen Eintrag
(Abkürzung und Langform zusammengezogen, Dokumente beider Schreibweisen vereinigt) und je Wahlbezirksname
einen weiteren, `render_report` legt sie als `<script id="suche-daten" type="application/json">` in die Seite
(rund 144 KB), und `sections/15-suche.js` gleicht Teilstrings auf zwei gefalteten Schlüsseln ab (einmal ohne
Akzente, einmal mit `ä` als `ae`). Die Vorschläge brauchen kein Netz und funktionieren aus `file://`; die
Auswahl markiert über `georep.select` und zeigt die Dokumente über `georep.showDocuments`. Die
Abkürzungsregel steht einmal als `STREET_ABBREVIATIONS` in `search/dictionary.py`, aus der das Wörterbuch und
der Payload lesen; `tests/unit/test_report_js_fold.py` prüft mit `node`, dass JavaScript und Python gleich
falten. `karte.html` ist die zweite Datei und die einzige mit
Fremdressourcen: Leaflet 1.9.4 per Subresource Integrity gepinnt, OpenStreetMap-Kacheln mit Namensnennung,
Flächen und Orte inline als JSON (`</` escaped), eigene Allowlist in `render_map`. Entscheidungen und verworfene
Alternativen stehen in [plan-report-2026-10.md](plan-report-2026-10.md), § 2. Der Abschnitt
`34-gewichtung` („Was ändert die Gewichtung?", Option 06) steht direkt hinter der Regression: eine
Sensitivitätstabelle mit beiden Spalten von Tabelle 5 je Gewichtungsvariante und der Rangkorrelation zur
ungewichteten Quote, darunter die Themen mit ihren stärksten Wörtern. Die Einheitszeile trägt dieselben
Zahlen wie Tabelle 5 (ein Test vergleicht sie); eine Variante ohne Streuung zeigt „—", und fehlt der ganzen
Tabelle die zweite Regression, entfällt die Spaltengruppe. Mit gesäten Themen (Punkt 45) trägt eine
Themenzeile den Namen ihres Ausschusses aus dem Profil, und die Themen-Tabelle eine Spalte „Gremium"; der
Abschnitt „Gremien" bekommt daneben die Tabelle „Dokumente je passendem Ausschuss" mit der Spalte „davon
ohne Ausschussberatung". Die Zerlegung der Seite in ihre Posten steht gemessen in
`docs/seitengroesse-2026-10.md` (2026-10-13).

Die Stadtseite kennt ihre Nachbarn nicht: wo die Zeile „Weitere Städte" steht, hinterlässt der Rahmen nur die
Marke `<!--georep:weitere-staedte-->`. Erst `georep publish` (`report.publish`) weiß, welche Stadtseiten es
wirklich gibt, trägt sie zusammen (die erste Stadt aus `publish.cities` bleibt an der Wurzel, jede weitere
kommt unter ihren Slug), setzt die Zeile in jede kopierte Seite und baut `vergleich.html` (`report.comparison`:
Tabelle, zwei kleine Choroplethen mit gemeinsamen Quantilklassen, ein Streudiagramm mit einer Farbe und einer
Markenform je Stadt, eigene Allowlist). Gelesen wird je Stadt nur ihr veröffentlichter Ordner
(`summary.json`, `wahlbezirke.geojson`, `wahlbezirke_auswertung.parquet`). Weil `publish` beim Kopieren löscht,
nimmt es nur seinen eigenen Zielordner an: die Standardwurzel, ein leeres Verzeichnis oder eines mit seiner
Markerdatei `.georep-publish`.

Teile der Seite hängen am Profil. Ohne Wahlbeteiligung zur Periode (`report.regression = false`) ist
`model.regression` leer: Streudiagramm, Tabelle 5 und der Umschalter der Karte entfallen, und Kopf wie
englische Kurzfassung sagen, warum. Der Abschnitt „Je Monat" (`sections/55-monate`) zeichnet aus der
Monatsreihe zwei Balken je Monat über dieselbe `Axes`-Klasse wie das Streudiagramm; der Abschnitt
„Laufende Wahlperiode" (`sections/75-laufend`) erscheint nur, wenn `report.monitoring_url` gesetzt ist, und
verweist relativ auf die Unterseite. Der Datenstand im Kopf nennt die Abrufdaten aus den Stamps von
`papers.jsonl` und `manifest.jsonl`, das neueste Dokument und die Zahl der Dokumente ohne Text — alles aus
dem Modell, nichts fest kodiert.

## Betrieb

Die Hauptperiode entsteht in GitHub Actions aus der Referenz und, seit Punkt 68, ihrem Textpaket (`bootstrap`, `run`, `publish`; der Workflow
liest die Pfade mit `georep paths`, damit kein Ordnername zweimal dasteht). Die laufende Wahlperiode
(Paketprofil `duesseldorf-2025`, Datenordner `2025`) braucht dagegen einen Rechner mit Speicher: sie ruft je Lauf nur Geändertes ab
(`modified_since`), lädt neue PDFs, extrahiert deren Texte und baut ihre eigene Seite unter
`<data_root>/2025/site/`. Das Skript `deploy/bin/georep-monitor.sh` führt einen solchen Lauf, die beiden
systemd-Einheiten daneben machen daraus einen Timer; beide tragen keinen Pfad, alles kommt aus
`%E/georep/monitor.env`. Dieselben Dateien laufen als Nutzereinheit auf kookaburra und als Systemeinheit auf
dem VPS; die Hauptseite kommt aus dem Ordner der Stadt (`<data_root>/<slug>/site/`, Punkt 52), beide Pfade
aus `georep paths`. PDFs und Textstore gehen optional in ein privates R2-Bucket (`cache/2025/…`), die fertigen Seiten
und Tabellen per `rsync` auf den VPS; ohne die Variablen passiert nichts von beidem. Eine `flock`-Sperre
lässt nur einen Lauf zu, ein Fehler bricht mit Exit 1 ab und nennt den Schritt. Installation, Trockenlauf,
Erstabruf und die Handgriffe für R2 und VPS stehen in [../deploy/README.md](../deploy/README.md), die
Entscheidungen in [decisions.md](decisions.md).

## Verträge

deal-Verträge stehen an den Batch-Grenzen, nicht in heißen Schleifen: Vorbedingungen (Pflichtspalten,
Begriffe kleingeschrieben und ohne Komma, Koordinaten in Grad, Wahlberechtigte positiv), Nachbedingungen
(eine Zeile je Schlüssel, Listen sortiert und eindeutig, `anzahl_treffer` gleich Mächtigkeit, Wahlbezirke
nur aus den Eingaben, r in [-1, 1], eine Zerlegung ohne Rest über `parts_sum_to`), `raises` an den
Fetchern, `pure` auf kleinen totalen Funktionen (nicht aber auf solchen, die eine Batch-Funktion je
Zeile ruft: `deal.has()` patcht je Aufruf prozessweit, darum trägt `prep.bodies.parse_reference` nur
`deal.safe` und wird über `deal.cases` und crosshair auf Reinheit geprüft). Die
Gewichtung hat die ihren: jeder Faktor und jedes Dokumentgewicht in [0, 1] (`in_unit_interval`), eine Zeile
je Paar (Wahlbezirk, Dokument), dieselbe Paarmenge wie die Vereinigung in `hits_by_district`, und als
stärkste Zusage, dass die Variante `einheit` genau `anzahl_treffer` reproduziert und die Themenvarianten
diese Zählung zerlegen; beim Themenmodell: genau `k` Themen, Zeilensummen 1 ± 1e-9, jedes Dokument mit Text
einmal, jedes Gremienkürzel höchstens einmal und die gesäten Themen zuerst; beim passenden Ausschuss: eine
Zeile je Dokument mit Text, nur gelernte Kürzel oder die Restklasse, jede Wahrscheinlichkeit über der
Schwelle, und die Tabelle zerlegt die Dokumente ohne Rest. Die
Prädikate liegen in `georep.contracts`, damit dieselbe Eigenschaft überall gleich heißt. `settings.contracts
= "off"` ruft `deal.disable` beim Start; der Overhead liegt unter einem Prozent (2026-10-11). Pydantic
validiert an der Systemgrenze (OParl, Records, Settings), Verträge sichern das Innere; `icontract` wird
nicht gemischt.

Grenzen von deal 4.24.6, umschifft: `deal.raises` vergleicht exakte Typen (darum `NetworkError` statt der
requests-Unterklassen), und der `has()`-Patcher ist nicht reentrant (darum `deal.safe`, nicht `deal.pure`,
auf dem rekursiven `deep_merge`).

## Tests und Prüfungen

| Schicht | Inhalt |
|---|---|
| `tests/unit/` | eine Funktion, ein Verhalten; Vertragsverletzungen je mit Gegenbeispiel |
| `tests/property/` | hypothesis-Invarianten (darunter: Einheitsgewichte reproduzieren die Zählung exakt, Gewichte in [0, 1], Monotonie, Themenzerlegung, die Stoppwörter aus dem Profil sind Token des Modells), das Matcher-Orakel (400 Zufallsfälle), `deal.cases` auf reinen Funktionen (`test_contract_cases.py`) |
| Messskripte unter `docs/` | was kein Test tragen kann, weil es am Rechner hängt: die Methodikkennzahlen (`methodik-review-2026-10-messung.py`) und die Kohärenz, Saattreue und Kreuzvalidierung des Themenmodells (`themenmodell-2026-10-messung.py`) |
| `tests/golden/` | Mini-Fixture (3 Wahlbezirke, 200 Dokumente, Erwartung aus dem Altcode `v0.2.0`) und die volle Referenz (`slow`) gegen die Ergebnisse der Arbeit; beide mit `as_in_the_thesis(...)`, also mit abgeschalteten eigenen Regeln (decisions.md, Punkte 43 und 44), und beide unter dem Profil der Settings, nicht flach (Punkt 52) |
| `tests/bench/` | pytest-benchmark, nur in `nox -s bench` |
| Marker `models` | ruft den lokalen Modellserver (Fundament F5), nur von Hand: `uv run pytest -m models`; jede nox-Session schließt ihn aus |
| `tests/fixtures/` | Mini-Datensatz (drei Wahlbezirke mit ihren 22 Stimmbezirken), vier PDFs mit Herkunft, eine OParl-Seite, aufgezeichnete Antworten von Overpass, Wikidata, Wikipedia |

Netz kommt in Tests nie von echten Endpunkten; Zeit (`today`), Zufall (hypothesis-Profile) und Netz
(`Transport`, `sleep`) sind Eingaben.

| nox-Session | Was | wo |
|---|---|---|
| `lint`, `typecheck`, `deps`, `test` | Ruff, mypy strict, Lockfile ohne pandas/geopandas/osmnx, schnelle Suite parallel mit Abdeckung als Untergrenze (90 %) | lokal (`uv run nox`) und CI |
| `golden` | die volle Referenz | CI, lokal `uv run pytest -m slow` |
| `bench` | heiße Pfade gegen den letzten gespeicherten Lauf, rot ab 20 % langsamer im Minimum | lokal |
| `profile -- SCHRITT` | ein echter Schritt unter cProfile | lokal |
| `verify` | crosshair über die reinen Funktionen mit Verträgen (`VERIFY_TARGETS`); zwei Ziele sind mit Begründung ausgenommen (`parse_reference`: crosshair baut für `re.Pattern \| None` einen symbolischen Regex und bricht ab; `bars`: sein Gegenbeispiel ist eine Zahl mit 300 Stellen) | lokal, und wöchentlich in Actions (`quality.yml`) |
| `alone` | Reihenfolgeunabhängigkeit: jede Testdatei einmal allein (drei parallel), dann die ganze schnelle Suite rückwärts | lokal |
| `mutate` | pytest-gremlins, **eine Sitzung je Modul** mit genau seinen Testdateien (`MUTATION_SCOPE` im `noxfile.py`), drei Arbeiter, einmal pro größerer Änderung; `analysis/topics.py` ist ausgenommen (jeder Mutant rechnet NMF). Der Zuschnitt ist Pflicht, nicht Bequemlichkeit: ohne Abdeckungsdaten läuft jeder Mutant gegen alle übergebenen Tests | lokal, und wöchentlich in Actions (`quality.yml`) mit `-- fast` |

Wie viele Tests es gibt, wie viele Ziele `verify` hat und die letzte Mutationsquote stehen datiert in
[../STATUS.md](../STATUS.md), „Zahlen"; die Mutationsläufe selbst in
[mutation-2026-10-13.md](mutation-2026-10-13.md), [mutation-2026-10-12.md](mutation-2026-10-12.md) und
[mutation-2026-10-11.md](mutation-2026-10-11.md).

## Bekannte Grenzen

Hier stehen nur Grenzen des Entwurfs. Fakten über Daten, Quellen und Werkzeuge — dass ein voller
Abruf nie in einem Zug lief, die Eigenheiten des Wörterbuchs, die Abweichung in Tabelle 5 der Arbeit
— stehen datiert in [../STATUS.md](../STATUS.md), „Bekannt".

- Die Regel „Einrichtung mit Stadtnamen" urteilt über den Namen, nicht über die Sache: sie trifft auch, was
  eine Stadt im Namen trägt und kein Ort ist (eine Zeitung, eine Ausstellung), und sie trifft nicht, was ohne
  Stadtnamen stadtweit vorkommt („Hofgarten", „Schulweg") — dafür steht die Liste der stadtweiten Begriffe,
  und die urteilt umgekehrt nur über die Häufigkeit, nicht über die Sache. Die Gattungswortliste ist
  deutschsprachig; eine Stadt in einem anderen Sprachraum ersetzt sie im Profil.
- crosshair prüft nur rein-pythonische Funktionen; Polars-Funktionen haben Laufzeitverträge und hypothesis.
- Der passende Ausschuss ist eine Schätzung aus Wörtern, keine Aussage darüber, wo ein Dokument hätte
  beraten werden müssen; vier von fünf Dokumenten der Bezirksvertretungen bleiben in der Restklasse
  (decisions.md, Punkt 45c).
- Der OParl-Server füllt für Düsseldorf die Urheberfelder (`originatorPerson`, `originatorOrganization`,
  `underDirectionOf`) nicht (STATUS, „Bekannt"). Der Urheber ist deshalb aus `paperType`, Titel und
  Textkopf abgeleitet; die Quelle `oparl` greift ohne Codeänderung, sobald der Server die Felder füllt.
  Einzelne Mandatsträger (865 Dokumente) bleiben ohne Partei, auch wenn der Titel eine nennt; nennt erst der
  Textkopf den Mandatsträger, zählt das Dokument als unbekannt (die Anreden der Vorlagen würden sonst halbe
  Anträge zu Personen machen).
- Eine Periode derselben Stadt kann eine andere Taxonomie und eine andere Vorlagenform haben
  (Punkt 60): `Verwaltungsvorlage` steht in `admin_types` und kommt nur in der Wahlperiode 2014 bis
  2020 vor (8 337 Dokumente), und `letterhead_markers` trägt den Briefkopf jener Form, der den
  Urheber zwischen der Formularzeile und dem Gremium nennt. Ein Briefkopfmarker gilt **vor** jeder
  Dokumentart-Liste (Punkt 62): die Art sagt, wie das System die Vorlage geführt hat, der Briefkopf,
  wer sie geschrieben hat, und 47 Dokumente jener Periode widersprechen sich darin. Er darf nur
  dort stehen, wo ein Zitat ihn nicht trägt — für diese Formularzeile ist das gemessen. „Urheber unbekannt" liegt damit in
  jener Periode bei 10,6 % statt 55,9 %; die beiden anderen Perioden sind byteidentisch unberührt,
  weil ihr Korpus den Text hinter `search.text_split_marker` abschneidet und die Formularzeile
  davor liegt.
- Eine Stadt kann die Urheberklasse in der **Dokumentart** führen, ohne den Urheber zu nennen
  (Punkt 59): `originators.fraction_types` und `person_types` nennen solche Arten, die Klasse steht
  dann fest, und die Partei wird im Titel und im ganzen Textkopf gesucht statt in einem Fenster.
  Mönchengladbachs 16 Dokumentarten sind so vollständig zugeordnet (`Urheber unbekannt` 0,0 %); offen
  bleibt dort die Partei — 239 der 581 Fraktionsanträge (41,1 %) nennen eine, die übrigen 342 sind
  eine Fraktion ohne Namen (314 ohne Text, 28 mit Briefkopf ohne Namen). Vom Titel zählt dabei nur,
  was hinter seinem letzten Bezugsmarker steht (`title_split_markers`, Punkt 63).
- Der Abgleich mit dem Stimmenanteil lässt Bezirke, in denen eine Partei nicht angetreten ist, je
  Partei aus (`angetreten`), sonst läse sich „kein Wahlvorschlag“ wie „keine Zustimmung“.
