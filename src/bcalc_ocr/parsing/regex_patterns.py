"""Expresiones regulares para extraer valores del texto reconocido."""

from __future__ import annotations

import re

# Un entero de 1-3 cifras (IVs 0-31; se valida el rango aparte).
INTEGER = re.compile(r"\d{1,3}")
# Símbolos de género que puede devolver el OCR si se leen como texto.
MALE = re.compile(r"[♂]")
FEMALE = re.compile(r"[♀]")
