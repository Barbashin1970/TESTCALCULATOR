"""Статическая проверка JavaScript: синтаксис файлов без запуска браузера.

Полноценный браузерный сценарий не подключён осознанно: правила чисел
проверяются общим корпусом (см. ``tests/test_number_syntax_js.py``), а здесь
ловится то, что не видит ни один Python-тест, — синтаксические ошибки в
скриптах интерфейса.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

NODE = shutil.which("node")
STATIC = Path(__file__).resolve().parent.parent / "src" / "static"
SCRIPTS = ("app.js", "number-syntax.js")

pytestmark = pytest.mark.skipif(NODE is None, reason="node недоступен")


@pytest.mark.parametrize("script", SCRIPTS)
def test_script_has_valid_syntax(script):
    path = STATIC / script
    assert path.is_file(), f"нет файла {path}"

    result = subprocess.run(
        [NODE, "--check", str(path)],
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
