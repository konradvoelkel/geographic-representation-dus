# Datenpaket duesseldorf-wahl (Ratswahl 2020, 2025, Düsseldorf, gepackt am 2026-11-30)

Das amtliche Ergebnis der Ratswahl je Wahlbezirk und Partei, die Sitze je Partei und eine Zählung, für
wie viele Sitze der Mandatstyp (direkt gewählt oder über die Liste) bekannt ist. Vorhaben 27
(`docs/plans/27-personen.md`, § 6 und § 10). Erzeugt mit `georep --profile duesseldorf pack --elections
--from <Ergebnispräsentation> snapshots/duesseldorf-wahl`; `[persons].package` des Profils zeigt hierher,
`bootstrap` kopiert die Dateien nach `external/wahl/`, und der Schritt `mandate_types` liest sie. Der
Ordner wird **nur gelesen** (`Layout.guard_writable`).

**Kein Name und keine Kennung.** Die Bewerber tragen in der Quelle Namen; sie stehen in keiner Datei
dieses Pakets. Den Abgleich der Bewerber mit den Ratsmitgliedern aus OParl macht `pack` im Speicher, und
ins Paket kommen nur Zählungen (`abdeckung`). Es gibt keine OParl-Adresse und keine Spalte je Person;
`tests/unit/test_persons_steps.py` prüft das. Schreibt die Quelle den Namen eines Einzelbewerbers ins Parteifeld,
steht hier `Einzelbewerber` (`prep.elections`).

## Herkunft und Lizenz

- Quelle: die amtliche Wahlergebnispräsentation der Stadt (votemanager,
  `https://wep.itk-rheinland.de/vm/prod/kw_<jahr>/05111000/daten/`), geladen am 2026-11-24 mit curl
  (Ladeprotokoll mit Größe und SHA-256 jeder Datei lokal unter `fremddaten/wahlen/votemanager-<stadt>/`).
  Verwendet sind `ergebnis_ebene_5_id_<n>_0.json` je Wahlbezirk und `ergebnis_ebene_3_id_1_0.json`
  (Sitze).
- Lizenz (wörtlich aus der Quelle): **keine Datenlizenz angegeben**. Die Open-Data-CSV derselben Wahl
  stehen auf dem Open-Data-Portal der Stadt unter „Datenlizenz Deutschland – Zero – Version 2.0", dort
  ohne Namen; dieselben Zahlen (Stimmen je Wahlbezirk und Partei) liegen hier als abgeleitetes Paket
  ohne Namen vor (Frage 27.3, Annahme gilt).
- Die Zählung der Deckung stammt aus dem Abgleich mit den Personenlisten des Ratsinformationssystems
  (OParl, Netzlauf von F6), die lokal bleiben.

## Inhalt mit Prüfsummen (SHA-256)

| Datei | Bytes | SHA-256 |
|---|---|---|
| `external/wahl/ergebnisse.parquet` | 12 480 | `7f4262ac0c9d7635a9a63a76f6e771ad2ec7a5915871fa5998ebc0c56c2e0769` |
| `external/wahl/sitze.parquet` | 1 845 | `8c4d48579e37536713a8841e2605238678d7fc595311403155873a9738efcb86` |
| `external/wahl/abdeckung.parquet` | 3 920 | `3b36a9b20551c7fe296c544ebf16ea2ea39a5491f9abd47fe9950723903b0b9a` |

Zusammen 18 245 Bytes. `tests/unit/test_data_packages.py` hält diese Tabelle
gegen die Dateien im Repo.

## Zahlen

| Größe | Wert |
|---|---|
| 2020: Sitze | 90 |
| 2020: Mandatstyp bekannt | 62 |
| 2020: Nenner (Sitze plus Nachrücker) | 94 |
| 2025: Sitze | 92 |
| 2025: Mandatstyp bekannt | 92 |
| 2025: Nenner (Sitze plus Nachrücker) | 93 |

## Spalten

`ergebnisse.parquet`: `jahr`, `wahlbezirk`, `partei`, `stimmen`, `anteil` (Prozent), `gewonnen` (der
Bewerber der Partei gewann den Wahlbezirk), `vorsprung` (Punkte vor der Zweiten beim Gewinner, sonst
Rückstand auf den Ersten, negativ).

`sitze.parquet`: `jahr`, `partei`, `sitze` (Endergebnis der Stadt), `direkt` (in Wahlbezirken gewonnen).

`abdeckung.parquet`: `jahr`, `sitze`, `nachruecker` (Ratsmitglieder, deren Mitgliedschaft später als 60
Tage nach Beginn der Ratsperiode beginnt), `nenner` (Sitze plus Nachrücker, mindestens die Zahl der
Ratsmitglieder), `ratsmitglieder` (die OParl für die Periode nennt), `direkt`, `liste`, `unbekannt`,
`bekannt` (direkt oder Liste), `eigener_wahlbezirk`.

Die Hauptperiode trägt eine **Lücke**: OParl nennt Ratsmitglieder, die 2025 ausgeschieden sind, nicht mehr
(Messdokument § 3.2); der Mandatstyp ist dort nicht für alle Sitze bekannt, und die Seite nennt die Zahl.
