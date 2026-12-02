"""HTTP-слой калькулятора на Flask.

Запуск приложения::

    flask --app src.app run --debug

Эндпоинты:

* ``GET /`` — веб-интерфейс;
* ``POST /calculate`` — JSON-API: ``{"a": "0.1", "b": "0.2", "operator": "add"}``
  → ``{"operator": "add", "result": "0.3"}``.
"""

from __future__ import annotations

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from .calculator import (
    BINARY_OPERATORS,
    SUPPORTED_OPERATORS,
    DivisionByZeroError,
    InvalidOperationError,
    calculate,
    format_result,
)

#: Максимальная длина строкового аргумента (защита от «мусорного» ввода).
MAX_INPUT_LENGTH = 64

API_PATH = "/calculate"


def _error(message: str, status: int):
    """Единый формат JSON-ошибки."""
    return jsonify(error=message, status=status), status


def create_app(config: dict | None = None) -> Flask:
    """Создать Flask-приложение (фабрика для тестов и ``flask run``)."""
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config["MAX_INPUT_LENGTH"] = MAX_INPUT_LENGTH
    if config:
        app.config.update(config)

    @app.get("/")
    def index():
        return render_template(
            "index.html",
            operators=SUPPORTED_OPERATORS,
            binary_operators=BINARY_OPERATORS,
        )

    @app.post(API_PATH)
    def calculate_view():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return _error("Ожидается JSON-объект с полями a, b, operator", 400)

        operator = payload.get("operator")
        if not isinstance(operator, str) or not operator:
            return _error("Не указана операция", 400)
        if operator not in SUPPORTED_OPERATORS:
            return _error(f"Неизвестная операция: «{operator}»", 400)

        if "a" not in payload:
            return _error("Не указано число «a»", 400)
        operand_a = payload["a"]

        operand_b = payload.get("b")
        if operator in BINARY_OPERATORS and operand_b is None:
            return _error("Не указано число «b»", 400)

        limit = app.config["MAX_INPUT_LENGTH"]
        for name, value in (("a", operand_a), ("b", operand_b)):
            if isinstance(value, str) and len(value) > limit:
                return _error(
                    f"Слишком длинное значение «{name}»: максимум {limit} символов",
                    400,
                )

        try:
            result = calculate(operator, operand_a, operand_b)
        except DivisionByZeroError as exc:
            return _error(str(exc), 422)
        except InvalidOperationError as exc:
            return _error(str(exc), 422)

        return jsonify(operator=operator, result=format_result(result))

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        if request.path == API_PATH:
            return _error(exc.description or exc.name, exc.code or 500)
        return exc.get_response()

    @app.errorhandler(Exception)
    def handle_unexpected_error(exc: Exception):  # pragma: no cover - защитная сетка
        app.logger.exception("Необработанная ошибка: %s", exc)
        message = "Внутренняя ошибка сервера"
        if request.path == API_PATH:
            return _error(message, 500)
        return message, 500

    return app


if __name__ == "__main__":  # pragma: no cover
    create_app().run(debug=True)
