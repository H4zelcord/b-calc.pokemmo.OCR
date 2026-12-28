"""Interfaz común de los backends de captura de pantalla.

Se asume que PokeMMO está a pantalla completa mientras se toman datos, así que los
backends capturan monitores completos: no hace falta conocer la geometría de la ventana
(algo que Wayland no permite). La posición de los paneles se busca después con anclas.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

import cv2
import numpy as np


class CaptureError(RuntimeError):
    """La captura no se pudo realizar con el backend elegido."""


@dataclass(frozen=True)
class Availability:
    ok: bool
    reason: str = ""


class CaptureBackend(ABC):
    """Un método de captura. `grab()` devuelve una imagen BGR `uint8` (convención OpenCV)."""

    name: ClassVar[str]
    description: ClassVar[str]

    @classmethod
    @abstractmethod
    def availability(cls) -> Availability:
        """Comprobación barata de si el backend puede funcionar en este sistema."""

    @abstractmethod
    def grab(self, monitor: int = 0) -> np.ndarray:
        """Captura la pantalla. `monitor` = 0 captura todos los monitores, si el backend lo admite."""


def read_image(path: Path) -> np.ndarray:
    """Lee una imagen a BGR. Usa `imdecode` para admitir rutas no ASCII en Windows."""
    data = np.fromfile(str(path), dtype=np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None
    if img is None:
        raise CaptureError(f"No se pudo leer la imagen capturada: {path}")
    return img


def write_image(path: Path, img: np.ndarray) -> Path:
    """Guarda una imagen PNG (admite rutas no ASCII)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(path.suffix or ".png", img)
    if not ok:
        raise CaptureError(f"No se pudo codificar la imagen: {path}")
    buf.tofile(str(path))
    return path
