import json

import pytest

from bcalc_ocr.gamedata import GameData
from bcalc_ocr.parsing.validator import STATS
from tests.conftest import REPO

DATA = REPO / "data"


@pytest.fixture(scope="module")
def game() -> GameData:
    return GameData.load(DATA)


def test_counts(game):
    assert len(game.monsters) == 649
    assert len(game.natures) == 25
    meta = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))
    assert meta["counts"]["monsters"] == 649
    assert len(meta["sources"]["pokemmo-data"]["commit"]) == 40


def test_references_are_consistent(game):
    for m in game.monsters.values():
        for slot, ability in m["abilities"].items():
            assert ability is None or ability in game.abilities, (m["name"], slot)
        for k in ("egg_moves", "special_egg_moves", "learnable_moves"):
            assert all(mv in game.moves for mv in m[k]), (m["name"], k)
        assert set(m["base_stats"]) == set(STATS)


def test_every_name_has_both_languages(game):
    for table in (game.monsters, game.moves, game.abilities, game.natures):
        for item in table.values():
            assert item["names"]["en"] and item["names"]["es"]


def test_natures(game):
    neutral = [n for n in game.natures.values() if n["plus"] is None]
    assert len(neutral) == 5
    assert game.natures["Adamant"]["plus"] == "attack" and game.natures["Adamant"]["minus"] == "sp_attack"
    assert game.natures["Adamant"]["names"]["es"] == "Firme"


@pytest.mark.parametrize("matcher,text,key", [
    ("species_matcher", "Garchomp", 445),
    ("move_matcher", "Placaje", 33),
    ("move_matcher", "Tackle", 33),
    ("move_matcher", "Paisaje Nevado", 258),
    ("ability_matcher", "Clorofila", 34),
    ("nature_matcher", "Miedosa", "Timid"),
])
def test_matchers(game, matcher, text, key):
    assert getattr(game, matcher).match(text).key == key


def test_hidden_ability(game):
    assert game.is_hidden_ability(1, 34)  # Bulbasaur: Clorofila
    assert not game.is_hidden_ability(1, 65)  # Espesura
