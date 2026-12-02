"""Проверки запускателя start.command (только POSIX/macOS)."""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

LAUNCHER = Path(__file__).resolve().parent.parent / "start.command"

pytestmark = pytest.mark.skipif(os.name != "posix", reason="macOS/Linux launcher")


@pytest.fixture(scope="module")
def launcher_text() -> str:
    return LAUNCHER.read_text(encoding="utf-8")


def test_launcher_exists():
    assert LAUNCHER.is_file()


def test_launcher_is_executable():
    mode = LAUNCHER.stat().st_mode
    assert mode & stat.S_IXUSR, "start.command должен быть исполняемым (chmod +x)"


def test_launcher_has_shebang(launcher_text):
    assert launcher_text.startswith("#!/bin/bash")


def test_launcher_starts_flask_app(launcher_text):
    assert "--app src.app" in launcher_text
    assert "python3 -m venv" in launcher_text
    assert "requirements.txt" in launcher_text


def test_launcher_syncs_dependencies_by_hash(launcher_text):
    # Зависимости переустанавливаются по хэшу requirements.txt, а не на
    # каждом запуске и не только при первом создании окружения.
    assert "sha256" in launcher_text
    assert ".requirements.stamp" in launcher_text
    assert 'import flask' in launcher_text
    assert "-r requirements.txt" in launcher_text


def test_launcher_opens_browser_with_opt_out(launcher_text):
    assert 'open "$URL"' in launcher_text
    assert "NO_BROWSER" in launcher_text
