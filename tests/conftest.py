from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from bcalc_ocr.capture.base import write_image

REPO = Path(__file__).resolve().parents[1]


def make_panel(width: int = 320, height: int = 220, seed: int = 0) -> np.ndarray:
    """Panel sintético tipo 'Resumen': marco, cabecera con texto y filas de valores."""
    rng = np.random.default_rng(seed)
    panel = np.full((height, width, 3), (60, 45, 40), np.uint8)
    cv2.rectangle(panel, (0, 0), (width - 1, height - 1), (200, 180, 120), 3)
    cv2.rectangle(panel, (3, 3), (width - 4, 34), (120, 70, 40), -1)
    cv2.putText(panel, "RESUMEN", (14, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    cv2.circle(panel, (width - 24, 18), 9, (40, 200, 240), -1)
    for i in range(6):
        y = 60 + i * 26
        value = f"{int(rng.integers(0, 32)):2d}"
        cv2.putText(panel, value, (220, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (230, 230, 230), 1)
    return panel


def make_screen(panel: np.ndarray, at: tuple[int, int], size: tuple[int, int] = (1920, 1080),
                scale: float = 1.0, seed: int = 1) -> np.ndarray:
    """Pantalla completa con ruido de 'escenario' y el panel pegado en `at` a la escala dada."""
    rng = np.random.default_rng(seed)
    w, h = size
    screen = rng.integers(0, 255, (h // 8, w // 8, 3), dtype=np.uint8)
    screen = cv2.resize(screen, (w, h), interpolation=cv2.INTER_LINEAR)
    if scale != 1.0:
        panel = cv2.resize(panel, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
    x, y = at
    screen[y:y + panel.shape[0], x:x + panel.shape[1]] = panel
    return screen


@pytest.fixture
def panel() -> np.ndarray:
    return make_panel()


@pytest.fixture
def png_file(tmp_path: Path) -> Path:
    img = np.zeros((40, 60, 3), np.uint8)
    img[:, 30:] = (0, 0, 255)
    return write_image(tmp_path / "sample.png", img)
