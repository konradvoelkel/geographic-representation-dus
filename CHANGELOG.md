# Changelog

Ein Eintrag je Version, die Änderungen aus Sicht eines Nutzers, neueste oben. Versionen sind Git-Tags.

## 0.54.0 (2026-12-03), CAP-Codes als Spaltenwerte unter CC0

- **Lizenz geändert** (`docs/decisions.md`, Punkt 109, Konrad, ersetzt Frage 37): unsere Zählungen und Zuordnungen
  mit CAP-Codes als Spaltenwerten (`themen.html`, `zusagen_feld`, `politikfelder`, `politikfelder_anteile`, die
  Pakete `snapshots/*-politikfelder/`) stehen unter CC0 statt CC BY-NC-SA 4.0; der zweite Lizenzvermerk im Fuß
  von `index.html` und `details.html` entfällt. Das Codebuch und die Vergleichswerte des CAP bleiben unter den
  Bedingungen des CAP, die Namensnennung bleibt überall. Keine Zahl ändert sich (A/B-Bau: nur Lizenztexte).
- **Verträge**: `stratified_share` und `rrf` nennen jetzt ihre Grenzen (Schichtgröße höchstens 10^15, k höchstens
  10^9); crosshair 0.0.115 hatte dort Überläufe gefunden, bleibt aber wegen eines eigenen Absturzes bei 0.0.111.

## 0.53.0 (2026-12-03), Rückstand: Fraktionen, Downloadtabelle, Probeabruf

- **Geändert: Antragserfolg je Partei (R4, Vorhaben 28) zählt je Fraktion** (`docs/decisions.md`, Punkt 108, todo 42):
  die Ratsfraktion SPD/Volt steht als eine Zeile (21 von 100), die Zeile Volt (4 von 9) entfällt. Haupttest,
  R1 und R3 und alle Urteile bleiben.
- **Downloadtabelle auf schmalen Schirmen**: die Prüfsumme bricht nicht mehr um (Zeilen 77 bis 142 statt 358 px); der
  Linkblock nennt das Spaltenschema nicht mehr als Inhalt des Abschnitts (todo 39).
- **`fetch papers --max-pages`** ist jetzt der Anfang des Abrufs: der Fortschritt bleibt stehen, und der nächste Lauf
  setzt ohne `modified_since` fort, wie bei den Sitzungslisten (todo 8).
- **Literatur**: Titel und Gutachter der Arbeit eingetragen; der Platzhalter für eine Kölner Untersuchung entfällt,
  die Arbeit zitiert keine (Punkt 47). numpy 2.5.5 (A/B-Bau aller Seiten gleich).

## 0.52.0 (2026-12-03), Politikfelder in den anderen Perioden

- **Geändert: `themen.html` für 2014–2020 und ab 2025** (`docs/decisions.md`, Punkt 100, Nachtrag, Frage 46): statt
  „angenommen, nicht gemessen“ steht die Prüfung an je 100 Dokumenten gegen einen unabhängigen Sonnet-Kodierer:
  Genauigkeit 79 % (2014–2020) und 81 % (ab 2025), Makro-F1 0,667 und 0,564, also unter der vorab festgelegten
  Schwelle von 0,70; ein einzelner Kodierer, keine Zweitkodierung mit α. Seltene Felder stehen einzeln da, mit dem
  Hinweis, dass sie nicht verlässlich gemessen sind (das Zusammenfassen bleibt offen, `docs/todo.md`, Punkt 43).
  Hauptperiode und Mönchengladbach unverändert (A/B-Bau: nur `themen.html` und `details.html` der beiden Perioden).

## 0.51.0 (2026-12-01), Wahlprogramme und Versprechen

- **Neu: Seite `versprechen.html`** (`docs/decisions.md`, Punkte 105 und 107, Vorhaben 25), nur Hauptperiode: je Partei
  und Politikfeld, wie viele Zusagen der Wahlprogramme (und der Vereinbarung CDU/GRÜNE) in Anträgen „auftauchen“;
  787 von 3 558 Zusagen (22,1 %), je Rang 1 bis 3. Parteien ohne Programm heißen „kein Programm gefunden“. Das
  Paket `snapshots/duesseldorf-versprechen/` trägt nur Kennungen und Zählungen, keinen Text; Tabellen
  `zusagen_partei` (CC0) und `zusagen_feld` (CC BY-NC-SA 4.0 wegen der CAP-Codes).
- **Vorläufig**: Messung α 0,635 liegt unter der vorab festgelegten Schwelle 0,7; gebaut auf Konrads Entscheidung
  vom 2026-11-30, Seite und Prüfsatz nennen das. Erfüllung wird nicht gezeigt. Alle anderen Seiten byte-gleich
  (A/B-Bau), Textprüfung gegen Programmsätze: 0 Treffer.

## 0.50.0 (2026-11-30), Personen und Mandatstyp

- **Neu: Abschnitt „Personen“ auf `akteure.html`** (`docs/decisions.md`, Punkt 106, Vorhaben 27): nur Rollen und
  Zählungen, nie eine Person; Wahlpaket `snapshots/duesseldorf-wahl/` (Stimmen und Sitze je Partei, ohne Namen und
  Kennungen), Mandatstyp in der laufenden Periode für 92 von 93, in der Hauptperiode für 62 von 94 Sitzen (die Seite
  nennt die Lücke), H1 „nicht entscheidbar“. Der Teil „Wer zeichnet“ und die Downloads zu Personen entstehen nur
  lokal. Keine bestehende Zahl ändert sich (A/B-Bau: alle anderen Seiten byte-gleich).
- **Entschieden, nicht gebaut**: Vorhaben 21 verworfen (Punkt 104, Präzision 0,73), Vorhaben 25 auf Konrads
  Entscheidung gebaut, obwohl α 0,635 unter der Schwelle 0,7 liegt (Punkt 105; Bau steht aus).

## 0.49.0 (2026-11-29), Urheber

- **Mitantragsteller gehen nicht mehr verloren** (`docs/decisions.md`, Punkt 103): die Parteien eines
  Dokuments vereinigen jetzt die drei Quellen von Vorhaben 15 (Dokumentart, Titel, Textkopf), Parteien im
  Gegenstand zählen nicht mit; das BSW steht im Profil. **Zahlen ändern sich** in den Parteikarten und der
  Tabelle je Partei (Hauptperiode etwa CDU 2140 → 2165, SPD 2107 → 2125; Pearson r um höchstens 0,02), in
  H28.2 (41 von 458 → 39 von 456, weiter bestätigt) und in einzelnen Zellen von `zeit.html`.

## 0.48.0 (2026-11-29), Wörterbuch Mönchengladbachs

- **Alltagswörter aus dem Wörterbuch Mönchengladbachs** (`docs/decisions.md`, Punkt 102): „Stadt“, „Bau“,
  „Markt“ und „Baum“ stehen nicht mehr als Straßen und Orte darin (neuer Schlüssel `search.common_words`).
  **Zahlen ändern sich dort**: Dokumente mit Treffer 490 → 337, Regression über alle 33 Wahlbezirke r 0,129 →
  −0,337 (p 0,473 → 0,055), 11 statt 0 von 26 Gewichtungen auf dem 5-%-Niveau. Düsseldorf und die Perioden
  bleiben gleich.
- Der Absatz zur Größe des Wörterbuchs in „Methode“ sagt „vor allem“ nur noch ab r ≥ 0,5.

## 0.47.0 (2026-11-28), Politikfelder

- **Unterseite `themen.html`** (Vorhaben 19, Stufe 2 und 3, `docs/decisions.md`, Punkt 100): je Ratsdokument
  eines der 21 Hauptthemen des Comparative Agendas Project, je Gremiumsart, Fraktion und Wahlbezirk, mit
  einem Vergleich zum Bundestag. Das Feld kommt aus einem Klassifikator (XLM-RoBERTa, Weg 3b), der außerhalb
  des Pakets auf der GPU vorhersagt; im Repo liegt nur das Ergebnis (`snapshots/<profil>-politikfelder/`,
  `georep policy-areas export`, `georep pack --policy-areas`).
- **Lizenz**: die Politikfelder und alles, was aus ihnen abgeleitet ist, stehen unter CC BY-NC-SA 4.0 (Frage
  37); der Fuß von `details.html` und der Startseite nennt die Ausnahme. Neue Downloads `politikfelder` (nur
  Parquet) und `politikfelder_anteile`.
- Mit dieser Version sind die Vorverarbeitung 2026-11 und ihre Phase „Zeigen“ abgeschlossen (2026-11-28,
  Bericht `docs/plans/bericht-zeigen-2026-11.md`): alle Vorhaben mit dem Urteil „bauen“ stehen auf der Seite.

## 0.46.0 (2026-11-28), Beschlusslage

- **Beschlusslage auf `vorgaenge.html` und im Dialog** (Vorhaben 26, Stufe 3, `docs/decisions.md`, Punkt 99):
  drei neue Abschnitte (Beschlusslage je Gremium, Erfolg der Anträge je Fraktion explorativ und ohne
  Rangfolge, Anfragen „in der Sitzung beantwortet"); im Dokumentdialog je Antrag Klasse, Gremium und Tag der
  Entscheidung. Neue Downloads `beschlusslage`, `beratungsverlauf` (nur Parquet) und `antragserfolg`.
- Die Gremienkürzel `gr/400224` (Rat, Haushaltsanträge) und `gr/65` (Ausschuss für Gleichstellung) stehen mit
  Beleg im Stadtprofil. Bei den Abstimmungen (28) sinkt „Gremium unbekannt" von 192 auf 12; H28.2 rechnet 41
  von 458 Anträgen (9,0 %) und bleibt bestätigt.
- Die Spalte `rolle` heißt in den Tabellen von 26 `beratung_rolle` und `dokument_rolle`.

## 0.45.0 (2026-11-28), Abstimmungen

- **Abstimmungen** (Vorhaben 28, nur Ebene A, Stufe 2 und 3, `docs/decisions.md`, Punkt 98): je
  Tagesordnungspunkt mit Beratung Ergebnis, Änderung und Mehrheitsform (einstimmig, mehrheitlich) aus dem
  Eintrag der Sitzungsleitung, nach der vorab festgelegten Wortregel. Neuer Abschnitt „Abstimmungen" auf
  `akteure.html`: Einstimmigkeit je Gremienart und die drei vorab festgelegten Prüfungen (H28.2 bestätigt,
  H28.1 und H28.3 nicht entscheidbar, weil die Positionen der Fraktionen die Prüfung verfehlt haben).
- Neue Downloads `abstimmungen` (nur Parquet), `abstimmungen_gremien` und `abstimmungen_hypothesen`.

## 0.44.0 (2026-11-28), Ortsbezug

- **Ortsbezug** (Vorhaben 16, Stufe 2 und kleine Stufe 3, `docs/decisions.md`, Punkt 97): ein früher Schritt
  `places` bestimmt je Treffer, wo im Dokument der Ort steht (Titel, Betreff, Kern, Begleittext, Rest), und
  verortet Hausnummern über die Gebäudereferenzen NRW. Zwei neue Gewichtungen in „Was ändert die
  Gewichtung?" der Hauptperiode: `ortsbezug` (nur Treffer, die vom Ort handeln, Nebenregel C, bestätigt an
  100 Paaren) und `stelle` (explorativ); dazu ein Satz in „Methode und Grenzen".
- Neues Paket `snapshots/duesseldorf-adressen/` (`georep pack --addresses`), neuer Download
  `dokumente_wahlbezirke_stelle` (nur Parquet). Adressen und Textstellen bleiben lokal.

## 0.43.0 (2026-11-28), Ähnliche Dokumente

- **Ähnliche Dokumente im Dokumentdialog** (Vorhaben 18, Stufe 3, `docs/decisions.md`, Punkt 96): je Dokument
  die fünf mit der ähnlichsten Einbettung, als Liste zum Aufklappen, mit Modell, Lizenz (Apache-2.0),
  Präzision@5 und Prüfsatz; nur in der Hauptperiode, wo die Nachbarn gemessen sind.
- Der Dialog-Haken schreibt seine Dateien im Format 3 und lässt Haken ohne Zeilen weg; der Inhalt von
  `vorgaenge.json` ist unverändert.
- Neuer Download `aehnliche_dokumente` (nur Parquet).

## 0.42.0 (2026-11-27), Bedarf

- **Unterseite `bedarf.html`** (Vorhaben 22, Stufe 3, `docs/decisions.md`, Punkt 95): amtliche Zahlen zum
  Bedarf je Wahlbezirk (Unfälle, Einwohner, Schulsozialindex, sozialer Handlungsbedarf, Anteil unter 18)
  neben der Nennung in den Ratsdokumenten; die drei vorab festgelegten Tests mit Streudiagrammen, Moran's
  I und der Rechnung innerhalb der Stadtbezirke. Hauptperiode und Mönchengladbach (dort ohne Klassen).
- **Prüfung der Klasse „Ordnung und Verkehr"** an 100 Dokumenten ohne Ausschussberatung
  (`validierung/22-bedarf-ova`, zwei KI-Kodierer verschiedener Modelle): einig bei 99 von 100, α 0,000;
  nach der vorab festgelegten Regel nennt die Seite keine geprüfte Präzision.
- Neue Downloads `wahlbezirke_bedarf` und `bedarf_hypothesen`; die Namensnennung der Bedarfsquellen sagt
  „verändert".
- `number_key` (Vorhaben 20) normalisiert Zahlen über 28 Stellen, ohne abzubrechen.

## 0.41.0 (2026-11-27), Spalten

- **Das Spaltenschema steht auf `spalten.html`** (`docs/decisions.md`, Punkt 94; Rückstand 36): je Profil
  eine Seite mit allen Tabellen des Registers, je Tabelle ein Abschnitt mit ihrem Namen als Anker;
  `details.html` verlinkt aus jeder Downloadzeile dorthin und trägt kein Schema mehr (Hauptperiode
  −46 852 Byte). Budget der neuen Seite 500 000 Byte (`report.columns_budget_bytes`).

## 0.40.0 (2026-11-27), Startseite

- **Neue Startseite** (`docs/decisions.md`, Punkt 93, `docs/plan-startseite-2026-11.md`): eine Kurzfassung in
  drei bis vier Sätzen aus dem Modell, jeder mit Link auf die Stelle in `details.html`; eine Karte aus
  eigenen Vektordaten (Wahlbezirke, Stadtbezirke, Stadtteilnamen, keine Kacheln von Dritten) mit einem
  Punkt je Ort und Wahlbezirk; ein Zeitregler in Monaten, beim Öffnen die letzten zwölf Monate; ein Filter
  „Gremium". Ein Klick auf einen Punkt öffnet die Dokumente im Dialog. Ohne JavaScript steht die Karte als
  Fläche je Wahlbezirk.
