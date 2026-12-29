"""Línea de comandos: `bcalc-ocr <orden>` o `python -m bcalc_ocr <orden>`.

Órdenes:
    diagnose  prueba todos los métodos de captura de este equipo y guarda lo que ve cada uno
    capture   guarda una captura de pantalla completa (PokeMMO a pantalla completa)
    locate    busca el panel de una pantalla (summary, pc) en una captura
    ocr       lee una captura: los campos calibrados de una pantalla, o todo el texto
    config    muestra la configuración y dónde se guarda
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import cv2

from bcalc_ocr import __version__
from bcalc_ocr.config import CONFIG_FILE, Config
from bcalc_ocr.paths import user_config_dir

DEFAULT_CAPTURES = Path("captures")


def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def cmd_diagnose(args: argparse.Namespace, cfg: Config) -> int:
    from bcalc_ocr.capture.diagnose import run_diagnostics

    out = args.out or DEFAULT_CAPTURES / f"diagnose-{_timestamp()}"
    print("Probando los métodos de captura. Puede aparecer un diálogo pidiendo permiso para capturar la pantalla.")
    report = run_diagnostics(out, args.monitor if args.monitor is not None else cfg.monitor)
    print(report.to_text())
    print(f"\nInforme guardado en {out / 'diagnose-report.txt'}")
    return 0 if report.recommended else 1


def cmd_capture(args: argparse.Namespace, cfg: Config) -> int:
    from bcalc_ocr.capture import get_backend
    from bcalc_ocr.capture.base import write_image

    backend = get_backend(args.backend or cfg.capture_backend)
    img = backend.grab(args.monitor if args.monitor is not None else cfg.monitor)
    out = args.out or DEFAULT_CAPTURES / f"screen-{_timestamp()}.png"
    write_image(out, img)
    print(f"{backend.name}: {img.shape[1]}x{img.shape[0]} → {out}")
    return 0


def _load_layout(name: str):
    from bcalc_ocr.capture.regions import load_layouts

    layouts = load_layouts()
    if name not in layouts:
        raise SystemExit(f"Pantalla desconocida '{name}'. Opciones: {', '.join(layouts)}")
    return layouts[name]


def cmd_locate(args: argparse.Namespace, cfg: Config) -> int:
    from bcalc_ocr.capture.base import read_image, write_image
    from bcalc_ocr.capture.regions import locate_panel

    layout = _load_layout(args.screen)
    if not layout.templates:
        print(f"La pantalla '{layout.name}' aún no tiene plantillas de ancla (data/regions.json sin calibrar).")
        return 2
    img = read_image(args.image)
    panel = locate_panel(img, layout, cfg.anchor_scales)
    if panel is None:
        print(f"No se encontró el panel '{layout.name}' (umbral {layout.threshold}).")
        return 1
    print(f"Panel '{layout.name}' en {panel.origin}, escala {panel.scale}, puntuación {panel.score:.3f}, "
          f"idioma {panel.template.language or '?'}")
    if args.debug_out:
        dbg = img.copy()
        a = panel.anchor
        cv2.rectangle(dbg, (a.x, a.y), (a.x + a.width, a.y + a.height), (0, 0, 255), 2)
        for spec in layout.fields.values():
            r = panel.field_rect(spec)
            cv2.rectangle(dbg, (r.x, r.y), (r.x + r.w, r.y + r.h), (0, 255, 0), 1)
            cv2.putText(dbg, spec.name, (r.x, max(10, r.y - 3)), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 0), 1)
        write_image(args.debug_out, dbg)
        print(f"Imagen de depuración: {args.debug_out}")
    return 0


def cmd_ocr(args: argparse.Namespace, cfg: Config) -> int:
    from bcalc_ocr.capture.base import read_image
    from bcalc_ocr.ocr.reader import OcrReader

    img = read_image(args.image)
    reader = OcrReader(cfg.languages, cfg.ocr_device, cfg.min_confidence)
    if not args.screen:
        for r in reader.read(img):
            print(f"{r.confidence:.2f}  {r.top_left}  {r.text}")
        return 0

    from bcalc_ocr.gamedata import GameData
    from bcalc_ocr.parsing.record import build_record
    from bcalc_ocr.pipeline import read_screen

    layout = _load_layout(args.screen)
    if not layout.calibrated:
        print(f"La pantalla '{layout.name}' aún no está calibrada en data/regions.json.")
        return 2
    reading = read_screen(img, layout, reader, cfg.anchor_scales, args.debug)
    if reading is None:
        print(f"No se encontró el panel '{layout.name}'.")
        return 1
    readings = {n: (f.raw, f.confidence) for n, f in reading.fields.items()}
    record = build_record(readings, GameData.load(), layout.name, reading.panel.template.language, cfg.min_confidence)
    print(json.dumps(record, indent=2, ensure_ascii=False))
    return 0


def cmd_config(args: argparse.Namespace, cfg: Config) -> int:
    print(f"Archivo: {user_config_dir() / CONFIG_FILE}")
    print(json.dumps(asdict(cfg), indent=2, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="bcalc-ocr", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    p.add_argument("--config", type=Path, help="archivo de configuración alternativo")
    sub = p.add_subparsers(dest="command", required=True)

    d = sub.add_parser("diagnose", help="probar los métodos de captura de este equipo")
    d.add_argument("--out", type=Path, help="carpeta de salida (por defecto captures/diagnose-<fecha>)")
    d.add_argument("--monitor", type=int, help="monitor (0 = todos)")
    d.set_defaults(func=cmd_diagnose)

    c = sub.add_parser("capture", help="guardar una captura de pantalla completa")
    c.add_argument("--backend", help="forzar un método: mss, portal, grim, spectacle, gnome-screenshot")
    c.add_argument("--monitor", type=int, help="monitor (0 = todos)")
    c.add_argument("--out", type=Path, help="archivo PNG de salida")
    c.set_defaults(func=cmd_capture)

    lo = sub.add_parser("locate", help="buscar el panel de una pantalla en una captura")
    lo.add_argument("image", type=Path)
    lo.add_argument("--screen", default="summary", help="summary o pc")
    lo.add_argument("--debug-out", type=Path, help="guardar la captura con el ancla y los campos dibujados")
    lo.set_defaults(func=cmd_locate)

    o = sub.add_parser("ocr", help="leer una captura con OCR")
    o.add_argument("image", type=Path)
    o.add_argument("--screen", help="summary o pc; sin esto, se lee todo el texto de la imagen")
    o.add_argument("--debug", type=Path, help="carpeta donde guardar los recortes y su preprocesado")
    o.set_defaults(func=cmd_ocr)

    cf = sub.add_parser("config", help="mostrar la configuración")
    cf.set_defaults(func=cmd_config)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cfg = Config.load(args.config)
    from bcalc_ocr.capture.base import CaptureError

    try:
        return args.func(args, cfg)
    except CaptureError as e:
        print(f"Error de captura: {e}", file=sys.stderr)
        return 1
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
