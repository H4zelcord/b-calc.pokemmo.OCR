"""Convierte las lecturas de los campos en un registro con el formato de data/schema.json.

Nombres de campo esperados en data/regions.json:
    species, nature, ability, move_1..move_4, iv_hp, iv_attack, iv_defense,
    iv_sp_attack, iv_sp_defense, iv_speed (OCR) y gender, shiny, alpha (iconos).
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone

from bcalc_ocr.gamedata import GameData
from bcalc_ocr.parsing.validator import STATS, NameMatcher, parse_iv, status_for

MOVE_FIELDS = ("move_1", "move_2", "move_3", "move_4")


def _name_field(matcher: NameMatcher, raw: str, conf: float, min_conf: float):
    m = matcher.match(raw) if raw else None
    if m is None:
        return None, {"raw": raw, "confidence": conf, "status": "unknown" if not raw else "invalid"}
    return m.key, {"raw": raw, "confidence": conf, "status": status_for(conf, min_conf)}


def build_record(
    readings: Mapping[str, tuple[str, float]],
    game: GameData,
    screen: str,
    language: str | None,
    min_confidence: float = 0.6,
) -> dict:
    """`readings`: nombre de campo → (texto, confianza). Lo que falte queda como desconocido."""
    fields: dict[str, dict] = {}

    def get(name: str) -> tuple[str, float]:
        return readings.get(name, ("", 0.0))

    species_id, fields["species"] = _name_field(game.species_matcher, *get("species"), min_confidence)
    nature, fields["nature"] = _name_field(game.nature_matcher, *get("nature"), min_confidence)
    ability_id, fields["ability"] = _name_field(game.ability_matcher, *get("ability"), min_confidence)

    moves = []
    for f in MOVE_FIELDS:
        if f in readings:
            move_id, fields[f] = _name_field(game.move_matcher, *get(f), min_confidence)
            moves.append(move_id)

    ivs = {}
    for stat in STATS:
        fv = parse_iv(*get(f"iv_{stat}"), min_confidence)
        ivs[stat] = fv.value
        fields[f"iv_{stat}"] = {"raw": fv.raw, "confidence": fv.confidence, "status": fv.status}

    hidden = None
    if species_id is not None and ability_id is not None:
        hidden = game.is_hidden_ability(species_id, ability_id)

    return {
        "species_id": species_id,
        "gender": None,
        "ivs": ivs,
        "nature": nature,
        "ability_id": ability_id,
        "hidden_ability": hidden,
        "moves": moves,
        "shiny": None,
        "alpha": None,
        "source": {
            "screen": screen,
            "language": language,
            "captured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        },
        "fields": fields,
    }
