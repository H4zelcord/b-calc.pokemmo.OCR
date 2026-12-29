"""Validación de valores leídos y búsqueda aproximada de nombres del juego.

Los campos que no se pueden validar se devuelven como desconocidos (value None) para que
el usuario los corrija a mano; nunca se inventa un valor.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Generic, TypeVar

from rapidfuzz import fuzz, process

from bcalc_ocr.ocr.postprocess import fix_digits
from bcalc_ocr.parsing.regex_patterns import INTEGER

IV_MIN, IV_MAX = 0, 31
STATS = ("hp", "attack", "defense", "sp_attack", "sp_defense", "speed")
# Puntuación mínima (0-100) para aceptar un nombre aproximado.
DEFAULT_MIN_SCORE = 80.0

T = TypeVar("T")


@dataclass(frozen=True)
class FieldValue(Generic[T]):
    value: T | None
    raw: str
    confidence: float
    status: str  # "ok", "low_confidence", "invalid" o "unknown" (ver data/schema.json)


def status_for(confidence: float, min_confidence: float) -> str:
    return "ok" if confidence >= min_confidence else "low_confidence"


def parse_iv(raw: str, confidence: float, min_confidence: float = 0.6) -> FieldValue[int]:
    digits = fix_digits(raw)
    m = INTEGER.fullmatch(digits)
    if not m:
        return FieldValue(None, raw, confidence, "unknown")
    v = int(m.group())
    if not IV_MIN <= v <= IV_MAX:
        return FieldValue(None, raw, confidence, "invalid")
    return FieldValue(v, raw, confidence, status_for(confidence, min_confidence))


def normalize_name(s: str) -> str:
    """Clave de comparación: sin acentos, minúsculas y sin separadores. ♀/♂ se conservan como f/m."""
    s = unicodedata.normalize("NFKD", s.replace("♀", " f").replace("♂", " m"))
    return re.sub(r"[^a-z0-9]", "", s.encode("ascii", "ignore").decode().lower())


@dataclass(frozen=True)
class NameMatch(Generic[T]):
    key: T
    name: str
    language: str
    score: float


class NameMatcher(Generic[T]):
    """Busca el nombre más parecido entre todos los idiomas conocidos."""

    def __init__(self, entries: Iterable[tuple[T, str, str]]) -> None:
        self._keys: list[str] = []
        self._meta: list[tuple[T, str, str]] = []
        seen = set()
        for key, name, lang in entries:
            norm = normalize_name(name)
            if not norm or (key, norm) in seen:
                continue
            seen.add((key, norm))
            self._keys.append(norm)
            self._meta.append((key, name, lang))
        self._exact: dict[str, int] = {}
        for i, k in enumerate(self._keys):
            self._exact.setdefault(k, i)

    def __len__(self) -> int:
        return len(self._keys)

    def match(self, text: str, min_score: float = DEFAULT_MIN_SCORE) -> NameMatch[T] | None:
        q = normalize_name(text)
        if not q:
            return None
        idx = self._exact.get(q)
        if idx is not None:
            key, name, lang = self._meta[idx]
            return NameMatch(key, name, lang, 100.0)
        best = process.extractOne(q, self._keys, scorer=fuzz.ratio, score_cutoff=min_score)
        if best is None:
            return None
        _, score, idx = best
        key, name, lang = self._meta[idx]
        return NameMatch(key, name, lang, float(score))
