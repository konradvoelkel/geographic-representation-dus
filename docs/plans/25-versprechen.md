# Vorhaben 25: Wahlprogramme und Versprechen — Messplan Stufe 1

**Stand 2026-11-30: Stufe 1 gemessen (Hauptperiode 2020 bis 2025), Urteil umbauen (§ 12), Umbaurunde gelaufen (§ 15, § 16): verworfen, weil α 0,635 unter 0,7 liegt.** Die §§ 1 bis 8 sind der Messplan, § 9 die vor Extraktion und Kodierung festgelegten Regeln (Commit 50ce82a); die §§ 10 bis 14 tragen die Messung. Ersetzt das überholte Briefing (Meta-Plan § 11 „25“). Quellen und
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

## 10. Datenlage und Teil a: Umfang (Hauptperiode, 2026-11-29)

Skript `docs/plans/25-versprechen-messung.py` (`uv run python -I docs/plans/25-versprechen-messung.py auswertung`; jede Zahl
unten kommt aus seiner Ausgabe), Kodierer `docs/plans/25-versprechen-kodierer.py`. Texte, Absätze, Zusagesätze und Aufträge liegen
nur lokal unter `messdaten/25-versprechen/` und `messdaten/kodierung/25-versprechen*/` (urheberrechtlich geschützt); im Repo stehen
Kennungen, Hashes (SHA-256 von `absaetze.parquet` und `zusagen.parquet` in `stichprobe.json`, zwölf Stellen je Absatz in
`stichprobe.csv`) und Labels.

**Extraktion.** `qwen3.6:27b`, Prompt `25-zusagen-1`, 1 994 Absätze (acht Dokumente), 5 340 s. **3 558 Zusagen** aus 1 671 Absätzen (83,8 %),
94 unlesbare Antworten (4,7 %, nicht wiederholt). Der Extraktor ist großzügig: fast jeder Absatz trägt mindestens eine Zusage, die
Dichte liegt außer bei TIERSCHUTZ hier! bei 19 bis 27 je 1 000 Wörter.

| Dokument | Absätze | mit Zusage | Zusagen | je 1 000 Wörter | unlesbar |
|---|---|---|---|---|---|
| CDU 2020 | 256 | 224 (87,5 %) | 503 | 26,9 | 9 |
| SPD 2020 | 289 | 232 (80,3 %) | 536 | 20,0 | 19 |
| GRÜNE 2020 | 445 | 353 (79,3 %) | 716 | 20,1 | 35 |
| FDP 2020 | 229 | 204 (89,1 %) | 490 | 22,7 | 5 |
| LINKE 2020 | 92 | 73 (79,3 %) | 169 | 19,5 | 5 |
| Volt 2020 | 158 | 126 (79,7 %) | 238 | 18,8 | 9 |
| TIERSCHUTZ hier! 2020 | 31 | 12 (38,7 %) | 17 | 8,6 (**Ausreißer**, unter der Hälfte des Medians 20,1) | 2 |
| Vereinbarung CDU/GRÜNE 2021 | 494 | 447 (90,5 %) | 889 | 26,3 | 10 |

Kandidaten: 35 580 Paare (3 558 Zusagen × 10 Vorgänge). Parteien ohne Programm (Freie Wähler, Klimaliste, Die PARTEI 2020, AfD 2020)
fehlen und sind benannt (§ 6); der Befund bei TIERSCHUTZ hier! kommt aus einem kurzen Fließtext in Forderungsform („Wir fordern: ...“),
den der Extraktor oft nicht als Vorhaben der Stadt liest.

## 11. Teile b bis e

Kodierer A `qwen3.6:27b`, B `gemma4:latest`, Schlichtung und Gegenprüfung `claude-sonnet-5-5`; Labels, README und `guete.json` je Teil unter
`validierung/25-versprechen-zusagen/` (b), `25-versprechen/` (c), `25-versprechen-erfuellung/` (d), `25-versprechen-recall/` (e). Kein
menschlicher Goldstandard; die Zahlen gelten mit dem Vermerk aus `docs/validierung.md`, § 1.

