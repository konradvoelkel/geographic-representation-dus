"""Das Ergebnis der Ratswahl aus der Ergebnispräsentation der Stadt lesen (Vorhaben 27).

Nur ``georep pack --elections`` liest diese Dateien (Fremddaten, lokal, ohne Datenlizenz; Plan § 2.2
und Frage 27.3). Die Bewerber tragen hier ihre Namen; sie gehen in den Abgleich mit den
Ratsmitgliedern und nie in eine Datei (``analysis.persons.result_table`` kennt keine Namensspalte).
Das Format ist das von votemanager: je Wahlbezirk ``ergebnis_ebene_5_id_<n>_0.json`` mit der
Tabelle ``Komponente.tabelle.zeilen`` („Vorname Name, PARTEI") und den ``gewaehlte_kandidaten``,
für die Stadt ``ergebnis_ebene_3_id_1_0.json`` mit den Sitzen.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from georep.analysis.persons import Candidacy, name_words, norm
from georep.errors import SchemaError

SINGLE = "Einzelbewerber"  # Bewerber ohne Partei: die Quelle schreibt ihren Namen oder Spruch ins Parteifeld
DISTRICT_FILES = "ergebnis_ebene_5_id_*_0.json"
CITY_FILE = "ergebnis_ebene_3_id_1_0.json"


def ballot_folder(root: Path, year: int, ballot: int) -> Path:
    return root / f"kw_{year}" / "api" / f"wahl_{ballot}"


def _without_name(party: str, name: list[str]) -> str:
    """Das Parteifeld ohne den Namen des Bewerbers: nennt es ein Wort seines Namens (ab drei Buchstaben),
    ist es der Eigenname eines Einzelbewerbers („Mai Weber: Solidarität statt …"), und das Paket
    trägt ``SINGLE`` statt dessen. Ein Name im Paket wäre ein Name im Repo."""
    own = {norm(w) for w in name if len(norm(w)) >= 3}
    words = {norm(w) for w in party.replace(":", " ").split()}
    return SINGLE if own & words else party


def parse_district(year: int, data: Mapping[str, Any], source: str) -> list[Candidacy]:
    """Die Bewerber eines Wahlbezirks; ``SchemaError`` ohne Wahlbezirk im Titel oder bei mehr oder
    weniger als einem Gewählten."""
    title = str(data["seitentitel"]).split(" - ", 2)[-1]
    # 2025: „KWB 1 - Name", 2020: „001 Name"
    match = re.match(r"(?:KWB\s*)?0*(\d+)\b", title)
    if match is None:
        raise SchemaError(f"{source}: kein Wahlbezirk im Titel")
    district = int(match.group(1))
    elected = [str(i["label"]) for i in data["Komponente"]["gewaehlte_kandidaten"]["items"]]
    if len(elected) != 1:
        raise SchemaError(f"{source}: {len(elected)} Gewählte statt einer")
    lines = []
    for row in data["Komponente"]["tabelle"]["zeilen"]:
        name, party = str(row["label"]["labelKurz"]).rsplit(",", 1)
        votes = int(str(row["zahl"]).replace(".", ""))
        share = float(str(row["prozent"]).replace("%", "").replace(",", ".").strip())
        lines.append((name.strip(), party.strip(), votes, share))
    lines.sort(key=lambda r: -r[2])
    if len(lines) < 2:
        raise SchemaError(f"{source}: weniger als zwei Bewerber")
    first_share, second_share = lines[0][3], lines[1][3]
    out = []
    for name, party, votes, share in lines:
        words = name_words(name)
        party = _without_name(party, words)
        won = elected[0].startswith(name + " (")
        out.append(
            Candidacy(
                year=year,
                district=district,
                party=party,
                first=norm(words[0]) if words else "",
                last=norm(" ".join(words[1:])),
                votes=votes,
                share=share,
                won=won,
                lead=(share - second_share) if won else (share - first_share),
            )
        )
    return out


def read_candidacies(root: Path, year: int, ballot: int) -> list[Candidacy]:
    """Alle Bewerber aller Wahlbezirke einer Wahl; je Wahlbezirk genau ein Gewinner."""
    folder = ballot_folder(root, year, ballot)
    files = sorted(folder.glob(DISTRICT_FILES))
    if not files:
        raise SchemaError(f"{folder}: keine Ergebnisse je Wahlbezirk")
    out: list[Candidacy] = []
    for file in files:
        out.extend(parse_district(year, json.loads(file.read_text(encoding="utf-8")), file.name))
    if sum(c.won for c in out) != len({c.district for c in out}):
        raise SchemaError(f"{folder}: Gewinner und Wahlbezirke passen nicht zusammen")
    return out


def read_seats(root: Path, year: int, ballot: int) -> dict[str, int]:
    """Sitze je Partei im Rat nach dem amtlichen Endergebnis der Stadt."""
    data = json.loads((ballot_folder(root, year, ballot) / CITY_FILE).read_text(encoding="utf-8"))
    entries = data["Komponente"]["sitze"]["tortenDiagramm"]["entries"]
    return {str(e["label"]): int(e["sitze"]) for e in entries}
