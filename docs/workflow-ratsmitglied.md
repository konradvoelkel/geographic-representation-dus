# Arbeitsablauf: neu im Rat, ein Gebiet oder ein Thema einarbeiten

Stand 2026-10-14, Kopf und Fakten nachgezogen am 2026-11-26 (`v0.32.0`), die neuen Seiten der Phase „Zeigen“
am 2026-11-28 (`v0.47.0`). Diese Sicht
ist ein **Beispiel**, kein Versprechen: sie zeigt Schritt für
Schritt, wie jemand, der neu im Rat der Stadt Düsseldorf ist, mit der veröffentlichten Seite und den
Schnittstellen schneller findet, was zu seinem Gebiet oder seinem Thema gehört — und § 4 sagt
ehrlich, was die Seite dafür **nicht** kann. Jede Behauptung unten ist am 2026-10-14 an der
veröffentlichten Seite oder an den Seitenvorlagen geprüft. Die Zahlen sind die jenes Tages: seit
dem 2026-11-18 liest die Hauptseite ihre Texte selbst mit pypdf 7.1.0 statt der Texte der Arbeit
([decisions.md](decisions.md), Punkt 68), und die Treffer liegen rund ein Prozent höher (10 799
statt 10 739 Dokumente mit Treffer); die Schritte bleiben dieselben.

Die drei anderen Sichten: [technik.md](technik.md), [inhalt.md](inhalt.md),
[statistik.md](statistik.md). Als durchgehendes Beispiel dient **Wahlbezirk 39, Benrath,
Stadtbezirk 9** und das Thema **Verkehr**; jeder Schritt funktioniert mit jeder anderen Nummer und
jedem anderen Thema genauso.

Alle Adressen unten sind relativ zu
<https://konradvoelkel.github.io/geographic-representation-dus/>.

## 1. Der Weg über die Seite

**Die Startseite** (seit `v0.40.0`) ist der schnellste Einstieg: drei oder vier Sätze Kurzfassung, jeder
mit Link auf die Stelle der Auswertung, aus der seine Zahl kommt, und eine Karte der Wahlbezirke mit
einem Punkt je Ort, der in Dokumenten vorkommt. Der Zeitregler darunter steht beim Öffnen auf den
letzten zwölf Monaten, der Filter „Gremium“ wählt etwa die Bezirksvertretung 9; ein Klick auf einen
Punkt öffnet die Dokumente dazu. Die Einstellung steht in der Adresse und ist teilbar, etwa
`#zeitraum=2024-10..2025-09&gremium=BV9`. Ein Punkt heißt „der Name kommt im Dokument vor“, nicht „das
Dokument handelt davon“; die Karte sagt das selbst. Die ganze Auswertung, um die es in den Schritten
unten geht, steht unter `details.html`; alte Links mit Anker auf die Wurzel leitet die Startseite
dorthin weiter.

### Schritt 1: die Größenordnungen (eine Minute)

