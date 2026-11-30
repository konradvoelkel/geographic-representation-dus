"""Vorhaben 25, Bauplan § 17, Punkt 8: lokale Textprüfung, ob ein wörtlicher Programmtext in Seite oder Paket steht.

    uv run python -I docs/plans/25-versprechen-textpruefung.py <datei-oder-ordner>...

Liest die acht Programmtexte der Messung (``fremddaten/programme``), die Absätze und die Zusagesätze
(``messdaten/25-versprechen``) und bildet alle Folgen von **acht Wörtern** (klein, nur Buchstaben und Ziffern,
Silbentrennung am Zeilenende entfernt). Dann liest es jede angegebene Datei oder jeden Ordner (HTML, CSV, JSON,
Markdown, Parquet: alle Textzellen), bildet dieselben Folgen und zählt Treffer. Gedruckt werden nur Zahlen und
Dateinamen, **nie ein Text aus einem Programm**. Exit 0: kein Treffer; Exit 1: mindestens einer; Exit 2:
Bedienfehler.

Die Texte liegen nur lokal (urheberrechtlich geschützt); das Skript steht im Repo, weil es nichts davon enthält.
"""

from __future__ import annotations

import html
import re
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path

import polars as pl

PROGRAMME = Path("/media/konrad/xtraspace/georep/fremddaten/programme")
MESSDATEN = Path("/media/konrad/xtraspace/georep/messdaten/25-versprechen")
WORDS = 8  # so viele Wörter am Stück gelten als wörtlicher Auszug (§ 17, Punkt 8)
TOKEN = re.compile(r"[0-9a-zäöüß]+")
TAGS = re.compile(r"<(script|style)\b.*?</\1>|<[^>]+>", re.S | re.I)


def tokens(text: str) -> list[str]:
    """Wörter in kleiner Schrift; ein Bindestrich am Zeilenende verbindet, wie bei der Absatzbildung."""
    joined = re.sub(r"-\s*\n\s*", "", text)
    return TOKEN.findall(joined.lower())


def windows(words: list[str]) -> Iterator[tuple[str, ...]]:
    for i in range(len(words) - WORDS + 1):
        yield tuple(words[i : i + WORDS])


def reference_windows() -> set[tuple[str, ...]]:
    """Alle Achterfolgen der Programme, Absätze und Zusagesätze."""
    found: set[tuple[str, ...]] = set()
    for path in sorted(PROGRAMME.glob("2020/**/*.txt")):
        found.update(windows(tokens(path.read_text(encoding="utf-8", errors="replace"))))
    for name, column in (("absaetze.parquet", "text"), ("zusagen.parquet", "satz")):
        for text in (
            pl.read_parquet(MESSDATEN / name, columns=[column]).get_column(column).to_list()
        ):
            found.update(windows(tokens(text)))
    return found


def texts_of(path: Path) -> Iterator[tuple[str, str]]:
    """Die Texte einer Datei als (Name, Text); eine Parquet-Datei liefert jede Zelle einer Textspalte."""
    if path.suffix == ".parquet":
        frame = pl.read_parquet(path)
        for name, dtype in frame.schema.items():
            if dtype == pl.String:
                yield (
                    f"{path.name}:{name}",
                    "\n".join(frame.get_column(name).drop_nulls().to_list()),
                )
            elif isinstance(dtype, pl.List) and dtype.inner == pl.String:
                cells = frame.get_column(name).drop_nulls().explode().drop_nulls().to_list()
                yield f"{path.name}:{name}", "\n".join(cells)
    elif path.suffix in {".html", ".csv", ".json", ".md", ".txt", ".toml", ".jsonl"}:
        raw = path.read_text(encoding="utf-8", errors="replace")
        yield path.name, html.unescape(TAGS.sub(" ", raw)) if path.suffix == ".html" else raw


def files_of(paths: Iterable[Path]) -> Iterator[Path]:
    for path in paths:
        if path.is_dir():
            yield from sorted(p for p in path.rglob("*") if p.is_file())
        elif path.is_file():
            yield path


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    reference = reference_windows()
    print(f"{len(reference)} verschiedene Achterfolgen aus Programmen, Absätzen und Zusagesätzen")
    hits = 0
    scanned = 0
    for path in files_of(Path(a) for a in argv):
        for name, text in texts_of(path):
            words = tokens(text)
            scanned += len(words)
            found = sum(1 for w in windows(words) if w in reference)
            if found:
                hits += found
                print(f"TREFFER {path}: {name}: {found} Achterfolgen")
    print(f"{scanned} Wörter geprüft, {hits} Treffer")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
