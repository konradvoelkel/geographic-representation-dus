# Vorhaben 25: Wahlprogramme und Versprechen — Messplan Stufe 1

**Stand 2026-11-29: Stufe 1 begonnen, Regeln in § 9 vorab festgelegt (vor Extraktion und Kodierung).** Ersetzt das überholte Briefing (Meta-Plan § 11 „25“). Quellen und
Bestand: [25-quellen.md](25-quellen.md) (24 Programme, 3 Vereinbarungen, Texte nur lokal unter
`fremddaten/programme/`, urheberrechtlich geschützt). Eingaben auf `main`: 14 (Vorgänge), 18 (Einbettungen,
Nachbarn), 26 (Beschlusslage), 15 (gemeinsame Anträge, Urheber). Lehren aus 21 sind eingearbeitet (§ 6).

## 1. Frage und Umfang

Welche **Zusagen** der Programme und der Kooperationsvereinbarung tauchen in Anträgen und Beschlüssen auf?
Vorab festgelegt und verengt: **Hauptperiode 2020–2025** (Programme 2020 von CDU, SPD, GRÜNE, FDP, LINKE, Volt,
TIERSCHUTZ hier!; Kooperationsvereinbarung CDU/GRÜNE vom Januar 2021; 83 von 90 Sitzen). 2014 und 2025 folgen nur,
wenn 2020 besteht. Die Nähe der Programme zueinander (Vergleich mit den gemeinsamen Anträgen aus 15) ist
**ausgesetzt**, bis die Zuordnung steht; die Erfüllung nach Thomson u. a. (2017) wird nur auf Kodierbarkeit
geprüft (Teil d), nicht ausgewertet.

## 2. Verfahren (vorab festgelegt)

1. **Zusagen extrahieren**: je Dokument Absätze (lokal, nach Seitengrenzen), ein lokales Modell (qwen3.6:27b)
   schlägt je Absatz null bis drei Zusagen vor („konkretes Vorhaben, das die Partei oder die Kooperation tun
   will“, nicht Haltung, nicht Rückblick); Ausgabe: Absatzkennung, Zusage in einem Satz (eigene Worte des Modells,
   nur lokal gespeichert), Politikfeld (19).
2. **Kandidaten**: je Zusage die 10 nächsten Anträge und Beschlussvorlagen der Hauptperiode über die
   Einbettungen (18, hybrid mit BM25); Urheber zählt nicht, nur Inhalt.
3. **Zuordnung**: ein Paar (Zusage, Vorgang) gilt als **Treffer**, wenn der Vorgang die Zusage ganz oder in
   einem klar abgrenzbaren Teil umsetzen oder anstoßen will. Stufen „ja / teilweise / nein“.
4. Kodierung der Erfüllung (Thomson u. a.: erfüllt, teilweise, nicht, nicht entscheidbar) **nur** an 30 Treffern.

## 3. Messung (`docs/plans/25-versprechen-messung.py`, rechnet jede Zahl nach)

| Teil | Was | Zahl |
|---|---|---|
| a Umfang | Zusagen je Dokument und Partei; Anteil Absätze mit Zusage; Ausreißer | Zahlen je Dokument |
| b Extraktion | 100 Absätze (Seed): Absatz enthält die vorgeschlagene Zusage und ist keine Haltung | Präzision, Wilson |
| c Zuordnung | **100 Paare**, geschichtet nach Rang (1, 2–3, 4–10) und Partei; dazu **20 Kontrollpaare** (Zusage mit zufälligem Vorgang desselben Politikfelds), unter die die Kodierer gemischt sehen | Präzision der Treffer, α, Quote „ja“ der Kontrollpaare |
| d Erfüllung | 30 Treffer nach Thomson | α, Anteil „nicht entscheidbar“ |
| e Recall | 30 Anträge der Kooperationspartner: steht eine passende Zusage in Programm oder Vereinbarung und findet das Verfahren sie in den Top 10? | Recall, nur Größenordnung |

