"""Prueba el protocolo del portal contra un servicio falso en un bus D-Bus privado.

No necesita escritorio: arranca su propio `dbus-daemon` y un hilo que hace de
org.freedesktop.portal.Desktop (responde a Screenshot y emite la señal Response).
"""

import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    not sys.platform.startswith("linux") or shutil.which("dbus-daemon") is None,
    reason="necesita Linux con dbus-daemon",
)

jeepney = pytest.importorskip("jeepney")

from jeepney import DBusAddress, HeaderFields, MessageType, new_method_return, new_signal  # noqa: E402
from jeepney.bus_messages import message_bus  # noqa: E402
from jeepney.io.blocking import Proxy, open_dbus_connection  # noqa: E402

from bcalc_ocr.capture.backends import portal as portal_mod  # noqa: E402
from bcalc_ocr.capture.base import CaptureError  # noqa: E402


@pytest.fixture
def session_bus(monkeypatch):
    proc = subprocess.Popen(
        ["dbus-daemon", "--session", "--nofork", "--print-address=1"],
        stdout=subprocess.PIPE,
        text=True,
    )
    address = proc.stdout.readline().strip()
    monkeypatch.setenv("DBUS_SESSION_BUS_ADDRESS", address)
    yield address
    proc.terminate()
    proc.wait(timeout=5)


class FakePortal(threading.Thread):
    def __init__(self, png: Path, response: int = 0, honor_token: bool = True):
        super().__init__(daemon=True)
        self.png, self.response, self.honor_token = png, response, honor_token
        self.ready = threading.Event()
        self.calls = []

    def run(self):
        conn = open_dbus_connection(bus="SESSION")
        Proxy(message_bus, conn).RequestName(portal_mod.PORTAL_BUS)
        self.ready.set()
        while True:
            msg = conn.receive(timeout=10)
            h = msg.header
            if h.message_type != MessageType.method_call or h.fields.get(HeaderFields.member) != "Screenshot":
                continue
            parent, options = msg.body
            self.calls.append(options)
            sender = h.fields[HeaderFields.sender].lstrip(":").replace(".", "_")
            token = options["handle_token"][1] if self.honor_token else "otro"
            handle = f"{portal_mod.PORTAL_PATH}/request/{sender}/{token}"
            conn.send(new_method_return(msg, "o", (handle,)))
            # Una respuesta ajena primero: el cliente debe ignorarla.
            other = DBusAddress(f"{portal_mod.PORTAL_PATH}/request/x/y", interface=portal_mod.REQUEST_IFACE)
            conn.send(new_signal(other, "Response", "ua{sv}", (2, {})))
            results = {"uri": ("s", self.png.as_uri())} if self.response == 0 else {}
            req = DBusAddress(handle, interface=portal_mod.REQUEST_IFACE)
            conn.send(new_signal(req, "Response", "ua{sv}", (self.response, results)))
            conn.close()
            return


def start(png, **kw):
    fake = FakePortal(png, **kw)
    fake.start()
    assert fake.ready.wait(5)
    return fake


def test_unavailable_without_portal(session_bus):
    avail = portal_mod.PortalBackend.availability()
    assert not avail.ok and "portal" in avail.reason


@pytest.mark.parametrize("honor_token", [True, False])
def test_screenshot_roundtrip(session_bus, tmp_path, png_file, honor_token):
    shot = tmp_path / "Captura de pantalla.png"  # el portal suele usar nombres con espacios
    shutil.copy(png_file, shot)
    fake = start(shot, honor_token=honor_token)
    assert portal_mod.PortalBackend.availability().ok
    img = portal_mod.PortalBackend().grab()
    fake.join(5)
    assert img.shape == (40, 60, 3)
    assert fake.calls[0]["interactive"] == ("b", False)
    assert not shot.exists()  # se borra el archivo temporal del portal


def test_keep_file(session_bus, tmp_path, png_file):
    shot = tmp_path / "shot.png"
    shutil.copy(png_file, shot)
    start(shot)
    portal_mod.PortalBackend(keep_file=True).grab()
    assert shot.exists()


def test_cancelled(session_bus, tmp_path, png_file):
    start(png_file, response=1)
    with pytest.raises(CaptureError, match="cancelada"):
        portal_mod.PortalBackend().grab()


def test_uri_to_path():
    assert portal_mod.uri_to_path("file:///home/a/Im%C3%A1genes/x%20y.png") == Path("/home/a/Imágenes/x y.png")
    with pytest.raises(CaptureError):
        portal_mod.uri_to_path("https://example.com/x.png")
