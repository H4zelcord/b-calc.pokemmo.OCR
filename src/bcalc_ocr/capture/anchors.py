"""Localización de paneles del juego mediante anclas visuales.

Las ventanas internas de PokeMMO (Resumen, PC) se pueden mover, así que no basta con
coordenadas fijas: se busca en la captura un elemento fijo del panel (la plantilla o
"ancla") y los campos se recortan con posiciones relativas a él.

La búsqueda es multiescala (escala de interfaz del juego / resolución) y de grueso a fino:
primero sobre la captura reducida, y luego se refina a resolución completa alrededor del
mejor candidato, para que una captura 4K no sea lenta.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

import cv2
import numpy as np

# Ancho máximo de la captura en la fase gruesa de la búsqueda.
COARSE_MAX_WIDTH = 1280
# Lado mínimo de la plantilla en la fase gruesa (por debajo, la coincidencia no es fiable).
COARSE_MIN_TEMPLATE = 12


@dataclass(frozen=True)
class AnchorMatch:
    x: int
    y: int
    width: int
    height: int
    scale: float
    score: float


def to_gray(img: np.ndarray) -> np.ndarray:
    if img.ndim == 2:
        return img
    if img.shape[2] == 4:
        return cv2.cvtColor(img, cv2.COLOR_BGRA2GRAY)
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def _resize(img: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    shrinking = size[0] < img.shape[1]
    return cv2.resize(img, size, interpolation=cv2.INTER_AREA if shrinking else cv2.INTER_LINEAR)


def _best(result: np.ndarray) -> tuple[float, tuple[int, int]]:
    # Las zonas uniformes de la captura dan NaN/inf con TM_CCOEFF_NORMED.
    result = np.nan_to_num(result, nan=-1.0, posinf=-1.0, neginf=-1.0)
    _, score, _, loc = cv2.minMaxLoc(result)
    return float(score), loc


def match_template(
    screen: np.ndarray,
    template: np.ndarray,
    scales: Iterable[float] = (1.0,),
) -> AnchorMatch | None:
    """Mejor coincidencia de `template` en `screen` entre todas las escalas (sin umbral)."""
    gs, gt = to_gray(screen), to_gray(template)
    if float(gt.std()) < 1e-6:
        raise ValueError("La plantilla del ancla es uniforme: elige una zona con detalle")
    sh, sw = gs.shape
    coarse_cache: dict[float, np.ndarray] = {}
    best: AnchorMatch | None = None

    for scale in scales:
        tw, th = round(gt.shape[1] * scale), round(gt.shape[0] * scale)
        if tw < 4 or th < 4 or tw > sw or th > sh:
            continue
        tmpl = _resize(gt, (tw, th)) if scale != 1.0 else gt

        factor = max(1.0, sw / COARSE_MAX_WIDTH)
        factor = max(1.0, min(factor, min(tw, th) / COARSE_MIN_TEMPLATE))
        if factor > 1.0:
            small = coarse_cache.get(factor)
            if small is None:
                small = _resize(gs, (round(sw / factor), round(sh / factor)))
                coarse_cache[factor] = small
            small_t = _resize(tmpl, (max(1, round(tw / factor)), max(1, round(th / factor))))
            if small_t.shape[0] > small.shape[0] or small_t.shape[1] > small.shape[1]:
                continue
            _, (cx, cy) = _best(cv2.matchTemplate(small, small_t, cv2.TM_CCOEFF_NORMED))
            margin = int(np.ceil(2 * factor)) + 2
            x0, y0 = max(0, round(cx * factor) - margin), max(0, round(cy * factor) - margin)
            x1, y1 = min(sw, round(cx * factor) + tw + margin), min(sh, round(cy * factor) + th + margin)
            roi = gs[y0:y1, x0:x1]
        else:
            x0 = y0 = 0
            roi = gs

        score, (lx, ly) = _best(cv2.matchTemplate(roi, tmpl, cv2.TM_CCOEFF_NORMED))
        if best is None or score > best.score:
            best = AnchorMatch(x0 + lx, y0 + ly, tw, th, scale, score)
    return best


def find_anchor(
    screen: np.ndarray,
    template: np.ndarray,
    scales: Iterable[float] = (1.0,),
    threshold: float = 0.8,
) -> AnchorMatch | None:
    """Como `match_template`, pero sólo devuelve la coincidencia si supera `threshold`."""
    match = match_template(screen, template, scales)
    return match if match is not None and match.score >= threshold else None
