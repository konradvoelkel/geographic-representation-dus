# Datenpaket duesseldorf-2025-politikfelder (Politikfelder, Düsseldorf, Wahlperiode seit der Kommunalwahl 2025, gepackt am 2026-11-28)

Ein Politikfeld nach dem **Comparative Agendas Project** (CAP) je Ratsdokument des Profils
`duesseldorf-2025`: eines der 21 Hauptthemen des CAP-Master-Codebuchs oder 99 („kein Politikfeld
erkennbar"), leer ohne Rohtext. Vorhaben 19, Weg 3b (`docs/plans/19-politikfelder.md`, § 5, § 6 und
§ 10). Erzeugt mit `georep --profile duesseldorf-2025 pack --policy-areas --from politikfelder.parquet
snapshots/duesseldorf-2025-politikfelder`; `[policy_areas].package` des Profils zeigt hierher, `bootstrap` kopiert die Datei
nach `raw/politikfelder_paket.parquet`, und der Schritt `policy_areas` prüft sie gegen den Korpus.
Der Ordner wird **nur gelesen** (`Layout.guard_writable`).

## Lizenz

Wie der Rest der Ergebnisse steht diese Datei unter **CC0 1.0** (https://creativecommons.org/publicdomain/zero/1.0/): sie ist eine
Zuordnung von Dokumenten zu Codes, also eine Zählung und Kennung mit den Codes des CAP als
Spaltenwerten, und keine Übernahme eines Werks des CAP. So hat Konrad es am 2026-12-03 gewählt;
das ersetzt seine Antwort auf Frage 37 („unter NC-SA zeigen", 2026-11-26). Das ist seine Wahl, keine
Rechtsberatung: ein Restrisiko liegt beim Klassifikator, der auf den menschlich kodierten Daten des
German Policy Agendas Project (CC BY-NC-SA 4.0) trainiert ist; nach Konrads Einschätzung braucht
es für Zählungen und Kennungen mit Codes keine Übernahme dieser Lizenz.

Unverändert unter den Bedingungen des CAP, **CC BY-NC-SA 4.0** (https://creativecommons.org/licenses/by-nc-sa/4.0/), stehen das Codebuch
(`validierung/19-politikfelder/codebuch.toml`, eine Bearbeitung des CAP-Codebuchs) und die Zahlen
des CAP selbst (die Vergleichswerte des Bundestags auf `themen.html`, die Trainingsdaten). Die
Namensnennung des CAP bleibt auch ohne Lizenzpflicht. Zitat: Comparative Agendas Project, www.comparativeagendas.net; German Policy Agendas Project: Christian Breunig, Benjamin Guinaudeau und Tinette Schnatterer (2021), Policy agendas in Germany – database and descriptive insights, The Journal of Legislative Studies, doi 10.1080/13572334.2021.2010395.

## Modell

- Klassifikator `xlm-roberta-large` (FacebookAI, Revision `c23d21b0`, MIT-Lizenz), feinjustiert auf
  den deutschen CAP-Daten (Anfragentitel des Bundestags 1976–2005, Sätze aus Wahlprogrammen) und auf
  Silberlabels des lokalen Sprachmodells `qwen3.6:27b` für 4 200 Ratsdokumente der Hauptperiode
  (`docs/plans/19-politikfelder-training.py`, Variante 3b).
- Gewichte `training-3b/beste/model.safetensors`, SHA-256 `80ca2a823bd191c26f6f8c4be0f425ed90c1507c657e78468391ea57f9cab309`; die Gewichte
  (2,24 GB) liegen **nicht** im Repo. Jede Zeile trägt die Kennung `xlm-roberta-large@80ca2a82`.
- Eingabe: Titel und die ersten 1 500 Zeichen des Rohtexts (Fundament F1),
  Leerraum zusammengezogen (`georep policy-areas export`), im Modell auf 256 Token gekürzt;
  `abgeschnitten` sagt, ob der Klassifikator weniger als den ganzen Text sah.
- Die Wahrscheinlichkeit (Softmax des gewählten Themas) steht auf 3 Stellen gerundet da.

## Güte

Geprüft nur am Datensatz der Stichprobe (Profil `duesseldorf`, `validierung/19-politikfelder/`): von
zwei KI-Kodierern desselben Modells an 300 Dokumenten, nicht von Menschen (`guete.json`), Makro-F1
0,704 (Bootstrap 0,620–0,807), Genauigkeit 83,7 %; an 200 von Menschen kodierten Bundestagsanfragen
Makro-F1 0,688. Für dieses Profil ist die Datei nicht geprüft (Fragen 46 und 9.10).

## Inhalt mit Prüfsummen (SHA-256)

| Datei | Bytes | SHA-256 |
|---|---|---|
| `processed/politikfelder.parquet` | 16 425 | `1260de62510868212c67e14b5bb0d73dbff3c83ae0ede055592ebb52c160b4c6` |

Zusammen 16 425 Bytes. `tests/unit/test_data_packages.py` hält diese
Tabelle gegen die Dateien im Repo.

## Zahlen

| Größe | Wert |
|---|---|
| Dokumente | 4 095 |
| mit Politikfeld | 4 075 |
| ohne Rohtext | 20 |
| abgeschnitten | 3 443 |

## Spalten

| Spalte | Typ | Inhalt |
|---|---|---|
| `id` | str | OParl-URL des Dokuments, eine Zeile je Korpus-ID, sortiert |
| `politikfeld` | str | Hauptthema des CAP (1–10, 12–21, 23) oder 99; leer ohne Rohtext |
| `quelle` | str | `klassifikator`; leer ohne Rohtext |
| `modell` | str | `xlm-roberta-large@80ca2a82`; leer ohne Rohtext |
| `prompt` | str | leer (kein Sprachmodell) |
| `wahrscheinlichkeit` | float | Softmax des gewählten Themas, 0 bis 1; leer ohne Rohtext |
| `abgeschnitten` | bool | Rohtext über 1 500 Zeichen oder Eingabe über 256 Token; leer ohne Rohtext |
