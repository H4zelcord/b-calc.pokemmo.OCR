"""Captura con `mss`: Windows y Linux X11 (en Wayland sólo ve ventanas XWayland)."""

from __future__ import annotations

import os
import sys

import cv2
import numpy as np

from bcalc_ocr.capture.base import Availability, CaptureBackend, CaptureError


class MssBackend(CaptureBackend):
    name = "mss"
    description = "mss (Windows y X11)"

    @classmethod
    def availability(cls) -> Availability:
        try:
            import mss  # noqa: F401
        except ImportError:
            return Availability(False, "el paquete 'mss' no está instalado")
        if sys.platform.startswith("linux"):
            if not os.environ.get("DISPLAY"):
                return Availability(False, "no hay servidor X11 (variable DISPLAY vacía)")
            if os.environ.get("WAYLAND_DISPLAY"):
                return Availability(True, "sesión Wayland: mss usa XWayland y puede devolver una imagen negra")
        return Availability(True)

    def grab(self, monitor: int = 0) -> np.ndarray:
        import mss

        factory = getattr(mss, "MSS", None) or mss.mss  # mss >= 10 usa MSS; antes, mss.mss()
        try:
            with factory() as sct:
                monitors = sct.monitors
                if not 0 <= monitor < len(monitors):
                    raise CaptureError(f"Monitor {monitor} inexistente: hay {len(monitors) - 1} monitor(es)")
                shot = sct.grab(monitors[monitor])
        except mss.exception.ScreenShotError as e:
            raise CaptureError(f"mss no pudo capturar la pantalla: {e}") from e
        return cv2.cvtColor(np.asarray(shot), cv2.COLOR_BGRA2BGR)