**b Extraktion** (100 Zusagen, acht Schichten, Seed 2501). Präzision (Endlabel `zusage = ja`) **88 von 100 = 0,880** (Wilson 0,802 bis 0,930),
hochgerechnet **0,869** (0,773 bis 0,928; n_eff 73,1, N 1 671). α der Kodierer **0,045** (κ 0,128, gleich 79 von 100): A sagt in 98, B in 77
von 100 Fällen ja, die Prävalenz ist so hoch, dass α fast nichts misst; A ist zudem dasselbe Modell wie der Extraktor. Gründe bei nein (12):
unbestimmt 5, andere Ebene 3, Haltung 2, Rückblick 1, nicht im Absatz 1. Je Dokument ja von n: CDU 12/13, SPD 13/13, GRÜNE 9/13, FDP 12/12,
LINKE 10/12, Volt 11/12, TIERSCHUTZ 10/12, Vereinbarung 11/13. In 44 Fragen (23 Einheiten) waren A und B uneinig; die Schlichtung entschied sie.

**c Zuordnung** (100 reguläre Paare in 24 Schichten, Seed 2502, dazu 20 Kontrollpaare, Seed 2512; 120 Einheiten):

| Maß | Wert |
|---|---|
| Endlabels der 100 regulären | ja 14, teilweise 27, nein 59 |
| **Präzision, mild** (ja und teilweise), roh | 41 von 100 = 0,410 (Wilson 0,319 bis 0,508) |
| **Präzision, mild, hochgerechnet** (N_h/n_h, Kish n_eff 51,1, N 35 580) | **0,380 (0,260 bis 0,517)** |
| Präzision, streng (teilweise halb), hochgerechnet | 0,227 (0,134 bis 0,359) |
| Rangband 1 / 2 bis 3 / 4 bis 10 (mild, hochgerechnet) | 0,620 (0,420 bis 0,786) / 0,345 (0,187 bis 0,547) / 0,356 (0,207 bis 0,540) |
| **α der Kodierer** (nominal, 120 Einheiten) | **0,372** (κ 0,388, gleich 76 von 120; nur reguläre 0,320; Treffer ja/nein zusammengefasst 0,509) |
| Kodierer A / B: ja, ja oder teilweise | A 16 und 39 von 120; B 33 und 64 von 120 |
| **Kontrollpaare** (Zusage, zufälliger Vorgang desselben Politikfelds) | Endlabel ja **0 von 20** (A 0, B 1) |
| Gegenprüfung, 20 Fälle blind, voller Ausschnitt (Seed 2505) | A gleich dem blinden Urteil in 16, B in 11, das Endlabel in 17 von 20 |
| Schlichtung: Entscheidung gleich A / gleich B / drittes | 35 / 6 / 3 von 44 |

Je Dokument (milde Treffer von je 12 oder 13 Paaren): LINKE 8, SPD 8, FDP 7, GRÜNE 5, Vereinbarung 5, CDU 4, TIERSCHUTZ 2, Volt 2; je Art des Vorgangs:
Antrag 25 von 59, Beschlussvorlage 16 von 38, Beschlussvorlage der Bezirksvertretung 0 von 3. **Fehlerbild** (Schlichtung und Gegenprüfung):
(1) Berichts-, Informations- und Prüfanträge („die Verwaltung wird gebeten, zu berichten ...“) zum Thema einer Zusage: gleiches Thema, keine
Handlung; (2) ein Vorgang an einem Ort oder für eine Einrichtung zu einer stadtweiten Zusage (teilweise, nicht ja); (3) Vorgänge mit demselben
Politikfeld, aber anderem Gegenstand (Radverkehr gegen Fahrradständer, Kita-Fachkräfte gegen Kita-Planung). B vergibt ja oder teilweise in 64 von 120 Fällen,
A in 39; die Pflichtwahl mit Gegenfrage hat B nicht auf das Niveau von A gebracht (in Vorhaben 21 sagte B in 93 von 100 ja, hier in 33 von 120), aber
die Kontrollpaare sind rein: das Verfahren scheitert nicht an den Kontrollpaaren.