Die [Kernzahlen](https://konradvoelkel.github.io/geographic-representation-dus/details.html#kernzahlen) ganz oben
sagen, worüber geredet wird: 41 Wahlbezirke aus 306 Stimmbezirken, **19 108 Ratsdokumente** der
Wahlperiode 2020 bis 2025, davon 19 033 mit Text, 5 727 Suchbegriffe, 10 739 Dokumente mit Treffer.
Das ist der Rahmen: ein einzelner Wahlbezirk liegt zwischen 316 und 1 761 Treffern.

### Schritt 2: das eigene Gebiet markieren

Ins Suchfeld unter
[`#suche`](https://konradvoelkel.github.io/geographic-representation-dus/details.html#suche) „Benrath" tippen
oder die Adresse gleich teilbar aufrufen:

**[`details.html#suche=Benrath`](https://konradvoelkel.github.io/geographic-representation-dus/details.html#suche=Benrath)**

Die Vorschlagsliste führt den Wahlbezirk („Benrath", Wahlbezirk 39, 811 Dokumente) **und** die
Straßen, die seinen Namen tragen („benrather schloßallee" 29 Dokumente, „benrather marktplatz" 13).
Die Auswahl des Wahlbezirks markiert ihn gleichzeitig in der Karte, in der Tabelle „Je Wahlbezirk" und
im Streudiagramm, und die markierte Tabellenzeile klappt aus der Vorschau von selbst auf. Die Adresse
in der Leiste ist teilbar — ein Link an die Fraktion zeigt dort dieselbe Markierung.

Die Zeile des Bezirks 39 in der Tabelle
[`#wahlbezirke`](https://konradvoelkel.github.io/geographic-representation-dus/details.html#wahlbezirke) sagt
dann: 811 Treffer, 11 318 Wahlberechtigte, 6 650 Wähler, 58,8 % Wahlbeteiligung, Trefferquote 0,072,
**189 Begriffe**, und als häufigste Begriffe „münchener straße (135), koblenzer straße (109), frankfurter
straße (96), benrodestraße (67), bonner straße (62)". Die Spaltenköpfe sind Sortierschalter.

### Schritt 3: woran die Sichtbarkeit des Gebiets hängt

Der Abschnitt
[`#begriffe`](https://konradvoelkel.github.io/geographic-representation-dus/details.html#begriffe) hat je
Wahlbezirk eine aufklappbare Liste **aller** seiner Begriffe mit Dokumentzahl (sie wird beim ersten
Aufklappen aus `data/begriffe.json` nachgeladen). Zwei Dinge sind dort gleich mitzulesen:

- Die **20 trefferstärksten Begriffe stadtweit** — „grafenberger allee" (205), „vennhauser allee"
  (176), „hofgarten" (172) — zeigen, wie viel ein einzelner großer Straßenname trägt.
- Die **55 stadtweiten Begriffe** über dem 99-%-Quantil (64 Dokumente) sind benannt, weil viele ihrer
  Dokumente **nicht** von dem Bezirk handeln, dessen Wörterbuch sie führt. Für Benrath betrifft das
  „münchener straße" (135 Dokumente, geteilt mit sechs anderen Bezirken) und „koblenzer straße" (109,
  geteilt mit 40 und 41). Wer die Zahl 811 liest, sollte diese Liste gesehen haben.

### Schritt 4: die Dokumente wirklich öffnen

**Jeder Begriff auf der Seite ist eine Schaltfläche.** Ein Klick auf „benrodestraße" öffnet einen
Dialog mit den 67 Dokumenten, neueste zuerst, je Zeile Datum, Titel, Drucksachennummer, Dokumentart,
Urheber — und einen Link auf das PDF im Ratsinformationssystem, also auf
`https://ris-oparl.itk-rheinland.de/Oparl/bodies/0015/downloadfiles/<datei>.pdf`. Von dort ist es ein
Schritt in das Ratsinformationssystem selbst, wo Beratungsfolge, Sitzung und Beschluss stehen, die
diese Seite nicht hat.

Unter jedem Dokument stehen seit der Phase „Zeigen“ bis zu drei Zeilen mehr, je mit dem Satz, wie
sie geprüft sind: der **Vorgang** (welche Drucksachen es nennt oder von welchen es genannt wird, etwa
die Antwort auf eine Anfrage, Vorhaben 14), die **Beschlusslage** eines Antrags (angenommen, abgelehnt,
offen, mit Gremium und Tag, Vorhaben 26) und, nur in der Hauptperiode, fünf **ähnliche Dokumente** zum
Aufklappen (Vorhaben 18). Für Benrath heißt das: von einem Antrag der BV 9 aus ist die Antwort der
Verwaltung und der spätere Beschluss einen Klick weit.

Der Dialog arbeitet mit `data/dokumente.json` (2,2 MB, beim ersten Klick nachgeladen) und braucht
darum einen Webserver; aus dem Dateisystem geöffnet sagt die Seite das.

### Schritt 5: wo über das Gebiet beraten wurde

Die Tabelle „Je Wahlbezirk" im Abschnitt
[`#gremien`](https://konradvoelkel.github.io/geographic-representation-dus/details.html#gremien) zerlegt die 811
Treffer nach dem Gremium, das das Dokument eingebracht hat:

| Bezirk | Stadtbezirk | Treffer | eigene BV | andere BV | Rat | Ausschüsse | Beiräte | unbekannt |
|---|---|---|---|---|---|---|---|---|
| 39 Benrath | 9 | 811 | **403 (49,7 %)** | 170 | 29 | 204 | 5 | 0 |

Also: die Hälfte dessen, was über Benrath geschrieben wird, kommt aus der **Bezirksvertretung 9** —
dem Gremium, in dem es zuerst zu lesen ist. Ein Viertel kommt aus den Ausschüssen des Rates.

**Das Gremium wird nicht geschätzt, und der Abschnitt sagt, woher es kommt.** Erste Quelle ist das
Kürzel der Drucksachennummer (`BV9/…`, `RAT/…`, `OVA/…`); in der Hauptperiode trägt jede der 19 108
Nummern eines, also kommt dort jedes Gremium von dort. Zweite Quelle ist seit Punkt 58 die
**Beratungsfolge** des Ratsinformationssystems — die Gremien, die ein Dokument beraten haben. Sie
entscheidet nur, wo die Nummer kein bekanntes Gremium nennt, und auch dann nur, wenn sie genau eine
Organisation nennt; der Abschnitt nennt beide Anteile mit Zahlen. Für Düsseldorf steht dort, dass
Nummer und Folge in 16 902 Fällen übereinstimmen und sich in 145 widersprechen (0,9 % der
Vergleiche) — **wo beide etwas sagen, bleibt die Nummer**, denn die Folge ist ein Weg und die Nummer
eine Akte. Auf den anderen Seiten trägt die Folge mehr: in `2014-2020/` kommen 5 659 Gremien aus ihr
und 1 535 Dokumente bleiben offen, weil ihre Folge mehrere Gremien nennt, und in
`moenchengladbach/`, wo keine Nummer ein Kürzel trägt, kommen **alle** 1 620 erkannten Gremien aus
der Folge.

Was aus den Anträgen wurde, steht auf
[`vorgaenge.html`](https://konradvoelkel.github.io/geographic-representation-dus/vorgaenge.html):
die Beschlusslage je Gremium (angenommen, abgelehnt, zurückgezogen, offen), der Erfolg der Anträge je
Fraktion (explorativ, ohne Rangfolge) und welche Anfragen eine Antwort im System oder in der Sitzung
haben. Wie einstimmig die Gremien entscheiden, steht auf
[`akteure.html#abstimmungen`](https://konradvoelkel.github.io/geographic-representation-dus/akteure.html#abstimmungen).

Wer wissen will, welche Bezirke stark und welche schwach an ihrer eigenen Bezirksvertretung hängen,
schaltet die Karte unter
[`#karte`](https://konradvoelkel.github.io/geographic-representation-dus/details.html#karte) auf **„Anteil eigene
Bezirksvertretung"** (die Klassen reichen von unter 37 % bis ab 62 %) — dieselbe Einfärbung erscheint
dann als Zahl in der Kennzahlspalte der Bezirkstabelle.

### Schritt 6: ein Thema statt eines Gebiets — Beispiel Verkehr

Für ein Thema gibt es drei Zugänge, und alle sind Schätzungen, keine Volltextsuche.

**Das Politikfeld** (seit `v0.47.0`).
[`themen.html`](https://konradvoelkel.github.io/geographic-representation-dus/themen.html) gibt jedem
Ratsdokument eines der 21 Hauptthemen des Comparative Agendas Project, nach dem auch Bundestag und
Landtage kodiert sind; Verkehr trägt in der Hauptperiode rund ein Viertel der Dokumente. Die Seite
zeigt die Felder je Gremiumsart, je Fraktion und je Wahlbezirk und sagt, wie gut der Klassifikator
trifft (Makro-F1 0,70, geprüft von KI-Kodierern, nicht von Menschen). Die Zählungen mit den Feldern
stehen wie der Rest der Seite unter CC0; nur die Vergleichswerte des Bundestags bleiben unter den Bedingungen des CAP. Wo amtliche Zahlen viel Bedarf zeigen (Unfälle,
soziale Lage, Kinder), stellt
[`bedarf.html`](https://konradvoelkel.github.io/geographic-representation-dus/bedarf.html) neben die
Nennungen.

**Der Ausschuss.** Die zweite Tabelle unter
[`#gremien`](https://konradvoelkel.github.io/geographic-representation-dus/details.html#gremien), „Dokumente je
passendem Ausschuss", ordnet jedem Dokument mit Text den Ausschuss zu, der sachlich zu ihm passt —
auch einem, das nie in einem Ausschuss war:

| Ausschuss | Dokumente | Anteil | davon ohne Ausschussberatung | Wahrscheinlichkeit (Median) |
|---|---|---|---|---|
| **Ordnungs- und Verkehrsausschuss (OVA)** | 1 825 | 9,6 % | **1 082** | 60 % |
| Ausschuss für Planung und Stadtentwicklung (APS) | 1 250 | 6,6 % | 710 | 62 % |
| keine Zuordnung (Restklasse) | 11 869 | 62,4 % | 11 284 | — |

Die Spalte „davon ohne Ausschussberatung" ist die interessante: rund 1 082 der 1 825
Verkehrsdokumente tragen **kein** OVA-Kürzel in ihrer Drucksachennummer, ihre Zuordnung ist also
eine echte Schätzung und keine Wiederholung dessen, was ohnehin in der Nummer steht. (Die Zahlen
sind die der veröffentlichten Seite; ein Lauf auf einem anderen Rechner landet um einzelne Dokumente
daneben, weil die Thread-Zahl den Klassifikator in der letzten Stelle bewegt.) Und 62,4 % aller
Dokumente bleiben in der Restklasse — bei den Dokumenten der Bezirksvertretungen sind es vier von
fünf. **Das ist eine Vorsortierung, keine Auskunft.**

**Das Thema.** Die Themen-Tabelle unter
[`#gewichtung`](https://konradvoelkel.github.io/geographic-representation-dus/details.html#gewichtung) nennt die
stärksten Wörter je Thema; Thema 0 heißt „Ordnungs- und Verkehrsausschuss (OVA)" und trägt „ordnungs,
verkehrsausschuss, straße, verkehrsmanagement, rheinbahn, öpnv, radverkehr, verkehr, straßen, platz"
über 2 425 Dokumente (13,9 % der Treffer). Die Zahlen daneben sind eine **Sensitivitätsrechnung** —
sie sagen, wie Tabelle 5 aussähe, wenn jedes Dokument nur mit seinem Anteil an diesem Thema zählte —
und keine Themensuche. Die Themennummern gelten nur für diesen Datenstand.

### Schritt 7: wer schreibt, und wohin die eigene Partei blickt

Welche Funktion ein Dokument hat (Antrag, Anfrage, Beschlussvorlage …), welche Instrumente die
Fraktionen nutzen und wer mit wem gemeinsame Anträge stellt, steht auf
[`akteure.html`](https://konradvoelkel.github.io/geographic-representation-dus/akteure.html), für alle
Fraktionen gleich gebaut.

Der Abschnitt
[`#parteien`](https://konradvoelkel.github.io/geographic-representation-dus/details.html#parteien) hat sechs
kleine Karten, je eine Partei: welcher Anteil **ihrer eigenen** Dokumente einen Wahlbezirk erwähnt.
Die Klassen sind je Partei gerechnet, die Karten sagen also „wohin eine Partei blickt", nicht „wie
viel sie schreibt". Der Umschalter darüber rechnet jede Zelle zusätzlich als **Abweichung vom Mittel
aller Parteien** in Prozentpunkten und als **Verhältnis** dazu — die Frage „redet meine Fraktion über
diesen Bezirk mehr oder weniger als der Durchschnitt" ist damit eine Radiotaste weit.

Die Tabelle „Je Partei" daneben nennt je Fraktion die Dokumentzahl (GRÜNE 2 308, CDU 2 140, SPD 2 107,
FDP 879, Die Linke 792, AfD 183) und die Korrelation zum Stimmenanteil samt der Bonferroni-Grenze
0,008 — das ist die auf sechs gleichzeitige Tests heruntergeteilte 5-%-Schwelle (0,05 / 6), denn bei
sechs Parteien wäre ein „signifikanter" Wert allein durch Zufall zu erwarten. Zwei Dinge gehören dazugelesen: der Urheber ist **abgeleitet** (der OParl-Server füllt seine
Urheberfelder nicht; 0 von 19 109), und 865 Dokumente einzelner Mandatsträger bleiben ohne Partei.
Jede Zuordnung steht mit ihrer Quelle in `dokumente_urheber` zum Download.

### Schritt 8: was gerade läuft

Für die **laufende** Wahlperiode seit dem 14.09.2025 gibt es eine eigene Seite:
**[`2025/`](https://konradvoelkel.github.io/geographic-representation-dus/2025/)** — 4 095 Dokumente,
4 075 mit Text, 2 173 mit Treffer, Karte, Begriffe, Gremien, Urheber und die **Monatsreihe** unter
[`2025/#monate`](https://konradvoelkel.github.io/geographic-representation-dus/2025/details.html#monate) mit zwei
Balken je Monat (alle Dokumente, die mit Treffer) über 14 Monate. Dort gibt es keine Regression und
kein Streudiagramm, weil zu einer laufenden Periode keine Wahlbeteiligung gehört; Kopf und Kurzfassung
sagen das. **Der Stand ist der Erstabruf vom 13.10.2026**, und die Seite nennt ihr Abrufdatum selbst —
der Timer, der die Periode fortschreibt, läuft noch nicht.

Für den langen Blick zurück:
[`2014-2020/`](https://konradvoelkel.github.io/geographic-representation-dus/2014-2020/) rechnet
dieselbe Auswertung über 22 215 Dokumente der vorigen Periode, und der Abschnitt
[`#perioden`](https://konradvoelkel.github.io/geographic-representation-dus/details.html#perioden) der Hauptseite
stellt beide nebeneinander. Benrath ist dort einer der Bezirke mit dem stärksten Rückgang: Quote
0,1283 → 0,0717.

### Schritt 9: eigene Zahlen, ohne Programm

[`#downloads`](https://konradvoelkel.github.io/geographic-representation-dus/details.html#downloads) listet 96
Dateien mit Format, Zeilenzahl, Größe, Beschreibung und SHA-256. Für eine Tabellenkalkulation sind
diese vier der kürzeste Weg:

| Datei | gut für |
|---|---|
| [`data/wahlbezirke_auswertung.csv`](https://konradvoelkel.github.io/geographic-representation-dus/data/wahlbezirke_auswertung.csv) | 41 Zeilen: Treffer, Begriffe, Dokument-IDs, Wahlberechtigte, Wähler, Stimmen je Partei, Wahlbeteiligung, Trefferquote |
| [`data/wahlbezirke_gremien.csv`](https://konradvoelkel.github.io/geographic-representation-dus/data/wahlbezirke_gremien.csv) | Treffer je Bezirk nach Gremium, mit den Stadtbezirken des Bezirks |
| [`data/inverted_index.csv`](https://konradvoelkel.github.io/geographic-representation-dus/data/inverted_index.csv) | 5 727 Zeilen: je Begriff die Dokumente (mit „;" verbunden) |
| [`data/summary.json`](https://konradvoelkel.github.io/geographic-representation-dus/data/summary.json) | die Kernzahlen und beide Spalten von Tabelle 5 in einer Datei, 1,2 KB — das ist die Schnittstelle, aus der auch der Städtevergleich liest. Die zweite Spalte lässt die Wahlbezirke 1 und 10 aus; auf der Seite heißt ihr Kopf seit Punkt 61 „explorativ", weil sie nach dem Ansehen der Daten entstanden ist ([statistik.md](statistik.md), § 1) |

Die Spalten sind in
[`data/schema.json`](https://konradvoelkel.github.io/geographic-representation-dus/data/schema.json)
maschinenlesbar beschrieben (je Spalte `column`, `dtype`, `description`, `unit`), und `spalten.html`
neben der Auswertung zeigt dieselbe Beschreibung je Tabelle; jede Zeile der Downloads verlinkt sie. Prüfsummen sind SHA-256; Listen sind in CSV mit „; "
verbunden, bei `paper_ids` mit „;".

## 2. Der Weg über die Kommandozeile

Wer mehr als 41 Zeilen braucht — etwa die Dokumente eines Bezirks nach Gremium, Datum und Titel —
nimmt die Parquet-Dateien (ein spaltenweises Tabellenformat, das Typen und Listen mitbringt und das
Polars, DuckDB, R und pandas direkt lesen). Zwei Tabellen sind **nicht** veröffentlicht und nur nach einem eigenen Lauf
da: `papers_gremien` (Gremium je Dokument) und der Korpus `interim/papers.parquet` mit den
Metadaten. Ein Lauf braucht kein Netz, nur die Datenpakete aus dem Repo:

```bash
git clone git@github.com:konradvoelkel/geographic-representation-dus.git   # das Repository holen
cd geographic-representation-dus
uv sync --locked            # Python und alle Pakete genau in den Versionen aus uv.lock
uv run georep bootstrap     # den Datensatz aus reference/ übernehmen
uv run georep run           # alle Offline-Schritte, ohne Netz
uv run georep export        # die Parquet-Ergebnisse zusätzlich als CSV
```

Danach liegen die Tabellen unter `data/duesseldorf/processed/` und der Korpus unter
`data/duesseldorf/interim/papers.parquet`. Welcher Schritt was schreibt, zeigt `uv run georep steps`;
`uv run georep status` sagt je Schritt, ob er aktuell ist und warum.

**Die Dokumente eines Bezirks, die aus einem bestimmten Ausschuss kommen** (geprüft am 2026-10-14,
Polars 1.x):

```python
import polars as pl

B, BEZIRK, GREMIUM = "data/duesseldorf", 39, "OVA"
treffer = pl.read_parquet(f"{B}/processed/wahlbezirke_auswertung.parquet").filter(
    pl.col("wahlkreis_id") == BEZIRK
)
meine = pl.LazyFrame({"id": list(treffer.get_column("paper_ids").item())})
print(
    pl.scan_parquet(f"{B}/interim/papers.parquet")
    .select("id", "date", "reference", "name")
    .join(meine, on="id", how="semi")
    .join(pl.scan_parquet(f"{B}/processed/papers_gremien.parquet").select("id", "gremium"), on="id")
    .filter(pl.col("gremium") == GREMIUM)
    .sort("date", descending=True)
    .collect()
)
```

Ergebnis am 2026-10-14: 811 Treffer im Bezirk 39, davon **59 aus dem Ordnungs- und
Verkehrsausschuss**, der jüngste `OVA/096/2025` vom 03.06.2025 („Maßnahmen zur Optimierung des …").
`select("text")` statt `select("name")` gibt den extrahierten Volltext dazu — der liegt lokal, auf der
veröffentlichten Seite nicht. `papers_gremien.parquet` trägt seit Punkt 58 außerdem `quelle`
(`nummer`, `alias`, `beratungsfolge`, `unbekannt`), `folge_gremium` und `folge_anzahl`: wer wissen
will, welche Zuordnung aus der Nummer kommt und welche aus der Beratungsfolge, nimmt
`select("id", "gremium", "quelle")` und gruppiert danach.

**Welche Begriffe das eigene Gebiet tragen, nach Dokumentzahl:**

```python
import polars as pl

B, BEZIRK = "data/duesseldorf", 39
zeile = pl.read_parquet(f"{B}/processed/wahlbezirke_auswertung.parquet").filter(
    pl.col("wahlkreis_id") == BEZIRK
)
meine = pl.DataFrame({"suchbegriffe": list(zeile.get_column("suchbegriffe").item())})
print(
    pl.read_parquet(f"{B}/processed/inverted_index.parquet")
    .join(meine, on="suchbegriffe", how="semi")
    .sort("anzahl_treffer", descending=True)
    .head(10)
)
```

**Ohne Klon** geht derselbe Blick auf die 41 Zeilen direkt aus der veröffentlichten CSV:

```python
import polars as pl

df = pl.read_csv("wahlbezirke_auswertung.csv")  # vorher von …/data/ geladen
spalten = ["wahlkreis_id", "anzahl_treffer", "wahlbeteiligung", "trefferquote"]
print(df.select(spalten).sort("trefferquote", descending=True))
```

Zwei weitere Befehle, die sich lohnen: `uv run georep regress --exclude 1 10` druckt Tabelle 5, und
`uv run georep regress --controls` Tabelle 6 mit den Kontrollvariablen. Wer die **aktuellen**
Dokumente der laufenden Periode will und bereit ist, dafür Netz zu benutzen, hat einen schnellen und
einen langsamen Schritt:

```bash
uv run georep --profile duesseldorf-2025 bootstrap               # Stand 13.10.2026 aus snapshots/2025/
uv run georep --profile duesseldorf-2025 fetch papers --force    # eine OParl-Seite, 45 bis 85 s
uv run georep --profile duesseldorf-2025 fetch pdfs texts        # nur die neuen PDFs, je 1 s Pause
uv run georep --profile duesseldorf-2025 run                     # Kette und Seite
```

`georep fetch` auf einem leeren Datenverzeichnis dauert dagegen **Stunden** (Hochrechnung: 5,8 h für
19 108 PDFs, 2,8 GB) — das ist nichts, was man nebenbei startet.

## 3. Der Datenstand, den man mitlesen muss

| Was | Stand |
|---|---|
| Ratsdokumente 2020 bis 2025 | Datensatz der Arbeit, November 2025; die Texte seit dem 2026-11-18 neu gelesen mit pypdf 7.1.0 |
| Straßen und Orte (das Wörterbuch) | November 2025 — gilt auch für die beiden anderen Düsseldorfer Perioden |
| Wahlergebnis und Zuschnitt | Kommunalwahl 14.09.2025 |
| Laufende Periode (`2025/`) | Erstabruf 13.10.2026; der Timer ist nicht installiert |
| Sozialdaten der Kontrollvariablen | 31.12.2021 |
| Namen der Gremien | 24.11.2026 (die Seite nennt den Stand selbst) |

Der Kopf jeder Seite nennt ihr Abrufdatum, das neueste Dokument und die Zahl der Dokumente ohne Text
— alles aus dem Modell, nichts fest kodiert.

## 4. Was die Seite nicht kann

Diese Liste ist der Grund, warum der Weg oben mit „finden, dann im Ratsinformationssystem lesen"
endet und nicht dort bleibt.

- **Keine Volltextsuche.** Die Texte der PDFs liegen auf keiner veröffentlichten Seite — aus Lizenz-
  und Datenschutzgründen werden nur abgeleitete Tabellen und Kennungen veröffentlicht. Die Suche
  findet **Namen von Straßen, Orten und Wahlbezirken**, keine Wörter im Dokument. Wer „Radverkehr"
  sucht, findet hier nichts; wer „Benrodestraße" sucht, findet 67 Dokumente. Volltext gibt es nach
  einem lokalen Lauf (`interim/papers.parquet`, Spalte `text`) oder im Ratsinformationssystem selbst;
  lokal sucht `georep search "<frage>"` nach Bedeutung oder nach Wörtern, braucht für die Suche nach
  Bedeutung aber den Modellserver ollama und die Einbettungen eines Laufs mit `--models`.
- **Keine Themensuche.** Der passende Ausschuss und die 20 Themen sind Vorsortierungen mit
  ausgewiesener Unsicherheit: 62,4 % der Dokumente bleiben in der Restklasse, bei den Dokumenten der
  Bezirksvertretungen vier von fünf. Ein Dokument, das kein Thema trifft, ist deswegen nicht
  themenlos. Das Politikfeld auf `themen.html` ordnet jedes Dokument zu, aber als Schätzung eines
  Klassifikators mit genau einem Feld je Dokument, nicht als Suche.
- **Neuigkeiten je Wahlbezirk als Feed, keine Benachrichtigung per Mail.** Seit `v0.27.0` gibt es je
  Wahlbezirk der laufenden Periode einen Atom-Feed (`2025/feeds/wahlbezirk-NN.xml`, etwa
  `2025/feeds/wahlbezirk-39.xml`); die Liste mit Links und dem Stand der Daten steht auf
  `2025/zeit.html` unter „Neuigkeiten je Wahlbezirk" (Vorhaben 17, Stufe 3), die Hauptseite verlinkt
  keinen Feed. Ein Feed trägt den Stand des Schnappschusses, solange kein Timer die Periode
  fortschreibt, und die Seite sagt das. Wer eine Mail will, nimmt die Abo-Funktion des
  Ratsinformationssystems, wenn es eine hat.
- **Keine Sitzungstermine, keine Beratungsfolge je Dokument auf der Seite.** Seit `v0.46.0` sagt der
  Dialog bei einem Antrag, was zuletzt in der Sache entschieden wurde, aus dem Eintrag der
  Sitzungsleitung; ob der Eintrag stimmt, zeigt nur die Niederschrift. Wann die nächste Sitzung ist,
  sagt die Seite nicht. Die Beratungsfolge (`consultation`, bei 18 708 von 19 109 Dokumenten der
  Hauptperiode) wird seit Punkt 58 **gelesen**, aber nur als zweite Quelle des Gremiums und nur als
  Zahl: wie viele Dokumente ihr Gremium von ihr haben, wie oft sie der Nummer zustimmt oder
  widerspricht. Welche Stationen ein einzelnes Dokument durchlaufen hat, steht **nicht** auf der
  Seite und in keiner veröffentlichten Datei — dafür ist das Ratsinformationssystem da. Die
  Beratungen selbst, die Sitzungen mit Tagesordnung und Ergebnis sind seit dem 2026-11-24 lokal
  abgerufen (Fundament F6, `docs/runbook-sitzungen.md`), und die Kette rechnet daraus den
  Beratungsverlauf und die Beschlusslage je Drucksache (Vorhaben 26); beide stehen als Parquet unter
  den Downloads, die Stationen eines einzelnen Dokuments zeigt die Seite selbst nicht.
- **Keine Mandatsträger.** Wer in welchem Gremium sitzt, steht nicht auf der Seite; die Personen und
  Mitgliedschaften aus OParl liegen seit dem 2026-11-24 nur lokal und bleiben dort. Der Urheber eines Dokuments ist eine Fraktion oder eine Klasse,
  keine Person — 865 Dokumente einzelner Mandatsträger bleiben ohne Partei.
- **Keine Suche über mehrere Perioden oder Städte zugleich.** Jede Periode und jede Stadt ist eine
  eigene Seite mit eigener Suche; nur `vergleich.html` und der Abschnitt „Zwei Wahlperioden" stellen
  Zahlen nebeneinander.
- **Die Zahl 811 ist nicht „811 Dokumente über Benrath".** Sie ist „811 Dokumente, in denen ein Name
  aus dem Wörterbuch dieses Bezirks vorkommt". Ein Dokument über die Münchener Straße zählt für sieben
  Bezirke; ein Dokument, das Benrath beim Namen nennt, aber keine Straße darin, zählt **gar nicht** —
  „Benrath" steht in `search.exclude` des Profils, wie alle Stadtteilnamen, weil ein Stadtteil zu grob
  für einen Wahlbezirk ist und oft in mehreren liegt (der Name allein stünde in 411 Dokumenten, die
  63 Namen der Liste zusammen in 19 644). Wie weit die Zahl 811 dadurch trägt, steht in
  [statistik.md](statistik.md), § 3 und § 12.
- **Kein Suchfeld auf `vergleich.html`** und keine Downloads dort: die Vergleichsseite liest nur die
  `summary.json` der Stadtseiten und rechnet selbst nichts.
- **`karte.html` braucht Netz.** Die Hauptkarte und die Karte der Startseite sind inline-SVG und
  funktionieren offline (die Startkarte dann als Fläche je Wahlbezirk); die Leaflet-Karte mit
  OpenStreetMap-Kacheln daneben ist die einzige Datei mit Fremdressourcen.
- **Aus dem Dateisystem geöffnet** (`file://`) bleiben der Dokumentdialog und die Begriffslisten je
  Wahlbezirk leer — der Browser erlaubt das Nachladen dort nicht, und die Seite sagt es. Alles andere,
  Suche eingeschlossen, funktioniert offline.
