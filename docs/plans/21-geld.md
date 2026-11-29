# Vorhaben 21: Geld auf der Karte — Messplan Stufe 1

**Stand 2026-11-29: Stufe 1 gemessen (Runde 1, Urteil umbauen, § 12), Umbaurunde gelaufen (§ 15): verworfen.** Die §§ 1 bis 8 sind der Messplan, vorab festgelegt
(Commits 9437794 und 3cac12e); die §§ 9 bis 13 tragen die Messung. Das Briefing im Meta-Plan (§ 11 „21") ist überholt
([00-synergien-2026-11.md](00-synergien-2026-11.md), § 2.2 Konflikt 17); dieser Plan ersetzt es. Alle Eingaben
liegen auf `main`: 11 (Abschnitte), 12 (Beträge, Fassung 1, ohne Rolle), 14 (Vorgänge), 16 (Stelle, Ort je
Wahlbezirk), 22 (Bedarf je Wahlbezirk). Das Vorhaben ist **explorativ**; es zeigt, wohin Beträge in den Vorlagen
fallen, nicht, wohin Geld fließt (§ 6).

## 1. Frage

Welche Beträge der Vorlagen gehören zu einem Ort, und wie verteilen sie sich je Wahlbezirk? Danach, vorab und
nur explorativ: folgt die Betragssumme je Einwohner dem Bedarf (22) oder der Wahlbeteiligung (Option 03,
Verteilungspolitik)? Nutzen für die Ratsarbeit: „Was ist in meinem Bezirk beschlossen worden, und wie viel?"

## 2. Zuordnungsregel (vorab festgelegt, vor dem ersten Lauf)

Einheit ist die **Zuordnung** (Dokument, Betrag, Wahlbezirk).

1. **Betragskandidaten** je Dokument: Beträge aus `kennungen` (Art `betrag`) im Beschlussvorschlag; fehlt der
   Abschnitt, in der Sachdarstellung; sonst keiner. Nie aus Anlagen oder Tabellenköpfen.
2. **Ein Betrag je Dokument**: der größte Einzelbetrag des gewählten Abschnitts (Gesamtbetrag vor Teilbeträgen);
   Varianten B (Summe der verschiedenen Beträge) und C (erster Betrag) nur als Empfindlichkeit.
3. **Ein Betrag je Vorgang** (14): gleiche Norm in mehreren Dokumenten desselben Vorgangs zählt einmal, bei
   Abweichung der des letzten Dokuments mit Beschlussvorschlag.
4. **Ort**: Wahlbezirke aus `dokumente_wahlbezirke_stelle` (16) mit `handelt_von`; teilt sich ein Dokument auf
   mehrere, wird der Betrag nach den Erwähnungen aufgeteilt. Dokumente ohne Ort oder mit gesamtstädtischem Ort
   (mehr als 5 Wahlbezirke) bekommen keinen Betrag je Wahlbezirk, sie zählen als „gesamtstädtisch".

## 3. Messung (ein Skript, `docs/plans/21-geld-messung.py`, rechnet jede Zahl nach)

| Teil | Was | Zahl |
|---|---|---|
| a Umfang | Dokumente mit Betrag; davon mit Ort; davon mit einem Wahlbezirk; je Dokumentart | Anteile, Summen in € je Periode |
| b Vorgänge | Doppelzählung vor und nach Regel 3 | Faktor |
| c Güte | Zuordnung (Dokument, Betrag, Ort) an **100 Fällen**, geschichtet: Beschlussvorlage Bezirksvertretung, Fachamt, Rat; Ort aus Straße/Adresse, Bebauungsplan, Stadtteil | Präzision mit Wilson-Intervall, α der zwei Kodierer |
| d Größenordnung | Jahressumme der zugeordneten Beträge gegen den städtischen Haushalt (Investitionen) | Verhältnis, nur Größenordnung |
| e Empfindlichkeit | Rangfolge der Wahlbezirke nach Betrag je Einwohner unter B und C | Spearman |
| f Hypothesen | HG1 Betrag je Einwohner gegen Handlungsbedarf (Quartiersatlas), HG2 gegen Wahlbeteiligung 2025; Spearman, Holm über beide, Moran's I der Residuen wie in 22 | ρ, p_Holm |

**Kodierung** (F4, zwei Kodierer, Modelle je Rolle wie V3): je Fall „Betrag und Ort gehören zusammen: ja /
nein / unklar", dazu bei „nein" der Grund (Teilbetrag, fremdes Vorhaben, gesamtstädtisch, Ort nur Fundstelle).
Codebuch und Stichprobe unter `validierung/21-geld/`.

## 4. Kriterium (vorab)

**Bauen**, wenn die Präzision der Zuordnung **≥ 0,9** (Punktschätzung, Intervall wird genannt) und α der
Kodierer ≥ 0,8; sonst nach der Entscheidungsregel eine Umbaurunde (Regel 2 oder Abschnittswahl), danach
verwerfen. **Die Hypothesen HG1 und HG2 entscheiden nichts über das Bauen**; sie stehen auf der Seite nur,
wenn die Präzision besteht, und dann als „explorativ, ökologischer Fehlschluss" (Robinson 1950).

## 5. Bau und Anzeige, falls bestanden (nur Gliederung, ausgearbeitet in einem § 10)

Beitrag `money` → `processed/betraege_wahlbezirke.parquet` (Wahlbezirk, Periode, Summe, Zahl der Vorgänge,
gesamtstädtisch getrennt); Unterseite `geld.html` mit Karte nach dem Muster von `bedarf.html` und dem
Prüfsatz aus `guete.json`; Budget wie die anderen Unterseiten (≤ 500 KB, Hauptperiode insgesamt ≤ 1 MB, hier
nur noch rund 230 KB frei, also Karte aus der Startkarte wiederverwenden, nicht neu einbetten).

## 6. Risiken

- **Ohne Rolle** (12): Beträge sind Kosten, Zuschüsse, Einnahmen oder Verfügungsmittel zugleich; die Seite darf
  nie „Geld, das fließt" sagen, nur „in Vorlagen genannte Beträge". Ein Merker „aus bezirklichen Mitteln" brauchte
  eigene Labels (12, Frage 11), nicht in dieser Stufe.
- **Beschluss ≠ Ausgabe**: abgelehnte Vorlagen zählen mit, solange 26 (Beschlusslage) sie nicht ausfiltert;
  Teil c kodiert darum, falls vorhanden, auch die Beschlusslage; eine Variante „nur beschlossen" ist
  Empfindlichkeit (e).
- **Mehrfachnennung** über Vorlage, Nachtrag und Beschluss (Regel 3 fängt nur das Verknüpfte).
- **Straßenmitten** an Wahlbezirksgrenzen (22: 28 % der Punkte); Anteilsaufteilung wie dort.
- **Mönchengladbach**: Beträge ja, Wahlbezirke der Stufe 16 nur dort, wo Straßen verortet sind; erst
  messen, dann entscheiden; Teile a und c laufen für beide Profile, f nur für die Hauptperiode.

## 7. Antworten von Konrad (2026-11-29)

1. **Haushaltsplan (Teil d)**: ja, einmaliger Abruf, nicht ins Repo, Quelle und Lizenz ins README der Fremddaten.
2. **Bezirksmittel**: ja, Verfügungsmittel der Bezirksvertretungen werden eigens gelabelt (zusätzliche Frage je
   Fall in der Kodierung und eine eigene Zahl in Teil a); Anzeige falls bestanden getrennt von den übrigen Beträgen.
3. **Aufwand**: lokale Ollama-Läufe sind billig (GPU frei, unter `gpu.lock`), Claude-Token teuer. Darum: der
   Bau-Agent schreibt Skript und Codebuch und kodiert **nicht** selbst; Kodierer sind lokale Modelle, soweit die
   Regel der zwei verschiedenen Modelle (V3, Frage 19) sie trägt; Claude nur für die Schlichtung der
   Uneinigen und eine Stichprobe von 20 Fällen zur Gegenprüfung der lokalen Kodierer.

## 8. Aufwand

Ein Bau-Agent (Sonnet) für Skript, Codebuch und Stichprobe; Kodierung mit zwei lokalen Modellen über ollama
(GPU frei), Schlichtung und Gegenprüfung durch Claude; Netz nur für den Haushalt. Ergebnis: dieses Dokument mit §§ 3 bis 5
gefüllt und ein Urteil.

## 9. Datenlage (Stand 2026-11-29)

Das Messskript ist `docs/plans/21-geld-messung.py` (`uv run python -I docs/plans/21-geld-messung.py --teil alle`,
rund 5 s; jede Zahl unten kommt aus seiner Ausgabe vom 2026-11-29), die lokale Kodierung
`docs/plans/21-geld-kodierer.py`. Eingaben je Profil unter `processed/`, alle aus Schritten von `main`
(`v0.49.0`); `kennungen.parquet`, die Abschnitte und die Stelle lagen vorher nicht in `processed/` und wurden am
2026-11-29 lokal gebaut (`georep run sections places identifiers need council_results outcomes`, dazu
`georep bootstrap` für das Adresspaket; Mönchengladbach: `sections identifiers references procedures`).

| Eingabe | Düsseldorf (Hauptperiode) | Mönchengladbach |
|---|---|---|
| Dokumente im Korpus / mit Rohtext | 19 108 / 19 091 | 2 895 / 658 |
| Betragsspannen (Art `betrag`, 12) / Dokumente | 27 854 / 5 101 | 2 221 / 238 |
| Beschlussvorschlag-Abschnitt (11) | 10 559 Dokumente | 398 |
| Stelle je Wahlbezirk (16, `handelt_von`) | 1 527 Dokumente mit Betrag und Ort | **keine** (Schritt `places` fehlt im Profil) |
| Beschlusslage (26), Bedarf (22), `hb_score`, Wahlbeteiligung | ja | nein |

Haushalt (Teil d, Antwort 1): Investitionsmaßnahmen des Entwurfs 2025, XML, 1 652 312 Bytes, nach
`/media/konrad/xtraspace/georep/fremddaten/haushalt/` (README dort: Quelle, Abruf 2026-11-29, SHA-256, „Datenlizenz
Deutschland Namensnennung 2.0"). Nicht im Repo. Die Planjahre ab 2025 sind in dieser Ressource leer; benutzt sind die
Ergebnisse 2022 und 2023 und der Ansatz der Spalte `ANS_VJ` (Kopf: 2024; 739 Mio. €, die Pressefolien der Stadt nennen
für 2025 746 Mio. €, die Jahreszuordnung ist also nicht sicher).

## 10. Messung (Düsseldorf, Hauptperiode, wenn nicht anders genannt)

**a Umfang.** Nach Regel 1 haben **3 575 Dokumente (18,7 %)** einen Betragskandidaten (10 123 Spannen); 2 974 Beträge
stammen aus dem Beschlussvorschlag, 601 aus der Sachdarstellung. Von 10 559 Dokumenten mit Beschlussvorschlag-Abschnitt haben
7 585 keinen Betrag darin (kein Rückfall, Regel 1 liest „fehlt der Abschnitt" wörtlich). Mit Ort (`handelt_von`): 1 527
(42,7 %), mit **genau einem** Wahlbezirk 626 (17,5 %), mit zwei bis fünf 751, gesamtstädtisch (mehr als fünf) 150, ohne Ort
2 048. Je Art, Dokumente mit Betrag (Anteil): Beschlussvorlage 988 (24,7 %), Bezirksvertretung Beschlussvorlage 988
(67,0 %), Informationsvorlage 425 (32,0 %), Antrag 853 (16,7 %), A+F Beschluss 126 (86,9 %), Anfrage 22 (0,6 %).
Die **Summen sind unbrauchbar**: Summe A 1 258 Mrd. €, davon 1 225 Mrd. € in 18 Dokumenten mit mehr als 1 Mrd. € (der größte
Betrag: 1 154,5 Mrd. €, ein Extraktionsfehler; 80 Dokumente über 100 Mio. €); ohne sie 33,2 Mrd. €, Median 30 000 €. B
(Summe der verschiedenen Beträge) 1 298 Mrd. €, C (erster Betrag) 56,9 Mrd. €. Je Jahr nach Dokumentdatum: 2020 (ab September)
190, 2021 803, 2022 707, 2023 754, 2024 692, 2025 429 Dokumente mit Betrag. **Bezirksmittel** (Antwort 2): die
Wortregel `BEZIRKSMITTEL` findet 479 Dokumente (13,4 % der mit Betrag; 462 davon in Vorlagen der Bezirksvertretungen),
68,5 Mio. €; die Kodierung (§ 11) schätzt den Anteil an den Zuordnungen auf **0,389 (0,276 bis 0,515), rund 527 von 1 356**,
nach Euro nur 0,9 %; die Regel findet davon gewichtet 0,197. Die Regel ist zu eng: es fehlen „bezirksbezogene
Haushaltsmittel", „Bauunterhaltungsmittel" der Bezirksvertretung und die Listen „Unterhaltung von Grundstücken … im
Stadtbezirk". Mönchengladbach: 31 Dokumente mit Betrag (1,1 % aller, 4,7 % der mit Rohtext), Summe 2,58 Mrd. € (ein Betrag
2,40 Mrd. €), kein Ort, 0 Bezirksmittel.

**b Vorgänge.** 3 575 Dokumente werden zu **3 520 Vorgängen**: Faktor 1,016 in der Zahl, 1,000 in der Summe. 42 Vorgänge
haben mehr als ein Dokument mit Betrag, 13 davon mit abweichendem Betrag. Die Doppelzählung ist mit dem Betrag je Dokument
klein, weil der Betrag selten über Dokumente eines Vorgangs wiederkehrt; die Regel schadet nicht, entscheidet aber nichts.
Nach Ort (Regel 4, Summe A): **einem Wahlbezirk zugeordnet 1 356 Vorgänge mit 13,87 Mrd. € (1,1 % der Summe)**,
gesamtstädtisch 138 mit 22,42 Mrd. €, ohne Ort 2 026 mit 1 221 Mrd. € (97,1 %). Je Wahlbezirk Median 68,8 Mio. €, Spanne
2,4 Mio. € bis 2,72 Mrd. €. Nur beschlossene Vorgänge (26: beschlossen oder geändert): 3,32 Mrd. € (24,0 %) der
zugeordneten Summe. Mönchengladbach: 31 Vorgänge, Faktor 1,000.

**d Größenordnung gegen den Haushalt.** Investitionsauszahlungen der Stadt (Summe der 458 Maßnahmen, in €): 2022 336,0 Mio.,
2023 403,2 Mio., 2024 (Ansatz) 739,2 Mio. Die Betragssumme der Vorgänge je Vorlagenjahr (Summe A, Regel 3) ist das **50,1-,
50,9- und 40,8-Fache** (16,8, 20,5 und 30,2 Mrd. €); ohne Beträge über 100 Mio. € noch das 5,7-, 4,9- und 2,0-Fache; den
Wahlbezirken zugeordnet 2022 bis 2024 zusammen 10,4 Mrd. €, das 7,0-Fache der Auszahlungen (1,48 Mrd. €). Beträge in
Vorlagen sind Gesamtkosten, Rahmen, Zuschüsse und Einnahmen und laufen über Jahre; die Verhältnisse sagen nur: **die
Betragssumme je Wahlbezirk ist keine Ausgabe**, sondern in der Größe ein Vielfaches davon.

**e Empfindlichkeit.** Rangfolge der 41 Wahlbezirke nach Betrag je Einwohner (Zensus 2022): A gegen B Spearman **0,990**,
A gegen C 0,908, B gegen C 0,870, A gegen „nur beschlossen" 0,816; die zehn obersten Wahlbezirke unter A und B sind dieselben
(10 von 10). Die Rangfolge hängt kaum an der Wahl des Betrags je Dokument; sie hängt an wenigen Großbeträgen (Median A
4 375 € je Einwohner, Maximum 182 689 €: gesamtstädtische Programme, die einem Wahlbezirk zugeordnet sind).

**f Hypothesen, explorativ** (zweiseitig, 10 000 Permutationen, Seed 21, Holm über beide, festgelegt in § 3, nicht
entscheidend für das Bauen): **HG1** Betrag je Einwohner ~ `hb_score`: ρ = 0,114 [−0,208; 0,416], p = 0,477, Holm 0,953;
**HG2** ~ Wahlbeteiligung 2025: ρ = −0,061 [−0,370; 0,251], p = 0,702, Holm 0,953. Beide: kein Zusammenhang nachweisbar.
Moran's I der Residuen 0,132 (p 0,068) und 0,133 (p 0,071); mit der absoluten Summe ρ 0,168 und −0,120. Zum Vergleich
`hb_score` ~ Wahlbeteiligung ρ = −0,941. Die Zahlen stehen auf keiner Seite (Präzision nicht bestanden, § 4).

## 11. Validierung (Teil c)

**Material.** Grundgesamtheit: 1 356 Zuordnungen (Dokument, Betrag nach Regel 2 und 3, Ort von einem bis fünf Wahlbezirken),
`messdaten/21-geld/grundgesamtheit.parquet` (SHA-256 `cd385b17…`). Stichprobe: 100 Fälle, Seed 21, zehn Schichten
(Gremiengruppe Bezirksvertretung / Rat / Fachausschuss × Ortsart Adresse / Bebauungsplan / Straße oder Stadtteil, dazu die
Schicht der Bezirksmittel-Regel; gleich viele je Schicht, kleine ganz), gezogen und committet vor der Kodierung (Commit
5d34df9). Codebuch Fassung 1 (`validierung/21-geld/codebuch.toml`): `zusammen` (ja / nein / unklar), `grund`,
`bezirksmittel`, `beschlusslage`; Auftrag zeigt den Anfang des Dokuments (5 000 Zeichen) und ein Fenster um den Betrag.

**Kodierer.** A `qwen3.6:27b`, B `gemma4:latest` (zwei verschiedene lokale Modelle, ohne Denkspur, Temperatur 0, über die
Modellnaht von F5, unter `gpu.lock`; 386 s und 121 s; 0 Rückfälle). Schlichtung der 46 Einheiten mit Uneinigkeit und die
Gegenprüfung durch den Bau-Agenten (Claude Sonnet 5.5) nach dem Codebuch. **Gegenprüfung**: 20 zufällige Fälle (Seed 2021)
hat der Schlichter blind kodiert, bevor er A und B sah (`gegenpruefung.csv`): A stimmt in 18 von 20 überein (0,90),
B in 16 von 20 (0,80, Wilson 0,58 bis 0,92). Die Grenze von 0,8 ist erreicht, nicht unterschritten; B antwortet in 94 von
100 Fällen „ja" (A 79), die lokalen Kodierer sind schwächer als die Modelle des Handbuchs, **die Zahlen gelten mit
diesem Vermerk** (kein menschlicher Goldstandard, das Urteil des Schlichters ist selbst ein Modell).

**Ergebnis.**

| Maß | Wert |
|---|---|
| α der Kodierer, `zusammen` (nominal) | **0,361** (κ 0,387; gleich 85 von 100) |
| Präzision der Zuordnung, roh | 0,830 (Wilson 0,745 bis 0,891) |
| Präzision, auf die Grundgesamtheit hochgerechnet (N_h/n_h, Kish n_eff 60,4) | **0,842** (0,730 bis 0,913) |
| nach Euro gewichtet | 0,740 |
| Labels `zusammen` | ja 83, nein 17, unklar 0 |
| Gründe bei nein | Sonstiges 6 (meist ein Haushaltsansatz oder ein Durchschnittspreis), Teilbetrag 5, fremdes Vorhaben 3, gesamtstädtisch 3 |
| `bezirksmittel`: α / Anteil der Zuordnungen | 0,936 / 0,389 (0,276 bis 0,515) |
| `beschlusslage`: α / Labels | −0,047 / nicht erkennbar 98, beschlossen 2 (der Ausschnitt zeigt keinen Beschluss) |

Je Teilgruppe (roh, Wilson in Klammern): ein Wahlbezirk 43 von 48 = 0,90; zwei bis fünf 40 von 52 = 0,77 (0,64 bis 0,86);
Betrag aus dem Beschlussvorschlag 72 von 84 = 0,86, aus der Sachdarstellung 11 von 16 = 0,69; Beschlussvorlagen 0,89,
Informationsvorlagen 4 von 7. Je Schicht 0,58 (Bezirksvertretung, Adresse) bis 1,00. **Fehlerbild**: Maßnahmenlisten
(Unterhaltung von Grundstücken im Stadtbezirk, Verwendung von Haushaltsmitteln: ein Ansatz oder ein Posten statt der Summe
des Orts), Gesamtbeträge gesamtstädtischer Programme in Informationsvorlagen mit „Ort im Fließtext" und Teilbeträge
(Planungskosten gegen Gesamtkosten). Die Bezirksmittel-Regel (§ 10 a) bestätigten die Kodierer in 12 von 12 Fällen
(Präzision 1,0), sie findet aber nur rund ein Fünftel der Fälle (gewichtet 0,197).

## 12. Urteil

**Kriterium (§ 4): Präzision ≥ 0,9 und α ≥ 0,8. Nicht bestanden, beide Teile**: Präzision hochgerechnet 0,842 (0,730 bis
0,913; roh 0,830), α 0,361. **Urteil: umbauen** (Entscheidungsregel: eine Umbaurunde an Regel 2 oder der Abschnittswahl,
danach verwerfen). Das α ist von der Prävalenz und von B bestimmt (85 % Übereinstimmung bei κ 0,39); es sagt vor allem,
dass das Codebuch Fassung 1 für zwei lokale Modelle bei den Grenzfällen (Teilbetrag, Ansatz, Liste) nicht eindeutig
genug ist; ob zwei stärkere Modelle ein höheres α erreichten, ist nicht gemessen. Die Hypothesen ändern nichts (§ 4).

**Entwurf der Umbaurunde** (nicht gemessen; die Hinweise stammen aus Runde 1 und sind darum nur eine Hypothese, die eine
frische Stichprobe prüfen muss): (1) Abschnittswahl: nur der Beschlussvorschlag, kein Rückfall auf die Sachdarstellung
(0,86 gegen 0,69). (2) Regel 2: Maßnahmenlisten (mehrere Beträge mit je einer Zeile Ort, ein „Ansatz" oder „Restmittel") liefern
den Betrag der **Zeile**, in der der Ortsbegriff steht, oder zählen nicht je Dokument. (3) Beträge über 100 Mio. € und
Informationsvorlagen ohne Beschlussvorschlag bekommen keinen Betrag je Wahlbezirk. Probe an Runde 1, aus ihr gewonnen und
darum keine Messung: ohne Fälle mit Listentitel und ohne Informationsvorlagen und Anträge wäre die Präzision 58 von 62 =
0,935 (hochgerechnet 0,955). Danach: neue Stichprobe, Codebuch Fassung 2 (Regeln zu Zeile, Ansatz und Teilbetrag
ausgeschrieben, Beispiele), und besser zwei stärkere Kodierer für α (Frage 50). Erreicht auch die Runde 2 die Schwelle nicht:
verworfen. Der Bau (§ 5) hängt allein an Runde 2.

**Wenn die Zuordnung steht, bleiben drei Befunde für die Anzeige**: (a) die Summe je Wahlbezirk ist nicht „Geld, das fließt"
(§ 10 d: ein Vielfaches der Investitionsauszahlungen); (b) eine Zahl je Wahlbezirk braucht eine Obergrenze oder den Median
statt der Summe (Großbeträge entscheiden die Rangfolge); (c) die **Bezirksmittel** sind ein eigenes, wohl abgrenzbares
Gebiet (rund 39 % der Zuordnungen, unter 1 % des Geldes, α 0,94), nicht getrennt zu zeigen, bevor eine bessere Regel als
`BEZIRKSMITTEL` sie findet.

## 13. Risiken und offene Fragen

- **Abweichungen vom Plan** (alle hier benannt): (1) die Einheit der Stichprobe ist (Dokument, Betrag), nicht (Dokument,
  Betrag, Wahlbezirk); der Kodierer sieht Ortsbegriffe, nicht Wahlbezirke (Vorhaben 16 hat jene Zuordnung geprüft). (2) Zehnte Schicht
  für die Bezirksmittel-Regel, damit ihre Präzision messbar ist. (3) Kodierer sind lokale Modelle (Antwort 3), Schlichtung und
  Gegenprüfung durch Claude Sonnet 5.5, nicht Opus. (4) Mönchengladbach nur in Teil a und b (keine Stelle, 658 Rohtexte) und
  nicht in Teil c. (5) Das Urteil nimmt die hochgerechnete Präzision (Kriterium § 4 sagt „Punktschätzung"); roh 0,830, beides unter 0,9.
  (6) Die Umbaurunde ist in § 14 und § 15 gelaufen.
- **Extraktion**: ein Betrag von 1 154,5 Mrd. € und 17 weitere über 1 Mrd. € in Vorlagen (Zahlenfehler oder Bezug auf andere
  Größen); die Spannen kommen aus 12 (Betrag, Fassung 1), hier sind sie nur als Ausreißer sichtbar und nicht neu geprüft. Eine Obergrenze wäre eine
  Regeländerung nach Sicht der Daten und gehört in die Umbaurunde.
- **Ohne Rolle, Beschluss gleich Ausgabe, Mehrfachnennung, Straßenmitten, Mönchengladbach**: wie § 6; die Beschlusslage ist
  im Ausschnitt fast nie erkennbar (98 von 100), die Variante „nur beschlossen" kommt darum aus Vorhaben 26 (24 % der Summe).
- **Frage 50** (`fragen-2026-11.md`): Umbaurunde jetzt, und mit welchen Kodierern.
- **Frage 51**: Bezirksmittel als eigenes Vorhaben (Wortregel erweitern und prüfen), auch wenn die Karte nicht gebaut wird?

## 14. Umbaurunde (Runde 2), vorab festgelegt am 2026-11-29

Konrad hat die Umbaurunde freigegeben (Auftrag an den Bau-Agenten). Festgelegt **vor der Ziehung der neuen Stichprobe**
(Commit dieses Abschnitts, danach Ziehung mit Seed 2122, dann Kodierung); nach dem Blick auf die neue Stichprobe ändert sich
nichts. Es gibt keine zweite Umbaurunde: besteht Runde 2 nicht, wird verworfen.

**Regeländerungen** (alle im Entwurf von § 12 angelegt, Skript `docs/plans/21-geld-messung.py --runde 2`):
1. Abschnittswahl: nur der Beschlussvorschlag, kein Rückfall auf die Sachdarstellung.
2. Listentitel schließen das Dokument aus: Titel mit „Unterhaltung von Grundstücken“, „Bauunterhalt“, „Liste“ oder
   „Verwendung von/der … Haushaltsmittel“ (Konstante `LISTENTITEL`, aus den Titeln der Fehlfälle von Runde 1).
   Das ist die Form „zählen nicht je Dokument“ des Entwurfs; die Zeilenzuordnung (Betrag der Zeile des Orts) wird
   nicht gebaut.
3. Informationsvorlagen (`Informationsvorlage`, `Bezirksvertretung Informationsvorlage`) bekommen keinen Betrag.
   Anträge und Berichtsvorlagen bleiben drin (der Entwurf nennt sie nur in der Probe an Runde 1).
4. Dokumente, deren gewählter Betrag über 100 Mio. € liegt (Extraktionsfehler wie 1 154,5 Mrd. €, Programme), bekommen
   keinen Betrag. Die Grenze ist einheitlich in Teil a bis e.
5. Regel 2 (größter Betrag), Regel 3 (Vorgang), Regel 4 (Ort, höchstens fünf Wahlbezirke) und die Bezirksmittel-Regel
   bleiben wie in § 2. Bezirksmittel (Frage 51) werden nicht angefasst: keine eigene Schicht, keine Regeländerung.

**Stichprobe**: 100 Fälle, Seed 2122, gleich viele je Schicht (Gremiengruppe × Ortsart, sieben besetzte Schichten),
aus der Grundgesamtheit der Zuordnungen der Runde 2 (866), **ohne** die sechs Fälle, die als Beispiele im Codebuch stehen
(`BEISPIELE_RUNDE1`). Sonst frisch, nicht an Runde 1 gemessen.

**Codebuch Fassung 2** (`validierung/21-geld-2/codebuch.toml`): feste Prüffolge für `zusammen` (erst die sechs Gründe für
nein, dann ja, im Zweifel nein), Zeile, Ansatz und Teilbetrag ausgeschrieben, sechs Beispiele aus Runde 1 (vier nein, zwei ja)
für beide Kodierer; der Systemprompt der lokalen Kodierer verlangt die Prüffolge ausdrücklich (`PRUEFUNG` im Kodierskript),
weil B (gemma4) in Runde 1 in 94 von 100 Fällen „ja“ sagte. Kodierer wie in Runde 1: A `qwen3.6:27b`, B `gemma4:latest`
(zwei stärkere Modelle wären Frage 50, Konrad hat sie nicht verlangt). Gegenprüfung 20 Fälle blind, Schlichtung der
Uneinigen, beides durch den Bau-Agenten (Claude Sonnet 5.5).

**Kriterium unverändert (§ 4)**: Präzision ≥ 0,9 (die Rechnung nimmt wie in Runde 1 die hochgerechnete, daneben roh
und Wilson) und α ≥ 0,8, sonst verworfen. Bei Bestehen nur das Urteil „bauen“ und ein Bauplan-Entwurf (§ 5); gebaut wird
in einer eigenen Sitzung. Teile a bis e werden mit den Regeln der Runde 2 neu gerechnet; f (Hypothesen) nicht.

## 15. Ergebnis der Umbaurunde und Urteil: verworfen (2026-11-29)

**Kriterium (§ 4): Präzision ≥ 0,9 und α ≥ 0,8. Nicht bestanden, beide Teile. Urteil: verworfen** (eine zweite Umbaurunde gibt es
nach § 14 nicht; die Entscheidungsregel wurde nach Runde 1 nicht geändert, keine Regel nach Sicht der neuen Stichprobe).
Es wird kein Bauplan geschrieben und die Karte nicht gebaut.

**Material.** Neue Grundgesamtheit 866 Zuordnungen (872 Vorgänge mit ein bis fünf Wahlbezirken, abzüglich der sechs Beispielfälle),
sieben Schichten, 100 Fälle, Seed 2122, gezogen und committet vor der Kodierung (Commit „Stichprobe der Umbaurunde 21“). Kodierer A
`qwen3.6:27b`, B `gemma4:latest` mit Codebuch Fassung 2 und dem Prüfauftrag im Systemprompt (365 s und 140 s, 0 Rückfälle).
Schlichtung der 41 Einheiten mit Uneinigkeit in einer Frage und Gegenprüfung durch den Bau-Agenten (Claude Sonnet 5.5).

| Maß | Runde 1 | Runde 2 |
|---|---|---|
| α der Kodierer, `zusammen` | 0,361 (gleich 85 von 100) | **0,276** (κ 0,324; gleich 79 von 100) |
| Präzision, roh | 0,830 (0,745 bis 0,891) | **0,730** (Wilson 0,636 bis 0,807) |
| Präzision, hochgerechnet (Kish n_eff 61) | 0,842 (0,730 bis 0,913) | **0,732** (0,609 bis 0,827) |
| nach Euro gewichtet | 0,740 | 0,573 |
| Labels `zusammen` | ja 83, nein 17 | ja 73, nein 27 |
| B sagt „ja“ | 94 von 100 | 93 von 100 |
| Gegenprüfung (20, blind): A / B gleich dem Schlichter | 18 / 16 | 16 / 17 |
| Gründe bei nein | Sonstiges 6, Teilbetrag 5, fremdes Vorhaben 3, gesamtstädtisch 3 | Teilbetrag 17, Sonstiges 6, gesamtstädtisch 4 |
| Bezirksmittel α / Anteil der Zuordnungen | 0,936 / 0,389 | 0,938 / 0,343 (rund 297 von 866); Regel findet 0,323 |

**Befund.** Die Regeln haben die in § 12 vermuteten Fehlfälle (Listen, Informationsvorlagen, Ausreißer) entfernt, aber die
Präzision sank, weil das Schlichterurteil nach der Prüffolge fast die Hälfte der Fälle mit „Mehrkosten“, Planungs- oder
Zuschussbeträgen als **Teilbetrag** wertet (17 von 27 Nein): ein Änderungsbeschluss nennt die Mehrkosten, die Gesamtkosten stehen
daneben; ein Zuschuss ist ein Anteil der zuschussfähigen Gesamtkosten. Das ist keine Eigenschaft der Zuordnungsregel allein,
sondern der Frage: „der Betrag des Vorhabens“ ist bei Vorlagen mit Mehrkosten und Zuschüssen nicht eindeutig. Je Schicht:
Bezirksvertretung 0,87, Fachausschuss 0,78, Rat 0,58 (Rat, Adresse 0,27: Änderungsbeschlüsse mit Mehrkosten). B bleibt trotz
Prüffolge und Beispielen bei 93 „ja“ (A 72): gemma4 folgt der Prüffolge nicht, die Uneinigkeit (67 Fälle über alle Fragen, 21
bei `zusammen`) ist die des Modells, nicht des Codebuchs allein; ob stärkere Kodierer ein höheres α erreichten, ist weiterhin
nicht gemessen (Frage 50, Konrad hat sie nicht verlangt). Selbst bei α-Nachsicht wäre die Präzision mit der oberen Wilson-Grenze
0,827 unter 0,9.

**Teile a bis e mit den Regeln der Runde 2** (Düsseldorf; f nicht gerechnet, § 14):
- a: 2 492 Dokumente mit Betrag (13,0 %, Runde 1: 3 575), alle aus dem Beschlussvorschlag; 14 Dokumente wegen eines Betrags
  über 100 Mio. € ohne Betrag; mit Ort 934, mit genau einem Wahlbezirk 442, zwei bis fünf 444, gesamtstädtisch 48, ohne Ort 1 558.
  **Summe A ohne Ausreißer 6,30 Mrd. €** (Runde 1: 1 258 Mrd. €, ohne 18 Dokumente über 1 Mrd. € 33,2 Mrd. €), Median 11 761 €,
  Maximum 100,0 Mio. €. Bezirksmittel (Wortregel) 440 Dokumente, 12,9 Mio. €. Mönchengladbach: 30 Dokumente, kein Ort.
- b: 2 448 Vorgänge (Faktor Zahl 1,018, Summe 1,084); einem Wahlbezirk zugeordnet 872 Vorgänge mit 2,52 Mrd. € (43,4 % der
  Summe 5,81 Mrd.), gesamtstädtisch 36 mit 0,29 Mrd. €, ohne Ort 1 540 mit 2,99 Mrd. €; Median je Wahlbezirk 35,3 Mio. €
  (1,7 bis 403,4 Mio. €); nur beschlossen 2,28 Mrd. € (90,6 %).
- c: siehe Tabelle.
- d: Betragssumme der Vorgänge 2022 bis 2024 3,10 Mrd. € gegen 1,48 Mrd. € Investitionsauszahlungen (Verhältnis 2,1, Runde 1
  rund 50; den Wahlbezirken zugeordnet 1,61 Mrd. €, Verhältnis 1,09): jetzt dieselbe Größenordnung, aber weiterhin Gesamtkosten
  und Rahmen über mehrere Jahre, keine Ausgabe.
- e: Spearman der Rangfolge je Einwohner A gegen B 0,986, A gegen C 0,922, B gegen C 0,875, A gegen „nur beschlossen“ 0,983;
  die zehn obersten Wahlbezirke A und B: 9 von 10 gleich. Median 2 667 € je Einwohner, Maximum 25 206 €.

**Abweichungen** in Runde 2: Gegenprüfung und Schlichtung sahen den Ausschnitt gekürzt (Titel, Ort, 700 Zeichen um den Betrag, 700
Zeichen vom Anfang, dazu bei der Schlichtung die Zeilen mit „Gesamtkosten/insgesamt“) statt der vollen 5 000 Zeichen, um Token zu
sparen; Anträge blieben drin (Entwurf § 12 nennt sie nur in der Probe); der Listentitel-Filter ließ „Unterhaltung von städtischen
Grundstücken …“ durch (Wortlaut der Regel nach Runde 1 festgelegt, nicht geändert); Bezirksmittel ohne eigene Schicht (Frage 51
unberührt); Teil f nicht gerechnet. Kein menschlicher Goldstandard, Schlichter ist ein Modell.

**Was bleibt**: die Summen je Wahlbezirk mit den Regeln der Runde 2 sind als Größenordnung bekannt (§ 15 d, e), aber eine
Karte „Beträge je Wahlbezirk“ trägt die Zuordnung (Präzision 0,73) nicht. Offen für Konrad: Frage 51 (Bezirksmittel als eigenes
Vorhaben; α 0,94, Regel findet nur rund ein Drittel; Zuschüsse der Bezirksvertretung ohne Teilbetragsproblem sind die sauberste
Teilmenge: Bezirksvertretung 0,87).