- Neue Datei `data/karte.json` je Profil und die Pakete `snapshots/duesseldorf-strassenpunkte/` und
  `snapshots/moenchengladbach-strassenpunkte/` (Straßenpunkte aus den Gebäudereferenzen NRW, auf 25 m
  gerundet, ohne Hausnummern; Netzschritt `street_points` nur mit Schalter, `georep pack --street-points`).
- Budgets je Datei: Startseite 150 000 Byte, `karte.json` 500 000 Byte; `details.html` behält 1 000 000.
- Die Dokumentliste öffnet sich auf jeder Seite über `georep.showDocumentList`; die Unterseiten sagen
  „Details" und „Startseite" statt „Hauptseite"; der Monitor misst beide Seiten.

## 0.39.0 (2026-11-27), Details

- **Die Auswertung steht als `details.html`** (Startseite, Stufe U, `docs/decisions.md`, Punkt 92): Inhalt
  unverändert bis auf „Zur Startseite" im Kopf; `index.html` ist vorläufig eine kurze Startseite mit
  Linkblock. Ein Skript oben auf der Startseite leitet alte Adressen mit Anker (`#suche=…`, `#bezirk-17`)
  auf `details.html` mit demselben Anker weiter.
- Unterseiten zeigen „Zur Startseite", der Fuß verweist für Quellen und Lizenzen auf `details.html`;
  `karte.html` führt zurück auf `details.html`. `publish` setzt die Nachbarstädte in beide Seiten und
  prüft das Budget je Datei.

## 0.38.0 (2026-11-27), Vorgänge

- **Unterseite `vorgaenge.html`** (Vorhaben 14, Stufe 3, `docs/decisions.md`, Punkt 91): Antworten auf
  Anfragen je Gremium und Fraktion (mit Mindestzahl und Poisson-Intervall, nicht sortierbar), Anfragen ohne
  Antwort im Datensatz als Kandidaten und die Vorgänge; gemessen nur in der Hauptperiode, sonst explorativ.
- **Dialog-Haken**: der Dokumentdialog der Hauptseite lädt Zeilen je Dokument erst beim Öffnen nach (heute
  die Vorgänge, später ähnliche Dokumente und Beschlusslage), `dokumente.json` wächst nicht.
- Neue Downloads `vorgang_kanten`, `dokumente_vorgang` (CSV nur Dokumente mit Vorgang), `antwortzeiten`;
  `verweise` bleibt lokal.

## 0.37.0 (2026-11-27), Zeit

- **Unterseite `zeit.html`** (Vorhaben 17, Stufe 3, `docs/decisions.md`, Punkt 90): der Rhythmus der
  Ratsarbeit über die Wahljahre und Haushaltsmonate, die drei vorab festgelegten Hypothesen mit Ergebnis,
  Holm und Festlegung, das Bundesvokabular mit Prüfsatz (94 von 100) und Ereignisspuren (explorativ). In
  der laufenden Periode listet die Seite die Feeds je Wahlbezirk mit ihrem Datenstand.
- Neue Downloads `zeit_monate`, `haushaltsmonate`, `dokumente_bundesvokabular` (CSV nur mit Treffern) und,
  in der Hauptperiode, `zeit_hypothesen`. Neue Einstellung `feeds.timer` (Anzeige, nicht im
  Fingerprint).

## 0.36.0 (2026-11-27), Kopf und Kennungen als Download

- **Downloads von 11 und 12** (Stufe 3, `docs/decisions.md`, Punkt 89): `dokumente_kopf` (Amt, Dezernat
  als Amtsbezeichnung, Beratungsfolge, Sitzung, Beschlussvorschlag; nur Parquet, ohne Namen) und
  `kennungen` (Bebauungspläne, Beträge, Termine, Verwaltungseinheiten; CSV nur für Bauleitplanung und
  Beträge), je mit Spaltendoku und dem Prüfsatz aus der Validierung, nur in gemessenen Datensätzen mit
  Rohtext (auf Pages die Hauptperiode). Die Hauptseite wächst um 6,9 KB.

## 0.35.0 (2026-11-27), Akteure

- **Die erste Unterseite `akteure.html`** (Vorhaben 15, Stufe 3, `docs/decisions.md`, Punkt 88): welche
  Funktion ein Ratsdokument hat (Kontrolle, Information, Initiative, Erklärung oder Appell, Vollzug), welche
  Instrumente die Fraktionen nutzen (explorativ, ohne Rangfolge), wer mit wem gemeinsame Anträge stellt,
  die Konkordanz über die Grenze der Ratsmehrheit und die Liste der Erklärungen und Appelle. Der Prüfsatz
  kommt aus der Validierung; die Hauptseite verlinkt die Seite im Abschnitt „weitere".