Kodierung (F4): zwei lokale Modelle (qwen3.6:27b, gemma4 mit **Pflichtwahl und einer Kontrollfrage**, siehe
§ 6), Schlichtung und eine blinde Gegenprüfung von 20 Fällen durch Claude mit **vollem** Ausschnitt; Codebuch
und Labels unter `validierung/25-versprechen/`.

## 4. Kriterium (vorab)

**Bauen**, wenn die Präzision der Zuordnung (Teil c, „ja“ und „teilweise“ gezählt, „teilweise“ halb in der
strengen Variante) **≥ 0,8** und α der Kodierer **≥ 0,7** (Teil c), die Extraktion (Teil b) **≥ 0,8** und die
Kontrollpaare höchstens 15 % „ja“ ergeben. Teil d entscheidet nur über den Umfang der Anzeige: α < 0,67 heißt
**keine Erfüllung auf der Seite**, nur „taucht auf“. Eine Umbaurunde nach der Entscheidungsregel (Regel der
Kandidaten oder der Absatzbildung), danach verwerfen.

## 5. Bau und Anzeige, falls bestanden (Gliederung)

Beitrag `pledges` → `processed/zusagen_vorgaenge.parquet` (Zusagekennung, Dokument, Partei, Vorgang, Stufe,
Rang; **ohne Zusagetext**). Unterseite `versprechen.html` mit Zahlen je Partei und Periode; die Zusagen selbst
bleiben lokal (Urheberrecht), die Seite zeigt Zählungen, Politikfelder und Links auf Vorgänge, keine Zitate.
Gleiche Darstellung für alle Parteien; Parteien ohne Programm heißen „kein Programm gefunden“, nicht „keine
Zusagen“. Budgets wie die anderen Unterseiten.

## 6. Risiken und was aus 21 folgt

- **Kodierer B sagt „ja“** (21: 93 von 100). Darum Kontrollpaare im Strom, Pflichtwahl mit Gegenfrage („Welches
  Detail der Zusage fehlt im Vorgang?“) und die Prüfung, ob das Verfahren nur an den Kontrollpaaren scheitert.
- **Die Messeinheit muss eindeutig sein**: ein Paar, ein Ausschnitt; Teilbeträge und Teilzusagen sind das
  Fehlerbild von 21, hier „teilweise“ als eigene Stufe.
- **Ausschnitt nicht kürzen** bei der Gegenprüfung (21: 700 Zeichen waren zu knapp).
- **Urheberrecht**: nichts Wörtliches auf die Seite oder ins Repo; Zusagesätze nur lokal, Paketdaten nur Kennungen.
- **Parteien ohne Programm** (Freie Wähler, Klimaliste, 2014 Linke und AfD): fehlen, werden benannt, nicht gefüllt.
- **Beschluss ≠ Umsetzung**: Treffer heißt „taucht auf“, nicht „erfüllt“.

## 7. Fragen an Konrad (vor Stufe 1)

1. Darf die Seite je Zusage ein **Stichwort in eigenen Worten** zeigen, oder nur Zählungen? Annahme ohne
   Antwort: nur Zählungen.
2. Hauptperiode 2020–2025 zuerst, 2014 und 2025 nur nach Bestehen. Annahme ohne Antwort: ja.

## 8. Aufwand

Ein Bau-Agent (Sonnet) für Skript, Codebuch, Stichprobe; Extraktion und Kodierung lokal über ollama (GPU frei,
unter `gpu.lock`); Claude nur für Schlichtung und Gegenprüfung. Kein Netz.

## 9. Vorab festgelegt vor der ersten Extraktion (2026-11-29)

