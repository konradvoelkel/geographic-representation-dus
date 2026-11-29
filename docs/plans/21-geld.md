# Vorhaben 21: Geld auf der Karte — Messplan Stufe 1

**Stand 2026-11-29: Plan, nichts gemessen.** Das Briefing im Meta-Plan (§ 11 „21") ist überholt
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
