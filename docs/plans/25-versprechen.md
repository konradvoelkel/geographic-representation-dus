# Vorhaben 25: Wahlprogramme und Versprechen — Messplan Stufe 1

**Stand 2026-11-29: Plan, nichts gemessen.** Ersetzt das überholte Briefing (Meta-Plan § 11 „25“). Quellen und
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
