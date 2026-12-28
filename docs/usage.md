# Uso

> Estado: fase 1. Ya funcionan la captura, el diagnóstico, la localización de paneles por anclas, el
> preprocesado, el OCR y la conversión al esquema de datos. Falta **calibrar** las pantallas de Resumen y
> PC con capturas reales (plantillas de ancla y posiciones de los campos en `data/regions.json`).

Siempre se asume que **PokeMMO está a pantalla completa** mientras se toman datos.

## Órdenes

```bash
bcalc-ocr diagnose
```

Prueba todos los métodos de captura de este equipo y guarda en `captures/diagnose-<fecha>/` lo que ve cada
uno, junto con `diagnose-report.txt`. Es lo primero que hay que ejecutar en un equipo nuevo.

```bash
bcalc-ocr capture
```

Guarda una captura de pantalla completa en `captures/screen-<fecha>.png`. Opciones: `--backend`
(`mss`, `portal`, `grim`, `spectacle`, `gnome-screenshot`), `--monitor N` (0 = todos) y `--out archivo.png`.

```bash
bcalc-ocr locate captures/screen.png --screen summary --debug-out captures/locate.png
```

Busca el panel de la pantalla `summary` o `pc` en una captura e indica su posición, la escala de interfaz
detectada, la puntuación y el idioma de la plantilla. Con `--debug-out` dibuja el ancla (rojo) y los
campos (verde).

```bash
bcalc-ocr ocr captures/screen.png --screen summary --debug captures/debug
```

Lee los campos calibrados de la pantalla y muestra un JSON con el formato de `data/schema.json`.
Sin `--screen`, lee todo el texto de la imagen con su confianza (útil para probar EasyOCR).
Con `--debug` guarda cada recorte y su versión preprocesada.

```bash
bcalc-ocr config
```

Muestra la configuración y dónde se guarda.

## Configuración

`~/.config/bcalc-ocr/config.json` en Linux y `%APPDATA%\bcalc-ocr\config.json` en Windows. Si no existe, se
usan los valores por defecto:

| Clave | Por defecto | Significado |
|---|---|---|
| `capture_backend` | `null` | Método de captura forzado; `null` = automático |
| `monitor` | `0` | Monitor a capturar (0 = todos), en los métodos que lo admiten |
| `languages` | `["es", "en"]` | Idiomas que lee EasyOCR |
| `min_confidence` | `0.6` | Las lecturas con menos confianza se descartan o se marcan |
| `ocr_device` | `"auto"` | `auto` (GPU si hay CUDA), `cpu` o `cuda` |
| `anchor_scales` | `[1.0, 0.75, 1.25, 1.5, 2.0]` | Escalas de interfaz que se prueban al buscar las anclas |

## Mapa de regiones (`data/regions.json`)

Las ventanas internas de PokeMMO se pueden mover, así que cada pantalla se localiza con un **ancla**: un
recorte de una zona fija del panel (por ejemplo su cabecera) guardado como PNG en `data/anchors/`. Puede haber
varias plantillas por pantalla (una por idioma del cliente). Cada una indica su posición (`offset`) dentro del
panel, y los campos se definen relativos al origen del panel en píxeles a escala 1.0:

```json
{
  "version": 1,
  "screens": {
    "summary": {
      "anchor": {
        "threshold": 0.8,
        "templates": [
          {"path": "anchors/summary_es.png", "offset": [0, 0], "language": "es"},
          {"path": "anchors/summary_en.png", "offset": [0, 0], "language": "en"}
        ]
      },
      "fields": {
        "species": {"rect": {"x": 12, "y": 40, "w": 140, "h": 18}, "kind": "text"},
        "iv_hp":   {"rect": {"x": 210, "y": 60, "w": 30, "h": 16}, "kind": "number"},
        "gender":  {"rect": {"x": 160, "y": 40, "w": 16, "h": 16}, "kind": "icon"}
      }
    }
  }
}
```

Nombres de campo que entiende la conversión al esquema: `species`, `nature`, `ability`, `move_1`…`move_4`,
`iv_hp`, `iv_attack`, `iv_defense`, `iv_sp_attack`, `iv_sp_defense`, `iv_speed`. Los campos `gender`,
`shiny` y `alpha` son iconos (`kind: "icon"`) y se reconocerán por plantilla o color en una fase posterior.

Tipos de campo (`kind`): `text` (nombres), `number` (sólo dígitos) e `icon` (no pasa por OCR). Se puede elegir
un perfil de preprocesado con `"preprocess"`: `text`, `number` o `raw`.

## Resultado

Cada Pokémon leído sigue `data/schema.json`. Los valores que no se pudieron leer o validar son `null`
(desconocido) y en `fields` queda el texto en bruto, su confianza y un estado (`ok`, `low_confidence`,
`invalid`, `unknown`) para corregirlo a mano.

## Datos del juego

`data/monsters.json`, `moves.json`, `abilities.json` y `natures.json` se generan con:

```bash
python scripts/build_data.py
```

El script descarga sus fuentes (fijadas a un commit) en `data-raw/`. Con `--offline` usa sólo lo descargado.
