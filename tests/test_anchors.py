import numpy as np
import pytest

from bcalc_ocr.capture.anchors import find_anchor, match_template
from tests.conftest import make_screen

SCALES = (1.0, 0.75, 1.25, 1.5, 2.0)


def header(panel: np.ndarray) -> np.ndarray:
    return panel[0:40, 0:200]


def test_exact_match_at_scale_one(panel):
    screen = make_screen(panel, (700, 300))
    m = find_anchor(screen, header(panel))
    assert m is not None
    assert (m.x, m.y, m.scale) == (700, 300, 1.0)
    assert m.score > 0.99


@pytest.mark.parametrize("scale,size", [(1.5, (1920, 1080)), (2.0, (3840, 2160)), (0.75, (1366, 768))])
def test_multiscale_match(panel, scale, size):
    at = (size[0] // 3, size[1] // 4)
    screen = make_screen(panel, at, size=size, scale=scale)
    m = find_anchor(screen, header(panel), SCALES, threshold=0.8)
    assert m is not None
    assert m.scale == scale
    assert abs(m.x - at[0]) <= 2 and abs(m.y - at[1]) <= 2


def test_not_found_returns_none(panel):
    screen = make_screen(np.zeros((10, 10, 3), np.uint8), (0, 0))
    assert find_anchor(screen, header(panel), SCALES, threshold=0.8) is None
    best = match_template(screen, header(panel), SCALES)
    assert best is not None and best.score < 0.8


def test_uniform_template_is_rejected(panel):
    with pytest.raises(ValueError):
        match_template(make_screen(panel, (0, 0)), np.zeros((20, 20, 3), np.uint8))


def test_template_larger_than_screen(panel):
    small = np.zeros((20, 20, 3), np.uint8)
    assert match_template(small, header(panel)) is None
