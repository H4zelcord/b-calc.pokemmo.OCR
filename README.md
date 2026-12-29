# b-calc.pokemmo.OCR

Versión con OCR de [breeding-calc.pokemmo](https://github.com/H4zelcord/breeding-calc.pokemmo): lee los datos
de tus Pokémon directamente de la pantalla de **PokeMMO** (Resumen del Pokémon y PC), en español o en inglés,
para usarlos en la calculadora de crianza.

La herramienta **sólo captura la pantalla**: no lee la memoria del juego ni modifica el cliente.

## Estado

Fase 1 (base, captura y OCR sobre capturas):

- Captura de pantalla completa en **Windows**, **Linux X11** y **Linux Wayland** (GNOME, KDE Plasma,
  Sway/Hyprland y otros), con un diagnóstico que prueba cada método en tu equipo.
- Localización de los paneles del juego (que se pueden mover) mediante **anclas visuales** multiescala.
- Preprocesado con OpenCV y lectura con **EasyOCR** (CPU o GPU NVIDIA).
- Validación de IVs y búsqueda aproximada de especies, naturalezas, habilidades y movimientos en ambos idiomas.
- Datos del juego generados a partir de fuentes públicas fijadas a un commit.

Pendiente: calibrar las pantallas con capturas reales, iconos (género, shiny, alfa), interfaz PyQt6, motor de
crianza propio y empaquetado. Ver [docs/roadmap.md](docs/roadmap.md).

## Instalación

- Linux: [docs/setup_linux.md](docs/setup_linux.md)
- Windows: [docs/setup_windows.md](docs/setup_windows.md)

Resumen (Python 3.12+):

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -e ".[ocr,ui,dev]"
bcalc-ocr diagnose
```

## Uso

Con PokeMMO a pantalla completa: [docs/usage.md](docs/usage.md).

| Orden | Qué hace |
|---|---|
| `bcalc-ocr diagnose` | Prueba los métodos de captura de tu equipo y recomienda uno |
| `bcalc-ocr capture` | Guarda una captura de pantalla completa |
| `bcalc-ocr locate IMG --screen summary` | Busca el panel en una captura |
| `bcalc-ocr ocr IMG [--screen summary]` | Lee los campos (o todo el texto) con OCR |
| `bcalc-ocr config` | Muestra la configuración |

## Estructura

```
src/bcalc_ocr/
├── capture/         Captura multiplataforma, anclas y regiones
│   ├── backends/    mss, xdg-desktop-portal, grim, spectacle, gnome-screenshot
│   └── platform/    Selección de backends en Linux (X11/Wayland) y Windows
├── preprocessing/   Preprocesado OpenCV
├── ocr/             Lector EasyOCR y correcciones
├── parsing/         Validación, nombres aproximados y registro final
├── breeding/        Motor de crianza (fase posterior)
├── ui/              Interfaz PyQt6 (fase posterior)
├── pipeline.py      Captura → panel → campos → OCR
└── main.py          Línea de comandos
data/                Datos del juego, esquema, mapa de regiones y plantillas de ancla
scripts/             Generación de data/
tests/               pytest
docs/                Instalación, uso y hoja de ruta
```

## Tests

```bash
pytest
```

## Fuentes de datos y créditos

- Especies, grupos huevo, habilidades, movimientos y nombres de especies en español:
  [PokeMMO-Tools/pokemmo-data](https://github.com/PokeMMO-Tools/pokemmo-data) (mantenido por PokeMMOHub).
- Nombres oficiales en español de movimientos, habilidades y naturalezas:
  [PokeAPI](https://github.com/PokeAPI/pokeapi).
- Commits exactos en [data/meta.json](data/meta.json).

Proyecto de fans sin ánimo de lucro. **No está afiliado a PokeMMO** ni a Nintendo, Game Freak, Creatures o
The Pokémon Company. Pokémon y sus nombres son marcas registradas de sus respectivos propietarios.

## Licencia

Código bajo licencia [MIT](LICENSE). Los datos del juego y los nombres pertenecen a sus propietarios.
