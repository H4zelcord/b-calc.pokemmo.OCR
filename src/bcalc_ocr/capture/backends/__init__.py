"""Implementaciones de captura. Cada una declara si está disponible en el sistema actual."""

from bcalc_ocr.capture.backends.command import GnomeScreenshotBackend, GrimBackend, SpectacleBackend
from bcalc_ocr.capture.backends.mss_backend import MssBackend
from bcalc_ocr.capture.backends.portal import PortalBackend

ALL_BACKENDS = {
    b.name: b
    for b in (MssBackend, PortalBackend, GrimBackend, SpectacleBackend, GnomeScreenshotBackend)
}

__all__ = [
    "ALL_BACKENDS",
    "GnomeScreenshotBackend",
    "GrimBackend",
    "MssBackend",
    "PortalBackend",
    "SpectacleBackend",
]
