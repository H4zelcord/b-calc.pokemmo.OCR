"""Preprocesado de recortes para OCR: texto oscuro y nítido sobre fondo blanco.

Orden: escala de grises → escalado (cúbico) → reducción de ruido → umbralización →
inversión si el fondo es oscuro → margen blanco. Escalar antes de umbralizar da bordes
más suaves en fuentes de píxeles pequeñas.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from bcalc_ocr.capture.anchors import to_gray

DENOISE = ("none", "median", "bilateral")
THRESHOLD = ("none", "otsu", "adaptive")
INVERT = ("auto", "yes", "no")


@dataclass(frozen=True)
class PreprocessConfig:
    scale: float = 3.0
    denoise: str = "median"
    denoise_ksize: int = 3
    threshold: str = "otsu"
    adaptive_block: int = 31
    adaptive_c: int = 10
    invert: str = "auto"
    pad: int = 8

    def __post_init__(self) -> None:
        if self.denoise not in DENOISE:
            raise ValueError(f"denoise debe ser uno de {DENOISE}")
        if self.threshold not in THRESHOLD:
            raise ValueError(f"threshold debe ser uno de {THRESHOLD}")
        if self.invert not in INVERT:
            raise ValueError(f"invert debe ser uno de {INVERT}")
        if self.scale <= 0:
            raise ValueError("scale debe ser positivo")


# Perfiles por tipo de campo (ver `kind` y `preprocess` en data/regions.json).
PROFILES: dict[str, PreprocessConfig] = {
    "text": PreprocessConfig(),
    "number": PreprocessConfig(scale=4.0),
    "raw": PreprocessConfig(scale=1.0, denoise="none", threshold="none", invert="no", pad=0),
}


def profile(name: str | None, kind: str = "text") -> PreprocessConfig:
    return PROFILES.get(name or kind, PROFILES["text"])


def border_is_dark(gray: np.ndarray) -> bool:
    """El fondo es lo que domina en el borde del recorte."""
    border = np.concatenate([gray[0], gray[-1], gray[:, 0], gray[:, -1]])
    return float(np.median(border)) < 128


def preprocess(img: np.ndarray, cfg: PreprocessConfig = PROFILES["text"]) -> np.ndarray:
    if img.size == 0:
        raise ValueError("Recorte vacío: la región queda fuera de la captura")
    gray = to_gray(img)
    if cfg.scale != 1.0:
        gray = cv2.resize(gray, None, fx=cfg.scale, fy=cfg.scale, interpolation=cv2.INTER_CUBIC)
    if cfg.invert == "yes" or (cfg.invert == "auto" and border_is_dark(gray)):
        gray = cv2.bitwise_not(gray)
    k = cfg.denoise_ksize | 1  # tamaño impar
    if cfg.denoise == "median":
        gray = cv2.medianBlur(gray, k)
    elif cfg.denoise == "bilateral":
        gray = cv2.bilateralFilter(gray, k * 3, 50, 50)
    if cfg.threshold == "otsu":
        _, gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    elif cfg.threshold == "adaptive":
        gray = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY,
                                     cfg.adaptive_block | 1, cfg.adaptive_c)
    if cfg.pad:
        gray = cv2.copyMakeBorder(gray, cfg.pad, cfg.pad, cfg.pad, cfg.pad, cv2.BORDER_CONSTANT, value=255)
    return gray


__all__ = ["PROFILES", "PreprocessConfig", "border_is_dark", "preprocess", "profile"]
