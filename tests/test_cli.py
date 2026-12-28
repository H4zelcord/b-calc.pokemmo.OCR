import json

import numpy as np

from bcalc_ocr import main as cli
from bcalc_ocr.capture.base import Availability, CaptureBackend


class FakeBackend(CaptureBackend):
    name = "fake"
    description = "falso"

    @classmethod
    def availability(cls):
        return Availability(True)

    def grab(self, monitor=0):
        return np.full((30, 40, 3), 128, np.uint8)


def test_config_command(capsys, tmp_path):
    assert cli.main(["--config", str(tmp_path / "c.json"), "config"]) == 0
    out = capsys.readouterr().out
    assert json.loads(out[out.index("{"):])["min_confidence"] == 0.6


def test_capture_command(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr("bcalc_ocr.capture.get_backend", lambda name=None: FakeBackend())
    out = tmp_path / "s.png"
    assert cli.main(["--config", str(tmp_path / "c.json"), "capture", "--out", str(out)]) == 0
    assert out.exists() and "40x30" in capsys.readouterr().out


def test_locate_uncalibrated(png_file, tmp_path, capsys):
    assert cli.main(["--config", str(tmp_path / "c.json"), "locate", str(png_file)]) == 2
    assert "sin calibrar" in capsys.readouterr().out


def test_diagnose_command(monkeypatch, tmp_path, capsys):
    import bcalc_ocr.capture.diagnose as diag

    monkeypatch.setattr(diag, "candidate_backends", lambda: [FakeBackend])
    monkeypatch.setattr(diag, "ALL_BACKENDS", {"fake": FakeBackend})
    out = tmp_path / "d"
    assert cli.main(["--config", str(tmp_path / "c.json"), "diagnose", "--out", str(out)]) == 0
    text = (out / "diagnose-report.txt").read_text(encoding="utf-8")
    assert "fake (previsto): OK 40x30" in text and "Backend recomendado: fake" in text
