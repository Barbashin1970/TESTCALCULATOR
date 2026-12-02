"""Сквозная проверка: Node-валидатор совпадает с Python по общему корпусу."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

NODE = shutil.which("node")
ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tests" / "js" / "number_syntax.test.cjs"

pytestmark = pytest.mark.skipif(NODE is None, reason="node недоступен")


def test_js_validator_matches_corpus():
    result = subprocess.run(
        [NODE, str(SCRIPT)],
        capture_output=True,
        text=True,
        timeout=120,
    )

    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    assert "кейсов синтаксиса чисел совпали" in result.stdout
