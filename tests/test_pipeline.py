"""Flujo completo sobre una captura sintética con un lector OCR simulado (sin EasyOCR)."""

import json

import jsonschema

from bcalc_ocr.capture.regions import load_layouts
from bcalc_ocr.gamedata import GameData
from bcalc_ocr.parsing.record import build_record
from bcalc_ocr.pipeline import read_screen
from tests.conftest import REPO, make_screen
from tests.test_regions import write_layout


class FakeReader:
    """Devuelve textos predefinidos en el orden en que se piden los campos."""

    def __init__(self, texts):
        self.texts = list(texts)
        self.calls = []

    def read_text(self, img, allowlist=None):
        self.calls.append((img.shape, allowlist))
        return self.texts.pop(0), 0.9


def test_read_screen_to_record(tmp_path, panel):
    layout = load_layouts(write_layout(tmp_path, panel))["summary"]
    screen = make_screen(panel, (800, 400), scale=1.25)
    reader = FakeReader(["3l", "Bulbasaur"])  # iv_hp, species
    reading = read_screen(screen, layout, reader, (1.0, 1.25), debug_dir=tmp_path / "debug")
    assert reading is not None and reading.panel.scale == 1.25
    assert reader.calls[0][1] == "0123456789"  # campo numérico: sólo dígitos
    assert reader.calls[1][1] is None
    assert (tmp_path / "debug" / "summary-iv_hp-pre.png").exists()

    readings = {n: (f.raw, f.confidence) for n, f in reading.fields.items()}
    rec = build_record(readings, GameData.load(REPO / "data"), "summary", reading.panel.template.language)
    jsonschema.validate(rec, json.loads((REPO / "data" / "schema.json").read_text(encoding="utf-8")))
    assert rec["species_id"] == 1 and rec["ivs"]["hp"] == 31 and rec["source"]["language"] == "es"


def test_panel_not_found(tmp_path, panel):
    layout = load_layouts(write_layout(tmp_path, panel))["summary"]
    blank = make_screen(panel[:5, :5], (0, 0))
    assert read_screen(blank, layout, FakeReader([]), (1.0,)) is None