**d Erfüllung** (30 Treffer: 41 Treffer unter den 100 regulären Paaren, 30 gezogen mit Seed 2503, kein Nachziehen nötig). Endlabels: teilweise 20, nicht entscheidbar 5,
nicht 4, erfüllt 1. **α 0,588** (κ 0,583, gleich 24 von 30), nicht entscheidbar 16,7 %. α liegt unter 0,67: **keine Erfüllung auf der Seite**
(§ 4). Die meisten Treffer sind Anträge, Prüfaufträge und Teilschritte, die „teilweise“ geben; die Beschlusslage nennt in 22 von 30 Fällen einen Beschluss (beschlossen oder geändert beschlossen).

**e Recall** (30 Anträge der Kooperationspartner ab 2021-01-19, 360 Paare mit je 12 Absätzen aus CDU 2020, GRÜNEN 2020 und Vereinbarung 2021, Seed 2514).
α der Kodierer 0,334 (κ 0,357, gleich 320 von 360; B sagt ja bei 53 Paaren, A bei 13). Endlabel ja bei 15 Paaren; **9 von 30 Anträgen** haben eine passende Zusage.
**Recall 6 von 9 = 0,667 (Wilson 0,354 bis 0,879)**: bei den drei verfehlten steht die Zusage unter den extrahierten, der Vorgang aber nicht unter ihren zehn
Kandidaten; kein Absatz mit ja blieb ohne extrahierte Zusage. Nur die Größenordnung, neun Anträge sind wenig; dass nur ein Drittel der Anträge der Kooperationspartner
eine passende Zusage hat, ist selbst ein Befund (Anträge sind meist kleinteilig und lokal, die Programme grob).

## 12. Urteil

**Kriterium (§ 4 mit § 9): Präzision der Zuordnung ≥ 0,8, α in Teil c ≥ 0,7, Präzision der Extraktion ≥ 0,8, Kontrollpaare höchstens 15 % ja.**
Präzision der Zuordnung **nicht bestanden** (0,380, obere Grenze 0,517; im besten Rangband 0,620), α **nicht bestanden** (0,372); Extraktion bestanden (0,869; α der
Kodierer dort ohne Aussage wegen der Prävalenz), Kontrollpaare bestanden (0 von 20). **Urteil: umbauen** (eine Runde nach der Entscheidungsregel, danach verwerfen).
Teil d: α 0,588, also keine Erfüllung. Die Umbaurunde ist nicht ausgeführt (Frage 52 in `fragen-2026-11.md`); es wird nichts gebaut, kein Bauplan geschrieben.

Was die Zahlen sagen: Das Verfahren findet zu jeder Zusage zehn Vorgänge desselben Politikfelds, aber nur etwa jeder dritte ist eine Umsetzung oder ein Anstoß (schon in Rang 1 nur 0,62). Das ist kein Mangel der Extraktion, sondern der Kandidatenregel: ein Antrag auf einen Bericht zum Thema oder eine Maßnahme an einem
Ort ist semantisch nah an der Zusage, aber keine Umsetzung. Die Kodierung ist dazu mit zwei lokalen Modellen nicht scharf genug (α 0,37; A streng, B großzügig, die
Schlichtung folgte in 35 von 44 Fällen A). Dass die Kontrollpaare alle nein sind, zeigt, dass beide Kodierer ein Paar ohne Bezug erkennen; die Unschärfe liegt bei
„ja“ gegen „teilweise“ gegen „nein“ bei verwandten Vorgängen.

