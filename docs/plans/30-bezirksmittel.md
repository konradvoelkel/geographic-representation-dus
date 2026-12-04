# Vorhaben 30: Bezirksmittel

Stand 2026-12-04. Konrad hat Frage 51 mit „ja“ beantwortet (`fragen-2026-11.md`): die Bezirksmittel werden ein
eigenes Vorhaben, auch wenn die Karte der Beträge (Vorhaben 21, verworfen am 2026-11-29) ausbleibt. Dieser Plan
ist ein Entwurf des Supervisors; gemessen ist noch nichts, und die Kriterien in § 4 gelten erst, wenn Konrad sie
bestätigt oder ändert.

## 1. Frage

Was geben die Bezirksvertretungen aus, und in welchen Stadtbezirken? Bezirksmittel (Verfügungsmittel sowie
bezirksbezogene Haushalts- und Bauunterhaltungsmittel) sind in Vorhaben 21 rund 39 % der Zuordnungen von
Beträgen zu Ortsbegriffen (je Schicht 0,276 bis 0,515) und unter 1 % des Geldes. Die Wortregel `BEZIRKSMITTEL`
findet nur etwa ein Fünftel von ihnen. Für die Ratsarbeit ist „was geben die Bezirksvertretungen aus“ die
greifbarere Größe als die Summe je Wahlbezirk, die Vorhaben 21 nicht belegen konnte.

## 2. Eingaben (liegen vor)

- Die Beträge je Dokument und ihre Stichproben aus Vorhaben 21 (`21-geld.md`, §§ 12 bis 15; die Umbaurunde mit
  100 neuen Zuordnungen, Seed 2122, ist die einzige Stichprobe, an der die Regel schon gesehen wurde; sie
  ist nach der Regel-Erweiterung keine frische mehr).
- Die Texte der Hauptperiode (`snapshots/duesseldorf-texte`) und die Vorgänge aus Vorhaben 14.
- Die Bezirksvertretungen als Gremien in den OParl-Sitzungen (Fundament F6).

## 3. Vorgehen

1. Die Fehlerfälle der Wortregel an der vorhandenen Stichprobe lesen (was die Regel nicht findet), daraus die
   Erweiterung ableiten, **ohne** weitere Daten anzusehen.
2. Regel und Codebuch einfrieren und committen.
3. Frische Stichprobe ziehen (Seed und Schichten vor dem Kodieren festschreiben, mindestens 100 Zuordnungen,
   Bezirksmittel-Schicht groß genug, damit ihre Präzision messbar ist), mit zwei lokalen Kodierern kodieren
   (Modelle unter der GPU-Sperre), Schlichtung durch Sonnet.
4. Zählen: je Stadtbezirk und Jahr die Dokumente und Summen mit Obergrenze (Beträge über 100 Mio. € sind keine
   Bezirksmittel), nur Zählungen und Summen, keine Texte, Lizenz CC0 (Punkt 109).

## 4. Kriterien (Entwurf, vor der Messung festgelegt)

- Präzision der erweiterten Regel auf der frischen Stichprobe, hochgerechnet über die Schichten, mindestens 0,9.
- Recall gegen die Kodierer, mindestens 0,6 (heute etwa 0,2).
- α zwischen den beiden Kodierern für „Bezirksmittel ja/nein“ mindestens 0,8 (Vorhaben 21 maß 0,94).
- Nicht erreicht: das Vorhaben endet verworfen, die Seite sagt es.

## 5. Offen

- Kriterien bestätigen (Konrad).
- Ob die Seite „Geld“ einen Abschnitt auf `vorgaenge.html` oder eine eigene Unterseite bekommt; erst nach der
  Messung.
