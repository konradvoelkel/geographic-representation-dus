"""Punkt 37: Wörter der Alltagssprache, die als Straßen- oder Ortsname ins Wörterbuch kämen.

``search.exclude`` greift nur bei den Orten (``clean_pois``); „Stadt" und „Markt" sind in
Mönchengladbach amtliche Straßennamen und kamen darum an der Ausschlussliste vorbei. Die Liste
``search.common_words`` gilt für beide Quellen und steht nur im Profil der Stadt, die sie braucht:
Düsseldorf bleibt beim Golden Master.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from georep.settings import load_settings

NOWHERE = Path("/nonexistent")


def test_the_second_city_drops_its_common_words() -> None:
    words = load_settings(profile="moenchengladbach", cwd=NOWHERE).search.common_words
    assert {"Stadt", "Bau", "Baum", "Markt"} <= set(words)


@pytest.mark.parametrize(
    "profile", ["duesseldorf", "duesseldorf-2014", "duesseldorf-2025", "duesseldorf-vergleich"]
)
def test_the_main_city_keeps_its_dictionary(profile: str) -> None:
    assert load_settings(profile=profile, cwd=NOWHERE).search.common_words == []