- Die Klasse `symbol` heißt in Daten und Seite jetzt `erklaerung` („Erklärung oder Appell"), die Definition
  ist unverändert. Neue Downloads `dokumente_funktion` und `dokumente_antragsteller`.

## 0.34.0 (2026-11-27), Prüfsatz mit Modellen

- **Prüfsatz mit dem Modell je Rolle** (Vorarbeit V3, `docs/decisions.md`, Punkt 87): `georep validate
  merge --model-a … --model-b … --model-adjudicator …`; `guete.json` und README nennen alle drei, und
  `georep validate restate` schreibt den Satz in die bisherigen Ordner, ohne dass sich ein Label ändert.
  Volle Einigkeit ohne Streuung genügt ab 16 Einheiten, wo α nicht definiert ist.
- **Fehlende Güteangaben**: `12-kennungen-2-f4` und `16-ortsbezug-f4` aus vorhandenen Labels
  (`validate import`), die Prüfstichprobe der Vorgänge `14-vorgaenge-3-f4`: 50 von 50 Kanten richtig,
  die erste Messung mit Kodierer B auf einem anderen Modell. Keine Zahl der Seite ändert sich.

## 0.33.0 (2026-11-27), Abschnitte aus fremden Beiträgen

- **Unterseiten mit Gästen** (Vorarbeit V1 der Phase „Zeigen", `docs/decisions.md`, Punkt 86): ein Beitrag
  hängt über `Contribution.sections` einen Abschnitt an die Unterseite eines anderen; die Seite kennt
  ihre Gäste (`guests`) und deren Anker (`<section id="<name>">`), fehlt die Zielseite in einem Profil,
  entfällt der Abschnitt mit einer Zeile im Log. Noch nutzt ihn kein Beitrag; die Seite ist bytegleich.

## 0.32.1 (2026-11-27), Konsolidierung und technischer Nachzug

- **Dokumente konsolidiert**: `STATUS.md` trägt nur noch Stand und Bekanntes (157 statt 1 133 Zeilen),
  `docs/todo.md` nur noch Offenes, jede Zahl steht an einer Stelle (Pakete in `docs/technik.md` § 3,
  Schritte in `docs/architecture.md`, Tests und Seitengrößen in `STATUS.md`); Pläne und Messdokumente
  sind auf dem Stand, abgeschlossene als historisch markiert. Neu: der Plan der nächsten Phase
  `docs/plan-zeigen-2026-11.md`; Punkte 84 und 85 halten die verworfenen Vorhaben 13 und 23 fest.
- **Technik**: der wöchentliche Qualitätslauf sammelt wieder (`nox -s alone`, rot seit 2026-11-16);
  CI und Pages haben Zeitgrenzen; A/B-Bau und Worktree-Anlage liegen unter `scripts/`. Keine Zahl der
  Seite ändert sich.

## 0.32.0 (2026-11-26), Kurzfassungen, gebaut und ausgeschaltet

- **Kurzfassungen** (Vorhaben 20, `docs/decisions.md`, Punkt 83): der Schritt `summaries` schreibt mit
  einem lokalen Modell zwei, drei Sätze je Dokument, nur unter `cache_root/<profil>/summaries/` und nie
  auf die Seite; die Eingabe nennt Absender und Beratungsfolge, eine deterministische Treueprüfung
  zählt unbelegte Angaben und Personennamen; `georep summary <drucksache|id>` zeigt eine Kurzfassung
  lokal.
- **Ausgeschaltet**: an 50 frischen Dokumenten fanden zwei KI-Kodierer mit Schlichtung bei gemma4 4,
  bei qwen3.6:27b 5 Kurzfassungen mit einer unbelegten Angabe, vorab festgelegt waren höchstens 2. Es
  gibt keinen Stapellauf; der Schritt ist in allen Profilen aus und lässt sich für eine spätere Messung
  mit `GEOREP_SUMMARIES__ENABLED=true` einschalten. Keine Zahl der Seite ändert sich.

## 0.31.1 (2026-11-26), Zahlentest von Vorhaben 22

- Der Zahlentest von Vorhaben 22 prüft die vorab festgelegten Urteile genau und die Zahlen von H1 und H3
  mit Toleranz: sie hängen am Ausschussklassifikator, der nur bis auf die Toleranz seines Solvers
  bestimmt ist und auf dem CI-Rechner ein Dokument anders zuordnet (CI war seit 0.29.0 rot). Die Urteile
  bleiben auf allen Ständen gleich. Keine Zahl der Seite ändert sich.

## 0.31.0 (2026-11-26), Kennungen und Beträge

- **Kennungen im Text** (Vorhaben 12, `docs/decisions.md`, Punkt 82): der Schritt `identifiers` findet
  Bebauungspläne, Beträge, Termine und Verwaltungseinheiten als Spannen auf dem Rohtext, mit ihrem
  Abschnitt aus 0.30.0 (`processed/kennungen.parquet`; Präzision und Recall je Art an zwei frischen
  Stichproben geprüft, von zwei KI-Kodierern desselben Modells). Haushaltsstellen, Rechtsgrundlagen, die
  Rolle eines Betrags und die Funktion einer Frist sind verworfen.
- Ohne Rohtext (auf Pages alle Profile außer der Hauptperiode) bleibt die Tabelle leer. Keine Zahl der
  Seite ändert sich.

## 0.30.0 (2026-11-26), Struktur der Dokumente

- **Abschnitte und Kopf je Dokument** (Vorhaben 11, `docs/decisions.md`, Punkt 81): der frühe Schritt
  `sections` schreibt die Abschnitte (Beschlussvorschlag, Begründung, Rumpf …) als Positionsspannen auf dem
  Rohtext und je Korpus-ID den Dokumentkopf mit Amt, Dezernat, Beratungsfolge und Sitzung
  (`processed/dokumente_abschnitte.parquet`, `processed/dokumente_kopf.parquet`). Die Regel ist der
  validierte Entwurf unverändert (Beschlussvorschlag 188 von 200 richtig, Kopffelder 0,95 bis 1,0, geprüft
  von zwei KI-Kodierern desselben Modells).
- **Spannen**: `value` ist der Text an der Stelle, wörtlich, oder leer bei einer Positionsspanne;
  `check_spans(…, texts=…, positions=…)` prüft das. Neue Bausteine `split_lines`, `section_of`, `read_span`.
- **Eine Zahl der Seite ändert sich**: sechs Ausschüsse (KUA, JHA, SCHUA, AGS, HFA, AWM) tragen jetzt
  ihren Namen aus dem Kopf der Vorlagen (Frage 15); die Zahl der Kürzel ohne gesicherten Namen sinkt in der
  Hauptperiode von 11 auf 5, in den Perioden von 9 auf 3, und der Satz zur Gremientabelle nennt die neue
  Quelle und den Stand 24.11.2026. Sonst ändert sich nichts auf der Seite.

## 0.29.0 (2026-11-26), Bedarf und Aufmerksamkeit

- **Bedarf je Wahlbezirk** (Vorhaben 22, `docs/decisions.md`, Punkt 80): `need` verbindet Unfälle,
  Zensus, Schulen und Sozialindex aus offenen Quellen (dl-de/by-2-0) über `crosswalk.point_shares` mit den
  Wahlbezirken und rechnet die drei vorab festgelegten Hypothesen mit dem Kern aus 0.27.0: H1 (Unfälle
  ziehen Verkehrsdokumente nach sich) bestätigt, aber nur zwischen den Stadtbezirken; H2 und H3 nicht.
  Die Auszüge für Düsseldorf und Mönchengladbach kommen als Pakete unter `snapshots/*-bedarf/`.
- **Abruf nur mit Schalter**: `GEOREP_CONTEXT__NEED__FETCH=true georep fetch need_data` lädt die Archive
  (rund 105 MB); ein bloßes `georep fetch` nimmt sie nicht mit. Nach dem Update einmal `georep bootstrap`
  je Profil. Die Seite zeigt noch nichts davon (Stufe 3); keine Zahl der Seite ändert sich.

## 0.28.0 (2026-11-26), Beschlusslage

- **Beschlusslage je Drucksache** (Vorhaben 26, `docs/decisions.md`, Punkt 79): `council_results`
  schreibt den Beratungsverlauf (aus dem Netzlauf, sonst aus dem Paket `snapshots/duesseldorf-beschluesse/`),
  `outcomes` die Klasse der Beschlusslage nach der letzten Entscheidung in der Sache (acht Klassen; ein
  Ergebnis für 94,3 % der Anträge der Hauptperiode; 150 von 150 richtig, geprüft von zwei KI-Kodierern
  desselben Modells) und den Antragserfolg je Fraktion, standardisiert und explorativ. Der beantragte
  Prüfauftrag ist nur eine beschreibende Spalte (Recall 0,73).
- Ein offener Abruf (`raw/<schritt>.progress.json`) gilt nicht als Netzlauf. Paketpfade stehen nicht
  mehr im Settings-Fingerprint (auch der des Anlagenpakets aus 0.25.0).
- Mönchengladbach bleibt ohne Beschlusslage: sein Server trägt 48 andere Ergebniswerte, einige ohne
  eindeutige Klasse. Nach dem Update einmal `georep bootstrap` je Profil. Die Seite zeigt noch nichts
  davon (Stufe 3); keine Zahl der Seite ändert sich.

## 0.27.0 (2026-11-26), Zeit und Neuigkeiten

- **Zyklen und Bundesvokabular** (Vorhaben 17, `docs/decisions.md`, Punkt 78): `cycles` zählt die
  Dokumente je Monat und Wahljahr, `vocabulary` findet bundespolitische Begriffe nach dem Lexikon
  2026-11-23.1 (94 von 100 richtig, geprüft von zwei KI-Kodierern desselben Modells) als Spannen auf dem
  Rohtext, `cycle_tests` rechnet die drei vorab festgelegten Hypothesen über die drei Perioden mit Holm
  (H17.2 bestätigt, H17.1 und H17.3 nicht).
- **Feeds**: je Wahlbezirk der laufenden Periode ein Atom-Feed unter `2025/feeds/` (nur Begriffe, die
  auch die Seite zeigt; noch ohne Link auf der Seite).
- **`analysis/hypotheses.py`**: der gemeinsame Kern für vorab festgelegte Hypothesen (Holm nach der
  Schrittregel, vorab festgelegte Familiengröße `m`, Schwelle `strict`).
- **Reihenfolge der Profile**: der Vergleich rechnet jetzt nach der laufenden Periode
  (`duesseldorf-2014`, `duesseldorf-2025`, dann `duesseldorf-vergleich`), auf Pages wie lokal; fehlt
  eine Periode, bricht `cycle_tests` mit dem Pfad ab. Keine Zahl der Seite ändert sich.

## 0.26.0 (2026-11-24), Einbettungen und Suche

- **Ähnliche Dokumente** (Vorhaben 18, `docs/decisions.md`, Punkt 77): der Schritt `embeddings` bettet
  die Rohtexte in Stücken über ollama ein (nur mit `georep run --models`, nur lokal), `neighbors`
  schreibt je Dokument die zehn ähnlichsten (`processed/aehnliche_dokumente.parquet`; Präzision@5 0,83,
  geprüft von zwei KI-Kodierern desselben Modells). Ohne Vektoren, etwa auf Pages, kommt die Tabelle
  der Hauptperiode aus dem Paket `snapshots/duesseldorf-aehnlich/`; Vektoren kommen nie ins Repo.
- **`georep search "<frage>"`** mit `--method embedding|hybrid|bm25` (Vorgabe `embedding`, nDCG@10
  0,883 gegen 0,709 für BM25): nur lokal; ohne ollama, ohne Vektoren oder bei belegter GPU-Sperre
  (`ml.gpu_lock` in `settings.local.toml`) sucht es mit BM25 und sagt das.
- **Nach dem Update einmal `georep bootstrap` je Profil** (legt das Nachbarpaket ab; ohne es schreibt
  `neighbors` in der Hauptperiode still eine leere Tabelle). Die Seite zeigt noch nichts davon
  (Stufe 3); keine Zahl der Seite ändert sich.

## 0.25.0 (2026-11-24), Vorgänge

- **Vorgänge** (Vorhaben 14, `docs/decisions.md`, Punkt 76): `references` findet Verweise zwischen
  Drucksachen (als Spannen auf dem Rohtext, wo er da ist), `procedures` verbindet sie nur über starke
  Kanten (Titel, Anlage, Nachtrag, Sammelbericht; 104 von 106 richtig) zu Vorgängen und erkennt
  Antworten auf Anfragen an ihren Anlagen. Die Anlagennamen kommen als Paket unter `snapshots/`; Namen
  von Personen hinter einer Anrede sind dort maskiert.
- **Stamp**: zwei Eingaben mit demselben Dateinamen (Pakete zweier Perioden, die Ergebnisse beider
  Perioden in `compare`) bekommen ihren Pfad als Schlüssel; bisher blieb eine Änderung an einer der
  beiden unbemerkt.
- **Nach dem Update einmal `georep bootstrap` je Profil**: es legt `raw/anlagen.parquet` an, ohne
  die `run` bei `references` abbricht. `--force` ist nicht nötig und legte auch die Stores neu an; nur
  wer den Branch von 14 vor der Maske gerechnet hat, löscht `raw/anlagen.parquet` vorher. Die Seite
  zeigt noch nichts davon (Stufe 3); keine Zahl der Seite ändert sich.

## 0.24.0 (2026-11-24), Dokumentfunktion und Antragsteller

- **Erster Beitrag eines Vorhabens** (Vorhaben 15, `docs/decisions.md`, Punkt 75): die Schritte
  `functions` und `cosponsors` schreiben je Korpus-ID die Funktion eines Dokuments (Initiative,
  Kontrolle, Vollzug, Symbol, …; Variante B, an zwei KI-Kodierern geprüft, κ 0,905) und seine
  Antragsteller mit Fraktionen und Lager (`processed/dokumente_funktion.parquet`,
  `processed/dokumente_antragsteller.parquet`). Die Ratsmehrheiten stehen je Wahlperiode des Rates
  als belegter Block im Stadtprofil.
- Noch zeigt die Seite nichts davon (Stufe 3 folgt); keine Zahl der Seite ändert sich. Die neuen
  Einstellungen ändern den Fingerprint: der erste Lauf nach dem Update rechnet die Kette einmal neu.

## 0.23.0 (2026-11-24), Nachzug der Fundamente für die Vorhaben

- **Frühe Beiträge** (`docs/decisions.md`, Punkt 74): `Contribution.early_steps` hängt Schritte eines
  Vorhabens vor `weights` ein, damit eine Gewichtsvariante (16) ihre Eingabe vor dem Kern hat.
- **Netz für Beiträge**: die Fabriken bekommen `(settings, layout, http)`; die Session entsteht erst beim
  ersten Abruf, `georep steps`, `status`, `paths` und `--dry-run` legen weiter kein `http.sqlite` an.
- **Spannen mit Zusatzspalten** hinter den acht von F3; `check_spans` prüft Folge und Typ der acht,
  `sort_spans` sortiert über alle acht, `empty_spans(extra)`.
- **`flatten_with_offsets`**: je Zeichen des geplätteten Texts die Stelle im Rohtext (0 Abweichungen
  über alle vier Stores).
- **Schrittfolge geprüft**: kein Schritt liest eine Ausgabe, die erst ein späterer schreibt; keine
  Ausgabe doppelt. Keine Zahl der Seite ändert sich.

## 0.22.0 (2026-11-23), Rohtext je PDF

- **Rohtextstore** (`docs/decisions.md`, Punkt 73): neben dem kleingeschriebenen Textstore, den die
  Arbeit verlangt, liegt je PDF der Rohtext mit Groß- und Kleinschreibung, Seitenwechseln und Kopf
  (Schritt `raw_texts`, `text/rohtexte.parquet` im Cache des Profils). Aus ihm ergibt `flatten` für jedes
  Dokument genau den Text des Textstores; die Vorhaben der Vorverarbeitung lesen Abschnitte, Kennungen
  und Orte daraus.
- **Paket** `snapshots/duesseldorf-rohtexte/` (14,2 MB) für die Hauptperiode; `georep bootstrap` legt es
  über einen fehlenden oder halben Store, `georep pack --raw-texts` schreibt es neu. Die anderen Perioden
  rechnen ihren Rohtext lokal aus den PDFs (Frage 18 an Konrad: die Grenze von 180 MiB).
- `georep run report` läuft auch ohne Rohtextstore; der Store ist eine optionale Eingabe, die Seite
  nennt den Extraktor im Methodenteil und, wo der Rohtext vollständig ist, auch ihn. Keine Zahl der Seite
  ändert sich.

## 0.21.0 (2026-11-23), Modellnaht für lokale Modelle

- **`georep.ml`** (`docs/decisions.md`, Punkt 72; Abschnitt „Modelle" in `docs/architecture.md`):
  Einbetter und Generator über ollama per HTTP, nur an `localhost` ohne ausdrückliche Freigabe
  (`ml.allow_remote`), mit einem Cache in SQLite je Modell, der Antworten, abgeschnittene Antworten,
  Abweisungen und Fehlschläge festhält. Ein Stapellauf rechnet nur, was fehlt, hält nach zehn neuen
  Fehlschlägen in Folge an und speichert, was er hat.
- Modellschritte laufen nur mit **`georep run --models`**; ohne den Schalter heißen sie „Modelle aus"
  und der Lauf endet wie bisher. `--limit` rechnet in Blöcken, `--retry-rejected` fragt abgewiesene
  Eingaben erneut, `georep ml status` zeigt Modelle und Caches, `georep ml bench` misst den Durchsatz.
- Die Einstellungen unter `[ml]` stehen außerhalb des Fingerprints; ein Modellschritt erkennt Modell,
  Digest, Prompt und Optionen an seinem Stamp. Noch nutzt kein Schritt ein Modell: keine Zahl der
  Seite ändert sich, und kein Lauf gegen einen echten Server ist Teil dieser Version.

## 0.20.0 (2026-11-23), Validierung: Herkunft, Mengen, vier Vorhaben im neuen Format

- Eine Schlichtungszeile kann ihre **Herkunft** nennen (`herkunft`), etwa einen Entscheid des
  Auswerters nach den Regeln des Schlichters; README und `guete.json` zählen sie getrennt.
- Fragen mit Mehrfachauswahl vergleichen ihre Antworten mit `unordered = true` als Menge.
- Eine Schlichtung für eine Einheit, bei der die Kodierer nach F4 einig sind, wird übergangen und
  gezählt, statt `merge` abzubrechen.
- Die Labels der Vorhaben 12, 15 und 17 liegen im Format von F4 neben den alten
  (`validierung/*-f4/`) und rechnen die Zahlen ihrer Messdokumente nach. Keine Zahl der Seite ändert
  sich.

## 0.19.0 (2026-11-23), Validierung mit zwei KI-Kodierern

- **`georep validate`** (`docs/decisions.md`, Punkt 71; Handbuch `docs/validierung.md`): `sample` zieht
  eine geschichtete Stichprobe ohne Zufallsgenerator, `tasks` schreibt den Kodierauftrag je Kodierer,
  `merge` führt zwei Kodierungen und die Schlichtung zu Labels zusammen, `score` misst ein Verfahren
  gegen die Labels, `import` übernimmt Antworten im vorläufigen Format der Messungen. Die Maße
  (Wilson-Intervall, Cohens κ, Krippendorffs α, F1, nDCG) sind reines Python.
- Ein Codebuch je Vorhaben mit mehreren Fragen, Gewichten je Schicht, Fragen ohne Schlichtung und der
  Einstellung `whitespace = "ignore"` für Freitext; Markierungen zweier Kodierer werden je Einheit
  abgeglichen (gemeinsam, nur bei einem, F1).
- Die Labels der Vorhaben 11 und 14 liegen im neuen Format neben den alten Dateien
  (`validierung/*-f4/`); die Zahlen der Messdokumente rechnen nach. Keine Zahl der Seite ändert sich.

## 0.18.0 (2026-11-23), OParl-Sitzungen, Beratungen und Personen

- **Drei neue Netzschritte** `meetings`, `consultations` und `persons` (`docs/decisions.md`, Punkt 70;
  Runbook `docs/runbook-sitzungen.md`): Sitzungen mit Tagesordnung und Ergebnis je Punkt, Beratungen,
  die Paper und Tagesordnungspunkt verbinden, ohne die Paper neu abzurufen, und Personen mit ihren
  Mitgliedschaften — ohne Telefon, E-Mail und Anschrift. Sie stehen hinter dem Schalter
  `council.enabled` (Vorgabe aus); ein bloßes `georep fetch` nimmt sie nicht mit.
- **Abrufe sind fortsetzbar und sicher**: jede Seite geht sofort in eine Teildatei, ein Fortschritt
  hält die nächste Seite, die Löschungen und einen Schlüssel der Einstellungen; erst ein vollständiger
  Abruf ersetzt die Ausgabe. Eine Probe mit `--max-pages` ist der Anfang des Abrufs, ein zweiter
  gleichzeitiger Lauf hält an einer Sperre an, und `georep status` zeigt „Abruf unvollständig".
- **`georep fetch --dry-run`** zeigt den Plan der Netzschritte.
- Keine Zahl der Seite ändert sich; der Server füllt das Ergebnis je Tagesordnungspunkt, nie den
  Beschlusstext (Stichprobe vom 2026-11-23).

## 0.17.0 (2026-11-23), Fundament der Vorverarbeitung: Register und Spannen

- **Vorhaben tragen bei, statt den Kern zu ändern** (`docs/decisions.md`, Punkt 69; Plan
  `docs/plan-vorverarbeitung-2026-11.md`): `georep.enrich.CONTRIBUTIONS` nimmt Schritte,
  veröffentlichte Tabellen und Unterseiten eines Vorhabens auf. Die Schritte stehen vor `report`,
  die Tabellen hinter denen des Kerns, jede Unterseite bekommt einen Schritt `page_<name>` und einen
  Eintrag im neuen Abschnitt „Weitere Auswertungen", der ohne Unterseiten fehlt. Noch trägt kein
  Vorhaben etwas bei: jede Seite ist gleich geblieben, geprüft mit einem A/B-Bau aller Seiten (194
  Dateien, keine Abweichung außer den Prüfsummen, die am Erzeugungszeitpunkt hängen).
- **Der Rahmen der Seite liegt in zwei Teilvorlagen** (`templates/frame/style.css.j2` und
  `templates/frame/script.js.j2`), die Hauptseite und Unterseiten gleich einbinden.
- **Ein Schema für Stellen im Text** (`georep.spans`): Spannen mit Dokument, Grenzen, Art, Wert,
  normalisiertem Wert, Abschnitt und Extraktor, mit einer Prüfung, die die erste falsche Zeile
  nennt, und einem Ausschnitt mit Kontext.

## 0.16.0 (2026-11-18), Hauptperiode mit pypdf 7.1.0, Textpaket

- **Die Hauptperiode liest ihre Texte selbst, mit pypdf 7.1.0** (`docs/decisions.md`, Punkt 68):
  nach dem Abruf ihrer 19 092 PDFs am 2026-11-17/18 kommen die Texte der Hauptseite nicht mehr aus
  der Arbeit, sondern aus dem Paket `snapshots/duesseldorf-texte/` (19 091 Texte aus pypdf 7.1.0,
  einer bleibt der der Arbeit, weil sein PDF mit AES verschlüsselt ist). Treffer 29 010 → 29 330,
  Dokumente mit Treffer 10 739 → 10 799, Tabelle 5 p = 0,234 (ohne 1 und 10: 0,036), Spearman
  zwischen den Perioden 0,8230. Kein Urteil der Seite kippt, und jeder Datensatz ist jetzt mit
  demselben Extraktor gelesen. Die Zahlen der Arbeit reproduziert weiter der Tag `bartzsch-exakt`.
- **Die Seite nennt die ausgeschlossenen Wahlbezirke nur noch „die beiden höchsten
  Trefferquoten", wenn sie es sind**, sonst ihre Plätze: auf der Seite der Periode 2014 bis 2020
  stehen 1 und 10 auf Platz 2 und 9, und seit Punkt 68 steht 10 auch in der Hauptperiode auf Platz 3.
- **`georep pack --texts`** packt nur den Textstore eines Laufs, **`[bootstrap].texts`** legt ein
  solches Paket über die Texte der Referenz, wenn es genau ihre Dateien trägt.
- **Eine exakte Anpassung erkennt `fit_ols` an R² = 1**, nicht mehr an einer Reststreuung von genau
  null: die hing am BLAS-Kern, und CI wurde auf einem anderen Prozessor rot.

## 0.15.0 (2026-11-16), pypdf 7.1.0 als Extraktor, Abhaengigkeitsrunde

- **Abhängigkeiten gehoben, keine Zahl bewegt sich** (Runde vom 2026-11-15, `docs/decisions.md`,
  Punkt 66): polars 2.1.0, numpy 2.5.4, pydantic 2.14.3, pydantic-settings 2.16.3, pyshp 3.1.8,
  loguru 0.8.0, dazu pytest 9.2.0, hypothesis, pytest-gremlins 1.14.1, syrupy 7.0.1, mypy, ruff,
  nox und 33 transitive Pakete. Geprüft mit einem A/B-Bau aller Seiten aus den Datenpaketen gegen
  den alten Stand: alle Tabellen gleich, alle CSV, JSON und GeoJSON bytegleich. Sichtbar ist allein,
  dass sieben Parquet-Dateien der Download-Tabellen etwas kleiner sind.
- **Zwei Sicherheitsmeldungen geschlossen**: tornado 6.6.1 (Open Redirect) und soupsieve 4.1.1
  (drei Denial-of-Service-Einträge); `uv audit` meldet für das Lock keinen Treffer mehr. Beide
  kamen nur über Entwicklungs- und Notebook-Werkzeuge ins Lock, nicht über die Kette.
- **pypdf 7.1.0 ist der Extraktor** (`docs/decisions.md`, Punkte 66 und 67): die neue Version
  lässt Leerzeichen mitten im Wort weg („ver putzt" wird „verputzt") und findet darum rund ein
  Prozent mehr Treffer. Die drei Datensätze mit eigenen PDFs sind neu extrahiert und neu gepackt:
  Mönchengladbach 1 700 Treffer statt 1 682 (490 statt 489 Dokumente mit Treffer), die laufende
  Periode 5 453 statt 5 448, die Wahlperiode 2014 bis 2020 36 788 statt 36 324 (13 085 statt 12 977
  Dokumente). Kein Urteil der Seite kippt: die Regression der alten Periode steht bei p = 0,136
  (ohne 1 und 10: 0,083), der Spearman der Trefferquoten zwischen den Perioden bei 0,8127.
  **Die Hauptperiode rechnet weiter mit den Texten der Arbeit**, bis ihre PDFs abgerufen sind; die
  Abschnitte, die Perioden oder Städte nebeneinanderstellen, vergleichen bis dahin Datensätze aus
  zwei Extraktoren.
- **Eine exakte Anpassung ist kein Regressionsergebnis**: `fit_ols` meldet sie als fehlendes
  Ergebnis, statt in einer Division durch null zu enden (Gegenbeispiel von hypothesis).
- **`district_weight` weist eine Zahl jenseits des float-Bereichs ab**, statt in einem
  OverflowError zu enden (Gegenbeispiel von crosshair 0.0.113).

## 0.14.0 (2026-10-15), Flaechen der Wahl, Beratungsfolge, Urheber, vier Sichten

- **Mönchengladbachs Stimmbezirksflächen sind die des Wahltags** (`docs/decisions.md`, Punkt 65):
  statt des Datensatzes „Wahlen" vom 08.06.2022, in dem nur 175 der 179 Urnen-Stimmbezirke der
  Kommunalwahl 2025 vorkamen, nennt das Profil jetzt den Layer „Kommunalwahl 2025 Stimmbezirke" des
  Geoportals — **alle 179**, 170,47 km² Stadtfläche, dl-de/zero-2.0. Diese Flächen gibt es nicht als
  Datei, nur über die ArcGIS-Operation `identify`; darum **eine dritte Quellform `esri-identify`**
  neben `geojson` und `shapefile-zip`. Esri-JSON kennt kein Feld für „Loch" (das Vorzeichen der
  Ringfläche sagt es), und die Umwandlung nach GeoJSON ist an der Fläche geprüft, die sie erhalten
  muss: Mönchengladbach hat in derselben Ecke ein Loch von 1 641 m² (`11003`) und eine zweite
  Fläche von 1 639 m² (`11001`).
  `fetch_districts_file` holt dafür eine URL mit Query-String und erkennt die Fehlerform eines
  ArcGIS-Dienstes (ein `error`-Objekt mit HTTP 200). Die Settings prüfen jetzt auch, welche
  Schlüssel zu welcher Quellform gehören (`member` und `dbf_encoding` nur am Zip). Seit dem
  2026-10-15 ist es auch **gerechnet und gepackt**: `reference/moenchengladbach/` trägt die
  Antwort des Dienstes statt des Zips, und die Stadtseite rechnet mit 179 Flächen. Die
  Übereinstimmung mit dem amtlichen Straßenverzeichnis steigt damit von 86,2 % auf **88,8 %** je
  Wahlbezirk (66,5 % → 70,8 % je Stimmbezirk, gezählt über 2 667 Zuordnungen von Stimmbezirk und
  Straßenname, nicht über Namen) — und bleibt unter den 90 %, die das Runbook als
  Grenze nennt: das Alter der Flächen war nicht der ganze Grund, der Rest liegt daran, dass das
  Verzeichnis über Adressen und OpenStreetMap über Straßenzüge zuordnet. Die Stadt hat damit
  1 682 Treffer statt 1 704; die 489 Dokumente mit mindestens einem Treffer bleiben.
- **Die Spalte „davon allein" der Parteitabelle heißt, was sie ist**: eine Trefferzahl, und sie
  steht hinter „Treffer" statt neben „Dokumente" — auf der Mönchengladbacher Seite war „Dokumente
  107 / davon allein 168" zu lesen. Der Satz zur Deckung nennt außerdem nur noch die Klassen, die
  es in der Stadt gibt (Punkt 39: was eine Stadt nicht hat, fehlt).
- **Im Titel zählt nur, was hinter dem letzten „hier:" steht** (`docs/decisions.md`, Punkt 63):
  Mönchengladbachs Titel stapeln Bezüge („… Fraktionsantrag DIE LINKE; hier: Antrag der
  Ratsfraktionen von SPD, Bündnis 90/Die Grünen und FDP"), und drei Dokumente bekamen so die Partei
  des zitierten Antrags. `[originators].title_split_markers` nennt den Marker, der letzte gewinnt,
  und gefragt wird nur bei einer Dokumentart aus `fraction_types`. Von den 581 Fraktionsanträgen
  nennen damit 239 statt 242 eine Partei.
- **Das Muster der Gruppe „Die FRAKTION" bekommt Wortgrenzen** (Punkt 64): `die fraktion` traf auch
  „die Fraktionsvorsitzende" und machte einen Antrag der Zentrumspartei zu einem der Gruppe.
- **Der eigene Briefkopf eines Dokuments gilt vor seiner Dokumentart** (`docs/decisions.md`,
  Punkt 62): 47 Fraktionsanträge der Wahlperiode 2014 bis 2020 liegen im Ratsinformationssystem
  unter `Verwaltungsvorlage` und tragen trotzdem den Fraktionsbriefkopf der alten Vorlagenform.
  `[originators]` hat dafür die neue Liste `letterhead_markers`, die vor allen
  Dokumentart-Listen gefragt wird; die vorhandenen `text_markers` bleiben hinter dem Titel, denn
  „antrag der cdu-fraktion" steht genauso in einer Vorlage, die den Antrag nur zitiert. Gemessen
  und als Test eingefroren: die Formularzeile trifft keines der 161 Zitate. Wirkung auf jene
  Periode: Verwaltung 10 622 → 10 575, Fraktion 8 768 → 8 815.
- **Die Spalte „ohne Ausreißer" von Tabelle 5 heißt jetzt „explorativ"** (`docs/decisions.md`,
  Punkt 61): sie bleibt, aber der Spaltenkopf sagt es, und unter der Tabelle steht, warum — sie ist
  **nach** dem Ansehen der Daten entstanden, und dieselbe Spalte liegt in der Wahlperiode 2014 bis
  2020 bei p = 0,082, hier bei p = 0,037 — zwei nah beieinander liegende Schätzungen, von denen eine
  darunter und eine knapp über der 5-%-Grenze liegt; die Steigung schwankt dabei um den Faktor 2,6.
  Alle Zahlen und auch das Urteil kommen aus dem Modell. Ohne das Vergleichsprofil steht nur der
  erste Satz, ohne zweite Spalte (Mönchengladbach) keiner. Im Abschnitt „Zwei Wahlperioden" steht
  ein Satz je Periode mit r und p beider Spalten, und „Methode und Grenzen" sagt in einem eigenen
  Absatz, warum ein nachträglich gewähltes Modell keinen Nachweis liefert.
- **Die Urheber der Wahlperiode 2014 bis 2020** (`docs/decisions.md`, Punkt 60): „Urheber
  unbekannt" fällt dort von **12 418 (55,9 %)** auf **2 356 (10,6 %)**. Zwei Dokumentarten jener
  Periode stehen neu im Profil (`Verwaltungsvorlage`, 8 337 Dokumente, und die dritte Schreibweise
  der Eingabe nach § 24 GO NRW), und ein dritter Textmarker liest den **Vorlagenkopf** der älteren
  Form, der den Urheber zwischen der Formularzeile und dem Gremium nennt („rsd vorlage x öffentlich
  nicht öffentlich  cdu-fraktion  der bezirksvertretung 8 …"). Verwaltung 2 285 → 10 622, Fraktion
  7 008 → 8 768. Die Hauptperiode und die laufende Periode sind davon **byteidentisch unberührt**
  (gemessen und als Test eingefroren): ihr Text beginnt hinter „betrifft", die Formularzeile liegt
  davor. Neue Schreibweisen der Parteien brauchte es nicht — 5 168 der 5 454 Briefköpfe mit
  Fraktion nennen eine Partei, die die vorhandenen Muster kennen, die übrigen 286 sind
  interfraktionelle Anträge.
- **Mönchengladbach zeigt Urheber und Parteien** (`docs/decisions.md`, Punkt 59): die Stadtseite
  hat den Abschnitt „Urheber und Parteien" mit sechs Parteikarten und dem Abgleich gegen den
  Stimmenanteil. Hier nennt die **Dokumentart** die Klasse und nicht den Urheber, darum kennt
  `[originators]` zwei neue Listen: `fraction_types` („3 - Fraktionsantrag", 581 Dokumente) und
  `person_types` („6.1 - Mitgliederantrag", 36). Alle 16 Dokumentarten der Periode sind damit
  zugeordnet, „Urheber unbekannt" ist **0,0 %** (Verwaltung 2 278, Fraktion 581, Person 36), und
  239 der 581 Fraktionsanträge (41,1 %) nennen ihre Partei im Titel oder im Briefkopf. In keiner
  der 33 Wahlbezirke erklärt der Dokumentanteil einer Partei ihren Stimmenanteil (r von −0,199 bis
  +0,151, p von 0,27 bis 0,95).
- Der Satz, der im Abschnitt „Urheber und Parteien" die Quellen nennt, **zählt** sie jetzt
  („2 656 aus der Dokumentart, 142 aus dem Titel und 97 aus dem Textkopf") statt drei Düsseldorfer
  Beispiele zu zitieren; mit einer zweiten Stadt waren die Beispiele falsch.
- **Die Beratungsfolge ist die zweite Quelle des Gremiums** (`docs/decisions.md`, Punkt 58): neben
  der Drucksachennummer entscheidet jetzt, wo die nichts sagt, die Liste der Gremien, die ein
  Dokument beraten haben (OParl `consultation`). Sie entscheidet nur, wenn sie **genau eine**
  **Organisation** nennt; nennt sie mehrere, bleibt das Dokument sichtbar „unbekannt", denn die
  Reihenfolge der Beratung steht nicht in den Daten und die beste von fünf Auswahlregeln trifft nur
  59,9 % (gemessen 2026-10-14). „Gremium unbekannt" fällt damit in der Wahlperiode 2014 bis 2020 von
  7 365 (33,2 %) auf **1 655 (7,4 %)**, in der laufenden Periode von 55 auf **0** und in
  Mönchengladbach von 2 895 (100 %) auf **1 275 (44,0 %)**; in der Hauptperiode bleibt es 0, und
  die Folge bestätigt dort 16 902 Zuordnungen und widerspricht 145. Der Abschnitt „Gremien" nennt
  die Anteile beider Quellen in einem Satz.
- **Zwei Ausschüsse mehr im Düsseldorfer Profil**: `POA` (Personal- und Organisationsausschuss, 51
  Nummern der Periode 2014 bis 2020) und `ACI` (Ausschuss für Chancengerechtigkeit und Integration,
  55 der laufenden). Beide Namen sind aus den Dokumenten belegt; ihre Nummern waren bis dahin
  „unbekannt", und ihre Organisationen durften darum nicht in der Abbildung stehen.
- **`georep learn-bodies`** lernt die Abbildung Organisation → Gremiumskürzel aus den Daten: aus
  den Dokumenten, deren Beratungsfolge genau eine Organisation nennt und deren Nummer ein Kürzel
  trägt. Der Befehl druckt den Katalog je Organisation (mit Namen und Klassifikation aus
  `raw/organizations.json`, wo sie vorliegt), den fertigen TOML-Block für das Profil und die
  Gegenprobe mit der Tabelle, die das Profil heute trägt; geschrieben wird nichts. Für Düsseldorf
  sind es 35 Organisationen mit einer Reinheit von 99,1 %, und die Rechnung auf den beiden anderen
  Perioden widerspricht in keiner gemeinsamen Zeile.
- **`georep pack --consultations ZIEL`** schreibt ein kleines Paket mit nur der Beratungsfolge je
  Dokument. Die Hauptperiode Düsseldorfs braucht es, weil ihr Korpus aus dem Altformat der Arbeit
  kommt und die Folge nicht trägt: `snapshots/duesseldorf-beratungsfolge/` (90 455 Bytes aus dem
  Vollabruf vom 2026-10-14) steht im Repo, das Profil nennt es, und `bootstrap` kopiert es.
- **Mönchengladbach hat Gremien**: 27 Organisationen mit Namen und Kürzel aus einem Abruf von
  `organizations` (2026-10-14), vier Bezirksvertretungen mit ihrem Himmelsrichtungsnamen statt
  einer Nummer (`[bodies.district_body_names]`), 18 Ausschüsse, vier Beiräte. Der
  Organisationskatalog liegt neu im Paket der Stadt. Der Ausschuss-Klassifikator bleibt aus, und das
  Themenmodell sät dort **keine** Themen je Ausschuss (`topics.seed = "none"`): beides, weil nur 650
  der 2 895 Dokumente Text tragen und der Server entscheidet, welche.
- `papers_gremien.parquet` trägt drei Spalten mehr (`quelle`, `folge_gremium`, `folge_anzahl`,
  Schema-Version 2); der Schritt `bodies` nennt in seiner Zeile, wie viele Zuordnungen die
  Beratungsfolge ergänzt, bestätigt, widerspricht oder mehrdeutig lässt. Die Zeile „ohne
  Drucksachennummer" der Gremientabelle heißt jetzt „ohne erkanntes Gremium".
- Der erste Lauf nach dieser Änderung rechnet alles neu (die neuen Settings-Schlüssel zählen zum
  Fingerprint), und die Seite braucht ein `georep run report --force`, weil nur die Vorlagen und
  `[report]` im Stamp des Schritts stehen, nicht der Python-Code.

## 0.13.0 (2026-10-14), Absicherung, Umzug und die Daten der Netzlaeufe

- Konrads vier Netzläufe vom 2026-10-13 sind gelaufen und liegen als Pakete im Repo: die Periode 2014 bis
  2020 (`snapshots/2014-2020/`), die laufende Periode seit September 2025 (`snapshots/2025/`) und
  Mönchengladbach (`reference/moenchengladbach/`); GitHub Pages baut damit die Hauptseite mit „Zwei
  Wahlperioden" und „Laufende Wahlperiode", die Unterseiten `2014-2020/`, `2025/` und `moenchengladbach/`
  sowie den Städtevergleich `vergleich.html` ohne Netz. Dazu die Absicherung (Mutationstests, crosshair,
  Stamps über Vorlagen und Anzeige, Reihenfolgeunabhängigkeit, wöchentlicher Qualitätslauf), der Umzug
  Düsseldorfs unter seinen Slug, das Overpass-Timeout als Setting mit Wiederholung, `georep pack` und
  `georep publish --strict-budget`. Einzelheiten in den Absätzen darunter.

- **`.gitattributes` hält die Bytes der Datenpakete fest** (`-text` für `reference/`, `snapshots/`
  und `context/`, Review-Befund 15): ohne die Zeilen entscheidet eine Heuristik je Datei und je
  Rechner, ob ein Checkout LF zu CRLF macht, und jede Prüfsumme einer CSV oder eines GeoJSON im
  README wäre dann falsch. Die READMEs selbst bleiben gewöhnlicher Text.
- **Eine zu große Seite macht den Pages-Lauf rot** (`georep publish --strict-budget`, in
  `pages.yml` gesetzt; Review-Befund 3): `report` und `publish` nannten eine Überschreitung des
  Budgets in ihrer Zeile, aber der Exit-Code blieb 0, und niemand liest eine Zeile in einem grünen
  Lauf. Von Hand bleibt es bei der Zeile. Dazu rechnet `tests/golden/test_published_page.py`
  (`slow`, 33 s) **die Seite, die wirklich veröffentlicht wird**: volle Referenz,
  `snapshots/2014-2020`, Profil `duesseldorf-vergleich`, beide Periodenabschnitte, 932 306 von
  1 000 000 Byte im veröffentlichten Ordner. Nachgemessen ist dabei, was die beiden Abschnitte
  wirklich kosten: „Zwei Wahlperioden" 45 417 Byte (geschätzt waren 35 KB) und „Laufende
  Wahlperiode" 374 (`docs/seitengroesse-2026-10.md`, § 4; Review-Befund 12). Vorher stand das Budget in vier Tests, und keiner baute diese Kombination.
- **`pages.yml` fragt die Frische je Profil ab** (Review-Befund 5): der abschließende
  `georep status` lief mit dem Standardprofil und meldete nach dem Lauf des Vergleichsprofils
  jeden Schritt als „offen: Settings geändert" — der Fingerprint ist global. Jetzt eine Zeile je
  Profil.
- **`georep pack ZIEL` macht aus einem gelaufenen Profil ein Datenpaket** (Review-Befund 6, die
  Gegenrichtung von `bootstrap`): es schreibt genau die Dateien, die `bootstrap` später sucht —
  `external/`, `raw/papers.jsonl`, Straßen und Orte, wo das Profil sein Wörterbuch selbst holt, und
  den Textstore nach `cache/text/` —, druckt die Prüfsummentabelle und schreibt ein fehlendes
  `README.md` als Gerüst. Vorher waren das sechs `cp`-Zeilen im Runbook, und genau daran ist es
  schiefgegangen: im Textstore des Laufs lagen fünf Zeilen aus einer Stichprobe und 100 aus einer
  synthetischen Fixture. `pack` bricht jetzt ab, statt ein halbes Paket zu schreiben, wenn eine
  Eingabe fehlt, eine Textzeile nicht aus einem Lauf dieses Profils kommt (`source` weder `pdf`
  noch `reference`) oder ein Text kein Paper in `papers.jsonl` hat; jede Meldung nennt Zahl und
  Beispiele. Dieselbe Invariante hält `tests/unit/test_data_packages.py` jetzt auch über die drei
  Pakete im Repo (Review-Befund 7).
- **Der Städtevergleich sagt, aus wie vielen Dokumenten überhaupt Text zu holen war** (Spalte
  „davon mit Text" plus ein Satz im Abschnitt „Vergleichbarkeit", Review-Befund 1): die Tabelle
  stellte 2 895 Mönchengladbacher Dokumente neben 19 108 Düsseldorfer, während nur 650 davon Text
  haben, und vier Dokumente behaupteten, die Seite sage das — sie tat es nicht. Dazu bezieht die
  Kachel „Dokumente mit Treffer" jeder Stadtseite den Anteil zusätzlich auf die Dokumente **mit
  Text** (Mönchengladbach 489 von 650 = 75,2 % statt nur 16,9 % aller 2 895); wo jedes Dokument
  Text hat, bleibt die zweite Zahl weg, weil sie dieselbe wäre.
- **Eine Periodenunterseite hat einen Rückweg**: ihr Kopf trägt „Zur Hauptperiode <Stadt>" als
  relativen Link `../` (Review-Befund 9). Er entsteht genau dort, wo `profile != base_profile`
  ist, also wo `publish` und `pages.yml` die Seite eine Ebene tiefer legen.

- **Die Bezirksvertretungen der Nummernform vor 2019 werden erkannt** (`[bodies.aliases]` im
  Stadtprofil, `docs/decisions.md`, Punkt 57): in der Wahlperiode 2014 bis 2020 heißt eine
  Drucksache bis 2019 `<Amtsnummer>/ <Nummer>/<Jahr>` (`61/ 12/2014`) und trug darum kein Gremium.
  Die zehn Köpfe `170` bis `179` sind die Bezirksvertretungen 10 und 1 bis 9; **unbekannt fällt von
  18 070 auf 7 365 von 22 215 Dokumenten** (81,3 % → 33,2 %), Bezirksvertretung steigt von 2 539 auf
  13 244, die anderen Klassen bleiben. Belegt an den Dokumenttexten des Pakets: 9 999 von 10 008
  (99,91 %) nennen die Bezirksvertretung des dritten Zeichens, die Gegenprobe mit dem heutigen
  Kürzel `BVn` derselben Periode trifft zu 99,89 %. Die 22 echten Amtsnummern (7 313 Dokumente)
  bleiben unbekannt — ein Amt ist kein Gremium. Die Hauptperiode (0 von 19 108 unbekannt) und die
  laufende Periode sind unberührt: die Tabelle wird nur befragt, wenn das Muster nicht trifft, und
  dort trifft es jede Nummer. Eine Stadt ohne `reference_pattern` darf keine Aliasse haben, und ein
  Alias auf ein Kürzel, das in keiner Tabelle des Profils steht, ist ein Settings-Fehler.

- **Die Datenpakete der drei Netzläufe vom 2026-10-13 liegen im Repo**, und damit baut GitHub Pages
  **jede** Seite ohne Netz (`docs/decisions.md`, Punkt 56; Konrads Antwort auf die Fragen 1.2, 2.1
  und 3.3 — 3.3 ist der Quartiersatlas unter `context/` — und, für die laufende Periode, auf 7.4
  „kein Bucket"): `reference/moenchengladbach/` (3 980 958 Bytes), `snapshots/2014-2020/` (37 875 851) und
  `snapshots/2025/` (13 894 254), je mit README, Lizenz, Abrufdatum, den Zahlen des Laufs und der
  SHA-256 jeder Datei. Jedes Paket trägt nur Eingaben: `external/`, `raw/papers.jsonl` und
  `cache/text/texts.parquet`; **die PDFs sind nicht dabei** (233 MB, 3,9 GB, 585 MB), ebenso keine
  Stamps, kein `manifest.jsonl`, kein `http.sqlite`. `tests/unit/test_data_packages.py` hält das
  fest, auch die Größen (zusammen 137,1 von 180 MiB) und die Prüfsummen aus den READMEs.
  - **Die zweite Stadt und die zweite Periode rechnen aus dem Repo**: `vergleich.html` mit beiden
    Städten und der Abschnitt „Zwei Wahlperioden" entstehen seitdem auch in CI.
  - **Die laufende Periode hat ihre eigene Referenz** (`snapshots/2025`, `seed_corpus = true` im
    Profil `duesseldorf-2025`): `bootstrap` füllt Metadaten und Texte daraus, wenn der Store leer
    ist. Wer die Periode fortschreibt, behält seinen Stand — nur `bootstrap --force` setzt ihn auf
    den Schnappschuss zurück. Vorher stand `seed_corpus = false`, weil die Referenz dieses Profils
    der Korpus der Arbeit war. Ein Umzug auf einen anderen Rechner braucht damit kein R2-Bucket
    (`deploy/README.md`, „Umzug").
  - **Die Hauptseite verlinkt die laufende Periode** (`report.monitoring_url = "2025/"` im Profil
    `duesseldorf.toml`, stadtneutral weiter leer): `pages.yml` legt die Unterseite nach
    `<stadt>/site/2025/`, wie schon die der Periode 2014 bis 2020. Wer lokal nur `georep run`
    laufen lässt, hat den Link, aber die Seite dahinter erst nach dem Lauf des Periodenprofils.
  - Befunde der Läufe, die in den READMEs und in `STATUS.md` stehen: Mönchengladbach liefert nur
    **658 von 2 871** Hauptdateien aus (die übrigen `404`), seine Straßen stimmen nur zu **86,2 %**
    je Wahlbezirk mit dem amtlichen Verzeichnis überein (Flächen von 2022), und alle 2 895
    Dokumente bleiben „Gremium unbekannt"; in der Periode 2014 bis 2020 sind es 18 070 von 22 215,
    weil die Drucksachennummern bis 2019 eine Amtsnummer statt eines Gremiumskürzels tragen.

- **Ein einzelner 504 von Overpass beendet nicht mehr den Schritt `streets_osm`**
  (`sources.osm.retries`, Standard 3, `docs/decisions.md`, Punkt 55): bei `504` und `429` fragt
  `fetch_street_names` je Stimmbezirk bis zu dreimal nach, mit wachsender Pause (`delay_s`, dann 2×,
  4×). Vorher kamen je Versuch rund 27 der 306 Abfragen durch, und nur der HTTP-Cache machte den
  Schritt überhaupt fertig. Die Session wiederholt das nicht selbst: ihre Retry-Regel erlaubt GET und
  HEAD, die Abfrage ist ein POST. Jeder andere Status kommt unverändert sofort heraus.

- **Der Abfrage-Timeout von Overpass ist ein Setting und steht auf 25 s**
  (`sources.osm.query_timeout_s`, `docs/decisions.md`, Punkt 54): `[timeout:90]` stand fest im Code,
  und mit dieser Zahl weisen alle vier öffentlichen Instanzen dieselbe Stimmbezirksabfrage unter Last
  nach wenigen Sekunden mit `504` ab, während sie mit 25 s in 2 s antwortet (gemessen 2026-10-13). Der
  Netz-Timeout bleibt bei 180 s. Zwei Folgen für einen laufenden Datenstand: der POST-Body ist der
  Cache-Schlüssel, die mit 90 s geholten Antworten werden also einmal neu geholt, und ein neuer
  Schlüssel in `sources` macht jeden Stamp ungültig — `georep status` sagt einmal für jeden
  gerechneten Schritt „offen: Settings geändert".

- **Vier Vorbedingungen sind strenger** (`docs/decisions.md`, Punkt 53): `report.terms.terms_payload`,
  `report.geometry.fit`, `report.model.body_figures` und `report.charts.bars` sagen jetzt, was sie von
  ihrer Eingabe annehmen, statt es in der Nachbedingung festzustellen. Für einen Lauf ändert sich
  nichts; eine fremde Eingabe nennt seitdem den Aufrufer statt einer Zählschleife.
- **Fünf Stellen sortieren nach einem Join** (ebenda, § 3c): die Kennzahlen des Methodenabsatzes, drei
  Regressionsframes und die beiden veröffentlichten Tabellen der Kontrollvariablen. Gedruckt ändert sich
  nichts, aber zwei Läufe schreiben wieder byteidentische Parquet-Dateien. Der Schritt `context` trägt
  dafür die **Schema-Version 2**: ein Lauf von vorher liegt unsortiert da, und `georep status` sagt
  seitdem „Schema geändert" statt „aktuell" — er rechnet die beiden Dateien einmal neu (unter einer
  Sekunde).
- **`nox -s alone`**: jede Testdatei einmal allein, dann die ganze schnelle Suite rückwärts.

- **Ein wöchentlicher Qualitätslauf in Actions** (`.github/workflows/quality.yml`): montags und von
  Hand, `nox -s verify` (crosshair über 31 Verträge) und die gezielte Mutationssitzung über die acht
  Module, die lokal unter 90 s brauchen. Kein Netz, kein Pages-Schritt, kein Gate für einen Push:
  rot wird der Lauf nur, wenn crosshair ein Gegenbeispiel findet oder eine Sitzung abbricht.
  Geschätzte Laufzeit rund 25 Minuten, `timeout-minutes: 45`.

- **Die Berichtsseite baut neu, wenn sich eine Vorlage oder eine Anzeigeeinstellung ändert**
  (`docs/decisions.md`, Punkt 53): der Stamp des Schritts `report` trägt zusätzlich einen Hash über
  die Vorlagendateien des Pakets (samt Abschnitts-CSS und -JavaScript), über `report/literatur.toml`,
  über den Block `[report]` der Settings und über die vier Anzeigewerte, die sonst in keinem
  Fingerprint stehen (Stand der Gremiennamen, Periodenüberschrift, Namensnennung der Fremddaten,
  Beschriftung der Gewichtungsregeln). Dasselbe gilt für das **Themenmodell**: `topics` merkt jetzt,
  wenn sich die Stoppwortliste des Pakets ändert. `georep status` sagt dann „Vorlagen oder Anzeige
  geändert"; vorher blieb der Schritt „aktuell", und die Seite brauchte ein
  `georep run report --force`. Die Datenschritte laufen nicht mit neu.

- **Mutationstest über die dreizehn Module des Ausbaus** (`docs/mutation-2026-10-13.md`): 876
  Mutanten, 652 getötet (74,4 %); mit den Tests, die die echten Lücken schließen, 712 (81,3 %). Die
  Quote ist kein Gate, aber sie hat echte Löcher gezeigt: `analysis/scaling.dictionary_bias` hatte
  keinen Test, die Zahlen der Vergleichsseite waren nur auf Anwesenheit geprüft, und die Spalte
  `treffer` der Urheberzuordnung (mit der ein Mensch eine Zuordnung nachprüft) war nie verglichen.
  Die Session `nox -s mutate` trägt jetzt alle gemessenen Module und läuft mit drei Arbeitern.

- **`georep publish` fasst nur noch an, was ihm gehört** (Review zum Umzug, 2026-10-13): der
  Arbeitsordner der Kopie heißt nicht mehr `<ziel>.neu` (ein fremder Ordner dieses Namens wurde
  gelöscht), sondern trägt einen Namen von `mkdtemp`, den es noch nicht gibt. Die Stamps der
  Schritte (`*.stamp.json`) bleiben beim Kopieren in der Datenwurzel und liegen damit nicht mehr im
  veröffentlichten Ordner.

- **Düsseldorfs Hauptperiode liegt unter ihrem Slug** (`docs/decisions.md`, Punkt 52; Frage 1.7, Konrads
  Antwort vom 2026-10-13): `georep bootstrap` und `georep run` schreiben nach `data/duesseldorf/` und
  `data/cache/duesseldorf/`, nicht mehr flach nach `data/`; `data/site/` bleibt der veröffentlichte Ordner. Die veröffentlichte Adresse bleibt dieselbe,
  weil `georep publish` die erste Stadt an die Wurzel von `data/site/` legt — neu ist nur, dass auch sie
  kopiert wird. Die Seite der zweiten Periode baut der Pages-Workflow in den Ordner der Stadt, damit die
  Kopie sie mitnimmt; die Pfade kommen dort aus `georep paths`. Die Ergebnisse ändern sich nicht: 27 der 28
  Parquet-Dateien sind byteidentisch zum flachen Lauf (die 28. an drei Texten, die aus lokal extrahierten
  PDFs stammen), und `index.html` bleibt 886 328 Byte.
  **Wer schon Daten hat**, löscht die flachen Ordner `data/{external,raw,interim,processed}` und lässt
  `bootstrap`, `run` und `publish` neu laufen (23 s); wer den PDF-Cache behalten will, verschiebt
  `data/cache/{pdf,text}` statt dessen nach `data/cache/duesseldorf/`. Der Handgriff für Konrads Rechner
  steht in `STATUS.md` unter „Nächster Schritt" und wartet dort auf das Ende der Netzläufe.

## 0.12.0 (2026-10-13), Rueckstand nach dem Ausbau

- Die sechs Punkte aus `docs/todo.md` sind abgearbeitet, je mit Dokument unter `docs/`: Methodik-Review mit
  der Regel für Einrichtungen mit Stadtnamen und der Lockerung der exakten Reproduktion (Tag
  `bartzsch-exakt` auf `v0.11.0`), Themenmodell mit gesäten Themen je Ausschuss und der Zuordnung eines
  passenden Ausschusses je Dokument, Skalierung der Kennzahlen mit Umschaltern, Literaturübersicht, kompakte
  Seite mit eingeklappten Tabellen und nachgeladenen Begriffslisten, Quelltext unter GPL-3.0-or-later.
  Dabei behoben: Splitterflächen aus Fließkomma-Schnitten im Crosswalk, ein Fehler in `canonical_term`, ein
  Überlauf in `nice_ticks`, der verlorene Marker von `georep publish`. Einzelheiten in den Absätzen darunter.

- **Der Hinweis auf eine nicht geladene Datei nennt den richtigen Grund** (Review 2026-10-13,
  Befund 11): aus dem Dateisystem geöffnet verbietet der Browser das Nachladen, über einen Webserver
  fehlt die Datei oder ist unvollständig — vorher stand überall die Erklärung für `file://`.

- **Die 1196 Orte der Karte tragen keinen `<title>` mehr** (Review 2026-10-13, Befund 2;
  `docs/decisions.md` Punkt 50): ihre Ebene ist `aria-hidden` und ohne JavaScript nie sichtbar, der
  Titel erreichte also keinen Screenreader und wiederholte nur, was der Tooltip zeigt. Das sind
  73 842 Byte — `index.html` ist jetzt 886 328 Byte groß, und das Budget von 1,0 MB trägt damit auch
  den Abschnitt „Zwei Wahlperioden" (gemessen rund 35 KB), der nach dem Abruf der zweiten Periode
  dazukommt.
- **`georep publish` prüft das Budget jeder veröffentlichten Seite** und nennt sie in seiner Zeile;
  erst dort kommen die Zeile „Weitere Städte" und die Vergleichsseite dazu.

- **Der Aufklapper langer Tabellen steht jetzt vor der Tabelle** und zeigt mit ▸ und ▾, ob sie zu
  oder offen ist (Review 2026-10-13, Befunde 5 und 7); hinter 41 Zeilen rutschte er beim Aufklappen
  mit dem Fokus aus dem Bild. Dazu ist die Akzentfarbe in Hell abgedunkelt (`#1f68c0` statt
  `#2a78d6`): mit 14,4 px lag sie bei 4,19:1 unter den 4,5:1 von WCAG AA — das betraf jeden Link
  der Seite. Jetzt 5,24:1 auf dem Seitengrund und 5,38:1 auf den Flächen, nachgerechnet von einem
  Test.

- **`index.html#bezirk-17` springt wieder** (Review 2026-10-13, Befund 1): die Vorschau langer
  Tabellen verbarg die Zeile, auf die eine geteilte Adresse zielt — für 38 der 41 Wahlbezirke lief
  der Sprung ins Leere. Die Vorschauregel zeigt jetzt neben einer markierten auch die Zeile unter
  `:target`.

- **Die Gebietsumrechnung zählt keine Splitter mehr** (`docs/decisions.md` Punkt 51). Zwei Flächen,
  die nur eine Grenze teilen, schneiden sich in Fließkomma nicht in 0, sondern in etwa 4,44e-16;
  solche Scheinschnitte wurden zu eigenen Zeilen mit Gewichten wie 2,9e-17. Neu fällt ein
  Schnittstück unter `crosswalk.min_share` (Vorgabe 1e-9 der Quellfläche, 0 schaltet ab) vor der
  Normierung weg. `wahlbezirke_crosswalk` hat auf der Referenz 465 statt 485 Zeilen; jede gedruckte
  Zahl der Seite bleibt gleich (Tabelle 5, Tabelle 6, 6b und die Kennzahlen byteidentisch, größte
  Änderung an einem Koeffizienten 3,9e-08).

- **Das Budget der Seite ist 1,0 MB und steht in den Settings** (`report.page_budget_bytes`,
  `docs/decisions.md` Punkt 50). `georep run` sagt es jetzt selbst, wenn `index.html` darüber liegt;
  vorher stand die alte Grenze von 1,5 MB als Zahl in vier Tests und hat nie gezuckt, während die
  Seite in zwei Tagen um 594 KB wuchs. 958 527 Byte lassen 41 473 Byte Luft — knapp mit Absicht;
  vier gemessene Hebel über zusammen rund 112 KB stehen in `docs/seitengroesse-2026-10.md`, § 5.

- **Die Begriffe je Wahlbezirk stehen nicht mehr in der Seite**, sondern in `data/begriffe.json`
  (`docs/decisions.md` Punkt 49). Der Abschnitt „Begriffe" holt die Liste beim ersten Aufklappen
  eines Wahlbezirks nach, wie der Dialog die Dokumente beim ersten Klick auf einen Begriff holt;
  inline bleiben die trefferstärksten Begriffe stadtweit, die stadtweiten Begriffe, die fünf
  häufigsten je Wahlbezirk und je Wahlbezirk seine Zahl. Das war mit 334 KB der größte Posten der
  Seite: `index.html` schrumpft von 1,29 MB auf 0,96 MB.
  - Die Datei steht mit Zeilenzahl, Größe und SHA-256 unter „Downloads" wie `dokumente.json`.
    Aus dem Dateisystem geöffnet (`file://`) zeigt der Abschnitt denselben Hinweis wie der Dialog:
    der Browser erlaubt das Nachladen dort nicht, über einen Webserver geht es.

- **Lange Tabellen zeigen drei Zeilen, der Rest klappt auf Bedarf auf** (`docs/todo.md` Punkt 2,
  `docs/decisions.md` Punkt 48, Messung in `docs/seitengroesse-2026-10.md`). Elf Aufzählungen der
  Seite (Wahlbezirke, Urheber je Wahlbezirk, Gremien, Monate, Gewichtungen, Themen, Downloads,
  Begriffe, Kontextvariablen) haben darunter eine Schaltfläche „alle *n* Zeilen zeigen"; die Zahl
  der Vorschauzeilen steht in den Settings (`report.table_preview_rows = 3`, 0 klappt nichts ein).
  Offen bleiben die Kernzahlen und die Tabellen 5, 6 und 6b — das ist der Befund.
  - Welche Zeilen sichtbar sind, entscheidet eine CSS-Regel. Darum stimmt die Vorschau auch nach
    dem Sortieren einer Spalte, eine Zeile, die aus Karte, Streudiagramm oder Suche heraus markiert
    wird, klappt von allein auf, und die Druckansicht zeigt jede Zeile. Ohne JavaScript steht alles
    offen.

- **Die Seite hat einen Abschnitt „Literatur und verwandte Arbeiten"** (`docs/todo.md` Punkt 5,
  `docs/decisions.md` Punkt 47). Fünfzehn Einträge zwischen „Abgeleitete Daten" und „Downloads", je
  mit vollständiger Zitation (Autor, Titel, Jahr, Ort oder Institution, URL mit Abrufdatum oder DOI)
  und einem oder zwei Sätzen, was die Arbeit beiträgt und wie dieses Vorhaben sich dazu verhält.
  Dieselbe Liste steht im README unter „Literatur"; ein Test hält beide zusammen.
  - Darunter die methodisch nächste verwandte Forschung, die wir bis jetzt nicht genannt hatten:
    Harmening u. a. 2025 untersuchen 10 189 Anfragen aus zwölf deutschen Großstädten mit demselben
    Werkzeugkasten (Stadtteil-Wörterbuch aus Verwaltungsgrenzen, Wikipedia-Markern und
    OpenStreetMap-Straßen), Nyhuis u. a. 2025 prüfen genau die Wörterbuchfrage, Zittel u. a. 2019
    sind der Ursprung des Ansatzes für Deutschland, und Cherif 2026 ist ein offenes
    OParl-Volltextkorpus. Dazu OParl 1.1 mit seinen Trägern und seiner Verbreitung in
    Nordrhein-Westfalen, die Linie „Offenes Köln" → „Politik bei uns" → „Politik bei uns 2" samt dem
    Beitrag, der erklärt, warum sie einschlief, `meine-stadt-transparent` und der OParl-Validator.
  - **Zwei Lücken stehen sichtbar als „Angaben nachzutragen" da**, statt eine Zitation zu behaupten:
    der Titel der Arbeit, der nirgends steht — ihr Repositorium hat keine Beschreibung, sein README
    nennt nur den Zweck des Programms —, und die Kölner Untersuchung, die die Arbeit zitiert, die am
    2026-10-13 in OpenAlex, Crossref, arXiv, Hochschulrepositorien und auf GitHub nicht auffindbar
    war. Beim Titel steht „[Titel nachzutragen]" da, nicht eine eigene Formulierung.
  - Die Einträge sind **Daten, nicht Vorlage**: `src/georep/report/literatur.toml` im Paket
    (stadtneutral) und `[[report.literature]]` im Profil der Stadt, damit eine zweite Stadt die
    allgemeinen Einträge erbt und nur ihre eigene Arbeit dazulegt. Jeder Link war am 2026-10-13
    erreichbar, jeder DOI über Crossref aufgelöst; die URLs kommen über die Daten in die Allowlist
    der Seite. `index.html` wächst um 13 166 Bytes auf 1,28 MB (Budget 1,5 MB).

- **Jede Kennzahl mit Nenner hat jetzt einen Umschalter** (`docs/skalierung-2026-10.md`,
  `docs/decisions.md` Punkt 46). Konrads Frage war: nicht sehen, wo eine Partei viel über
  Wahlbezirke redet, sondern wie viel mehr oder weniger als der Durchschnitt aller Parteien.
  - Der Abschnitt „Urheber und Parteien" schaltet die sechs kleinen Karten, die Spalte „im Mittel"
    der Parteitabelle und die sechs Parteispalten der Bezirkstabelle zwischen **Anteil**,
    **Abweichung vom Mittel aller Parteien** (in Prozentpunkten) und **Verhältnis zum Mittel** um.
    Das Mittel ist das ungewichtete der Parteianteile im selben Wahlbezirk. Die Antwort in einer
    Zeile: die AfD nennt einen Wahlbezirk in weniger als einem Drittel so vielen ihrer Dokumente
    wie der Durchschnitt der sechs Parteien (Verhältnis 0,32), die GRÜNEN in rund der Hälfte mehr
    (1,59).
  - Die Karte der Wahlbezirke bietet neben der Trefferquote **Treffer absolut**, **Treffer je
    Begriff im Wörterbuch** und die **Abweichung vom Stadtmittel**; die Kennzahlspalte der Tabelle
    je Wahlbezirk zeigt dieselbe Einfärbung als Zahl, und die Kernzahlen nennen den Median der
    Treffer je Begriff (4,57, Spannweite 2,25 bis 9,55).
  - Neben Tabelle 5 steht **dieselbe Regression mit Treffer je Begriff im Wörterbuch** — die
    stärkste offene Empfehlung des Methodik-Reviews. Mit ihr bleibt vom Zusammenhang nichts, nicht
    einmal das Vorzeichen: r = −0,112 und p = 0,486 über alle 41 Wahlbezirke, ohne die Ausreißer 1
    und 10 r = −0,042 und p = 0,800 (Tabelle 5: 0,189 / 0,236 und 0,335 / 0,037). Die einzige
    Spalte, in der die Arbeit ein signifikantes p berichtet, hängt an der Größe der Wörterbücher.
  - Die Standardansicht ändert sich nicht, und Tabelle 5, die Treffer (29 010) und das Wörterbuch
    (5727) sind unberührt. Neue Download-Tabelle `wahlbezirke_kennzahlen` (neuer Schritt
    `metrics`); `wahlbezirke_parteien` hat drei Spalten mehr. `index.html` wächst von 1,10 auf
    1,27 MB (Budget 1,5 MB), die Seite auf 52 Dateien.
  - Divergierende Varianten haben feste, symmetrische Klassengrenzen statt Quantile
    (`[report.diverging]`): eine Abweichung vom Stadtmittel ist eine streng monotone Umrechnung der
    Quote, Quantile darüber wären genau deren Klassen in anderer Farbe. Weil die Grenzen unter
    `[report]` stehen, zählen sie nicht zum Settings-Fingerprint: nach einer Änderung braucht die
    Seite ein `georep run report --force`.
  - „Methode und Grenzen" nennt jetzt die Verzerrung, die dahinter steht: wie stark die Trefferzahl
    an der Größe des Wörterbuchs hängt, was die Normierung herausnimmt und dass sie dafür in die
    andere Richtung verzerrt. Die Zahlen sind gemessen, nicht geschrieben.

- **Die Themen tragen Namen statt Nummern** (`docs/themenmodell-2026-10.md`, `docs/decisions.md` Punkt 45).
  Drei Änderungen am Themenmodell, gemessen auf der Referenz:
  - Die Stoppwörter kommen jetzt aus dem Profil (`topics.stop_sources`): Namen, Kürzel und Muster der
    Parteien und Fraktionen aus `[originators]`, die Gremienkürzel aus `[bodies]`, und Personennamen aus dem
    Korpus — ein Wort, das fast nur hinter einer Unterschrift oder einer Amtsbezeichnung steht, ist ein
    Name (254 Wörter auf der Referenz). Vorher prägten „cdu", „linke", „sönke" oder „torsten" sieben der 20
    Themen; jetzt entstehen dort Schule, Aufsichtsratsbesetzungen und Verfügungsmittel der
    Bezirksvertretungen. Ausnahmen nennt das Profil (`topics.stop_keep`).
  - Jeder Ausschuss mit genug beratenen Dokumenten bekommt ein eigenes Thema, dessen Wörter aus seinen
    Dokumenten kommen (`topics.seed = "committees"`, auf der Referenz 17 von 20 Themen; drei bleiben frei).
    Die Themenzeilen der Sensitivitätstabelle heißen damit „Thema 0: Ordnungs- und Verkehrsausschuss", und
    die Themen-Tabelle hat eine Spalte „Gremium". `themen.parquet` hat die neue Spalte `gremium`.
  - Neu: **Dokumente je passendem Ausschuss** im Abschnitt „Gremien". Ein Klassifikator (TF-IDF und
    logistische Regression, Schritt `committees`) ordnet jedem Dokument den sachlich passenden Ausschuss zu,
    auch denen, die nur im Rat oder in einer Bezirksvertretung waren; unter `classify.min_probability`
    bleibt es in der Restklasse. Genauigkeit 0,941 und Makro-F1 0,878 in der Kreuzvalidierung, aber vier von
    fünf BV-Dokumenten und sieben von acht Ratsdokumenten bleiben in der Restklasse — querschnittliche
    Vorlagen haben kein Ausschussthema, und ein Teil der Güte hängt daran, dass eine Ausschussvorlage ihren
    Ausschuss im Text nennt (ohne diese Wörter 0,929 / 0,864). Neue Download-Tabelle `ausschuss_zuordnung`.

  Tabelle 5, die Treffer und das Wörterbuch ändern sich dadurch nicht; die `thema_NN`-Zeilen der
  Gewichtungstabelle tragen andere Zahlen, weil die Themen andere sind. Der volle Offline-Lauf dauert 23 s
  statt 17 s.

- Behoben: `nice_ticks` (Achsenticks der Diagramme) warf einen `OverflowError`, wenn beide Grenzen endlich
  waren, ihre Differenz aber nicht; die Vorbedingung verlangt jetzt eine endliche Spanne. Mit echten
  Achsen kam der Fall nicht vor; gefunden hat ihn crosshair.
- Behoben: `canonical_term` (die Rückübersetzung „münchener str." → „münchener straße", Option 08) ließ eine
  Abkürzung stehen, wenn die eingesetzte Langform mit dem nächsten Zeichen des Begriffs eine neue bildete.
  Ersetzt wird jetzt bis zum Festpunkt. Mit den ausgelieferten Paaren konnte der Fall nicht vorkommen; gefunden
  hat ihn crosshair (`nox -s verify`).

- **Stadtweite Begriffe stehen auf der Seite** (`search.citywide_quantile`, Vorgabe 0,99): Begriffe, deren
  Dokumentzahl über dem 99-%-Quantil liegt (auf der Referenz 55 von 5727 Begriffen über 64 Dokumenten, ohne
  Regel 1 sind es 58 von 5841; darunter „grafenberger allee" 205, „hofgarten" 172, „schulweg" 144), bekommen
  im Abschnitt „Begriffe" eine
  eigene Liste mit Dokumentzahl und Wahlbezirk: sie stehen in weit mehr Dokumenten, als ihr Wahlbezirk
  hergibt, und das soll sichtbar sein. **Gezählt werden sie weiter**: die Regel zeigt an und rechnet nicht,
  denn die Schwelle trifft auch echte Ortsnamen. Alternativ zum Quantil eine Schwelle als Vielfaches des
  Medians (`search.citywide_median_factor`); genau eine der beiden gilt. „Methode und Grenzen" nennt beide neuen
  Regeln in einem Absatz (`docs/decisions.md`, Punkt 44b).
- **Einrichtungen mit Stadtnamen sind keine Orte** (`search.city_facilities`, standardmäßig an): ein Ort aus
  Wikidata oder Wikipedia, dessen Label mit dem Stadtnamen des Profils endet („Stadtwerke Düsseldorf",
  „Messe Düsseldorf") oder das Städteadjektiv als eigenes Wort führt („Düsseldorfer Schauspielhaus"), fällt
  aus dem Wörterbuch und von der Karte: solche Dokumente handeln von der Einrichtung, nicht von ihrem
  Wahlbezirk. Orte, in deren Label ein Wort auf ein Gattungswort aus `search.place_words` endet (Bahnhof,
  Park, Wald, Gymnasium, Klinik …) oder die dem Stadtnamen noch ein Wort nachstellen („Bahnhof
  Düsseldorf-Rath"), bleiben Orte; Straßen sind nie betroffen. Auf der Referenz trifft die Regel 113 von 1309 Labels, die Treffer sinken um 1,9 %, der
  Wahlbezirk 10 verliert 14,9 % seiner Treffer und ist kein Ausreißer mehr. `search.city_facilities_keep` im
  Profil nimmt einzelne Labels wieder heraus. Mit `city_facilities = false` rechnet die Kette wie die Arbeit
  (`docs/decisions.md`, Punkt 44a, gemessen in `docs/methodik-review-2026-10.md`).
- Der Quelltext steht unter GPL-3.0-or-later (`LICENSE`); bis zum Tag `v0.11.0` war es CC0 1.0 wie das
  Original. Ergebnisse, Tabellen und die Berichtsseite bleiben CC0 1.0, die Daten behalten die Lizenz ihrer
  Quelle; der Fuß der Seite nennt beides.
- Der Tag `bartzsch-exakt` markiert `v0.11.0` als letzten Stand, der die Zahlen der Arbeit exakt reproduziert;
  ab jetzt genügt eine ungefähre Reproduktion (Konrad, 2026-10-12, `docs/decisions.md`, Punkt 43).

## 0.11.0 (2026-10-12), Ausbau in acht Optionen

- Sammelversion des Ausbaus nach `docs/plan-ausbau-2026-10.md`: acht Optionen auf eigenen Branches, je mit Plan
  und Abnahme unter `docs/plans/`, Review und Merge in der Reihenfolge 08, 05, 06, 03, 04, 02, 01, 07. Die
  Einzelheiten stehen in den Absätzen darunter, neueste zuerst. Was die Seite noch nicht zeigt, wartet auf
  einen Netzlauf: die zweite Wahlperiode, Mönchengladbach und die laufende Periode (STATUS.md, „Nächster
  Schritt"). Nebenbei behoben: ein zweiter `georep publish --out` in denselben Ordner scheiterte, weil die
  Kopie der ersten Stadt die Markerdatei löschte.
- **Weitere Städte** (Option 01): dieselbe Kette rechnet jede Kommune, deren Profil im Paket liegt. Ein
  Profil ist eine TOML-Datei (`src/georep/profiles/<slug>.toml`) mit allem Stadtspezifischen: Endpunkt,
  Quellen mit Dateinamen, Wikidata-Entität, Spalten und Parteien, Ausschlussliste, Marker, Quellen mit
  Lizenz für den Fuß der Seite, Ausreißer der zweiten Regression. Gewählt wird es mit `--profile`, sonst
  `GEOREP_PROFILE`, sonst `default_profile`; `georep profiles` listet die Profile, `georep status` nennt
  Profil und Stadt. Ein Profil kann mit `base = "<profil>"` auf einem anderen aufbauen: so sind die beiden
  Wahlperioden-Profile (Option 02) jetzt `duesseldorf-2014` und `duesseldorf-vergleich` im Paket und erben
  alles Düsseldorfer. `defaults.toml` ist damit stadtneutral, und im Code steht kein Stadtwort mehr.
- Mitgeliefert ist neben Düsseldorf das Profil **Mönchengladbach** (AGS 05116000, OParl-Body 0011): sein
  Wahlergebnis kommt aus dem votemanager der ITK Rheinland (Spalten `A`, `B`, `D1` bis `Dn`, Wahlbezirk in
  den Zeichen 1 und 2 der Stimmbezirksnummer), seine Flächen aus einem Shapefile-Zip. Der volle Abruf ist
  ein Handgriff mit Prüfpunkten: `docs/runbook-stadt.md`.
- Neuer Schritt `shapes`: aus GeoJSON oder Shapefile-Zip entsteht `interim/stimmbezirke.geojson` mit drei
  festen Eigenschaften und dem CRS der Quelle; alles dahinter kennt nur noch dieses Format. Neue
  Abhängigkeit `pyshp` (reines Python, MIT) statt GDAL.
- Die Berichtsseite liest die Stadt: Kopf, Fuß und „Methode und Grenzen“ nennen Name, Rat, Wahl, Marker und
  die Quellen mit Lizenz und Prüfdatum aus dem Profil; wo es ein amtliches Straßenverzeichnis gibt, steht
  die gemessene Übereinstimmung der Flächen mit dem Zuschnitt der Wahl dort.
- Neuer Download `data/summary.json` je Stadt: Kernzahlen, beide Regressionen und Datenstand, beschrieben in
  `schema.json`. Er ist die Schnittstelle des Städtevergleichs.
- Neuer Befehl `georep publish`: trägt die Stadtseiten nach `data/site/` zusammen (die erste Stadt an der
  Wurzel, jede weitere unter ihrem Slug) und baut `vergleich.html` — Tabelle, zwei kleine Karten mit
  gemeinsamen Klassengrenzen, ein Streudiagramm mit beiden Städten, Hinweise zur Vergleichbarkeit. Fehlt der
  Lauf einer Stadt, sagt der Befehl das und lässt den Vergleich weg.
- Eine Stadt bringt mit, was sie hat: ohne Kontextdatensatz fehlt der ganze Block `[context]` und mit ihm die
  Schritte `context_data`, `context` und `controls`; ohne Fraktionsnamen (`[originators]`) entfällt der Schritt
  `parties`; tragen die Drucksachennummern kein Kürzel des Gremiums, bleibt `bodies.reference_pattern` leer und
  jedes Dokument zählt als „unbekannt". Den Stadtbezirk je Stimmbezirk liest das Profil aus einer Spalte oder
  aus der Stimmbezirksnummer (`city_district_from_precinct`).
- Düsseldorf rechnet unverändert: der Golden Master, die Zahlen der Seite und ihre Adresse bleiben, wie sie
  waren (`profile = ""`, Daten weiter flach unter `data/`).

- **Zweite Wahlperiode (Option 02).** Eine Wahlperiode ist jetzt ein Profil:
  `--profile duesseldorf-2014` rechnet
  dieselbe Kette für 2014 bis 2020 in `data/2014-2020/`, mit dem Wörterbuch der Hauptperiode und dem
  Wahlergebnis der Ratswahl 2020, das über Flächenanteile der Stimmbezirke auf die Wahlbezirke von 2025
  umgerechnet wird (Zählgrößen anteilig und ganzzahlig summentreu, Briefwahl proportional zu den
  Wahlscheinen, Zuordnung als `stimmbezirke_zuordnung.parquet` zum Download).
  `--profile duesseldorf-vergleich` schaltet auf der Hauptperiode den Schritt `compare` und den Seitenabschnitt „Zwei Wahlperioden" ein:
  Streudiagramm der Änderungen, Regression der Differenzen, Tabelle je Wahlbezirk, Link auf die eigene
  Seite der alten Periode. Ohne die beiden Profile ist die Kette unverändert. Der Abruf der alten Periode
  ist vorbereitet und wiederaufnehmbar (`sources.oparl.first_page`, `raw/papers.progress.json`), aber noch
  nicht gelaufen; bis dahin fehlt der Abschnitt auf der veröffentlichten Seite. Der README beschreibt den
  Lauf unter „Zwei Wahlperioden".
- `wahlbezirke_waehler.parquet` trägt in jeder Periode dieselben Spaltennamen; Quellspalten werden beim
  Lesen umbenannt (für die Hauptperiode ein No-op, die Zahlen sind unverändert). Vier Stellen, die eine
  abgeleitete Tabelle lesen (Gremien, Gewichtung, Parteien, Kontrollvariablen), lasen bisher den
  Quellspaltennamen — richtig nur, solange beide gleich heißen; sie lesen jetzt die Konstante.

- Neuer Abschnitt „Urheber und Parteien" auf der Berichtsseite: je Ratsdokument der Urheber (Verwaltung,
  Fraktion, Person, Eingabe nach § 24 GO NRW oder unbekannt) und bei Fraktionen die Parteien, abgeleitet aus
  Dokumentart, Titel und Textkopf, weil der OParl-Server die Urheberfelder für Düsseldorf nicht füllt. Sechs
  kleine Karten zeigen je Partei, welcher Anteil ihrer Dokumente einen Wahlbezirk erwähnt; eine Tabelle je
  Partei stellt das dem Stimmenanteil gegenüber (Pearson *r* und *p*, Bonferroni-Hinweis bei sechs Tests), und
  die Tabelle je Wahlbezirk zeigt die Urheberklassen und die schattierten Parteispalten. Drei neue
  Download-Tabellen (`dokumente_urheber`, `wahlbezirke_urheber`, `wahlbezirke_parteien`), der Dokumentdialog
  nennt den Urheber. Neuer Offline-Schritt `parties` und der schnelle Netzschritt `organizations`;
  `georep fetch papers --max-pages N` liest nur die ersten Seiten und zählt, wie viele Paper ein Urheberfeld
  tragen. Alle Muster und Parteien stehen in `defaults.toml` unter `[originators]`.
- Kontrollvariablen (Option 03): die Berichtsseite stellt der Regression von Tabelle 5 drei Modelle mit
  Sozialdaten der Stadt gegenüber (Tabelle 6), zeigt je Term des Hauptmodells ein partielles Streudiagramm,
  nennt in Tabelle 6b den Koeffizienten der Trefferquote mit je einer Kontrollvariable und sagt unter
  „Abgeleitete Daten", woraus jede Variable entsteht, mit Quelle, Lizenz, Datenstand und Abrufdatum. Die
  Fremddaten (Quartiersatlas Düsseldorf 2024, dl-de/by-2-0) liegen unter `context/` im Repo und werden über
  die Stimmbezirksflächen und die Wahlberechtigten auf die Wahlbezirke umgerechnet. Neu sind die Schritte
  `context_data` (Netz), `context` und `controls`, drei Download-Tabellen und `georep regress --controls`;
  ohne Fremddaten (`context.root = ""`) bleibt alles wie bisher. Befund auf der Referenz: mit den
  Kontrollvariablen erklärt das Hauptmodell R² = 0,89 statt 0,03, und der Zusammenhang der Trefferquote mit
  der Wahlbeteiligung ist nicht mehr von Null zu unterscheiden.
- Gewichtete Trefferquoten (Option 06): die Berichtsseite hat einen Abschnitt „Was ändert die Gewichtung?" mit
  einer Sensitivitätstabelle — Tabelle 5 unter 26 Gewichtungen, dazu die Rangkorrelation zur ungewichteten
  Quote. Gewichtet wird je Begriff (in wie vielen Wahlbezirken er geführt wird, in wie vielen Dokumenten er
  steht), je Dokumentart (Regex-Regeln aus den Settings, zwei Regelsätze) und je Thema; ein Themenmodell
  (TF-IDF und NMF, scikit-learn, 20 Themen) verteilt jedes Dokument mit Text auf Themen. Mit Einheitsgewichten
  ist die Rechnung exakt die Trefferquote der Arbeit. Zwei neue Schritte (`topics`, `weights`, zusammen rund
  10 s), vier neue Tabellen zum Download, `georep regress --varianten` druckt dieselbe Tabelle im Terminal.
  Auf der Referenz erreicht der Zusammenhang über alle 41 Wahlbezirke unter 2 von 26 Gewichtungen das
  5-%-Niveau, ohne die Wahlbezirke 1 und 10 unter 8 von 26. `topics.k = 0` schaltet das Themenmodell ab.
- Gremien (`docs/plans/05-gremien.md`): jedes Ratsdokument bekommt aus seiner Drucksachennummer das Gremium
  (Rat, eine der zehn Bezirksvertretungen, Ausschuss, Beirat oder „unbekannt"); auf der Referenz trifft das
  Muster alle 19 108 Nummern, 0 bleiben unbekannt. Die Berichtsseite bekommt den Abschnitt „Gremien" mit einer
  Tabelle je Wahlbezirk und einer je Gremium, die Karte einen dritten Umschalter „Anteil eigene
  Bezirksvertretung", und es gibt drei neue Tabellen zum Download (`wahlbezirke_gremien`, `gremien`,
  `wahlbezirke_stadtbezirke`). Welche Bezirksvertretung für einen Wahlbezirk die eigene ist, folgt aus den
  Stadtbezirken seiner Stimmbezirke, gewichtet über die Wahlberechtigten; der Wahlbezirk 40 liegt in zwei und
  bekommt eine Fußnote. Zwei neue Offline-Schritte (`bodies`, `body_hits`), elf statt neun;
  `wahlbezirke_auswertung.parquet` bleibt byteidentisch. Alle Kürzel und Namen stehen in den Settings
  (`[bodies]`); die neuen Schlüssel lassen alle Schritte einmal neu laufen.
- Suchfeld „Straße oder Ort" auf der Berichtsseite: beim Tippen erscheinen Vorschläge aus dem Wörterbuch
  (4176 Einträge: Straßen aus OpenStreetMap, Orte aus Wikidata und Wikipedia, die 41 Wahlbezirksnamen). Die
  Auswahl nennt die Art, die Wahlbezirke mit Namen und die Zahl der Dokumente mit Treffer, zeigt sie auf
  Wunsch im Dialog, markiert die Bezirke in Karte, Tabelle und Streudiagramm und setzt bei einem Ort eine
  Marke auf die Karte. „Münchener Str.", „muenchener strasse" und „suedstr" finden dasselbe; eine Suche ist
  als Adresse teilbar (`index.html#suche=hofgarten`). Die Vorschläge stecken in der Seite und brauchen kein
  Netz, also auch keinen Webserver; nur die Dokumentliste wird wie bisher nachgeladen. `index.html` wächst
  dadurch von 687 KB auf 848 KB (gzip 141 KB), Budget 1,5 MB.

- Die laufende Wahlperiode seit der Kommunalwahl 14.09.2025 lässt sich fortschreiben: das Profil
  Paketprofil `duesseldorf-2025` legt Daten unter `data/2025/` und Cache unter `<cache_root>/2025/`, holt je Lauf nur
  Geändertes (`modified_since`), entfernt im Ratsinformationssystem gelöschte Paper aus dem Store und baut
  eine eigene Seite ohne Regression, dafür mit der Monatsreihe. Neuer Schritt `timeline` mit zwei Tabellen
  (`monatsreihe`, `wahlbezirke_monate`) und ein Abschnitt „Je Monat" auf beiden Seiten; die Hauptseite
  verweist auf die laufende Periode, sobald `report.monitoring_url` gesetzt ist. Für den Betrieb liegen ein
  idempotentes Lauf-Skript, zwei systemd-Einheiten und eine Anleitung unter `deploy/`.
- Fundament für den Ausbau in acht Optionen (`docs/plans/00-synergien.md`): die Berichtsseite entsteht aus einem
  Rahmen und Abschnittsdateien (`templates/sections/`), die veröffentlichten Tabellen stehen in einem Register,
  die Ausreißer von Tabelle 5 in den Settings (`analysis.exclude_districts`), ein `profile` legt Daten und
  Cache einer weiteren Stadt oder Periode in einen Unterordner, `period.end` darf offen bleiben (`election`
  nennt dann den Wahltag), und `georep.crosswalk` rechnet Gebietseinheiten auf Wahlbezirke um. Ergebnisse und
  Seite sind unverändert; die neuen Settings-Schlüssel lassen alle Schritte einmal neu laufen.

## 0.10.0 (2026-10-11), Berichtsseite: Dokumente, Orte, Leaflet

- Ein Klick auf einen Begriff zeigt die Dokumente, in denen er vorkommt: Datum, Drucksache, Titel, Art und
  Link auf das PDF im Ratsinformationssystem. Die Liste kommt aus `data/dokumente.json` (11 051 Dokumente ohne
  Texte, Begriffe als Indizes, 2,1 MB, gzip 0,5 MB) und wird beim ersten Klick nachgeladen; aus dem
  Dateisystem geöffnet sagt die Seite, warum das nicht geht.
- Die Orte auf der Karte tragen Namen und Wahlbezirk im Tooltip.
- `karte.html`: dieselben Flächen und Orte auf OpenStreetMap-Kacheln mit Leaflet 1.9.4 (per Subresource
  Integrity gepinnt), als einzige Seite mit Fremdressourcen; die Hauptseite bleibt ohne Netz nutzbar.

## 0.9.0 (2026-10-11), Berichtsseite

- Neuer Pipeline-Schritt `report` am Ende der Kette: `georep run` schreibt `data/site/index.html`, eine in sich
  geschlossene Seite mit Kernzahlen, Karte der 41 Wahlbezirke (Trefferquote oder Wahlbeteiligung, Tooltips,
  Klick-Markierung, Orte als Punkte), Streudiagramm mit beiden Regressionsgeraden und Tabelle 5, sortierbarer
  Tabelle je Wahlbezirk, Begriffen, Methode und Grenzen, Lizenzen; Deutsch mit englischer Kurzfassung, hell und
  dunkel, ohne externe Ressourcen.
- Downloads unter `data/site/data/`: die sechs Ergebnistabellen als Parquet und CSV, `wahlbezirke.geojson`
  (EPSG:4326) und `schema.json`; Größe und SHA-256 jeder Datei stehen auf der Seite, das Spaltenschema daneben.
- Die Mini-Fixture trägt die Stimmbezirke ihrer drei Wahlbezirke; `bootstrap` findet jetzt alle vier Eingaben.
- Jinja2 ist Laufzeitabhängigkeit, matplotlib nur noch in der Gruppe `notebook`.

## 0.8.0 (2026-10-11), Phase 7

- README aus Sicht eines frischen Klons: vier Befehle bis zu Tabelle 5, Herkunft der Daten mit Quellen und
  Lizenzen; geprüft aus einem frischen Klon.
- `docs/architecture.md` beschreibt den Aufbau, `docs/decisions.md` zwanzig Entscheidungen mit verworfenen
  Alternativen und Kosten; der Entwicklungsplan ist abgeschlossen und liegt unter
  `docs/development-plan-2026-10.md`. Kein Pull Request an das Original.

## 0.7.0 (2026-10-11), Phase 6

- Verträge mit deal auf Suche, Auswertung, Aufbereitung, Geometrie, Layout, Stores, HTTP, Settings und
  Quellen: Pflichtspalten, sortierte eindeutige Schlüssel und Listen, Begriffe kleingeschrieben und ohne
  Komma, Koordinaten in Grad, r in [-1, 1]; eine Verletzung ist ein Programmierfehler und läuft durch.
  `contracts = "off"` in den Settings schaltet ab; der Overhead liegt unter einem Prozent.
- Kaputte Quellantworten und Netzfehler sind Domänenfehler (`FetchError`, `NetworkError`): `georep fetch`
  meldet einen abgebrochenen Abruf als eine Zeile statt als Traceback. Ein leerer `text_split_marker` ist ein
  Settings-Fehler, eine Regression ohne Streuung ein `EmptyResultError`.
- `nox -s verify` sucht mit crosshair Gegenbeispiele zu den Verträgen der reinen Funktionen, `nox -s mutate`
  misst mit pytest-gremlins die Mutationsquote (79 %); `deal.cases` lässt hypothesis die Verträge angreifen.
- Behoben: `street_names` warf `TypeError` bei einer Overpass-Antwort ohne Liste; deals `has()`-Patch blieb
  nach rekursivem `deep_merge` stehen und hätte jeden späteren `print` und Netzzugriff blockiert.

## 0.6.0 (2026-10-11), Phase 5

- `georep profile [SCHRITT …]` führt echte Schritte unter cProfile aus und schreibt `.prof`-Dateien für snakeviz;
  `nox -s profile` ruft dasselbe, `nox -s bench` misst die heißen Pfade mit pytest-benchmark gegen den letzten
  gespeicherten Lauf (rot ab 20 % langsamer im Minimum; 10 % lagen unter dem gemessenen Rauschen).
- Die PDF-Bibliothek steht hinter dem Protokoll `PdfTextExtractor`; der Extraktorname ist der Cache-Schlüssel
  des Textstores, ein neuer Name macht alte Texte veraltet.
- Erste Messung in `docs/profiling/README.md`: Offline-Lauf 6,3 s, davon 4,1 s FlashText; Extraktion 38 ms je
  PDF über 200 PDFs; pypdf 6.20.0 reproduziert 197 von 200 Texten der Arbeit zeichengleich. Empfehlung: pypdf
  und FlashText bleiben, kein Rust-Port.
- `.gitignore` ignorierte `/data/` und `mutants/` nicht (Kommentar hinter dem Muster); behoben.

## 0.5.0 (2026-10-11), Phase 4

- Eigenschaftstests mit hypothesis für Suche, Aufbereitung, Treffer, Geometrie und Speicher; ein lesbares
  Orakel legt den Matcher-Vertrag fest (längster Treffer an Wortgrenzen, Umlaute sind Grenzen).
- Testsuite läuft parallel mit Abdeckung als Untergrenze; `georep steps` hat einen Snapshot.
- Mutationstests vertagt: mutmut 3 forkt, Polars blockiert im Kind (`docs/mutation-2026-10-11.md`).

## 0.4.0 (2026-10-11), Phase 3

- `georep fetch` holt alles aus dem Netz, wiederaufnehmbar: Metadaten seitenweise mit Abbruch unter dem
  Periodenbeginn und `modified_since` beim zweiten Mal, PDFs einzeln mit Manifest und Limit, Straßen per
  Overpass, Orte per Wikidata und Wikipedia; HTTP-Antworten liegen mit Lebensdauer je Quelle im Cache.
- Texte werden nur neu extrahiert, wenn PDF oder Extraktor sich geändert haben; alle Texte liegen in einer
  Parquet-Datei.
- Geometrie ohne geopandas: ein metrisches Arbeits-CRS, STRtree-Zuordnung; die Zuordnung der Arbeit wird
  für alle 1996 Orte reproduziert.
- Der Code der Arbeit ist vollständig ersetzt; pandas, geopandas, osmnx, scikit-learn und tqdm sind weg.

## 0.3.0 (2026-10-11), Phase 2

- Neue Kommandozeile `georep`: `bootstrap`, `run`, `steps`, `status`, `export`, `regress`; Schritte werden
  übersprungen, wenn Eingaben, Settings, Code und Schema unverändert sind, und sagen sonst, warum sie laufen.
- Konfiguration in TOML: `defaults.toml` im Paket mit Begründungen, `settings.toml` und `settings.local.toml`
  im Arbeitsverzeichnis, Umgebungsvariablen `GEOREP_*`. Daten und Cache liegen, wo man sie hinlegt.
- `data/` heißt `reference/` und wird nur gelesen; Läufe schreiben nach `data_root`.
- Die Offline-Kette rechnet in Polars und schreibt Parquet; die Ergebnisse sind identisch mit denen der Arbeit.
- OParl-Antworten werden gegen ein typisiertes Modell geprüft; eine echte Antwort liegt als Fixture bei.
- Notebook nutzt `georep.analysis.regression`; pandas und scikit-learn sind keine direkten Abhängigkeiten mehr.

## 0.2.0 (2026-10-11), Phase 1

- Kein Lauf zerstört mehr Daten: alle Schreibvorgänge atomar; Schritte verweigern leere Ergebnisse
  und fehlende Eingaben; `prep_papers` überschreibt den Korpus nicht mehr mit leeren oder weniger Texten.
- Netz: Timeout 180 s, Wiederholung mit Backoff, User-Agent. Der PDF-Download läuft bei Fehlern weiter
  und berichtet, wie viele Dateien geladen, übersprungen und fehlgeschlagen sind; Antworten ohne PDF-Kopf
  werden abgewiesen. Der Metadaten-Download speichert nach jeder Seite und bricht laut ab.
- Wahlergebnis-CSV wird byteweise gespeichert; Umlaute hängen nicht mehr von geratenem Encoding ab.
- Invertierter Index nach Begriff sortiert; zwei Läufe schreiben dieselben Dateien.
- Wikidata-Entität und Sprache kommen aus der Konfiguration; Log-Level über `GEOREP_LOG_LEVEL`
  (Standard INFO statt DEBUG).
- Neu: Paket `georep` (`io`, `http`, `errors`), 37 neue Tests.

## 0.1.0 (2026-10-11), Phase 0

- uv-Projekt auf Python 3.14 mit Lockfile; `requirements.txt` entfällt.
- Charakterisierungstests für die Offline-Kette und Tabelle 5; Mini-Fixture; vier PDF-Fixtures mit Herkunft.
- nox, pre-commit, GitHub Actions; Code mit Ruff modernisiert und formatiert, ohne Verhaltensänderung.