## 13. Entwurf der Umbaurunde (nicht ausgeführt, Konrad entscheidet)

Die Hinweise stammen aus Runde 1 und sind darum nur eine Hypothese, die eine frische Stichprobe prüfen muss. Eine Regeländerung nach Sicht der Daten ist nur als diese
dokumentierte Runde erlaubt (§ 4); die Extraktion (Teil b) bleibt unverändert.
1. **Kandidatenregel** (Regel der Kandidaten, § 4): (a) Rang 1 bis 3 statt 1 bis 10 (die Bänder 4 bis 10 sind mit 0,356 so schlecht wie Rang 2 bis 3, der Nutzen je zusätzlichem
   Kandidaten ist klein); (b) Berichts-, Informations- und Einladungsanträge ausschließen (Instrument `berichtsantrag` und Anträge, deren Antragstext nur um Bericht, Vorstellung,
   Information oder Einladung bittet; als Wortregel vor der Ziehung festzulegen); (c) als zweite Stufe ein lokales Modell, das die Paare von (a) und (b) nach dem Codebuch
   von Teil c mit der Gegenfrage beurteilt und nur „ja“ weitergibt (Kosten: 3 558 Zusagen × 3 Kandidaten rund 10 700 Paare, bei etwa 3 s je Paar rund 9 GPU-Stunden unter `gpu.lock`).
   Das Kriterium bleibt, die Präzision wird an einer frischen Stichprobe (Seed 2602) hochgerechnet.
2. **Kodierer**: zwei stärkere Modelle (Opus und Sonnet, Handbuch § 3) statt `qwen3.6:27b` und `gemma4:latest`, falls α ≥ 0,7 gemessen werden soll; mit den lokalen Modellen ist ein
   α unter 0,5 zu erwarten (hier 0,37, mit Treffer ja/nein zusammengefasst 0,51). Dazu Codebuch Fassung 2: „teilweise“ nur bei einem benannten abgrenzbaren Teil (Ort, Zielgruppe, Schritt),
   Berichtsanträge ausdrücklich nein, Beispiele aus Runde 1 (erfunden oder in eigenen Worten, nie wörtlich).
3. Teil b bleibt wie gemessen (0,869); Teil d und e werden nicht wiederholt; wenn Runde 2 besteht, folgen 2014 und 2025 (§ 1).
Besteht auch Runde 2 nicht, ist das Vorhaben verworfen; die Zählung der Zusagen je Partei (§ 10) bleibt als Befund, sie braucht keine Zuordnung.

## 14. Abweichungen und offene Punkte

- **Schlichtung mit gekürzten Ausschnitten.** Die Schlichtung (44 Einheiten in c, 23 in b, 6 in d, 40 in e) sah den Absatz auf 320 bis 420 Zeichen und den Vorgang auf 650 bis 1 300 Zeichen gekürzt;
  die blinde Gegenprüfung sah den vollen Ausschnitt (3 500 Zeichen), wie verlangt. Teil e: der Absatz in 380 Zeichen, der Antrag in 420; die Schlichtung bewertete dort nur A-nein-B-ja-Fälle und vergab zwei von 40 mal ja.
- **Schlichter gleich Gegenprüfer.** Der Bau-Agent entschied die Uneinigen und kodierte die 20 Fälle der Gegenprüfung blind davor; sein Endlabel stimmt mit der blinden Kodierung in 17 von 20 Fällen überein, die
  Gegenprüfung ist also nur für A (16) und B (11) unabhängig von der Schlichtung.
- **Teil b: Schlichtung nur der strittigen Frage.** In zwei Einheiten stritten A und B nur über den Grund (beide nein); der Schlichter durfte das Nein nicht ändern, obwohl er eine davon (Open-Data) als Zusage gelesen hätte.
  A ist dasselbe Modell wie der Extraktor und stimmt ihm in 98 von 100 zu.
