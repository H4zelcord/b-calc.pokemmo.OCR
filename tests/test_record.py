import json

import jsonschema
import pytest

from bcalc_ocr.gamedata import GameData
from bcalc_ocr.parsing.record import build_record
from tests.conftest import REPO

SCHEMA = json.loads((REPO / "data" / "schema.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def game() -> GameData:
    return GameData.load(REPO / "data")


def test_full_reading(game):
    readings = {
        "species": ("Bulbasaur", 0.95),
        "nature": ("Modesta", 0.9),
        "ability": ("Clorofila", 0.88),
        "move_1": ("Placaje", 0.9),
        "move_2": ("Gigadrenado", 0.9),
        "iv_hp": ("31", 0.99), "iv_attack": ("0", 0.97), "iv_defense": ("3l", 0.9),
        "iv_sp_attack": ("31", 0.95), "iv_sp_defense": ("45", 0.9), "iv_speed": ("", 0.0),
    }
    rec = build_record(readings, game, "summary", "es")
    jsonschema.validate(rec, SCHEMA)
    assert rec["species_id"] == 1
    assert rec["nature"] == "Modest"
    assert rec["ability_id"] == 34 and rec["hidden_ability"] is True
    assert rec["moves"] == [33, 202]
    assert rec["ivs"] == {"hp": 31, "attack": 0, "defense": 31, "sp_attack": 31, "sp_defense": None, "speed": None}
    assert rec["fields"]["iv_sp_defense"]["status"] == "invalid"
    assert rec["fields"]["iv_speed"]["status"] == "unknown"


def test_empty_reading_is_all_unknown(game):
    rec = build_record({}, game, "pc", None)
    jsonschema.validate(rec, SCHEMA)
    assert rec["species_id"] is None and rec["nature"] is None and rec["hidden_ability"] is None
    assert all(v is None for v in rec["ivs"].values())
    assert rec["moves"] == []


def test_low_confidence_is_flagged(game):
    rec = build_record({"species": ("Garchomp", 0.3)}, game, "summary", "en")
    assert rec["species_id"] == 445
    assert rec["fields"]["species"]["status"] == "low_confidence"
