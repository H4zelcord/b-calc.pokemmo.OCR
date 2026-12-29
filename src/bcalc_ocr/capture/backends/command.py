"""Backends que delegan en herramientas de captura del escritorio (Linux Wayland)."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from abc import abstractmethod
from pathlib import Path
from typing import ClassVar

import numpy as np

from bcalc_ocr.capture.base import Availability, CaptureBackend, CaptureError, read_image

TIMEOUT_S = 20


class CommandBackend(CaptureBackend):
    executable: ClassVar[str]

    @classmethod
    def availability(cls) -> Availability:
        if not shutil.which(cls.executable):
            return Availability(False, f"no se encontró el programa '{cls.executable}'")
        if not os.environ.get("WAYLAND_DISPLAY"):
            return Availability(False, "no es una sesión Wayland")
        return Availability(True)

    @abstractmethod
    def command(self, out: Path, monitor: int) -> list[str]:
        """Línea de comandos que guarda una captura PNG de la pantalla completa en `out`."""

    def grab(self, monitor: int = 0) -> np.ndarray:
        with tempfile.TemporaryDirectory(prefix="bcalc-ocr-") as tmp:
            out = Path(tmp) / "screen.png"
            cmd = self.command(out, monitor)
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_S, check=False)
            except (OSError, subprocess.TimeoutExpired) as e:
                raise CaptureError(f"{self.executable} falló: {e}") from e
            if proc.returncode != 0 or not out.exists():
                detail = (proc.stderr or proc.stdout).strip() or f"código {proc.returncode}"
                raise CaptureError(f"{self.executable} no generó la captura: {detail}")
            return read_image(out)


class GrimBackend(CommandBackend):
    """Compositores wlroots (Sway, Hyprland, River, Wayfire…). Captura todas las salidas."""

    name = "grim"
    description = "grim (Sway, Hyprland y otros wlroots)"
    executable = "grim"

    def command(self, out: Path, monitor: int) -> list[str]:
        return ["grim", "-t", "png", str(out)]


class SpectacleBackend(CommandBackend):
    """KDE Plasma."""

    name = "spectacle"
    description = "Spectacle (KDE Plasma)"
    executable = "spectacle"

    def command(self, out: Path, monitor: int) -> list[str]:
        return ["spectacle", "--background", "--nonotify", "--fullscreen", "--output", str(out)]


class GnomeScreenshotBackend(CommandBackend):
    """GNOME. Alternativa al portal si éste no está disponible."""

    name = "gnome-screenshot"
    description = "gnome-screenshot (GNOME)"
    executable = "gnome-screenshot"

    def command(self, out: Path, monitor: int) -> list[str]:
        return ["gnome-screenshot", "--file", str(out)]
