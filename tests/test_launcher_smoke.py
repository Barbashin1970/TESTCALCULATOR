"""Smoke-тест: ``start.command`` действительно поднимает сервер.

Проверяем не содержимое скрипта, а результат: процесс запускается, находит
порт, отдаёт ``GET /`` и корректно завершается по сигналу.
"""

from __future__ import annotations

import os
import shutil
import signal
import socket
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
LAUNCHER = ROOT / "start.command"

pytestmark = [
    pytest.mark.smoke,
    pytest.mark.skipif(os.name != "posix", reason="лаунчер только для POSIX"),
    pytest.mark.skipif(shutil.which("bash") is None, reason="нужен bash"),
    pytest.mark.skipif(shutil.which("curl") is None, reason="лаунчер ждёт готовности через curl"),
]

READY_TIMEOUT = 30.0


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_ready(url: str, timeout: float = READY_TIMEOUT) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return True
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
            time.sleep(0.25)
    return False


def test_launcher_starts_server():
    port = _free_port()
    url = f"http://127.0.0.1:{port}/"
    env = {**os.environ, "NO_BROWSER": "1", "PORT": str(port)}

    process = subprocess.Popen(
        [str(LAUNCHER)],
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )

    try:
        assert _wait_ready(url), f"сервер не ответил на {url} за {READY_TIMEOUT} с"

        with urllib.request.urlopen(url, timeout=5) as response:
            body = response.read().decode("utf-8")

        assert "Калькулятор" in body
        assert 'id="calculator-form"' in body
    finally:
        os.killpg(os.getpgid(process.pid), signal.SIGTERM)
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:  # pragma: no cover - защита от зависания
            os.killpg(os.getpgid(process.pid), signal.SIGKILL)
            process.wait(timeout=10)
