# Validierung 21-geld

Erzeugt von `georep validate merge` am 2026-11-29; nicht von Hand ändern. Der Ablauf steht in [docs/validierung.md](../../docs/validierung.md).

- **Codebuch**: `codebuch.toml`, Version 1; Einheit `pair_with_span`, 4 Fragen.
- **Stichprobe**: 100 Einheiten aus Profil `duesseldorf`, geschichtet nach `schicht`, gewichtet mit N_h/n_h (`stichprobe.csv`, `stichprobe.json`).
- **Kodierer**: zwei KI-Kodierer, unabhängig voneinander und ohne die Ausgabe des geprüften Verfahrens; die 64 Uneinigkeiten entschied ein dritter Agent (Schlichtung). **Kein menschlicher Goldstandard**: die Labels messen Übereinstimmung mit einem stärkeren Modell, nicht mit Menschen.
- **Modelle**: Kodierer A `qwen3.6:27b`, Kodierer B `gemma4:latest`, Schlichtung `claude-sonnet-5-5`.
- **Datum**: 2026-11-29.

Übereinstimmung A–B je Frage; Stufe 3 verlangt α ≥ 0,80 (ordinal bei ordinaler, intervall bei Intervallskala, sonst nominal):

| Frage | Skala | gestellt | gleich | Cohens κ | Krippendorffs α | genügt |
|---|---|---|---|---|---|---|
| `zusammen` | nominal | 100 | 85 von 100 (85,0 %) | 0,387 | 0,361 | nein |
| `grund` | nominal | 21 | 4 von 6 (66,7 %) | 0,520 | 0,551 | nein |
| `bezirksmittel` | binary | 100 | 97 von 100 (97,0 %) | 0,936 | 0,936 | ja |
| `beschlusslage` | nominal | 100 | 71 von 100 (71,0 %) | 0,012 | -0,047 | nein |

## labels.csv

| Spalte | Inhalt |
|---|---|
| `id` | Schlüssel der Einheit (`stichprobe.csv` trägt seine Teile einzeln) |
| `frage` | die Frage aus dem Codebuch |
| `kodierer_a`, `kodierer_b` | die Antworten von A und B; leer, wo die Frage nicht gestellt war |
| `schlichtung` | die Antwort der Schlichtung; leer, wo A und B einig waren |
| `label` | das Endlabel: das gemeinsame, sonst das der Schlichtung |
