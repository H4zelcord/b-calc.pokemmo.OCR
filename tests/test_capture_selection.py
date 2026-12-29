import pytest

from bcalc_ocr import capture
from bcalc_ocr.capture import get_backend
from bcalc_ocr.capture.base import Availability, CaptureBackend, CaptureError
from bcalc_ocr.capture.platform.linux import candidate_backends, detect_session


def names(env):
    return [b.name for b in candidate_backends(detect_session(env))]


def test_detect_session():
    s = detect_session({"XDG_SESSION_TYPE": "wayland", "XDG_CURRENT_DESKTOP": "ubuntu:GNOME"})
    assert s.kind == "wayland" and s.has("gnome") and not s.is_wlroots
    assert detect_session({"WAYLAND_DISPLAY": "wayland-0"}).kind == "wayland"
    assert detect_session({"DISPLAY": ":0"}).kind == "x11"
    assert detect_session({}).kind == "unknown"


@pytest.mark.parametrize("desktop,expected", [
    ("ubuntu:GNOME", ["portal", "gnome-screenshot", "mss"]),
    ("KDE", ["portal", "spectacle", "mss"]),
    ("Hyprland", ["grim", "portal", "mss"]),
    ("sway", ["grim", "portal", "mss"]),
    ("COSMIC", ["portal", "grim", "spectacle", "gnome-screenshot", "mss"]),
])
def test_wayland_order(desktop, expected):
    assert names({"XDG_SESSION_TYPE": "wayland", "XDG_CURRENT_DESKTOP": desktop}) == expected


def test_x11_uses_mss():
    assert names({"XDG_SESSION_TYPE": "x11", "XDG_CURRENT_DESKTOP": "KDE"}) == ["mss"]


class Unavailable(CaptureBackend):
    name = "nope"
    description = "no disponible"

    @classmethod
    def availability(cls):
        return Availability(False, "falta algo")

    def grab(self, monitor=0):
        raise AssertionError


class Available(Unavailable):
    name = "yes"

    @classmethod
    def availability(cls):
        return Availability(True)


def test_auto_selection_skips_unavailable(monkeypatch):
    monkeypatch.setattr(capture, "candidate_backends", lambda: [Unavailable, Available])
    assert get_backend().name == "yes"


def test_no_backend_available(monkeypatch):
    monkeypatch.setattr(capture, "candidate_backends", lambda: [Unavailable])
    with pytest.raises(CaptureError, match="nope: falta algo"):
        get_backend()


def test_unknown_backend_name():
    with pytest.raises(CaptureError, match="desconocido"):
        get_backend("magic")
