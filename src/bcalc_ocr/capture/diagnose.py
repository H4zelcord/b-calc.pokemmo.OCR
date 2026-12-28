"""Diagnóstico de captura: prueba cada backend en este equipo y guarda lo que ve.

Pensado para ejecutarse en el equipo del usuario (con PokeMMO a pantalla completa) y
compartir el informe resultante.
"""

from __future__ import annotations

import importlib.metadata
import platform as py_platform
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from bcalc_ocr import __version__
from bcalc_ocr.capture.backends import ALL_BACKENDS
from bcalc_ocr.capture.base import CaptureError, write_image
from bcalc_ocr.capture.platform import candidate_backends, describe

# Una imagen con brillo medio inferior a esto se considera negra (captura fallida en silencio).
BLACK_MEAN_THRESHOLD = 3.0
PACKAGES = ("numpy", "opencv-python-headless", "mss", "jeepney", "rapidfuzz", "easyocr", "torch", "PyQt6")


@dataclass
class BackendResult:
    name: str
    expected: bool
    available: bool
    reason: str = ""
    ok: bool = False
    seconds: float | None = None
    size: tuple[int, int] | None = None
    mean: float | None = None
    image: Path | None = None
    error: str = ""

    @property
    def black(self) -> bool:
        return self.mean is not None and self.mean < BLACK_MEAN_THRESHOLD


@dataclass
class DiagnosticReport:
    environment: dict[str, str] = field(default_factory=dict)
    results: list[BackendResult] = field(default_factory=list)

    @property
    def recommended(self) -> str | None:
        for r in self.results:
            if r.ok and not r.black:
                return r.name
        return None

    def to_text(self) -> str:
        lines = ["# Diagnóstico de captura de b-calc.pokemmo.OCR", ""]
        lines += [f"- {k}: {v}" for k, v in self.environment.items()]
        lines += ["", "## Backends", ""]
        for r in self.results:
            tag = "previsto" if r.expected else "no previsto en esta sesión"
            if not r.available:
                lines.append(f"- {r.name} ({tag}): NO DISPONIBLE: {r.reason}")
            elif not r.ok:
                lines.append(f"- {r.name} ({tag}): ERROR: {r.error}")
            else:
                w, h = r.size or (0, 0)
                warn = " ⚠ IMAGEN NEGRA" if r.black else ""
                note = f" ({r.reason})" if r.reason else ""
                lines.append(
                    f"- {r.name} ({tag}): OK {w}x{h} en {r.seconds:.2f}s, brillo medio {r.mean:.1f}{warn}{note}"
                    f" → {r.image}"
                )
        lines += ["", f"Backend recomendado: {self.recommended or 'ninguno'}"]
        return "\n".join(lines)


def _package_versions() -> dict[str, str]:
    out = {}
    for pkg in PACKAGES:
        try:
            out[pkg] = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            out[pkg] = "no instalado"
    return out


def run_diagnostics(out_dir: Path, monitor: int = 0) -> DiagnosticReport:
    report = DiagnosticReport()
    report.environment = {
        "bcalc-ocr": __version__,
        "python": sys.version.split()[0],
        "plataforma": py_platform.platform(),
        **describe(),
        **{f"paquete {k}": v for k, v in _package_versions().items()},
    }
    expected = candidate_backends()
    ordered = expected + [b for b in ALL_BACKENDS.values() if b not in expected]
    for cls in ordered:
        avail = cls.availability()
        res = BackendResult(cls.name, cls in expected, avail.ok, avail.reason)
        report.results.append(res)
        if not avail.ok:
            continue
        start = time.perf_counter()
        try:
            img = cls().grab(monitor)
        except CaptureError as e:
            res.error = str(e)
            continue
        res.seconds = time.perf_counter() - start
        res.ok = True
        res.size = (img.shape[1], img.shape[0])
        res.mean = float(img.mean())
        res.image = write_image(out_dir / f"diagnose-{cls.name}.png", img)
    (out_dir / "diagnose-report.txt").write_text(report.to_text(), encoding="utf-8")
    return report
