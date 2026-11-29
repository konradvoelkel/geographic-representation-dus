# Validierung 21-geld-2

Erzeugt von `georep validate merge` am 2026-11-29; nicht von Hand ändern. Der Ablauf steht in [docs/validierung.md](../../docs/validierung.md).

- **Codebuch**: `codebuch.toml`, Version 2; Einheit `pair_with_span`, 4 Fragen.
- **Stichprobe**: 100 Einheiten aus Profil `duesseldorf`, geschichtet nach `schicht`, gewichtet mit N_h/n_h (`stichprobe.csv`, `stichprobe.json`).
- **Kodierer**: zwei KI-Kodierer, unabhängig voneinander und ohne die Ausgabe des geprüften Verfahrens; die 67 Uneinigkeiten entschied ein dritter Agent (Schlichtung). **Kein menschlicher Goldstandard**: die Labels messen Übereinstimmung mit einem stärkeren Modell, nicht mit Menschen.
- **Modelle**: Kodierer A `qwen3.6:27b`, Kodierer B `gemma4:latest`, Schlichtung `claude-sonnet-5-5`.
- **Datum**: 2026-11-29.

Übereinstimmung A–B je Frage; Stufe 3 verlangt α ≥ 0,80 (ordinal bei ordinaler, intervall bei Intervallskala, sonst nominal):

| Frage | Skala | gestellt | gleich | Cohens κ | Krippendorffs α | genügt |
|---|---|---|---|---|---|---|
| `zusammen` | nominal | 100 | 79 von 100 (79,0 %) | 0,324 | 0,276 | nein |
| `grund` | nominal | 28 | 5 von 7 (71,4 %) | 0,548 | 0,567 | nein |
| `bezirksmittel` | binary | 100 | 97 von 100 (97,0 %) | 0,938 | 0,938 | ja |
| `beschlusslage` | nominal | 100 | 80 von 100 (80,0 %) | 0,188 | 0,120 | nein |

## labels.csv

| Spalte | Inhalt |
|---|---|
| `id` | Schlüssel der Einheit (`stichprobe.csv` trägt seine Teile einzeln) |
| `frage` | die Frage aus dem Codebuch |
| `kodierer_a`, `kodierer_b` | die Antworten von A und B; leer, wo die Frage nicht gestellt war |
| `schlichtung` | die Antwort der Schlichtung; leer, wo A und B einig waren |
| `label` | das Endlabel: das gemeinsame, sonst das der Schlichtung |
