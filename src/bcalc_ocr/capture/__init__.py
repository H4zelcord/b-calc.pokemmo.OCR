"""Captura de pantalla multiplataforma y localización de regiones."""

from __future__ import annotations

from bcalc_ocr.capture.backends import ALL_BACKENDS
from bcalc_ocr.capture.base import Availability, CaptureBackend, CaptureError
from bcalc_ocr.capture.platform import candidate_backends


def get_backend(name: str | None = None) -> CaptureBackend:
    """Devuelve el backend pedido o, si `name` es None, el primero disponible de la plataforma."""
    if name:
        cls = ALL_BACKENDS.get(name)
        if cls is None:
            raise CaptureError(f"Backend desconocido '{name}'. Opciones: {', '.join(ALL_BACKENDS)}")
        avail = cls.availability()
        if not avail.ok:
            raise CaptureError(f"El backend '{name}' no está disponible: {avail.reason}")
        return cls()
    reasons = []
    for cls in candidate_backends():
        avail = cls.availability()
        if avail.ok:
            return cls()
        reasons.append(f"{cls.name}: {avail.reason}")
    raise CaptureError("No hay ningún método de captura disponible:\n  " + "\n  ".join(reasons))


__all__ = ["ALL_BACKENDS", "Availability", "CaptureBackend", "CaptureError", "candidate_backends", "get_backend"]