Konrad hat die Fragen aus § 7 so beantwortet, wie die Annahmen lauten: **nur Zählungen auf der Seite**, **Hauptperiode
2020 bis 2025 zuerst**. Der Bau-Agent führt Stufe 1 aus (Sonnet 5.5); Skript `docs/plans/25-versprechen-messung.py`,
Kodierer `docs/plans/25-versprechen-kodierer.py`, Codebücher Fassung 1 unter `validierung/25-versprechen*/`. Dieser
Abschnitt steht im Commit vor jeder Extraktion und Kodierung; nach dem Blick auf Daten ändert sich nichts außer in
einer dokumentierten Umbaurunde nach der Entscheidungsregel (§ 4).

**Dokumente (Teil a bis e).** Acht: Langfassungen 2020 von CDU, SPD, GRÜNE, FDP, LINKE, Volt, TIERSCHUTZ hier! und die
Kooperationsvereinbarung CDU/GRÜNE vom Januar 2021. Kurzfassungen (SPD, LINKE) bleiben draußen, sie wiederholen die
Langfassung. Kennungen `cdu20`, `spd20`, `gruene20`, `fdp20`, `linke20`, `volt20`, `tsh20`, `koop21`.

**Absätze.** Je Seite (`\f`), Silbentrennung entfernt, Seitenzahlen und Kopfzeilen (gleiche kurze Zeile auf mindestens
5 Seiten) gestrichen; Blöcke an Leerzeile oder Aufzählungszeichen, Blöcke unter 250 Zeichen mit dem folgenden derselben
Seite verbunden, Blöcke über 900 Zeichen an Satzgrenzen geteilt; Absätze unter 80 Zeichen oder mit weniger als der Hälfte
Buchstaben fallen weg. Kennung `<dok>-s<Seite>-<lfd>`.

**Extraktion.** `qwen3.6:27b` über die Modellnaht (F5), ohne Denkspur, Temperatur 0, Prompt `25-zusagen-1` (Regeln im
Skript, `REGELN`): null bis drei Zusagen je Absatz, je ein Satz in eigenen Worten und ein CAP-Hauptthema. Zusagetexte
liegen nur lokal. Ein Absatz mit unlesbarer Antwort zählt in Teil a als „unlesbar“ und wird nicht wiederholt.

**Kandidaten (Teil c).** Anfrage ist der Zusagesatz. Hybrid (BM25 und Einbettung, RRF, `rrf_k` 60, Tiefe 100) über die
Einheiten von Vorhaben 18, eingeschränkt auf Dokumente mit Instrument Antrag, Haushaltsantrag, Änderungsantrag,
Prüfauftrag oder Beschlussvorlage (Vorhaben 15); je Vorgang (14) zählt das bestplatzierte Dokument, die Rangzahl zählt
Vorgänge; Tiefe 10. Die Partei des Antrags zählt nicht.

**Stichproben (Seeds über `georep.validation.sample.rank`, SHA-256; „gleich viele je Schicht“ nach `allocate`).**
- b: 100 Zusagen (je Absatz die erste), Schicht = Dokument (8 Schichten), Seed 2501.
- c: 100 Paare, Schicht = Rangband (1, 2 bis 3, 4 bis 10) × Dokument (24 Schichten), Seed 2502; **20 Kontrollpaare**
  (Zusage mit zufälligem Vorgang desselben Politikfelds, nicht unter ihren zehn Kandidaten; Politikfeld der Zusage vom
  Extraktionsmodell, des Vorgangs aus Vorhaben 19; Seed 2512) in eigener Schicht „kontrolle“, die Kodierer sehen sie
  gemischt und unmarkiert. Kodiert wird an 120 Einheiten.
- Gegenprüfung: 20 der 120 Einheiten, Seed 2505, blind durch den Bau-Agenten mit dem vollen Ausschnitt.
- d: 30 Treffer (Endlabel ja oder teilweise unter den 100 regulären Paaren), gezogen mit Seed 2503. Reichen sie
  nicht: Paare der Rangbänder 1 und 2 bis 3 außerhalb der Stichprobe werden nachgezogen (Seed 2523, je Runde 40, gleich
  viele je Dokument, nur A und B kodieren Teil c), bis 30 Treffer da sind; als Treffer zählt dort, wenn A und B beide ja
  oder teilweise sagen.
