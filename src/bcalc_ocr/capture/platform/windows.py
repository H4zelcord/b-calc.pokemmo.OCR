"""Windows: mss captura los monitores directamente (y declara el proceso como DPI-aware)."""

from __future__ import annotations

import platform

from bcalc_ocr.capture.backends import MssBackend
from bcalc_ocr.capture.base import CaptureBackend


def candidate_backends() -> list[type[CaptureBackend]]:
    return [MssBackend]


def describe() -> dict[str, str]:
    return {"versión": platform.version(), "edición": platform.win32_edition() or ""}