- **Nachziehen von Teil d entfiel** (41 Treffer, 30 gezogen). Die Stichprobe von d und e wurde wie vorab bestimmt erst nach den Labels von c gezogen und vor der Kodierung von d und e committet (Commit 729dd12).
- **Das Skript** bekam nach dem Regel-Commit den Nachzug, die Teile d und e und die Auswertung dazu und die Hilfsfunktion `paar_aufgabe`; die Regeln (§ 9) sind unverändert.
- **Offen:** Frage 52 (Umbaurunde jetzt, mit welchen Kodierern) in `docs/plans/fragen-2026-11.md`. Die Mönchengladbach-Programme sind nicht gesammelt (Frage 49), 2014 und 2025 folgen nur nach Bestehen.

## 15. Umbaurunde (Runde 2), vorab festgelegt am 2026-11-30

Konrad hat die Umbaurunde freigegeben (Frage 52) und **lokale Kodierer** verlangt (A `qwen3.6:27b`, B `gemma4:latest`; keine Claude-Kodierer); Schlichtung und blinde
Gegenprüfung macht der Bau-Agent, diesmal die Schlichtung mit dem **vollen Ausschnitt**. Festgelegt **vor der Ziehung der frischen Stichprobe** (Commit „Regeln der Umbaurunde 25
vorab“); es gibt keine zweite Umbaurunde, besteht Runde 2 nicht, ist das Vorhaben verworfen. Skript `docs/plans/25-versprechen-runde2.py`, Codebuch Fassung 2
`validierung/25-versprechen-2/codebuch.toml`. Extraktion (Teil b, 0,869) bleibt unverändert; Teil d und e werden nicht wiederholt.

**Regeländerungen (aus dem Entwurf § 13).**
1. Kandidaten: Rang 1 bis 3 statt 1 bis 10 (derselbe hybride Abruf, gleiche Zusagen).
2. Berichts-, Informations- und Einladungsvorgänge scheiden aus dem Pool aus: Titel mit Bericht, Information, Vorstellung, Einladung, Sachstand, „Stand der/des/von“ (Konstante `TITEL_BERICHT`)
   oder ein Antragsblock (400 Zeichen ab dem ersten „Antrag:“, „Beschlussdarstellung:“ oder „Beschlussvorschlag“) mit Bitte um Bericht, Vorstellung, Information, Einladung oder Auskunft (`BLOCK_BERICHT`).
3. Zweite Stufe: `qwen3.6:27b` beurteilt jedes verbleibende Paar mit einem eigenen strengen Prompt (`S2_REGELN`, Gegenfrage, Ausschnitt 2 500 Zeichen) und gibt nur `ja` weiter.
   Weil die zweite Stufe fast 10 000 Paare hätte, läuft sie **nur auf der Stichprobe**: je Dokument werden die Paare in der Folge `rank(2602, Paar)` (ohne die Paare der Stichprobe von Runde 1) der Stufe vorgelegt,
   bis das Ziel an Durchgängen erreicht ist (CDU, SPD, GRÜNE, Vereinbarung je 13, die übrigen je 12; höchstens 250 Paare je Dokument). Die Grundgesamtheit je Dokument ist die Zahl der Paare der Rang-1-bis-3-Liste;
   die Zahl der Durchgänge schätzt (Ziel − 1)/(verarbeitet − 1) · Paare (unverzerrt bei Abbruch nach dem Ziel-ten Treffer). Die Präzision wird mit diesen N_h hochgerechnet (Kish, Wilson); roh daneben.
4. Kontrollpaare wie in Runde 1 (20, Seed 2612), Gegenprüfung 20 von 120 (Seed 2615), blind, voller Ausschnitt.
5. Codebuch Fassung 2: Schärfungen (a) bis (e) im Text (Berichte nein, `teilweise` nur mit benanntem Teil, Erhalt statt Ausbau nein, Einzelobjekt gegen stadtweite Zusage teilweise, anderer Gegenstand nein).

