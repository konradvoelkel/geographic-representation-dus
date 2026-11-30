"""Lokaler Kodierer für `validierung/25-versprechen*` (Vorhaben 25, Stufe 1): ein ollama-Modell füllt `antworten.jsonl`.

    flock /media/konrad/xtraspace/georep/gpu-queue/gpu.lock \\
        uv run python -I docs/plans/25-versprechen-kodierer.py A qwen3.6:27b 25-versprechen
    flock … uv run python -I docs/plans/25-versprechen-kodierer.py B gemma4:latest 25-versprechen

Das dritte Argument ist das Vorhaben: `25-versprechen-zusagen` (Teil b), `25-versprechen` (c),
`25-versprechen-erfuellung` (d), `25-versprechen-recall` (e). Wie `21-geld-kodierer.py`: liest
`auftrag.jsonl` und `codebuch.md` im Ordner des Kodierers (`validation.coding_root`, per
`GEOREP_VALIDATION__CODING_ROOT`; nie im Repo), schreibt je Einheit eine Antwortzeile (ein eigenes Urteil
je Einheit), spricht über die Modellnaht von F5 (`georep.ml.ollama`) mit Temperatur 0, festem Seed, ohne
Denkspur. Keine Ausgabe des geprüften Verfahrens im Prompt: der Auftrag zeigt weder Rang noch Score noch
Schicht. In Teil c und e verlangt der Prompt die **Pflichtwahl** (nie „unklar“) und vor der Wahl die
Gegenfrage „Welches Detail der Zusage fehlt?“, die als `fehlt:` in der Begründung steht (Plan § 6: Kodierer B
sagte in Vorhaben 21 in 93 von 100 Fällen „ja“). Eine ungültige Antwort wird bis zu dreimal mit anderem Seed
neu erfragt; danach steht der Rückfall (die vorsichtigste Antwort) mit dem Vermerk „[Rückfall]“, das Skript
zählt sie. Wiederaufnahme: Einheiten mit Antwort bleiben stehen. Die Texte der Programme stehen in den
Aufträgen und Antworten, die nur lokal liegen.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from georep.ml.base import GenerationOptions
from georep.ml.ollama import OllamaGenerator, client_from_settings
from georep.settings import Ml

SYSTEM = (
    "Du bist ein sorgfältiger Kodierer für eine Inhaltsanalyse von Wahlprogrammen und Dokumenten aus dem "
    "Ratsinformationssystem einer deutschen Großstadt. Du urteilst nur nach dem Codebuch und dem gezeigten "
    "Ausschnitt. Antworte ausschließlich mit einem JSON-Objekt, ohne Text davor oder danach."
)
PFLICHT = (
    " Wähle immer eine der erlaubten Antworten, nie eine andere. Beantworte vor der Wahl die Gegenfrage in "
    "`fehlendes_detail`: Welches Detail der Zusage (Gegenstand, Handlung, Ort, Zielgruppe, Umfang) fehlt im "
    "Vorgang oder Antrag? Steht dort nichts Wesentliches aus der Zusage, ist die Antwort `nein`; `ja` ist die "
    "Ausnahme und braucht, dass Gegenstand und Handlung übereinstimmen. Gleiches Thema genügt nicht."
)


def _text(doc: dict[str, Any]) -> str:
    return str(doc.get("text") or "")


def prompt_b(codebuch: str, t: dict[str, Any]) -> str:
    z, a = t["dokumente"]
    return (
        f"{codebuch}\n\n=== EINHEIT ===\n--- Vorgeschlagene Zusage (Satz eines Modells) ---\n{_text(z)}\n\n"
        f"--- Absatz des Programms ---\n{_text(a)}\n\n"
        'Antwortformat (nur dieses JSON-Objekt):\n{"begruendung": "ein kurzer Satz", '
        '"zusage": "ja|nein", "grund": "nicht_im_absatz|rueckblick|haltung|andere_ebene|unbestimmt oder null (null, wenn zusage = ja)"}'
    )


def vorgang_block(v: dict[str, Any]) -> str:
    return (
        f"Titel: {v.get('titel', '')}\nArt: {v.get('art', '')}\nDatum: {v.get('datum', '')}\n"
        f"Anfang des Dokuments:\n{v.get('ausschnitt', '')}"
    )


def prompt_c(codebuch: str, t: dict[str, Any]) -> str:
    z, v = t["dokumente"]
    return (
        f"{codebuch}\n\n=== EINHEIT ===\n--- Zusage (Satz eines Modells) ---\n{_text(z)}\n\n"
        f"--- Absatz des Programms, aus dem sie stammt ---\n{z.get('absatz', '')}\n\n"
        f"--- Vorgang des Rats ---\n{vorgang_block(v)}\n\n"
        'Antwortformat (nur dieses JSON-Objekt):\n{"fehlendes_detail": "welches Detail der Zusage im '
        'Vorgang fehlt, oder keines", "begruendung": "ein kurzer Satz", "zuordnung": "ja|teilweise|nein"}'
    )


def prompt_d(codebuch: str, t: dict[str, Any]) -> str:
    z, v = t["dokumente"]
    lage = (t.get("kontext") or {}).get("beschlusslage", "")
    return (
        f"{codebuch}\n\n=== EINHEIT ===\n--- Zusage (Satz eines Modells) ---\n{_text(z)}\n\n"
        f"--- Absatz des Programms, aus dem sie stammt ---\n{z.get('absatz', '')}\n\n"
        f"--- Vorgang des Rats ---\n{vorgang_block(v)}\n\n"
        f"--- Beschlusslage laut Beratungsfolge ---\n{lage}\n\n"
        'Antwortformat (nur dieses JSON-Objekt):\n{"begruendung": "ein kurzer Satz", '
        '"erfuellung": "erfuellt|teilweise|nicht|nicht_entscheidbar"}'
    )


def prompt_e(codebuch: str, t: dict[str, Any]) -> str:
    a, v = t["dokumente"]
    return (
        f"{codebuch}\n\n=== EINHEIT ===\n--- Absatz aus Programm oder Vereinbarung ---\n{_text(a)}\n\n"
        f"--- Antrag ---\n{vorgang_block(v)}\n\n"
        'Antwortformat (nur dieses JSON-Objekt):\n{"fehlendes_detail": "welches Detail der Zusage im '
        'Antrag fehlt, oder keines", "begruendung": "ein kurzer Satz", "stuetzt": "ja|nein"}'
    )


# Projekt -> (Prompt, Fragen mit erlaubten Werten, Rückfall, Pflichtwahl-Zusatz)
PROJEKTE: dict[
    str,
    tuple[
        Callable[[str, dict[str, Any]], str],
        dict[str, tuple[str, ...]],
        dict[str, str | None],
        bool,
    ],
] = {
    "25-versprechen-zusagen": (
        prompt_b,
        {
            "zusage": ("ja", "nein"),
            "grund": (
                "nicht_im_absatz",
                "rueckblick",
                "haltung",
                "andere_ebene",
                "unbestimmt",
            ),
        },
        {"zusage": "nein", "grund": "unbestimmt"},
        False,
    ),
    "25-versprechen": (
        prompt_c,
        {"zuordnung": ("ja", "teilweise", "nein")},
        {"zuordnung": "nein"},
        True,
    ),
    "25-versprechen-erfuellung": (
        prompt_d,
        {"erfuellung": ("erfuellt", "teilweise", "nicht", "nicht_entscheidbar")},
        {"erfuellung": "nicht_entscheidbar"},
        False,
    ),
    "25-versprechen-recall": (
        prompt_e,
        {"stuetzt": ("ja", "nein")},
        {"stuetzt": "nein"},
        True,
    ),
}

PROJEKTE["25-versprechen-2"] = PROJEKTE[
    "25-versprechen"
]  # Umbaurunde, Codebuch Fassung 2, gleiche Fragen


def lesen(text: str) -> dict[str, Any] | None:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    return obj if isinstance(obj, dict) else None


def gueltig(projekt: str, o: dict[str, Any]) -> bool:
    fragen = PROJEKTE[projekt][1]
    if projekt == "25-versprechen-zusagen":
        if o.get("zusage") not in fragen["zusage"]:
            return False
        grund = o.get("grund")
        if o["zusage"] == "ja":
            return grund in (None, "null", "")
        return grund in fragen["grund"]
    return all(o.get(q) in werte for q, werte in fragen.items())


def main() -> None:
    coder, modell, projekt = sys.argv[1], sys.argv[2], sys.argv[3]
    prompt, fragen, rueckfall_antwort, pflicht = PROJEKTE[projekt]
    system = SYSTEM + (PFLICHT if pflicht else "")
    wurzel = Path(os.environ["GEOREP_VALIDATION__CODING_ROOT"]) / projekt / coder
    codebuch = (wurzel / "codebuch.md").read_text(encoding="utf-8").split("## Antworten")[0]
    aufgaben = [
        json.loads(z) for z in (wurzel / "auftrag.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    antworten = [
        json.loads(z) for z in (wurzel / "antworten.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert [a["id"] for a in aufgaben] == [a["id"] for a in antworten]
    erste = next(iter(fragen))
    gen = OllamaGenerator(client_from_settings(Ml()), modell)
    t0 = time.perf_counter()
    rueckfall = 0
    for i, (auf, ant) in enumerate(zip(aufgaben, antworten, strict=True)):
        if ant[erste] is not None:
            continue
        text = prompt(codebuch, auf)
        erg: dict[str, Any] | None = None
        for versuch in range(3):
            opt = GenerationOptions(
                temperature=0.0, seed=versuch, num_ctx=8192, num_predict=400, think=False
            )
            erg = lesen(gen.generate(text, system=system, options=opt).text)
            if erg is not None and gueltig(projekt, erg):
                break
            erg = None
        if erg is None:
            rueckfall += 1
            erg = {
                **rueckfall_antwort,
                "begruendung": "[Rückfall] keine gültige Antwort des Modells",
            }
        for q in fragen:
            value = erg.get(q)
            if q == "grund" and erg.get("zusage") == "ja":
                value = None
            ant[q] = value
        fehlt = str(erg.get("fehlendes_detail", "")).strip()
        ant["begruendung"] = (
            (f"fehlt: {fehlt[:150]} / " if fehlt else "") + str(erg.get("begruendung", ""))
        )[:400]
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
        f"fertig: Kodierer {coder}, Modell {modell}, {projekt}, Rückfälle {rueckfall}, "
        f"{time.perf_counter() - t0:.0f} s"
    )


if __name__ == "__main__":
    main()
