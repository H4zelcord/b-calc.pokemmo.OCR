"""Rutas del proyecto: carpeta de datos y carpeta de configuración del usuario."""

from __future__ import annotations

import os
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    """Carpeta `data/` con los datos del juego, el esquema y las regiones.

    Orden: variable de entorno `BCALC_DATA_DIR`, ejecutable de PyInstaller y, por último,
    la carpeta `data/` del repositorio (instalación editable).
    """
    env = os.environ.get("BCALC_DATA_DIR")
    if env:
        return Path(env)
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        return Path(bundle) / "data"
    return _REPO_ROOT / "data"


def user_config_dir() -> Path:
    """Carpeta de configuración del usuario (`%APPDATA%` en Windows, XDG en Linux)."""
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "bcalc-ocr"
