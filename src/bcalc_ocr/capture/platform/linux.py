"""Linux: detecta la sesión gráfica (X11 / Wayland) y el escritorio, y ordena los backends."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

from bcalc_ocr.capture.backends import (
    GnomeScreenshotBackend,
    GrimBackend,
    MssBackend,
    PortalBackend,
    SpectacleBackend,
)
from bcalc_ocr.capture.base import CaptureBackend

# Escritorios que implementan wlr-screencopy (lo que necesita grim).
WLROOTS_DESKTOPS = {"sway", "hyprland", "river", "wayfire", "labwc", "niri", "qtile", "dwl"}


@dataclass(frozen=True)
class SessionInfo:
    kind: str  # "wayland", "x11" o "unknown"
    desktops: tuple[str, ...]  # XDG_CURRENT_DESKTOP en minúsculas, p. ej. ("ubuntu", "gnome")

    @property
    def is_wlroots(self) -> bool:
        return any(d in WLROOTS_DESKTOPS for d in self.desktops)

    def has(self, desktop: str) -> bool:
        return desktop in self.desktops


def detect_session(env: Mapping[str, str] | None = None) -> SessionInfo:
    env = os.environ if env is None else env
    kind = env.get("XDG_SESSION_TYPE", "").lower()
    if kind not in ("wayland", "x11"):
        kind = "wayland" if env.get("WAYLAND_DISPLAY") else "x11" if env.get("DISPLAY") else "unknown"
    desktops = tuple(d.strip().lower() for d in env.get("XDG_CURRENT_DESKTOP", "").split(":") if d.strip())
    return SessionInfo(kind, desktops)


def candidate_backends(session: SessionInfo | None = None) -> list[type[CaptureBackend]]:
    """Backends en orden de preferencia para la sesión. La disponibilidad real se comprueba aparte."""
    session = session or detect_session()
    if session.kind == "x11":
        return [MssBackend]
    order: list[type[CaptureBackend]] = []
    if session.is_wlroots:
        order.append(GrimBackend)
    order.append(PortalBackend)
    if session.has("kde"):
        order.append(SpectacleBackend)
    if session.has("gnome"):
        order.append(GnomeScreenshotBackend)
    # Escritorio desconocido: se prueban todas las herramientas conocidas.
    if not (session.is_wlroots or session.has("kde") or session.has("gnome")):
        order += [GrimBackend, SpectacleBackend, GnomeScreenshotBackend]
    # Último recurso: XWayland sólo ve ventanas X11 (PokeMMO suele serlo, pero no siempre).
    order.append(MssBackend)
    return order


def describe() -> dict[str, str]:
    s = detect_session()
    return {
        "sesión": s.kind,
        "escritorio": ":".join(s.desktops) or "desconocido",
        "WAYLAND_DISPLAY": os.environ.get("WAYLAND_DISPLAY", ""),
        "DISPLAY": os.environ.get("DISPLAY", ""),
    }
