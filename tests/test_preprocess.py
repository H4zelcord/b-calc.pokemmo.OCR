import cv2
import numpy as np
import pytest

from bcalc_ocr.preprocessing import PROFILES, PreprocessConfig, preprocess


def light_text_on_dark() -> np.ndarray:
    img = np.full((24, 80, 3), (50, 40, 30), np.uint8)
    cv2.putText(img, "31", (10, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (240, 240, 240), 1)
    return img


def test_output_is_dark_text_on_white():
    out = preprocess(light_text_on_dark(), PROFILES["number"])
    cfg = PROFILES["number"]
    assert out.ndim == 2
    assert out.shape == (24 * 4 + 2 * cfg.pad, 80 * 4 + 2 * cfg.pad)
    assert set(np.unique(out)) <= {0, 255}
    border = np.concatenate([out[0], out[-1], out[:, 0], out[:, -1]])
    assert (border == 255).all()
    assert (out == 0).sum() > 50  # quedan píxeles de texto


def test_dark_text_on_light_is_not_inverted():
    img = 255 - light_text_on_dark()
    out = preprocess(img, PreprocessConfig(scale=1.0, threshold="otsu", pad=0))
    assert np.median(out) == 255


def test_raw_profile_keeps_size():
    img = light_text_on_dark()
    assert preprocess(img, PROFILES["raw"]).shape == img.shape[:2]


def test_empty_crop_raises():
    with pytest.raises(ValueError):
        preprocess(np.zeros((0, 10, 3), np.uint8))


@pytest.mark.parametrize("kwargs", [{"denoise": "x"}, {"threshold": "x"}, {"invert": "x"}, {"scale": 0}])
def test_invalid_config(kwargs):
    with pytest.raises(ValueError):
        PreprocessConfig(**kwargs)
