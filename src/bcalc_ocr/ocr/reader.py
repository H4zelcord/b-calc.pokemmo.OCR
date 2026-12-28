"""Lector de texto con EasyOCR.

EasyOCR se importa y se inicializa sólo al primer uso: la primera vez descarga los modelos
(~100 MB) y después los carga desde la caché (`~/.EasyOCR/`, o `model_dir`). En CPU es
suficiente para leer unas pocas regiones pequeñas.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

DEVICES = ("auto", "cpu", "cuda")


@dataclass(frozen=True)
class OcrResult:
    text: str
    confidence: float
    box: tuple[tuple[int, int], ...]

    @property
    def top_left(self) -> tuple[int, int]:
        return min(self.box, key=lambda p: (p[1], p[0]))


def resolve_gpu(device: str) -> bool:
    if device not in DEVICES:
        raise ValueError(f"ocr_device debe ser uno de {DEVICES}")
    if device == "cpu":
        return False
    if device == "cuda":
        return True
    try:
        import torch

        return bool(torch.cuda.is_available())
    except ImportError:
        return False


class OcrReader:
    def __init__(
        self,
        languages: Sequence[str] = ("es", "en"),
        device: str = "auto",
        min_confidence: float = 0.6,
        model_dir: Path | None = None,
    ) -> None:
        self.languages = list(languages)
        self.device = device
        self.min_confidence = min_confidence
        self.model_dir = model_dir
        self._reader: Any = None

    @property
    def gpu(self) -> bool:
        return resolve_gpu(self.device)

    def _get_reader(self) -> Any:
        if self._reader is None:
            try:
                import easyocr
            except ImportError as e:
                raise RuntimeError(
                    "EasyOCR no está instalado. Instala PyTorch y después: pip install -e .[ocr] "
                    "(ver docs/setup_linux.md o docs/setup_windows.md)"
                ) from e
            kwargs: dict[str, Any] = {"gpu": self.gpu, "verbose": False}
            if self.model_dir is not None:
                kwargs["model_storage_directory"] = str(self.model_dir)
            self._reader = easyocr.Reader(self.languages, **kwargs)
        return self._reader

    def read(self, img: np.ndarray, allowlist: str | None = None) -> list[OcrResult]:
        """Todas las líneas detectadas con confianza ≥ `min_confidence`, en orden de lectura."""
        raw = self._get_reader().readtext(img, detail=1, paragraph=False, allowlist=allowlist)
        results = [
            OcrResult(str(text), float(conf), tuple((int(x), int(y)) for x, y in box))
            for box, text, conf in raw
            if float(conf) >= self.min_confidence
        ]
        return sorted(results, key=lambda r: (r.top_left[1], r.top_left[0]))

    def read_text(self, img: np.ndarray, allowlist: str | None = None) -> tuple[str, float]:
        """Texto de la región unido en una línea y la confianza mínima de sus partes (0 si nada)."""
        results = self.read(img, allowlist)
        if not results:
            return "", 0.0
        return " ".join(r.text for r in results), min(r.confidence for r in results)