**Kriterium unverändert (§ 4, § 9)**: Präzision der Zuordnung (mild, hochgerechnet) ≥ 0,8, α in Teil c ≥ 0,7, Kontrollpaare höchstens 15 % ja, Extraktion ≥ 0,8 (Runde 1: 0,869); sonst verworfen.
Bei Bestehen nur ein Bauplan-Entwurf (§ 5). **Bekannte Schwäche**: Stufe 2 und Kodierer A sind dasselbe Modell; ein Paar, das Stufe 2 passiert, sieht A schon mit anderem Prompt; die Endlabels entscheidet die Schlichtung.

## 16. Ergebnis der Umbaurunde und Urteil: verworfen (2026-11-30)

**Kriterium (§ 4, § 9, § 15): Präzision ≥ 0,8, α ≥ 0,7, Kontrollpaare höchstens 15 % ja, Extraktion ≥ 0,8. Die Präzision besteht, α nicht (0,635). Urteil: verworfen** (keine zweite
Umbaurunde; kein Bauplan). Kodierer lokal (A `qwen3.6:27b`, B `gemma4:latest`), Schlichtung (25 Einheiten, **voller Ausschnitt**) und blinde Gegenprüfung (20 Fälle, Seed 2615) durch den Bau-Agenten.

| Maß | Runde 1 | Runde 2 |
|---|---|---|
| Kandidaten je Zusage | 10 | 3, ohne Berichtsvorgänge, nach der zweiten Stufe |
| Paare, die die zweite Stufe passieren (geschätzt) | – | 1 337 von 10 674 (12,5 %); je Dokument 1 (TIERSCHUTZ) bis 483 (Vereinbarung) |
| Einheiten | 120 (100 + 20) | 109 (89 + 20; TIERSCHUTZ hier! trägt nur ein Paar) |
| **Präzision mild, hochgerechnet** | 0,380 (0,260 bis 0,517) | **0,977 (0,892 bis 0,995)**; roh 88 von 89 = 0,989 (Wilson 0,939 bis 0,998) |
| Präzision streng (teilweise halb) | 0,227 | 0,744 (0,611 bis 0,843) |
| Endlabels der regulären | ja 14, teilweise 27, nein 59 | ja 47, teilweise 41, nein 1 |
| **α der Kodierer** (nominal) | 0,372 | **0,635** (κ 0,634; gleich 84 von 109; nur reguläre 0,509) |
| A / B: ja oder teilweise | 39 / 64 von 120 | 89 / 91 von 109 |
| **Kontrollpaare**, Endlabel ja | 0 von 20 | 0 von 20 |
| Gegenprüfung (20, blind, voll): A / B / Endlabel | 16 / 11 / 17 | 17 / 16 / 19 |

**Befund.** Die Regeln haben getan, was § 13 vermutete: Berichtsvorgänge und die Rangbänder 4 bis 10 raus, eine strenge zweite Stufe, und die Präzision steigt von 0,38 auf 0,98. Dass sie so hoch ausfällt, hat zwei Gründe, die
das Urteil nicht ändert, aber lesen helfen: (1) die Stichprobe zieht nur Paare, die die zweite Stufe (dasselbe Modell wie Kodierer A, anderer Prompt) schon als ja bezeichnet hat; fast alle Paare sind dann auch für A und B
ja oder teilweise, 88 von 89. Die Zahl misst darum, ob die Kette aus Stufe 2 und Kodierung zu einem Urteil kommt, kaum, ob ein unabhängiges Urteil es auch täte. (2) Die Präzision gilt für die 12,5 % der Paare, die die
Stufe passieren; wie viele echte Umsetzungen sie verwirft (Recall der zweiten Stufe), ist nicht gemessen. α bleibt unter der Schwelle (0,635 gegen 0,7): nach den Kontrollpaaren liegt die Unschärfe weiter bei `ja` gegen
`teilweise` gegen `nein` bei Paaren desselben Gegenstands (Einzelobjekt gegen stadtweite Zusage, Teilschritt gegen Ganzes); mit Treffer ja/nein zusammengefasst wäre α wegen des fast leeren `nein` nicht definiert. Die Schlichtung
folgte A in 16 und B in 9 von 25 Fällen. Streng gezählt (teilweise halb) liegt die Präzision bei 0,744, also unter 0,8.

