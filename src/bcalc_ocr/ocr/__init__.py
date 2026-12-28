"""Reconocimiento de texto (EasyOCR) y correcciones posteriores."""

from bcalc_ocr.ocr.postprocess import DIGITS, fix_digits, normalize_text
from bcalc_ocr.ocr.reader import OcrReader, OcrResult, resolve_gpu

__all__ = ["DIGITS", "OcrReader", "OcrResult", "fix_digits", "normalize_text", "resolve_gpu"]
