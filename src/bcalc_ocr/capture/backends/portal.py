"""Captura con xdg-desktop-portal (interfaz org.freedesktop.portal.Screenshot) por D-Bus.

Es el método estándar en Wayland y funciona en GNOME, KDE Plasma y wlroots siempre que
haya un portal instalado. El portal captura todos los monitores. La primera vez, el
escritorio puede pedir permiso para hacer capturas. El portal guarda la captura en un
archivo; se lee y se borra salvo que se pida conservarlo.
"""

from __future__ import annotations

import secrets
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

import numpy as np

from bcalc_ocr.capture.base import Availability, CaptureBackend, CaptureError, read_image

PORTAL_BUS = "org.freedesktop.portal.Desktop"
PORTAL_PATH = "/org/freedesktop/portal/desktop"
SCREENSHOT_IFACE = "org.freedesktop.portal.Screenshot"
REQUEST_IFACE = "org.freedesktop.portal.Request"
# Margen para que el usuario conteste al diálogo de permiso la primera vez.
RESPONSE_TIMEOUT_S = 120


def uri_to_path(uri: str) -> Path:
    parsed = urlparse(uri)
    if parsed.scheme != "file":
        raise CaptureError(f"El portal devolvió una URI no local: {uri}")
    return Path(unquote(parsed.path))


class PortalBackend(CaptureBackend):
    name = "portal"
    description = "xdg-desktop-portal (Wayland: GNOME, KDE, wlroots…)"

    def __init__(self, keep_file: bool = False) -> None:
        self.keep_file = keep_file

    @classmethod
    def availability(cls) -> Availability:
        if not sys.platform.startswith("linux"):
            return Availability(False, "sólo existe en Linux")
        try:
            from jeepney.bus_messages import message_bus
            from jeepney.io.blocking import Proxy, open_dbus_connection
        except ImportError:
            return Availability(False, "el paquete 'jeepney' no está instalado")
        try:
            conn = open_dbus_connection(bus="SESSION")
        except Exception as e:  # sin bus de sesión, permisos, etc.
            return Availability(False, f"no hay bus de sesión D-Bus: {e}")
        try:
            bus = Proxy(message_bus, conn)
            names = set(bus.ListNames()[0]) | set(bus.ListActivatableNames()[0])
        finally:
            conn.close()
        if PORTAL_BUS not in names:
            return Availability(False, "xdg-desktop-portal no está instalado o no está activo")
        return Availability(True)

    def grab(self, monitor: int = 0) -> np.ndarray:
        from jeepney import DBusAddress, HeaderFields, MatchRule, new_method_call
        from jeepney.bus_messages import message_bus
        from jeepney.io.blocking import Proxy, open_dbus_connection
        from jeepney.wrappers import DBusErrorResponse, unwrap_msg

        try:
            conn = open_dbus_connection(bus="SESSION")
        except Exception as e:
            raise CaptureError(f"No se pudo abrir el bus de sesión D-Bus: {e}") from e
        try:
            token = "bcalc_" + secrets.token_hex(8)
            # Se escuchan todas las respuestas de Request y se filtra por la ruta que devuelva
            # el portal: las versiones antiguas no respetan handle_token.
            rule = MatchRule(type="signal", interface=REQUEST_IFACE, member="Response")
            Proxy(message_bus, conn).AddMatch(rule)
            with conn.filter(rule, bufsize=8) as queue:
                portal = DBusAddress(PORTAL_PATH, bus_name=PORTAL_BUS, interface=SCREENSHOT_IFACE)
                options = {"handle_token": ("s", token), "interactive": ("b", False)}
                msg = new_method_call(portal, "Screenshot", "sa{sv}", ("", options))
                try:
                    (handle,) = unwrap_msg(conn.send_and_get_reply(msg, timeout=10))
                except DBusErrorResponse as e:
                    raise CaptureError(f"El portal rechazó la captura: {e}") from e
                while True:
                    signal = conn.recv_until_filtered(queue, timeout=RESPONSE_TIMEOUT_S)
                    if signal.header.fields.get(HeaderFields.path) == handle:
                        break
        except TimeoutError as e:
            raise CaptureError("El portal no respondió a tiempo (¿diálogo de permiso sin contestar?)") from e
        finally:
            conn.close()

        response, results = signal.body
        if response == 1:
            raise CaptureError("Captura cancelada o permiso denegado en el diálogo del portal")
        if response != 0 or "uri" not in results:
            raise CaptureError(f"El portal no pudo hacer la captura (respuesta {response})")
        path = uri_to_path(results["uri"][1])
        try:
            return read_image(path)
        finally:
            if not self.keep_file:
                path.unlink(missing_ok=True)
