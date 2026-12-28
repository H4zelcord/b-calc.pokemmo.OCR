# Instalación en Windows

Requisitos: **Python 3.12 o superior** ([python.org](https://www.python.org/downloads/windows/), marca
"Add python.exe to PATH") y PokeMMO a **pantalla completa** mientras se toman datos.

Los comandos son para PowerShell.

## 1. Entorno virtual

```powershell
git clone https://github.com/H4zelcord/b-calc.pokemmo.OCR
cd b-calc.pokemmo.OCR
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

Si PowerShell no deja ejecutar el script de activación:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## 2. PyTorch (necesario para EasyOCR)

Instálalo **antes** que el proyecto. ¿Tienes una GPU NVIDIA? Ejecuta `nvidia-smi`: si muestra tu tarjeta y una
versión de CUDA, puedes usar la GPU; si el comando no existe, usa la CPU.

**CPU**:

```powershell
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

**GPU NVIDIA (CUDA)**: elige el comando de tu versión de CUDA en
[pytorch.org/get-started/locally](https://pytorch.org/get-started/locally/).

## 3. El proyecto

```powershell
pip install -e ".[ocr,ui,dev]"
```

## 4. Comprobar la captura

```powershell
bcalc-ocr diagnose
```

En Windows se usa `mss`, que captura los monitores directamente y tiene en cuenta el escalado de pantalla
(DPI). Con varios monitores se capturan todos salvo que fijes `"monitor"` en la configuración
(`bcalc-ocr config` muestra dónde está: `%APPDATA%\bcalc-ocr\config.json`).

## 5. Tests

```powershell
pytest
```

Los tests que usan scripts de shell o D-Bus se omiten en Windows.
