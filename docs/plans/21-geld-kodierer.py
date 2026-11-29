"""Lokaler Kodierer für `validierung/21-geld` (Vorhaben 21, Stufe 1): ein ollama-Modell füllt `antworten.jsonl`.

    flock /media/konrad/xtraspace/georep/gpu-queue/gpu.lock \\
        uv run python -I docs/plans/21-geld-kodierer.py A qwen3.6:27b [21-geld-2]
    flock … uv run python -I docs/plans/21-geld-kodierer.py B gemma4:latest [21-geld-2]

Das dritte Argument ist das Vorhaben (Vorgabe `21-geld`, Runde 1); für die Umbaurunde `21-geld-2` (Codebuch
Fassung 2): dann steht im Systemprompt zusätzlich `PRUEFUNG`, damit B nicht fast immer „ja“ sagt.

Liest `auftrag.jsonl` und `codebuch.md` im Ordner des Kodierers (`validation.coding_root`, per
`GEOREP_VALIDATION__CODING_ROOT`; nie im Repo) und schreibt je Einheit eine Antwortzeile wie ein
Kodier-Agent nach `docs/validierung.md`, § 4.1: ein eigenes Urteil je Einheit, kein Skript über
mehrere Zeilen. Das Modell spricht über die Naht von F5 (`georep.ml.ollama`): Temperatur 0, Seed fest,
keine Denkspur. Keine Ausgabe des geprüften Verfahrens im Prompt (der Auftrag enthält keine). Eine
Antwort, die kein gültiges JSON mit den erlaubten Werten ist, wird bis zu dreimal mit anderem Seed
neu erfragt; danach steht der Rückfall (`sonstiges`, `nein`, `nicht_erkennbar`) mit dem Vermerk
„[Rückfall]“ in der Begründung, und das Skript zählt sie. Wiederaufnahme: Einheiten mit Antwort
bleiben stehen.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

from georep.ml.base import GenerationOptions
from georep.ml.ollama import OllamaGenerator, client_from_settings
from georep.settings import Ml

ZUSAMMEN = ("ja", "nein", "unklar")
GRUND = ("teilbetrag", "fremdes_vorhaben", "gesamtstaedtisch", "ort_nur_fundstelle", "sonstiges")
BEZIRK = ("ja", "nein")
LAGE = ("beschlossen", "abgelehnt", "vertagt", "nicht_erkennbar")
SYSTEM = (
    "Du bist ein sorgfältiger Kodierer für eine Inhaltsanalyse von Dokumenten aus dem Ratsinformationssystem "
    "einer deutschen Großstadt. Du urteilst nur nach dem Codebuch und dem gezeigten Ausschnitt. "
    "Antworte ausschließlich mit einem JSON-Objekt, ohne Text davor oder danach."
)
PRUEFUNG = (
    " Prüfe bei jeder Einheit die Prüffolge des Codebuchs Punkt für Punkt, bevor du `ja` antwortest: "
    "suche im gesamten gezeigten Text ausdrücklich nach einem größeren Gesamtbetrag (Gesamtkosten, insgesamt), "
    "nach Listen und Ansätzen und nach gesamtstädtischen Programmen. `ja` ist die Ausnahme und braucht, dass der "
    "Betrag eindeutig der Betrag des ortsbezogenen Vorhabens ist; im Zweifel `nein`."
)
FORMAT = """Antwortformat (nur dieses JSON-Objekt, alle Schlüssel immer vorhanden):
{"begruendung": "ein kurzer Satz", "zusammen": "ja|nein|unklar", "grund": "teilbetrag|fremdes_vorhaben|gesamtstaedtisch|ort_nur_fundstelle|sonstiges oder null (null, wenn zusammen = ja)", "bezirksmittel": "ja|nein", "beschlusslage": "beschlossen|abgelehnt|vertagt|nicht_erkennbar"}"""


def prompt(codebuch: str, aufgabe: dict[str, object]) -> str:
    docs = aufgabe["dokumente"]
    assert isinstance(docs, list)
    anfang, fenster = docs[0], docs[1]
    kontext = aufgabe.get("kontext", {})
    assert isinstance(kontext, dict)
    return (
        f"{codebuch}\n\n=== EINHEIT ===\n"
        f"Titel: {anfang.get('titel', '')}\n"
        f"Ortsbegriffe (orte): {kontext.get('orte')}\n"
        f"Wahlbezirke des Dokuments (zahl_wb): {kontext.get('zahl_wb')}\n\n"
        f"--- Anfang des Dokuments ---\n{anfang['ausschnitt']}\n\n"
        f"--- Fenster um den Betrag (der Betrag steht zwischen ⟦ und ⟧) ---\n{fenster['markiert']}\n\n"
        f"{FORMAT}"
    )


def lesen(text: str) -> dict[str, object] | None:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    return obj if isinstance(obj, dict) else None


def gueltig(o: dict[str, object]) -> bool:
    z, g = o.get("zusammen"), o.get("grund")
    if (
        z not in ZUSAMMEN
        or o.get("bezirksmittel") not in BEZIRK
        or o.get("beschlusslage") not in LAGE
    ):
        return False
    if z == "ja":
        return g in (None, "null", "")
    return g in GRUND


def main() -> None:
    coder, modell = sys.argv[1], sys.argv[2]
    projekt = sys.argv[3] if len(sys.argv) > 3 else "21-geld"
    system = SYSTEM + (PRUEFUNG if projekt != "21-geld" else "")
    wurzel = Path(os.environ["GEOREP_VALIDATION__CODING_ROOT"]) / projekt / coder
    codebuch = (wurzel / "codebuch.md").read_text(encoding="utf-8").split("## Antworten")[0]
    aufgaben = [
        json.loads(z) for z in (wurzel / "auftrag.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    antworten = [
        json.loads(z) for z in (wurzel / "antworten.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert [a["id"] for a in aufgaben] == [a["id"] for a in antworten]
    client = client_from_settings(Ml())
    gen = OllamaGenerator(client, modell)
    t0 = time.perf_counter()
    rueckfall = 0
    for i, (auf, ant) in enumerate(zip(aufgaben, antworten, strict=True)):
        if ant["zusammen"] is not None:
            continue
        text = prompt(codebuch, auf)
        erg: dict[str, object] | None = None
        for versuch in range(3):
            opt = GenerationOptions(
                temperature=0.0, seed=versuch, num_ctx=8192, num_predict=400, think=False
            )
            antwort = gen.generate(text, system=system, options=opt)
            erg = lesen(antwort.text)
            if erg is not None and gueltig(erg):
                break
            erg = None
        if erg is None:
            rueckfall += 1
            erg = {
                "zusammen": "nein",
                "grund": "sonstiges",
                "bezirksmittel": "nein",
                "beschlusslage": "nicht_erkennbar",
                "begruendung": "[Rückfall] keine gültige Antwort des Modells",
            }
        ant["zusammen"] = erg["zusammen"]
        ant["grund"] = None if erg["zusammen"] == "ja" else erg["grund"]
        ant["bezirksmittel"] = erg["bezirksmittel"]
        ant["beschlusslage"] = erg["beschlusslage"]
        ant["begruendung"] = str(erg.get("begruendung", ""))[:300]
        if (i + 1) % 5 == 0 or i == len(aufgaben) - 1:
            (wurzel / "antworten.jsonl").write_text(
                "".join(json.dumps(a, ensure_ascii=False) + "\n" for a in antworten),
                encoding="utf-8",
            )
            print(
                f"{i + 1}/{len(aufgaben)} {time.perf_counter() - t0:.0f} s, Rückfälle {rueckfall}",
                flush=True,
            )
    (wurzel / "antworten.jsonl").write_text(
        "".join(json.dumps(a, ensure_ascii=False) + "\n" for a in antworten), encoding="utf-8"
    )
    print(
        f"fertig: Kodierer {coder}, Modell {modell}, Rückfälle {rueckfall}, {time.perf_counter() - t0:.0f} s"
    )


if __name__ == "__main__":
    main()
