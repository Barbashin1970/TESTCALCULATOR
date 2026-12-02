"""Общие фикстуры для тестов."""

from __future__ import annotations

import pytest

from src.app import create_app


@pytest.fixture()
def app():
    """Flask-приложение в режиме тестирования."""
    return create_app({"TESTING": True})


@pytest.fixture()
def client(app):
    """Тестовый HTTP-клиент Flask."""
    return app.test_client()
