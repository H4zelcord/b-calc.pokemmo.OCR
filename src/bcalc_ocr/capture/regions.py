"""Mapa de regiones (`data/regions.json`): anclas de cada pantalla y campos relativos al panel.

Coordenadas en píxeles del juego a escala 1.0, relativas al origen del panel. Cada plantilla
de ancla indica dónde está ella misma dentro del panel (`offset`), lo que permite tener
plantillas distintas por idioma del cliente sin repetir las posiciones de los campos.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from bcalc_ocr.capture.anchors import AnchorMatch, match_template
from bcalc_ocr.capture.base import read_image
from bcalc_ocr.paths import data_dir

FIELD_KINDS = ("text", "number", "icon")


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    w: int
    h: int

    @classmethod
    def from_json(cls, v: dict | list) -> "Rect":
        if isinstance(v, dict):
            return cls(int(v["x"]), int(v["y"]), int(v["w"]), int(v["h"]))
        x, y, w, h = v
        return cls(int(x), int(y), int(w), int(h))

    def crop(self, img: np.ndarray) -> np.ndarray:
        """Recorte limitado a los bordes de la imagen (puede quedar vacío)."""
        H, W = img.shape[:2]
        x0, y0 = max(0, self.x), max(0, self.y)
        x1, y1 = min(W, self.x + self.w), min(H, self.y + self.h)
        return img[y0:max(y0, y1), x0:max(x0, x1)]


@dataclass(frozen=True)
class AnchorTemplate:
    path: Path
    offset: tuple[int, int] = (0, 0)
    language: str | None = None


@dataclass(frozen=True)
class FieldSpec:
    name: str
    rect: Rect
    kind: str = "text"
    preprocess: str | None = None


@dataclass
class ScreenLayout:
    name: str
    description: str = ""
    threshold: float = 0.8
    templates: list[AnchorTemplate] = field(default_factory=list)
    fields: dict[str, FieldSpec] = field(default_factory=dict)

    @property
    def calibrated(self) -> bool:
        return bool(self.fields) and any(t.path.exists() for t in self.templates)


@dataclass(frozen=True)
class PanelMatch:
    """Panel localizado en la captura: origen en píxeles de pantalla y escala detectada."""

    screen: str
    origin: tuple[int, int]
    scale: float
    score: float
    template: AnchorTemplate
    anchor: AnchorMatch

    def field_rect(self, spec: FieldSpec) -> Rect:
        ox, oy = self.origin
        s = self.scale
        r = spec.rect
        return Rect(ox + round(r.x * s), oy + round(r.y * s), max(1, round(r.w * s)), max(1, round(r.h * s)))


def load_layouts(path: Path | None = None) -> dict[str, ScreenLayout]:
    path = path or data_dir() / "regions.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    base = path.parent
    layouts = {}
    for name, s in raw.get("screens", {}).items():
        anchor = s.get("anchor", {})
        templates = [
            AnchorTemplate(base / t["path"], tuple(t.get("offset", (0, 0))), t.get("language"))
            for t in anchor.get("templates", [])
        ]
        fields = {}
        for fname, f in s.get("fields", {}).items():
            kind = f.get("kind", "text")
            if kind not in FIELD_KINDS:
                raise ValueError(f"{name}.{fname}: tipo de campo desconocido '{kind}'")
            fields[fname] = FieldSpec(fname, Rect.from_json(f["rect"]), kind, f.get("preprocess"))
        threshold = float(anchor.get("threshold", 0.8))
        layouts[name] = ScreenLayout(name, s.get("description", ""), threshold, templates, fields)
    return layouts


def locate_panel(screen_img: np.ndarray, layout: ScreenLayout, scales: Iterable[float]) -> PanelMatch | None:
    """Busca el panel con todas sus plantillas y devuelve la mejor coincidencia sobre el umbral."""
    scales = tuple(scales)
    best: PanelMatch | None = None
    for t in layout.templates:
        if not t.path.exists():
            continue
        m = match_template(screen_img, read_image(t.path), scales)
        if m is None or m.score < layout.threshold:
            continue
        origin = (m.x - round(t.offset[0] * m.scale), m.y - round(t.offset[1] * m.scale))
        if best is None or m.score > best.score:
            best = PanelMatch(layout.name, origin, m.scale, m.score, t, m)
    return best


def crop_fields(screen_img: np.ndarray, panel: PanelMatch, layout: ScreenLayout) -> dict[str, np.ndarray]:
    return {name: panel.field_rect(spec).crop(screen_img) for name, spec in layout.fields.items()}