**Abweichungen.** (1) Die zweite Stufe lief nur auf der Stichprobe, nicht auf allen 10 674 Paaren (§ 15, Regel 3); die Grundgesamtheit je Dokument ist aus der Trefferrate geschätzt, die Intervalle sind
entsprechend nur Näherungen. (2) TIERSCHUTZ hier! ist mit einem Paar vertreten (46 Paare, ein Durchgang). (3) Die Kontrollpaare entstammen demselben Verfahren wie in Runde 1, aber andere Zusagen.
(4) Schlichter und Gegenprüfer sind dieselbe Instanz; das Endlabel stimmt mit dem blinden Urteil in 19 von 20 Fällen überein. (5) Kein menschlicher Goldstandard.

**Was bleibt.** Die Zählung der Zusagen je Partei (§ 10) und der Befund, dass ein Verfahren mit enger Kandidatenliste, ohne Berichtsvorgänge und mit strenger zweiter Stufe die Zuordnung sauber trifft, aber ein
unabhängiges, zwischen Kodierern reproduzierbares Urteil (α ≥ 0,7) mit lokalen Modellen nicht erreicht. Eine Seite mit Zählungen (Zusagen je Partei) bleibt möglich und braucht keine Zuordnung.


## 17. Bauplan (Stufe 2 und 3 in einem Bau), Supervisor 2026-11-30

Grundlage: Entscheidungspunkt 105 (Konrad: bauen, obwohl α 0,635 unter 0,7; vorläufig, nur Zählungen, nur Hauptperiode).
Dieser Abschnitt hat Vorrang vor § 5.

1. **Vorlauf, lokal (kein Repo-Eintrag außer Skript und Zahlen)**: die zweite Stufe (§ 15, Punkt 3) läuft auf **allen**
   Rang-1-bis-3-Paaren der Hauptperiode (rund 10 700 Paare, hochgerechnet etwa 6 bis 7 GPU-Stunden; unter
   `flock /media/konrad/xtraspace/georep/gpu-queue/gpu.lock`, in Blöcken mit Wiederaufnahme, Zwischenstand auf
   xtraspace). Die Näherung der Intervalle aus § 16 entfällt; die Präzision wird **nicht** neu gemessen, die Stichprobe von
   Runde 2 bleibt der Beleg. Erst wenn der Lauf fertig ist, wird gebaut.
2. **Paket** `snapshots/duesseldorf-versprechen/` (`georep pack --pledges`, README mit Quelle, Größe, SHA-256 wie bei den
   anderen Paketen): je Zusage eine Zeile mit `zusage` (Hash aus Dokumentkennung und Absatznummer, kein Text), `dokument`
   (Programm oder Vereinbarung, als Kennung `cdu-2020` usw.), `partei`, `politikfeld` (19), `vorgang` (Kennung aus 14, auch
   leer), `rang`, `stufe` (`ja`/`teilweise`). **Kein Zusagesatz, kein Absatz, kein wörtliches Stichwort** (Konrad, Frage 7.1);
   `pack` bricht ab, wenn eine Spalte Text trägt (Länge, Zeichenklasse). Dazu `dokumente.parquet` (Dokumentkennung, Partei,
   Art, Jahr, Zahl Absätze, Zahl Zusagen). Größe unter 1 MiB; Pakete zusammen unter 180 MiB.