- e: 30 Anträge (Instrument Antrag oder Haushaltsantrag, Urheber Fraktion mit Partei CDU und/oder GRÜNE, ab 2021-01-19),
  Seed 2514; je Antrag die 12 nächsten Absätze von CDU 2020, GRÜNEN 2020 und Vereinbarung 2021 (Einbettung und BM25, RRF,
  **unabhängig** vom Zuordnungsverfahren: alle Absätze, nicht nur die extrahierten Zusagen); Einheit (Absatz, Antrag),
  kodiert mit A, B und Schlichtung (nur Paare, bei denen mindestens ein Kodierer ja sagt); ein Antrag **hat eine passende
  Zusage**, wenn ein Paar das Endlabel ja trägt.

**Maße.**
- a: Zusagen und Absätze je Dokument und Partei, Anteil Absätze mit Zusage, unlesbare Antworten, Ausreißer (Dokument mit
  mehr als dem Doppelten oder weniger als der Hälfte des Medians der Dichte Zusagen je 1 000 Wörter).
- b: Präzision der Extraktion = Anteil `zusage = ja` (Endlabel), hochgerechnet (Gewichte N_h/n_h, Kish n_eff, Wilson),
  roh daneben; α der Kodierer.
- c: Präzision der Zuordnung = Anteil Treffer (Endlabel ja oder teilweise) an den 100 regulären Paaren der Ränge 1 bis
  10, hochgerechnet wie b; die **strenge Variante** zählt teilweise halb. Daneben je Rangband. α nominal über alle 120
  Einheiten (ja / teilweise / nein). Kontrollpaare: Anteil ja (Endlabel); je Kodierer die Quote „ja“ unter ihnen.
- d: α nominal der Erfüllung, Anteil nicht entscheidbar; kein Urteil über das Bauen.
- e: Recall = Anteil der Anträge mit passender Zusage, bei denen das Verfahren den Vorgang des Antrags unter den zehn
  Kandidaten **einer** Zusage findet, die aus einem der Absätze mit Endlabel ja extrahiert wurde; dazu, wie viele der
  Absätze mit ja keine extrahierte Zusage tragen. Nur Größenordnung, Wilson-Intervall.

**Urteil (§ 4 präzisiert).** Das Kriterium bezieht sich auf die Präzision der Zuordnung **in der milden Variante** (ja und
teilweise, alle Ränge 1 bis 10, hochgerechnet; Punktschätzung, Intervall genannt); die strenge Variante steht daneben. **Bauen**,
wenn zugleich: Präzision ≥ 0,8, α der Kodierer in Teil c ≥ 0,7, Präzision der Extraktion (b) ≥ 0,8 und höchstens 15 % der
Kontrollpaare mit Endlabel ja. Sonst **umbauen** (eine Runde, § 4), danach verwerfen. Teil d: α < 0,67 heißt keine
Erfüllung auf der Seite. Die Umbaurunde wird in Stufe 1 nur entworfen, nicht ausgeführt.

**Kodierer.** A `qwen3.6:27b`, B `gemma4:latest` (Konrad, 2026-11-29: lokale Modelle, wie Vorhaben 21), Temperatur 0, ohne
Denkspur, über die Modellnaht, unter `gpu.lock`. B und A müssen vor der Wahl die Gegenfrage beantworten („Welches Detail
der Zusage fehlt im Vorgang?“) und dürfen nicht „unklar“ sagen (Pflichtwahl). Schlichtung der Uneinigen und
Gegenprüfung durch den Bau-Agenten (Claude Sonnet 5.5), kein menschlicher Goldstandard.

