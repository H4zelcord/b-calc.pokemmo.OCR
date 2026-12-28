"""Configuración del usuario, guardada en JSON en `paths.user_config_dir()`.

Sólo contiene ajustes de usuario; las reglas de juego y las regiones viven en `data/`.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from bcalc_ocr.paths import user_config_dir

CONFIG_FILE = "config.json"


@dataclass
class Config:
    # Backend de captura forzado (p. ej. "portal", "grim", "mss"). None = automático.
    capture_backend: str | None = None
    # Monitor para los backends que lo admiten (mss, grim). 0 = todos los monitores.
    monitor: int = 0
    # Idiomas del cliente de PokeMMO que se esperan en pantalla, en orden de preferencia.
    languages: list[str] = field(default_factory=lambda: ["es", "en"])
    # Resultados de OCR con confianza menor se descartan (0-1).
    min_confidence: float = 0.6
    # GPU para EasyOCR: "auto" (CUDA si está disponible), "cpu" o "cuda".
    ocr_device: str = "auto"
    # Escalas de la interfaz del juego que se prueban al buscar las anclas.
    anchor_scales: list[float] = field(default_factory=lambda: [1.0, 0.75, 1.25, 1.5, 2.0])

    @classmethod
    def load(cls, path: Path | None = None) -> "Config":
        path = path or user_config_dir() / CONFIG_FILE
        if not path.exists():
            return cls()
        raw = json.loads(path.read_text(encoding="utf-8"))
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in raw.items() if k in known})

    def save(self, path: Path | None = None) -> Path:
        path = path or user_config_dir() / CONFIG_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False), encoding="utf-8")
        return path
