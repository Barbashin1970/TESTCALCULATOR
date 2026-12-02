"""Интеграционные тесты Flask-приложения."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest

CASES_PATH = Path(__file__).resolve().parent / "data" / "number_syntax_cases.json"
NUMBER_CASES = json.loads(CASES_PATH.read_text(encoding="utf-8"))


def test_index_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.mimetype == "text/html"
    body = response.get_data(as_text=True)
    assert 'id="calculator-form"' in body
    assert "Калькулятор" in body
    # unary-операция доступна в выпадающем списке
    assert 'value="sqrt"' in body


@pytest.mark.parametrize(
    ("operator", "a", "b", "expected"),
    [
        ("add", "0.1", "0.2", "0.3"),
        ("subtract", "5", "8", "-3"),
        ("multiply", "2.5", "4", "10"),
        ("divide", "1", "4", "0.25"),
        ("power", "2", "10", "1024"),
        ("sqrt", "144", None, "12"),
        ("multiply", "2,5", "2", "5"),
    ],
)
def test_calculate_endpoint_ok(client, operator, a, b, expected):
    payload = {"operator": operator, "a": a}
    if b is not None:
        payload["b"] = b

    response = client.post("/calculate", json=payload)

    assert response.status_code == 200
    assert response.mimetype == "application/json"
    assert response.get_json() == {"operator": operator, "result": expected}


@pytest.mark.parametrize(
    ("payload", "expected_status", "fragment"),
    [
        ({"operator": "divide", "a": "1", "b": "0"}, 422, "ноль"),
        ({"operator": "power", "a": "0", "b": "-1"}, 422, "деление на ноль"),
        ({"operator": "sqrt", "a": "-4"}, 422, "Корень"),
        ({"operator": "add", "a": "abc", "b": "1"}, 422, "не является числом"),
        ({"operator": "add", "a": "1", "b": "1.2.3"}, 422, "не является числом"),
        ({"operator": "add", "a": True, "b": "1"}, 422, "Логическое"),
        ({"operator": "modulo", "a": "1", "b": "2"}, 400, "Неизвестная операция"),
        ({"operator": "ADD", "a": "1", "b": "2"}, 400, "Неизвестная операция"),
        ({"operator": "", "a": "1", "b": "2"}, 400, "Не указана операция"),
        ({"operator": 42, "a": "1", "b": "2"}, 400, "Не указана операция"),
        ({"operator": "add", "b": "2"}, 400, "Не указано число «a»"),
        ({"operator": "add", "a": "1"}, 400, "Не указано число «b»"),
        ({"operator": "add", "a": "1", "b": "1" * 65}, 400, "Слишком длинное"),
        ({"a": "1", "b": "2"}, 400, "Не указана операция"),
    ],
)
def test_calculate_endpoint_errors(client, payload, expected_status, fragment):
    response = client.post("/calculate", json=payload)

    assert response.status_code == expected_status
    data = response.get_json()
    assert set(data) == {"error", "status"}
    assert data["status"] == expected_status
    assert fragment in data["error"]


@pytest.mark.parametrize(
    "body",
    ["not a json", "[1, 2, 3]", '"строка"', ""],
)
def test_calculate_endpoint_rejects_bad_json(client, body):
    response = client.post("/calculate", data=body, content_type="application/json")

    assert response.status_code == 400
    assert "JSON" in response.get_json()["error"]


def test_calculate_endpoint_json_response_for_wrong_method(client):
    response = client.get("/calculate")

    assert response.status_code == 405
    assert response.mimetype == "application/json"
    assert response.get_json()["status"] == 405


def test_unknown_page_returns_html_404(client):
    response = client.get("/no-such-page")

    assert response.status_code == 404
    assert response.mimetype == "text/html"


def test_unexpected_error_returns_500_without_traceback(client, app, monkeypatch):
    app.config["PROPAGATE_EXCEPTIONS"] = False

    def boom(*args, **kwargs):
        raise RuntimeError("неожиданный сбой")

    monkeypatch.setattr("src.app.calculate", boom)

    response = client.post("/calculate", json={"operator": "add", "a": "1", "b": "2"})

    assert response.status_code == 500
    assert response.get_json() == {
        "error": "Внутренняя ошибка сервера",
        "status": 500,
    }
    assert "Traceback" not in response.get_data(as_text=True)
    assert "неожиданный сбой" not in response.get_data(as_text=True)


def test_static_assets_available(client):
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/number-syntax.js").status_code == 200


def test_favicon_available(client):
    response = client.get("/static/favicon.svg")

    assert response.status_code == 200
    assert "svg" in response.mimetype


def test_page_has_accessible_markup(client):
    body = client.get("/").get_data(as_text=True)

    assert '<meta name="color-scheme" content="light dark">' in body
    assert 'aria-live="polite"' in body
    assert 'role="alert"' in body
    assert 'id="a-error"' in body
    assert 'aria-describedby="a-error"' in body
    assert 'id="result-error"' in body
    assert 'name="viewport"' in body


def test_no_trailing_zeros_in_result(client):
    response = client.post(
        "/calculate", json={"operator": "divide", "a": "10", "b": "4"}
    )

    assert response.get_json()["result"] == "2.5"


@pytest.mark.parametrize(
    "case",
    [case for case in NUMBER_CASES if case["valid"]],
    ids=[repr(case["input"]) for case in NUMBER_CASES if case["valid"]],
)
def test_api_accepts_numbers_from_corpus(client, case):
    response = client.post(
        "/calculate", json={"operator": "add", "a": case["input"], "b": "0"}
    )

    assert response.status_code == 200
    assert Decimal(response.get_json()["result"]) == Decimal(case["canonical"])


@pytest.mark.parametrize(
    "case",
    [case for case in NUMBER_CASES if not case["valid"]],
    ids=[repr(case["input"]) for case in NUMBER_CASES if not case["valid"]],
)
def test_api_rejects_numbers_from_corpus(client, case):
    response = client.post(
        "/calculate", json={"operator": "add", "a": case["input"], "b": "0"}
    )

    assert response.status_code == 422
    assert response.get_json()["status"] == 422
