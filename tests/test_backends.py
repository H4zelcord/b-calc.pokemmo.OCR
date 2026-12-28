import os
import stat
import sys
from pathlib import Path

import numpy as np
import pytest

from bcalc_ocr.capture.backends import GnomeScreenshotBackend, GrimBackend, MssBackend, SpectacleBackend
from bcalc_ocr.capture.base import CaptureError

posix_only = pytest.mark.skipif(sys.platform == "win32", reason="usa scripts de shell")


def fake_tool(tmp_path: Path, name: str, body: str) -> None:
    path = tmp_path / "bin" / name
    path.parent.mkdir(exist_ok=True)
    path.write_text("#!/bin/sh\n" + body)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


@pytest.fixture
def wayland_path(tmp_path, monkeypatch):
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-test")
    monkeypatch.setenv("PATH", str(tmp_path / "bin") + os.pathsep + os.environ["PATH"])
    return tmp_path


@posix_only
@pytest.mark.parametrize("backend", [GrimBackend, SpectacleBackend, GnomeScreenshotBackend])
def test_command_backend_reads_png(wayland_path, png_file, backend):
    # El archivo de salida es el último argumento en las tres herramientas.
    fake_tool(wayland_path, backend.executable, f'for last; do :; done\ncp "{png_file}" "$last"\n')
    assert backend.availability().ok
    img = backend().grab()
    assert img.shape == (40, 60, 3)
    assert tuple(img[0, 45]) == (0, 0, 255)


@posix_only
def test_command_backend_failure(wayland_path):
    fake_tool(wayland_path, "grim", 'echo "compositor doesn\'t support wlr-screencopy" >&2\nexit 1\n')
    with pytest.raises(CaptureError, match="wlr-screencopy"):
        GrimBackend().grab()


def test_command_backend_needs_wayland(monkeypatch):
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    monkeypatch.setattr("shutil.which", lambda exe: "/usr/bin/" + exe)
    assert not GrimBackend.availability().ok


@pytest.mark.display
@pytest.mark.skipif(not os.environ.get("DISPLAY") or sys.platform == "win32", reason="necesita X11 (p. ej. xvfb-run)")
def test_mss_grabs_x11_screen():
    img = MssBackend().grab()
    assert img.ndim == 3 and img.shape[2] == 3 and img.dtype == np.uint8
    with pytest.raises(CaptureError, match="inexistente"):
        MssBackend().grab(99)
