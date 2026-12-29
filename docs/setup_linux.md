# Instalación en Linux

Requisitos: **Python 3.12 o superior** y PokeMMO a **pantalla completa** mientras se toman datos.

## 1. Entorno virtual

```bash
git clone https://github.com/H4zelcord/b-calc.pokemmo.OCR
cd b-calc.pokemmo.OCR
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

## 2. PyTorch (necesario para EasyOCR)

EasyOCR funciona sobre PyTorch. Instálalo **antes** que el proyecto para elegir la variante.

¿Tienes una GPU NVIDIA? Compruébalo con:

```bash
lspci | grep -i nvidia
```

```bash
nvidia-smi
```

Si `nvidia-smi` muestra tu tarjeta y una versión de CUDA, puedes usar la GPU. Si no aparece nada, usa la CPU,
que basta para leer unas pocas regiones de texto.

**CPU** (recomendado si no estás seguro; ocupa mucho menos):

```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

**GPU NVIDIA (CUDA)**: elige el comando de tu versión de CUDA en
[pytorch.org/get-started/locally](https://pytorch.org/get-started/locally/).

Por defecto la herramienta usa la GPU si PyTorch la detecta (`"ocr_device": "auto"` en la configuración).

## 3. El proyecto

```bash
pip install -e ".[ocr,ui,dev]"
```

Sin EasyOCR (sólo captura y localización): `pip install -e ".[dev]"`.

## 4. Captura de pantalla según el escritorio

La herramienta elige el método automáticamente. Compruébalo con:

```bash
bcalc-ocr diagnose
```

El diagnóstico prueba cada método, guarda lo que ve cada uno en `captures/diagnose-<fecha>/` y recomienda uno.
Si quieres forzar un método, pon `"capture_backend"` en la configuración (`bcalc-ocr config` muestra dónde está).

| Sesión | Método | Paquetes del sistema |
|---|---|---|
| X11 (cualquier escritorio) | `mss` | ninguno |
| Wayland GNOME | portal (`xdg-desktop-portal-gnome`), alternativa `gnome-screenshot` | `xdg-desktop-portal`, `xdg-desktop-portal-gnome` |
| Wayland KDE Plasma | portal (`xdg-desktop-portal-kde`), alternativa `spectacle` | `xdg-desktop-portal`, `xdg-desktop-portal-kde` |
| Wayland Sway / Hyprland / wlroots | `grim`, alternativa portal | `grim` (y `xdg-desktop-portal-wlr` o `-hyprland` para el portal) |
| Otro escritorio Wayland | portal y después las herramientas anteriores | `xdg-desktop-portal` y el backend de tu escritorio |

Compruebas tu sesión con `echo $XDG_SESSION_TYPE` y tu escritorio con `echo $XDG_CURRENT_DESKTOP`.

### Notas sobre Wayland

- Wayland no deja que una aplicación consulte la posición de otras ventanas. Por eso la herramienta
  captura la pantalla completa y busca los paneles del juego por su aspecto (anclas), sin necesitar la ventana.
- **Portal**: la primera vez el escritorio puede mostrar un diálogo pidiendo permiso para hacer capturas.
  El portal guarda la captura en un archivo (normalmente en tu carpeta de Imágenes); la herramienta lo lee y
  lo borra.
- `mss` en Wayland sólo ve ventanas XWayland y suele devolver una imagen negra: el diagnóstico lo detecta.

## 5. Tests

```bash
pytest
```

El test de captura X11 se omite si no hay `DISPLAY`; puedes ejecutarlo con `xvfb-run pytest`.
Los tests del portal arrancan un `dbus-daemon` propio (paquete `dbus`) y no necesitan escritorio.
