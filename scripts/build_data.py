#!/usr/bin/env python3
"""Genera data/*.json a partir de fuentes públicas, fijadas a un commit concreto.

Fuentes:
- PokeMMO-Tools/pokemmo-data: volcado del cliente de PokeMMO (especies, grupos huevo,
  habilidades, movimientos, nombres de especies en español). Es la misma fuente que usa
  la calculadora web breeding-calc.pokemmo.
- PokeAPI/pokeapi (CSV): nombres oficiales en español de movimientos, habilidades y
  naturalezas, que el volcado de PokeMMO no incluye. Se enlazan por id y se avisa si el
  nombre en inglés no coincide.

Uso:
    python scripts/build_data.py            # descarga lo que falte en data-raw/ y genera data/
    python scripts/build_data.py --offline  # sólo usa lo que ya hay en data-raw/
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import unicodedata
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data-raw"
OUT = ROOT / "data"

POKEMMO_DATA = ("PokeMMO-Tools/pokemmo-data", "58b840b3014e2c2162c38c460cd4464589aa07af")
POKEAPI = ("PokeAPI/pokeapi", "acf7a9d3a061c6865648e8dc6ce970ae664962fc")
POKEMMO_FILES = ["data/monster.json", "data/moves.json", "locales/es-ES/monster.json"]
POKEAPI_FILES = [f"data/v2/csv/{n}.csv" for n in ("move_names", "ability_names", "nature_names", "natures")]
LANG_ES, LANG_EN = 7, 9  # local_language_id de PokeAPI

MAX_SPECIES_ID = 649  # 650-667 son formas alternativas (Deoxys, Rotom…), no especies nuevas.
STATS = {"hp": "hp", "attack": "attack", "defense": "defense", "sp_attack": "sp_attack",
         "sp_defense": "sp_defense", "speed": "speed"}
POKEAPI_STATS = {1: "hp", 2: "attack", 3: "defense", 4: "sp_attack", 5: "sp_defense", 6: "speed"}
# Métodos con los que se aprende un movimiento sin crianza (mismo criterio que la web).
NATURAL_METHODS = {"level", "move_tutor", "move_learner_tools", "on_evolution", "prevo_moves"}
# El volcado tiene algunos nombres con doble codificación UTF-8 -> CP1252.
MOJIBAKE = {"â™€": "♀", "â™‚": "♂", "Ã©": "é", "â€™": "’"}


def fix(s: str) -> str:
    for bad, good in MOJIBAKE.items():
        s = s.replace(bad, good)
    return s


def key(s: str) -> str:
    """Clave para comparar nombres entre fuentes: sin acentos, mayúsculas ni separadores."""
    s = unicodedata.normalize("NFKD", s.replace("♀", "f").replace("♂", "m"))
    return re.sub(r"[^a-z0-9]", "", s.encode("ascii", "ignore").decode().lower())


def fetch(repo: tuple[str, str], rel: str, offline: bool) -> Path:
    name, ref = repo
    dest = RAW / name.split("/")[1] / rel
    if dest.exists():
        return dest
    if offline:
        sys.exit(f"Falta {dest} y se pidió --offline")
    url = f"https://raw.githubusercontent.com/{name}/{ref}/{rel}"
    print(f"descargando {url}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=120) as r:
        dest.write_bytes(r.read())
    return dest


def read_csv(path: Path) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8"))))


def names_by_lang(rows: list[dict[str, str]], id_col: str) -> dict[int, dict[int, str]]:
    out: dict[int, dict[int, str]] = {}
    for r in rows:
        out.setdefault(int(r[id_col]), {})[int(r["local_language_id"])] = r["name"]
    return out


def spanish(table: dict[int, dict[int, str]], obj_id: int, en_name: str, kind: str, warnings: list[str]) -> str:
    """Nombre en español: por nombre en inglés (PokeMMO renombra o reasigna ids), luego por id.

    Si no hay traducción se devuelve el nombre en inglés, que es lo que muestra el cliente.
    """
    by_id = table.get(obj_id, {})
    if key(by_id.get(LANG_EN, "")) == key(en_name) and LANG_ES in by_id:
        return by_id[LANG_ES]
    for other_id, names in table.items():
        if key(names.get(LANG_EN, "")) == key(en_name) and LANG_ES in names:
            warnings.append(f"{kind} {obj_id} '{en_name}': enlazado por nombre con PokeAPI {other_id}")
            return names[LANG_ES]
    if LANG_ES in by_id:
        warnings.append(f"{kind} {obj_id}: PokeMMO '{en_name}' ≠ PokeAPI '{by_id.get(LANG_EN)}' (se usa el id)")
        return by_id[LANG_ES]
    warnings.append(f"{kind} {obj_id} '{en_name}': sin nombre en español, se usa el inglés")
    return en_name


def build(offline: bool) -> None:
    pm = {rel: fetch(POKEMMO_DATA, rel, offline) for rel in POKEMMO_FILES}
    pa = {Path(rel).stem: fetch(POKEAPI, rel, offline) for rel in POKEAPI_FILES}
    warnings: list[str] = []

    monsters_raw = [m for m in json.loads(pm["data/monster.json"].read_text(encoding="utf-8"))
                    if 1 <= m["id"] <= MAX_SPECIES_ID]
    species_es = json.loads(pm["locales/es-ES/monster.json"].read_text(encoding="utf-8"))
    move_names = names_by_lang(read_csv(pa["move_names"]), "move_id")
    ability_names = names_by_lang(read_csv(pa["ability_names"]), "ability_id")
    nature_names = names_by_lang(read_csv(pa["nature_names"]), "nature_id")

    abilities: dict[int, str] = {}
    monsters = []
    for m in sorted(monsters_raw, key=lambda m: m["id"]):
        slots = {}
        for slot, a in zip(("primary", "secondary", "hidden"), m["abilities"], strict=True):
            valid = a["id"] != 0 and a["name"] != "--"
            slots[slot] = a["id"] if valid else None
            if valid:
                abilities[a["id"]] = fix(a["name"])
        moves = {"egg": set(), "special_egg": set(), "learnable": set()}
        for mv in m["moves"]:
            if mv["type"] == "egg_moves":
                moves["egg"].add(mv["id"])
            elif mv["type"] == "special_egg":
                moves["special_egg"].add(mv["id"])
            elif mv["type"] in NATURAL_METHODS:
                moves["learnable"].add(mv["id"])
        name = fix(m["name"])
        es = species_es.get(name.lower()) or species_es.get(name.lower().replace("’", "'"))
        if es is None:
            warnings.append(f"especie {m['id']} '{name}': sin nombre en es-ES")
        monsters.append({
            "id": m["id"],
            "name": name,
            "names": {"en": name, "es": fix(es) if es else name},
            "types": [t.capitalize() for t in m["types"]],
            # Codificación Gen 5: 0 sólo macho, 254 sólo hembra, 255 sin género; resto: hembras/254.
            "gender_ratio": m["gender_ratio"],
            "egg_groups": m["egg_groups"],
            "abilities": slots,
            "evolutions": [{"id": e["id"], "method": e["type"], "value": e.get("val") or 0}
                           for e in m["evolutions"] if e["id"] <= MAX_SPECIES_ID],
            "egg_moves": sorted(moves["egg"]),
            "special_egg_moves": sorted(moves["special_egg"]),
            "learnable_moves": sorted(moves["learnable"]),
            "obtainable": m["obtainable"],
            "base_stats": {STATS[k]: v for k, v in m["stats"].items()},
        })

    used_moves = {i for m in monsters for k in ("egg_moves", "special_egg_moves", "learnable_moves") for i in m[k]}
    moves_out = []
    for mv in sorted(json.loads(pm["data/moves.json"].read_text(encoding="utf-8")), key=lambda x: x["id"]):
        if mv["id"] not in used_moves:
            continue
        name = fix(mv["name"])
        moves_out.append({
            "id": mv["id"],
            "name": name,
            "names": {"en": name, "es": spanish(move_names, mv["id"], name, "movimiento", warnings)},
            "type": mv["type"].capitalize(),
            "category": mv["skill_damage_type"],
            "power": mv["base_power"],
            "accuracy": mv["base_accuracy"],
            "pp": mv["base_pp"],
        })

    abilities_out = [
        {"id": i, "name": n, "names": {"en": n, "es": spanish(ability_names, i, n, "habilidad", warnings)}}
        for i, n in sorted(abilities.items())
    ]

    natures_out = []
    for r in sorted(read_csv(pa["natures"]), key=lambda r: int(r["game_index"])):
        nid = int(r["id"])
        up, down = int(r["increased_stat_id"]), int(r["decreased_stat_id"])
        natures_out.append({
            "name": nature_names[nid][LANG_EN],
            "names": {"en": nature_names[nid][LANG_EN], "es": nature_names[nid][LANG_ES]},
            "plus": None if up == down else POKEAPI_STATS[up],
            "minus": None if up == down else POKEAPI_STATS[down],
        })

    meta = {
        "sources": {
            "pokemmo-data": {"repo": f"https://github.com/{POKEMMO_DATA[0]}", "commit": POKEMMO_DATA[1]},
            "pokeapi": {"repo": f"https://github.com/{POKEAPI[0]}", "commit": POKEAPI[1],
                        "used_for": "nombres en español de movimientos, habilidades y naturalezas"},
        },
        "generated_at": date.today().isoformat(),
        "counts": {"monsters": len(monsters), "moves": len(moves_out),
                   "abilities": len(abilities_out), "natures": len(natures_out)},
        "warnings": warnings,
    }

    OUT.mkdir(exist_ok=True)
    for fname, obj in (("monsters.json", monsters), ("moves.json", moves_out), ("abilities.json", abilities_out),
                       ("natures.json", natures_out), ("meta.json", meta)):
        text = json.dumps(obj, ensure_ascii=False, indent=1 if fname in ("meta.json", "natures.json") else None,
                          separators=None if fname in ("meta.json", "natures.json") else (",", ":"))
        (OUT / fname).write_text(text + "\n", encoding="utf-8")
    print(f"monsters {len(monsters)}, moves {len(moves_out)}, abilities {len(abilities_out)}, "
          f"natures {len(natures_out)} -> {OUT}")
    for w in warnings:
        print("aviso:", w)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--offline", action="store_true", help="no descargar: usar sólo data-raw/")
    build(ap.parse_args().offline)


if __name__ == "__main__":
    main()