3. **Beitrag `pledges`** (`src/georep/enrich/pledges.py`, nach dem Muster von `votes` und `persons`): ein Schritt
   `pledges`, der das Paket liest und `processed/zusagen_*.parquet` schreibt (Zählungen je Partei, Dokument, Politikfeld,
   Treffer-Quote). Kein Modell, kein Netz, Schema-Version aus der Modulkonstante. Die Extraktion und die zweite Stufe
   bleiben Skripte (`docs/plans/25-versprechen-*.py`), keine Schritte, weil sie die Programmtexte brauchen, die nicht ins Repo
   dürfen.
4. **Seite `versprechen.html`** (Hauptperiode; für die anderen Profile keine Seite), höchstens 80 KB, ohne Karte, im Rahmen der
   Unterseiten (Hauptperiode zusammen unter 1 MB, jetzt 665 KB): Tabelle je Partei (Programm gefunden ja/nein, Zahl der
   Zusagen, Zahl mit Treffer unter den Rang-1-bis-3-Vorgängen), je Politikfeld, die Vereinbarung CDU/GRÜNE getrennt;
   **dieselbe Darstellung für alle Parteien**, Parteien ohne Programm heißen „kein Programm gefunden“. Sätze: „taucht auf“,
   nie „erfüllt“ oder „gehalten“; Recall nur als Größenordnung (6 von 9, Intervall 0,35 bis 0,88).
5. **Prüfsatz und Ausnahme**: `guete.json` bekommt die Kennzahlen aus Runde 2 mit `alpha_genuegt = false` und einem Feld
   `ausnahme = "Punkt 105"`. Der Generator zeigt sonst nur Kennzahlen mit `alpha_genuegt = true`; hier soll er die Zahlen
   **zeigen** und den Satz „α 0,635 unter der vorab festgelegten Schwelle 0,7; gebaut auf Entscheidung von Konrad am
   2026-11-30 (Punkt 105)“ voranstellen. Der Bau-Agent prüft, wie der Generator das heute löst, und macht die kleinste
   Änderung. Dazu die Grenzen im Klartext: zwei lokale Modelle, kein menschlicher Goldstandard, die Präzision ist zirkulär
   (§ 16), Erfüllung nicht gemessen (α 0,588), nur 9 von 30 Anträgen der Kooperationspartner haben eine passende Zusage.
6. **Register und Downloads**: Tabellen `zusagen_partei` und `zusagen_feld` (CSV, ohne Text), Spalten in `spalten.html` und
   `schema.json`; Lizenz CC0 wie der Rest (die Daten enthalten keinen geschützten Ausdruck); Eintrag in `details.html` nur,
   wenn das Budget (unter 1 MB) hält.
7. **Verträge und Tests** (rot zuerst, Test und Änderung in einem Commit mit rotem Lauf im Body): hypothesis „keine
   Paketspalte enthält mehr als ein Wort Text" und „kein Absatz der Programme (lokal geprüft, im Test an erfundenen Texten)
   erscheint in Paket oder Seite"; Zusagen je Partei summieren sich zur Gesamtzahl; Treffer-Quote zwischen 0 und 1;
   Seite ohne Programm einer Partei zeigt „kein Programm gefunden". Mini-Fixture mit erfundenen Zusagen.
8. **Abnahme**: A/B-Bau (alle Seiten außer `versprechen.html`, `details.html`, `spalten.html`, `schema.json` byte-gleich);
   Textprüfung der Seite auf wörtliche Programmtexte (lokaler Scan aller Programmsätze ab acht Wörtern gegen Seite und Paket);
   Budgets messen; `nox` lint, typecheck, deps, test einzeln. Entscheidungspunkt ohne Nummer (der Supervisor vergibt 107),
   kein CHANGELOG, keine Version, kein Tag, kein Push.
9. **Was nicht gebaut wird**: Erfüllung, die Perioden 2014 und 2025, Vergleich der Programme untereinander, Zusagetexte
   oder Stichwörter, eine Seite für Mönchengladbach.
