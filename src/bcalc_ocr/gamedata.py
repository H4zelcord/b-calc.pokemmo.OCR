"""Acceso a los datos del juego generados en `data/` (ver scripts/build_data.py)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from bcalc_ocr.parsing.validator import NameMatcher
from bcalc_ocr.paths import data_dir


def _load(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass
class GameData:
    monsters: dict[int, dict]
    moves: dict[int, dict]
    abilities: dict[int, dict]
    natures: dict[str, dict]

    @classmethod
    def load(cls, directory: Path | None = None) -> "GameData":
        d = directory or data_dir()
        return cls(
            monsters={m["id"]: m for m in _load(d / "monsters.json")},
            moves={m["id"]: m for m in _load(d / "moves.json")},
            abilities={a["id"]: a for a in _load(d / "abilities.json")},
            natures={n["name"]: n for n in _load(d / "natures.json")},
        )

    @staticmethod
    def _entries(items, key_field: str):
        for it in items:
            for lang, name in it["names"].items():
                yield it[key_field], name, lang

    @cached_property
    def species_matcher(self) -> NameMatcher[int]:
        return NameMatcher(self._entries(self.monsters.values(), "id"))

    @cached_property
    def move_matcher(self) -> NameMatcher[int]:
        return NameMatcher(self._entries(self.moves.values(), "id"))

    @cached_property
    def ability_matcher(self) -> NameMatcher[int]:
        return NameMatcher(self._entries(self.abilities.values(), "id"))

    @cached_property
    def nature_matcher(self) -> NameMatcher[str]:
        return NameMatcher(self._entries(self.natures.values(), "name"))

    def is_hidden_ability(self, species_id: int, ability_id: int) -> bool:
        return self.monsters[species_id]["abilities"].get("hidden") == ability_id
