import pytest

from bcalc_ocr.ocr.postprocess import fix_digits, normalize_text
from bcalc_ocr.parsing.validator import NameMatcher, normalize_name, parse_iv


@pytest.mark.parametrize("raw,expected", [("31", "31"), ("3l", "31"), ("O", "0"), ("l7", "17"), (" 2 5 ", "25"),
                                          ("S", "5"), ("B", "8"), ("--", "")])
def test_fix_digits(raw, expected):
    assert fix_digits(raw) == expected


def test_normalize_text():
    assert normalize_text("  Farfetch’d \n ") == "Farfetch'd"


@pytest.mark.parametrize("raw,conf,value,status", [
    ("31", 0.9, 31, "ok"),
    ("3l", 0.9, 31, "ok"),
    ("0", 0.4, 0, "low_confidence"),
    ("45", 0.9, None, "invalid"),
    ("", 0.0, None, "unknown"),
    ("x", 0.9, None, "unknown"),
])
def test_parse_iv(raw, conf, value, status):
    fv = parse_iv(raw, conf)
    assert (fv.value, fv.status) == (value, status)


def test_normalize_name():
    assert normalize_name("Huraña") == "hurana"
    assert normalize_name("Nidoran♀") != normalize_name("Nidoran♂")
    assert normalize_name("Mr. Mime") == "mrmime"


def test_name_matcher():
    m = NameMatcher([(1, "Placaje", "es"), (1, "Tackle", "en"), (2, "Terremoto", "es")])
    assert m.match("placaje").key == 1
    assert m.match("Terrem0to").key == 2
    assert m.match("Terrem0to").score < 100
    assert m.match("xyzzy") is None
    assert m.match("") is None
