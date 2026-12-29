"""Correcciones del texto reconocido."""

from __future__ import annotations

import re
import unicodedata

# Confusiones típicas letra → dígito. Sólo se aplican a campos numéricos.
DIGIT_CONFUSIONS = str.maketrans({
    "O": "0", "o": "0", "D": "0", "Q": "0",
    "l": "1", "I": "1", "i": "1", "|": "1", "!": "1", "L": "1",
    "S": "5", "s": "5",
    "B": "8",
    "Z": "2", "z": "2",
    "G": "6", "b": "6",
    "g": "9", "q": "9",
})
DIGITS = "0123456789"


def fix_digits(text: str) -> str:
    """Corrige confusiones y deja sólo los dígitos: 'l7' → '17', '3O' → '30'."""
    return re.sub(r"\D", "", text.translate(DIGIT_CONFUSIONS))


def normalize_text(text: str) -> str:
    """Unicode normalizado, apóstrofo tipográfico unificado y espacios colapsados."""
    text = unicodedata.normalize("NFC", text).replace("’", "'").replace("`", "'")
    return re.sub(r"\s+", " ", text).strip()
