# Bericht: Phase „Zeigen“ abgeschlossen (Haltepunkt Z2)

Stand 2026-11-28, `main` auf `v0.47.0`. Supervisor der Phase, für Konrad. Plan:
[../plan-zeigen-2026-11.md](../plan-zeigen-2026-11.md), Abschlusskriterium dort § 8, Meta-Plan
[../plan-vorverarbeitung-2026-11.md](../plan-vorverarbeitung-2026-11.md), § 9 Phase 5. Stand je Vorhaben
weiter in [README.md](README.md).

## 1. Ergebnis

Alle Vorhaben der Vorverarbeitung 2026-11 mit dem Urteil „bauen“ stehen auf der Seite, mit dem Prüfsatz
aus `guete.json`; dazu kamen eine neue Startseite mit Karte und Kurzfassung, die ganze Auswertung als
`details.html` und das Spaltenschema als eigene Seite. Keine bestehende Zahl hat sich still geändert: wo
sich eine Zahl änderte (H28.2 durch zwei belegte Gremienkürzel, die Zählsätze über die Gewichtungen
durch zwei neue), steht es im Entscheidungseintrag und im Commit. Jede Version lief durch `nox`, die
langsamen Tests und den CI; Worktrees, Branches, Venvs und A/B-Bäume der Phase sind entfernt. Offen
sind zwei Dinge für Konrad (§ 7): der Blick auf die Startseite (ZS2) und die Rückbauentscheidung zu 20.

## 2. Endzustand je Vorhaben (Abschlusskriterium § 8)

| Nr. | Vorhaben | Endzustand | Wo |
|---|---|---|---|
| 11 | Struktur der Dokumente | gebaut und gezeigt | Download `dokumente_kopf` (`v0.36.0`, Punkt 89) |
| 12 | Kennungen und Beträge | gebaut und gezeigt | Download `kennungen` (`v0.36.0`, Punkt 89) |
| 13 | Dubletten | verworfen | Punkt 84 |
| 14 | Vorgänge | gebaut und gezeigt | `vorgaenge.html` und Dialog-Haken (`v0.38.0`, Punkt 91) |
| 15 | Dokumentfunktion, gemeinsame Anträge | gebaut und gezeigt | `akteure.html` (`v0.35.0`, Punkt 88) |
| 16 | Ortsbezug | gebaut und gezeigt | Gewichtungen `ortsbezug`, `stelle` (`v0.44.0`, Punkt 97) |
| 17 | Zeit und Neuigkeiten | gebaut und gezeigt | `zeit.html` mit Feeds (`v0.37.0`, Punkt 90) |
| 18 | Einbettungen, Ähnlichkeit | gebaut und gezeigt | ähnliche Dokumente im Dialog (`v0.43.0`, Punkt 96) |
| 19 | Politikfelder (CAP) | gebaut und gezeigt | `themen.html`, CC BY-NC-SA 4.0 (`v0.47.0`, Punkt 100) |
| 20 | Kurzfassungen | gebaut und bewusst nicht gezeigt | Punkt 83; Rückbau fällig (§ 7) |
| 21 | Geld auf der Karte | übergeben | Stufe 1, [README.md](README.md); Plan der Phase § 10 |
| 22 | Bedarf und Aufmerksamkeit | gebaut und gezeigt | `bedarf.html` (`v0.42.0`, Punkt 95) |
| 23 | Textübernahme | verworfen | Punkt 85; Neumessung als `docs/todo.md`, Punkt 10 |
| 24 | Anfragen als Kontrolle | übergeben | Umbaurunde, Frage 41 |
| 25 | Wahlprogramme | übergeben | Stufe 1, [25-quellen.md](25-quellen.md) |
| 26 | Beschlusslage | gebaut und gezeigt | `vorgaenge.html` und Dialog (`v0.46.0`, Punkt 99) |
| 27 | Personen und Mandatstyp | übergeben | Stufe 2 und 3, Fragen 43 und 44 |
| 28 | Abstimmungen | Ebene A gebaut und gezeigt; Ebene B übergeben | `akteure.html#abstimmungen` (`v0.45.0`, Punkt 98); Frage 40 |
| 29 | Anwendungen für die Ratsarbeit | übergeben | Stufe 1, zuletzt |

Dazu, nicht im Kriterium: die Startseite und `details.html` (`v0.39.0` und `v0.40.0`, Punkte 92 und 93)
und `spalten.html` (`v0.41.0`, Punkt 94).

## 3. Budgets (Plan § 6), gemessen auf Pages am 2026-11-28

| Was | Grenze | gemessen |
|---|---|---|
| Startseite `index.html` | 150 000 Byte, Ziel 120 000 | 87 604 bis 93 636 |
| `details.html` | 1 000 000; Phase höchstens 30 KB über 937 528 | 935 773 (Hauptperiode), also 1 755 Byte unter dem Stand vor der Phase |
| jede Unterseite | 500 KB | höchstens 242 500 (`bedarf.html`) |
| Unterseiten je Profil zusammen | 1 MB | Hauptperiode 769 KB (`akteure`, `vorgaenge`, `zeit`, `bedarf`, `themen`, `spalten`; ohne `karte.html` mit 238 KB, die älter ist als die Phase) |
| nachgeladene Dialogdateien je Profil | 1,5 MB | Hauptperiode 1,14 MB (`aehnlich.json` 911 KB, `beschluesse.json` 134 KB, `vorgaenge.json` 95 KB) |
| `data/karte.json` | 500 000 | höchstens 448 872 (2014–2020) |
| Pages-Lauf | 8 Minuten | 4:24 bis 6:38 in den letzten zehn Läufen |
| Pakete | rund 171 MiB, hart 180 | 168,9 MiB in 21 Paketen |

