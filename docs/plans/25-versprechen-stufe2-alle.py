"""Vorhaben 25, Bauplan § 17, Punkt 1: die zweite Stufe auf allen Rang-1-bis-3-Paaren der Hauptperiode.

    flock /media/konrad/xtraspace/georep/gpu-queue/gpu.lock uv run python -I docs/plans/25-versprechen-stufe2-alle.py lauf
    uv run python -I docs/plans/25-versprechen-stufe2-alle.py auswerten      # schreibt stufe2_alle.parquet

Nutzt Prompt, Regeln und Cache (`stufe2.jsonl`, Schlüssel `zusage|vorgangsdokument`) aus `25-versprechen-runde2.py`; der Lauf
nimmt dort wieder auf, wo der Cache endet, und schreibt je Paar eine Zeile an die Cache-Datei (Wiederaufnahme nach Abbruch).
Fortschritt in `stufe2_fortschritt.txt`; den Exit-Code schreibt der Lauf selbst nach `stufe2_exit.txt`. Texte nur lokal.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
import time
from pathlib import Path

import polars as pl

_spec = importlib.util.spec_from_file_location(
    "r2", Path(__file__).with_name("25-versprechen-runde2.py")
)
assert _spec is not None and _spec.loader is not None
r2 = importlib.util.module_from_spec(_spec)
sys.modules["r2"] = r2
_spec.loader.exec_module(r2)
m = r2.m

CACHE = m.LOKAL / "stufe2.jsonl"
BLOCK = 40


def lies_cache() -> dict[str, str]:
    cache: dict[str, str] = {}
    if CACHE.is_file():
        for line in CACHE.read_text(encoding="utf-8").splitlines():
            o = json.loads(line)
            cache[o["paar"]] = o["antwort"]
    return cache


def lesen(antwort: str) -> str | None:
    """``ja`` oder ``nein`` aus der Antwort; ``None``, wenn sie nicht lesbar ist."""
    mm = re.search(r"\{.*\}", antwort, re.S)
    if not mm:
        return None
    try:
        wert = json.loads(mm.group(0)).get("umsetzung")
    except json.JSONDecodeError:
        return None
    return wert if wert in ("ja", "nein") else None


def ist_ja(antwort: str) -> bool:
    return lesen(antwort) == "ja"


def lauf() -> None:
    cfg = m.settings()
    layout = m.Layout.from_settings(cfg)
    zus, para, _ = m.tabellen()
    kand = pl.read_parquet(m.LOKAL / "kandidaten2.parquet").sort("zusage_id", "rang")
    z_row = {r["zusage_id"]: r for r in zus.iter_rows(named=True)}
    p_text = dict(zip(para["absatz_id"].to_list(), para["text"].to_list(), strict=True))
    cache = lies_cache()
    paare = [
        (z, d) for z, d in zip(kand["zusage_id"].to_list(), kand["dok_id"].to_list(), strict=True)
    ]
    offen = [(z, d) for z, d in paare if f"{z}|{d}" not in cache]
    print(f"{len(paare)} Paare, {len(offen)} offen", flush=True)
    client = m.client_from_settings(cfg.ml)
    gen = m.generator_from_settings(cfg.ml, client, model="qwen3.6:27b")
    t0 = time.perf_counter()
    fortschritt = m.LOKAL / "stufe2_fortschritt.txt"
    with CACHE.open("a", encoding="utf-8") as out:
        for lo in range(0, len(offen), BLOCK):
            chunk = offen[lo : lo + BLOCK]
            docs = m.titel_und_text(layout, sorted({d for _, d in chunk}))
            for z_id, dok in chunk:
                z = z_row[z_id]
                txt = ""
                for v in range(3):
                    opt = m.GenerationOptions(
                        temperature=0.0, seed=v, num_ctx=8192, num_predict=300, think=False
                    )
                    txt = gen.generate(
                        r2.s2_prompt(z, p_text[z["absatz_id"]], docs[dok]),
                        system=r2.S2_SYSTEM,
                        options=opt,
                    ).text
                    mm = re.search(r"\{.*\}", txt, re.S)
                    try:
                        if mm and json.loads(mm.group(0)).get("umsetzung") in ("ja", "nein"):
                            break
                    except json.JSONDecodeError:
                        pass
                cache[f"{z_id}|{dok}"] = txt
                out.write(
                    json.dumps({"paar": f"{z_id}|{dok}", "antwort": txt}, ensure_ascii=False) + "\n"
                )
                out.flush()
            fortschritt.write_text(
                f"{lo + len(chunk)} von {len(offen)} offenen Paaren, {time.perf_counter() - t0:.0f} s\n",
                encoding="utf-8",
            )
            print(fortschritt.read_text(encoding="utf-8").strip(), flush=True)


def auswerten() -> None:
    cache = lies_cache()
    kand = pl.read_parquet(m.LOKAL / "kandidaten2.parquet").sort("zusage_id", "rang")
    fehlt = [
        1 for z, d in zip(kand["zusage_id"], kand["dok_id"], strict=True) if f"{z}|{d}" not in cache
    ]
    assert not fehlt, f"{len(fehlt)} Paare ohne Antwort"
    ja = [ist_ja(cache[f"{z}|{d}"]) for z, d in zip(kand["zusage_id"], kand["dok_id"], strict=True)]
    unlesbar = sum(
        1
        for z, d in zip(kand["zusage_id"], kand["dok_id"], strict=True)
        if lesen(cache[f"{z}|{d}"]) is None
    )
    out = kand.with_columns(pl.Series("umsetzung_ja", ja))
    out.write_parquet(m.LOKAL / "stufe2_alle.parquet")
    print(
        out.height,
        "Paare,",
        sum(ja),
        "ja",
        f"({sum(ja) / out.height:.3f}),",
        unlesbar,
        "unlesbare Antworten (zählen als nein)",
    )
    for rang in (1, 2, 3):
        sub = out.filter(pl.col("rang") == rang)
        print(f"  Rang {rang}: {int(sub['umsetzung_ja'].sum())} von {sub.height} ja")


if __name__ == "__main__":
    {"lauf": lauf, "auswerten": auswerten}[sys.argv[1]]()
