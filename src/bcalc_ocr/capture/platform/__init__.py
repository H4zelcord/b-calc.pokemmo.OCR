"""Capa de plataforma: elige los backends de captura según `sys.platform`."""

from __future__ import annotations

import sys

from bcalc_ocr.capture.backends import MssBackend
from bcalc_ocr.capture.base import CaptureBackend


def candidate_backends() -> list[type[CaptureBackend]]:
    if sys.platform == "win32":
        from bcalc_ocr.capture.platform import windows

        return windows.candidate_backends()
    if sys.platform.startswith("linux"):
        from bcalc_ocr.capture.platform import linux

        return linux.candidate_backends()
    # macOS u otros: mss es multiplataforma, aunque no es un objetivo del proyecto.
    return [MssBackend]


def describe() -> dict[str, str]:
    info = {"sistema": sys.platform}
    if sys.platform == "win32":
        from bcalc_ocr.capture.platform import windows

        info |= windows.describe()
    elif sys.platform.startswith("linux"):
        from bcalc_ocr.capture.platform import linux

        info |= linux.describe()
    return info