## 4. Validierung

- Jede Seite nennt je Vorhaben, wie geprüft wurde, mit den Modellen je Rolle (V3, Punkt 87); nur
  Kennzahlen mit `alpha_genuegt = true` stehen da.
- Neue Messungen nach Frage 19 (Kodierer B ein anderes Modell): die Prüfstichprobe von 14 (50 von 50,
  A und Schlichtung Opus, B Sonnet) und die Prüfung der Klasse `OVA` für 22 (99 von 100 einig, α 0,000,
  darum nach der vorab festgelegten Regel keine geprüfte Präzision auf der Seite; Rückstand 40).
- Geprüft ist je Vorhaben nur, wo gemessen wurde; andere Perioden und Mönchengladbach heißen auf der
  Seite so (Gültigkeitsregel § 8). Für 19 ist die Stichprobe je Periode aus Frage 46 nicht gezogen.

## 5. Abweichungen vom Plan, mit Grund

- **Startseite** (Konrad, 2026-11-27): neu in der Phase, Prototyp und Haltepunkt ZS1 entfielen, weil
  Konrad die Fragen § 10 des Startseitenplans vorab beantwortet hatte.
- **Stufe 2 und 3 in einem Bau** für 16, 28 und 19 (Ressourcen); jeder schrieb vorher sein § 10.
- **`themen.html` ohne Karte**, damit die Unterseiten der Hauptperiode unter 1 MB bleiben.
- **Zahlen, die sich änderten**: H28.2 rechnet seit `v0.46.0` 41 von 458 statt 41 von 389 Anträgen
  (Kürzel `gr/400224` und `gr/65`, Nachtrag zu Punkt 98), bleibt bestätigt; die Zählsätze über die
  Gewichtungen sagen seit `v0.44.0` 28 statt 26 (ohne die Wahlbezirke 1 und 10: 9 statt 8, durch die
  explorative Variante `stelle`); in Mönchengladbach entfällt der Satz K2 der Kurzfassung (22 % Text).
- **Netz**: ein Probeabruf der Gebäudereferenzen für die Startseite (48 s). Ein Bau-Agent von 28 hat
  einmal `pytest` ohne Marker-Filter gestartet; ob dabei der Netztest lief, ist nicht feststellbar. Die
  späteren Bau-Agenten bekamen die Regel ausdrücklich.
- **GPU**: einmal 88 Sekunden für 19, unter der Sperre.

## 6. Versionen und Aufwand

15 Versionen (`v0.33.0` bis `v0.47.0`), Entscheidungspunkte 86 bis 100, 167 Commits auf `main` seit
`v0.32.1`. Je Vorhaben ein Bau-Agent in einem eigenen Worktree, Reviews am Diff, an den Fotos und am
A/B-Bau durch den Supervisor (bei 15 und 14 mit eigenen Review-Runden), Kodier-Agenten für 14 und 22.

## 7. Offen für Konrad

1. **ZS2: die Startseite ansehen** (<https://konradvoelkel.github.io/geographic-representation-dus/>);
   danach die Erweiterungen E1 bis E5 nach Antworten (Startseitenplan § 9).
2. **Rückbau von Vorhaben 20** (Plan § 8, Rückbauregel): der Schritt ist in allen Profilen aus, und
   nach der Regel bleibt er nur, wenn `docs/todo.md`, Punkt 19 (Codebuch Fassung 2) einen Termin hat.
   Er hat keinen. Also entweder ein Termin für Fassung 2, dann bleibt 20 bis dahin, oder der Ausbau
   (Code, Tests, Settings-Block; Messdokument und Punkt 83 bleiben).

## 8. Übergeben

- Die Vorhaben in § 2 mit „übergeben“ und der Plan der Phase § 10 („Nicht in dieser Phase“).
- Neu im Rückstand aus dieser Phase: 37 (allgemeine Wörter im Wörterbuch Mönchengladbachs), 38 (Satz
  zur Wörterbuchgröße erst ab r = 0,5), 39 (Downloadtabelle auf schmalen Schirmen), 40 (α bei fast
  konstanten Labels), 41 (Literatur der Phase); dazu offen aus den Reviews 12 (g) und 15 (a) bis (c).
- Der Literaturabschnitt der Seite ist nicht um die Quellen der Phase ergänzt (CAP, die WZB-Studie zu
  Anträgen der AfD, Robinson 1950); das braucht die Prüfung nach `literatur.toml` und steht als
  Rückstand 41.

## 9. Lehren für die nächste Phase

- Bau-Agenten teilen das Scratchpad der Sitzung; zwei haben sich am 2026-11-27 Dateien überschrieben.
  Jeder bekommt einen eigenen Unterordner.
- Eine Hintergrundschleife, die auf „passed“ wartet, endet bei `pytest -q` nie. Drei solche Schleifen
  liefen bis zu 23 Stunden; gewartet wird auf einen Exit-Code, den der Lauf selbst schreibt.
- Laufen Bau-Agenten parallel, merged jeder `main` vor seinen Abschlussprüfungen; die Konflikte waren
  fast nur Anhänge an derselben Stelle (Schnappschuss von `georep steps`, Downloadzählungen).
- Ein Prüfsatz mit α braucht Streuung; eine Stichprobe nur aus einer Klasse kann α nicht tragen
  (Rückstand 40).
