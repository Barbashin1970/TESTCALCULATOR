"""Чистое ядро калькулятора.

Модуль ничего не знает о Flask: его можно использовать из веб-слоя, CLI или
тестов. Все вычисления выполняются в :class:`decimal.Decimal`, поэтому
десятичные дроби не накапливают ошибку округления (``0.1 + 0.2 == 0.3``).
"""

from __future__ import annotations

import decimal
from decimal import Decimal, localcontext

from .number_syntax import NumberSyntaxError, normalize_number

__all__ = [
    "SUPPORTED_OPERATORS",
    "BINARY_OPERATORS",
    "PRECISION",
    "CalculatorError",
    "InvalidOperationError",
    "DivisionByZeroError",
    "parse_number",
    "format_result",
    "add",
    "subtract",
    "multiply",
    "divide",
    "power",
    "sqrt",
    "calculate",
]

#: Точность вычислений (значащих цифр).
PRECISION = 28

#: Операции, доступные через :func:`calculate` и HTTP-API.
SUPPORTED_OPERATORS = ("add", "subtract", "multiply", "divide", "power", "sqrt")

#: Операции, которым нужны два числа.
BINARY_OPERATORS = ("add", "subtract", "multiply", "divide", "power")

_MISSING = object()


class CalculatorError(Exception):
    """Базовое исключение калькулятора."""


class InvalidOperationError(CalculatorError):
    """Операция неизвестна либо аргументы некорректны."""


class DivisionByZeroError(CalculatorError):
    """Деление на ноль (в том числе ноль в отрицательной степени)."""


def parse_number(value: object) -> Decimal:
    """Привести значение к :class:`~decimal.Decimal`.

    Принимает ``int``, ``float``, ``Decimal`` и строку. Запись числа в строке
    разбирается по единой грамматике (:mod:`src.number_syntax`): пробел и
    неразрывный пробел — только разделители групп по три цифры, запятая —
    десятичный разделитель, порядок ограничен ±999. Поэтому «2,5»,
    «1 000,5» и «1e3» корректны, а «1 2», «1_000» и «1e1000» — нет.

    :raises InvalidOperationError: значение не является конечным числом.
    """
    if isinstance(value, bool):
        raise InvalidOperationError("Логическое значение не является числом")
    if isinstance(value, Decimal):
        number = value
    elif isinstance(value, int):
        number = Decimal(value)
    elif isinstance(value, float):
        number = Decimal(repr(value))
    elif isinstance(value, str):
        try:
            number = Decimal(normalize_number(value))
        except NumberSyntaxError as exc:
            raise InvalidOperationError(str(exc)) from exc
    else:
        raise InvalidOperationError(
            f"Ожидалось число, получено {type(value).__name__}"
        )

    if number.is_nan() or number.is_infinite():
        raise InvalidOperationError("NaN и бесконечность не поддерживаются")
    return number


def format_result(value: Decimal) -> str:
    """Отформатировать результат для показа пользователю.

    Убирает незначащие нули (``5.000000`` → ``5``) и не переходит в
    экспоненциальную запись для «обычных» чисел.
    """
    if value.is_zero():
        return "0"

    with localcontext() as ctx:
        ctx.prec = PRECISION
        normalized = value.normalize()

    exponent = normalized.as_tuple().exponent
    if isinstance(exponent, int) and -20 <= exponent <= 20:
        return format(normalized, "f")
    return str(normalized)


def _power(base: Decimal, exponent: Decimal) -> Decimal:
    """Возвести ``base`` в степень ``exponent`` с проверкой домена."""
    if base.is_zero():
        # ``Decimal`` считает 0 ** 0 неопределённым, поэтому фиксируем
        # общепринятое соглашение: 0 ** 0 == 1, 0 ** x == 0 при x > 0.
        if exponent < 0:
            raise DivisionByZeroError(
                "Ноль нельзя возводить в отрицательную степень: деление на ноль"
            )
        if exponent.is_zero():
            return Decimal(1)
        return Decimal(0)

    if exponent == exponent.to_integral_value():
        return base**exponent
    if base < 0:
        raise InvalidOperationError(
            "Дробная степень отрицательного числа не определена"
        )
    return (base.ln() * exponent).exp()


def _dispatch(operator: str, left: object, right: object = _MISSING) -> Decimal:
    """Единая точка выполнения операций с нормализацией ошибок."""
    if operator not in SUPPORTED_OPERATORS:
        raise InvalidOperationError(f"Неизвестная операция: «{operator}»")
    if operator in BINARY_OPERATORS and right is _MISSING:
        raise InvalidOperationError(f"Для операции «{operator}» нужны два числа")

    with localcontext() as ctx:
        ctx.prec = PRECISION
        first = parse_number(left)
        try:
            if operator == "sqrt":
                if first < 0:
                    raise InvalidOperationError(
                        "Корень из отрицательного числа не определён"
                    )
                return first.sqrt()

            second = parse_number(right)
            if operator == "add":
                return first + second
            if operator == "subtract":
                return first - second
            if operator == "multiply":
                return first * second
            if operator == "divide":
                if second.is_zero():
                    raise DivisionByZeroError("Деление на ноль невозможно")
                return first / second
            return _power(first, second)
        except CalculatorError:
            raise
        except decimal.DivisionByZero as exc:
            raise DivisionByZeroError("Деление на ноль невозможно") from exc
        except decimal.DecimalException as exc:
            raise InvalidOperationError(f"Операция невозможна: {exc}") from exc


def add(a: object, b: object) -> Decimal:
    """Сложить два числа."""
    return _dispatch("add", a, b)


def subtract(a: object, b: object) -> Decimal:
    """Вычесть ``b`` из ``a``."""
    return _dispatch("subtract", a, b)


def multiply(a: object, b: object) -> Decimal:
    """Умножить два числа."""
    return _dispatch("multiply", a, b)


def divide(a: object, b: object) -> Decimal:
    """Разделить ``a`` на ``b``.

    :raises DivisionByZeroError: если ``b`` равно нулю.
    """
    return _dispatch("divide", a, b)


def power(base: object, exponent: object) -> Decimal:
    """Возвести ``base`` в степень ``exponent``."""
    return _dispatch("power", base, exponent)


def sqrt(number: object) -> Decimal:
    """Вычислить квадратный корень.

    :raises InvalidOperationError: для отрицательного аргумента.
    """
    return _dispatch("sqrt", number)


def calculate(operator: str, a: object, b: object = _MISSING) -> Decimal:
    """Выполнить операцию по её имени.

    Удобная точка входа для веб-слоя: ``calculate("add", "2", "3")``.
    """
    return _dispatch(operator, a, b)
