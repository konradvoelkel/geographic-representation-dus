# Datenpaket duesseldorf-versprechen (Wahlprogramme und Versprechen, Düsseldorf, gepackt am 2026-11-30)

Die Zusagen aus den Wahlprogrammen 2020 und der Kooperationsvereinbarung vom Januar 2021 als **Kennungen und
Zählungen**: welche Zusage (als Hash) zu welchem Dokument, welcher Partei und welchem Politikfeld gehört und
zu welchem Vorgang des Rates sie nach der zweiten Stufe passt. Vorhaben 25 (`docs/plans/25-versprechen.md`,
§ 17; `docs/decisions.md`, Punkt 105). Erzeugt mit `georep --profile duesseldorf pack --pledges --from
<messdaten/25-versprechen> snapshots/duesseldorf-versprechen`; `[pledges].package` des Profils zeigt hierher, `bootstrap`
kopiert die Dateien nach `external/versprechen/`, und der Schritt `pledges` liest sie. Der Ordner wird
**nur gelesen** (`Layout.guard_writable`).

**Kein Text.** Weder ein Zusagesatz noch ein Absatz noch ein Stichwort eines Programms steht in einer
Datei (Urheberrecht; die Programme tragen keine freie Lizenz). Jede Zelle hat höchstens ein Wort; `pack`
bricht ab, wenn eine mehr trägt oder ein Zusagesatz der Quelle als Zelle vorkommt
(`enrich.pledges.check_package`, `tests/property/test_pledges_props.py`). Die Kennung einer Zusage ist die
SHA-256-Kurzform (zwölf Stellen) ihrer lokalen Kennung aus Dokument, Seite und Nummer; ohne die lokalen
Texte lässt sie sich nicht auflösen.

## Herkunft und Lizenz

- Quelle: eigene Berechnung. Ein lokales Sprachmodell (`qwen3.6:27b`) zog die Zusagen aus den Texten der
  Programme (Quellen und Bestand: `docs/plans/25-quellen.md`; die Texte liegen nur lokal). Für jede Zusage
  nannte der hybride Abruf (BM25 und Einbettung, Vorhaben 18) die drei nächsten Vorgänge ohne Berichts- und
  Informationsvorgänge (Messdokument § 15); dasselbe Modell mit einem strengen Prompt entschied je Paar, ob
  der Vorgang die Zusage umsetzen oder anstoßen will. Die zweite Stufe lief auf **allen** Paaren
  (`docs/plans/25-versprechen-stufe2-alle.py`); die Präzision wurde nicht neu gemessen, die Stichprobe der
  Umbaurunde bleibt der Beleg (§ 16).
- Lizenz: **CC0 1.0** für alle Spalten. Die Daten enthalten keinen geschützten Ausdruck. Die Spalte
  `politikfeld` trägt Hauptthemen des Comparative Agendas Project (CAP), die das Modell der Zusage zuwies;
  als Codes in einer Zählung stehen sie wie die Politikfelder von `themen.html` unter CC0 (Konrad,
  2026-12-03, ersetzt Frage 37; Namensnennung und Zitat des CAP bleiben: Codes nach dem Comparative
  Agendas Project, German Policy Agendas Project, Breunig, Guinaudeau und Schnatterer 2021). Das ist
  seine Wahl, keine Rechtsberatung.
- **Vorläufig**: α der Kodierer 0,635, unter der vorab festgelegten Schwelle 0,7; gebaut auf Entscheidung
  (Punkt 105). Zwei lokale Modelle, kein menschlicher Goldstandard, die Präzision ist zirkulär.

## Inhalt mit Prüfsummen (SHA-256)

| Datei | Bytes | SHA-256 |
|---|---|---|
| `external/versprechen/zusagen.parquet` | 37 394 | `13e6486e5248c3015ec5e5eb02eeb213454040148848743ae7e784403cee38a4` |
| `external/versprechen/dokumente.parquet` | 2 553 | `d3d71c8ca8975dc0952ecdaff6f17b8e041cad75d6de3cd5de3648bf6053bebb` |

Zusammen 39 947 Bytes. `tests/unit/test_data_packages.py` hält diese Tabelle gegen die
Dateien im Repo.

## Zahlen

| Größe | Wert |
|---|---|
| Dokumente | 8 |
| Absätze | 1 994 |
| Zusagen | 3 558 |
| Zusagen mit Treffer | 787 |
| Paare mit Treffer | 1 087 |
| Paare geprüft | 10 674 |

## Spalten

`zusagen.parquet`: `zusage` (Hash), `dokument` (Kennung wie in `[pledges].documents`, etwa `cdu-2020`),
`partei` (Schlüssel aus `[pledges].parties`; leer bei der Vereinbarung), `politikfeld` (Hauptthema des CAP,
1 bis 10, 12 bis 21, 23, 99; vom Extraktionsmodell), `vorgang` (OParl-Adresse des Vorgangs aus Vorhaben 14;
leer, wenn unter Rang 1 bis 3 keiner die zweite Stufe passiert), `rang` (1 bis 3; leer ohne Vorgang), `stufe`
(`ja`; leer ohne Vorgang). Eine Zusage ohne Treffer hat eine Zeile, eine mit Treffern eine je Vorgang.

`dokumente.parquet`: `dokument`, `partei`, `art` (`programm` oder `vereinbarung`), `jahr`, `absaetze` (Absätze,
die nach den Regeln der Messung in Betracht kamen), `zusagen`.

## Was im Paket **nicht** liegt

- die Texte der Programme, die Absätze, die Zusagesätze und alles Wörtliche daraus,
- Parteien ohne Programm (sie stehen im Profil und auf der Seite als „kein Programm gefunden“),
- die Kodierung und die Messdaten (`validierung/25-versprechen*/`).
