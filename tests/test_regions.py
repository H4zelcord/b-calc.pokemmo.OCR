import json

import numpy as np
import pytest

from bcalc_ocr.capture.base import write_image
from bcalc_ocr.capture.regions import Rect, crop_fields, load_layouts, locate_panel
from tests.conftest import REPO, make_screen


def write_layout(tmp_path, panel, offset=(10, 5)):
    tmpl = panel[offset[1]:offset[1] + 30, offset[0]:offset[0] + 150]
    write_image(tmp_path / "anchors" / "summary_es.png", tmpl)
    regions = {
        "version": 1,
        "screens": {
            "summary": {
                "anchor": {"threshold": 0.8, "templates": [
                    {"path": "anchors/summary_es.png", "offset": list(offset), "language": "es"},
                    {"path": "anchors/missing.png", "offset": [0, 0], "language": "en"},
                ]},
                "fields": {
                    "iv_hp": {"rect": {"x": 215, "y": 42, "w": 40, "h": 24}, "kind": "number"},
                    "species": {"rect": [10, 40, 120, 20]},
                },
            }
        },
    }
    path = tmp_path / "regions.json"
    path.write_text(json.dumps(regions), encoding="utf-8")
    return path


def test_rect_crop_is_clamped():
    img = np.zeros((50, 100), np.uint8)
    assert Rect(-10, -10, 30, 30).crop(img).shape == (20, 20)
    assert Rect(90, 40, 30, 30).crop(img).shape == (10, 10)
    assert Rect(200, 200, 5, 5).crop(img).size == 0


@pytest.mark.parametrize("scale", [1.0, 1.5])
def test_locate_panel_and_fields(tmp_path, panel, scale):
    layouts = load_layouts(write_layout(tmp_path, panel))
    layout = layouts["summary"]
    assert layout.calibrated
    screen = make_screen(panel, (500, 200), scale=scale)
    match = locate_panel(screen, layout, (1.0, 1.5))
    assert match is not None
    assert match.template.language == "es"
    assert match.scale == scale
    assert abs(match.origin[0] - 500) <= 2 and abs(match.origin[1] - 200) <= 2
    r = match.field_rect(layout.fields["iv_hp"])
    assert (r.w, r.h) == (round(40 * scale), round(24 * scale))
    crops = crop_fields(screen, match, layout)
    assert set(crops) == {"iv_hp", "species"}
    assert crops["iv_hp"].shape[:2] == (r.h, r.w)


def test_unknown_field_kind(tmp_path):
    bad = {"screens": {"s": {"fields": {"f": {"rect": [0, 0, 1, 1], "kind": "magic"}}}}}
    (tmp_path / "regions.json").write_text(json.dumps(bad))
    with pytest.raises(ValueError):
        load_layouts(tmp_path / "regions.json")


def test_repository_regions_file_loads():
    layouts = load_layouts(REPO / "data" / "regions.json")
    assert {"summary", "pc"} <= set(layouts)
