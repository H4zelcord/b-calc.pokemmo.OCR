"""Flujo completo sobre una captura: localizar el panel → recortar campos → preprocesar → OCR.

No depende de la interfaz: lo usan la línea de comandos y, más adelante, la UI.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from bcalc_ocr.capture.base import write_image
from bcalc_ocr.capture.regions import PanelMatch, ScreenLayout, crop_fields, locate_panel
from bcalc_ocr.ocr.postprocess import DIGITS, normalize_text
from bcalc_ocr.ocr.reader import OcrReader
from bcalc_ocr.preprocessing import preprocess, profile


@dataclass
class FieldReading:
    name: str
    kind: str
    raw: str
    confidence: float
    crop: np.ndarray
    processed: np.ndarray | None


@dataclass
class ScreenReading:
    panel: PanelMatch
    fields: dict[str, FieldReading]


def read_screen(
    screen_img: np.ndarray,
    layout: ScreenLayout,
    reader: OcrReader,
    scales: Iterable[float],
    debug_dir: Path | None = None,
) -> ScreenReading | None:
    """Lee todos los campos de una pantalla. None si no se encuentra el panel."""
    panel = locate_panel(screen_img, layout, scales)
    if panel is None:
        return None
    readings: dict[str, FieldReading] = {}
    for name, crop in crop_fields(screen_img, panel, layout).items():
        spec = layout.fields[name]
        if spec.kind == "icon" or crop.size == 0:
            # Los iconos (género, shiny, alfa) se reconocerán por plantilla/color, no por OCR.
            readings[name] = FieldReading(name, spec.kind, "", 0.0, crop, None)
            continue
        processed = preprocess(crop, profile(spec.preprocess, spec.kind))
        allow = DIGITS if spec.kind == "number" else None
        text, conf = reader.read_text(processed, allowlist=allow)
        readings[name] = FieldReading(name, spec.kind, normalize_text(text), conf, crop, processed)
        if debug_dir is not None:
            write_image(debug_dir / f"{layout.name}-{name}-crop.png", crop)
            write_image(debug_dir / f"{layout.name}-{name}-pre.png", processed)
    return ScreenReading(panel, readings)
