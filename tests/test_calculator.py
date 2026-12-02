"""Юнит-тесты ядра калькулятора (без Flask)."""

from decimal import Decimal, localcontext

import pytest

from src.calculator import (
    CalculatorError,
    DivisionByZeroError,
    InvalidOperationError,
    add,
    calculate,
    divide,
    format_result,
    multiply,
    parse_number,
    power,
    sqrt,
    subtract,
)


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("2", "3", "5"),
        ("0.1", "0.2", "0.3"),
        ("-5", "5", "0"),
        ("1e20", "1e20", "2E+20"),
        (7, 8, "15"),
        (0.5, 0.25, "0.75"),
        ("-0.001", "0", "-0.001"),
    ],
)
def test_add(a, b, expected):
    assert add(a, b) == Decimal(expected)


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("2", "5", "-3"),
        ("0.3", "0.1", "0.2"),
        ("-2", "-3", "1"),
        ("1e-5", "1e-5", "0"),
    ],
)
def test_subtract(a, b, expected):
    assert subtract(a, b) == Decimal(expected)


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("2.5", "4", "10"),
        ("-3", "-3", "9"),
        ("0.1", "3", "0.3"),
        ("1e-10", "1e10", "1"),
        ("0", "12345.678", "0"),
    ],
)
def test_multiply(a, b, expected):
    assert multiply(a, b) == Decimal(expected)


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("1", "4", "0.25"),
        ("10", "2", "5"),
        ("-9", "3", "-3"),
        ("1", "8", "0.125"),
    ],
)
def test_divide(a, b, expected):
    assert divide(a, b) == Decimal(expected)


def test_divide_keeps_precision():
    result = divide("1", "3")
    assert format_result(result) == "0." + "3" * 28


@pytest.mark.parametrize("zero", ["0", "0.0", "-0", Decimal("0"), 0])
def test_divide_by_zero(zero):
    with pytest.raises(DivisionByZeroError):
        divide("5", zero)


@pytest.mark.parametrize(
    ("base", "exponent", "expected"),
    [
        ("2", "10", "1024"),
        ("2", "0", "1"),
        ("2", "-1", "0.5"),
        ("-8", "2", "64"),
        ("-8", "3", "-512"),
        ("0", "0", "1"),
        ("0", "0.5", "0"),
        ("0", "3", "0"),
        ("9", "0.5", "3"),
        ("4", "0.5", "2"),
    ],
)
def test_power(base, exponent, expected):
    assert power(base, exponent) == Decimal(expected)


@pytest.mark.parametrize(
    ("base", "exponent"),
    [
        ("-8", "0.5"),
        ("-1", "0.5"),
    ],
)
def test_power_fractional_negative_base(base, exponent):
    with pytest.raises(InvalidOperationError):
        power(base, exponent)


def test_power_zero_negative_exponent():
    with pytest.raises(DivisionByZeroError):
        power("0", "-2")


def test_precision_limited_to_28_significant_digits():
    # Внутри одной операции точность — 28 значащих цифр; 29-я округляется.
    assert add("12345678901234567890123456789.5", "0") == Decimal(
        "1.234567890123456789012345679E+28"
    )


def test_power_fractional_is_accurate():
    # Эталон считаем с запасом точности (50 цифр) и сравниваем с результатом
    # при рабочей точности 28 цифр — так проверяется и сам расчёт через
    # ln/exp, а не только равенство самому себе.
    with localcontext() as ctx:
        ctx.prec = 50
        expected = (Decimal(2).ln() * Decimal("0.3")).exp()

    assert abs(power("2", "0.3") - expected) < Decimal("1e-26")


@pytest.mark.parametrize(
    ("number", "expected"),
    [
        ("16", "4"),
        ("0", "0"),
        ("0.25", "0.5"),
        ("1e4", "100"),
    ],
)
def test_sqrt(number, expected):
    assert sqrt(number) == Decimal(expected)


def test_sqrt_irrational():
    assert format_result(sqrt("2")).startswith("1.414213562373095048801688724")


def test_sqrt_negative():
    with pytest.raises(InvalidOperationError):
        sqrt("-4")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (" 2 ", "2"),
        ("2,5", "2.5"),
        ("1e3", "1000"),
        ("1 000 000", "1000000"),
        ("1 000,5", "1000.5"),

        (7, "7"),
        (-2.5, "-2.5"),
        (Decimal("1.25"), "1.25"),
    ],
)
def test_parse_number_accepts(value, expected):
    assert parse_number(value) == Decimal(expected)


@pytest.mark.parametrize(
    "value",
    [
        "",
        "   ",
        "abc",
        "NaN",
        "Infinity",
        "-inf",
        None,
        True,
        False,
        [],
        {},
        "1.2.3",
        "1_000",
        "1 2",
        "1\n2",
        "1,000.5",
        "1e1000",
        Decimal("NaN"),
        Decimal("Infinity"),
        float("inf"),
        float("nan"),
    ],
)
def test_parse_number_rejects(value):
    with pytest.raises(InvalidOperationError):
        parse_number(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Decimal("5.000000"), "5"),
        (Decimal("0E-10"), "0"),
        (Decimal("-0.000"), "0"),
        (Decimal("1E+3"), "1000"),
        (Decimal("1.500"), "1.5"),
        (Decimal("-2.50"), "-2.5"),
        (Decimal("1E+30"), "1E+30"),
        (Decimal("1E-30"), "1E-30"),
    ],
)
def test_format_result(value, expected):
    assert format_result(value) == expected


def test_calculate_dispatch():
    assert calculate("add", "1", "2") == Decimal("3")
    assert calculate("sqrt", "9") == Decimal("3")
    assert calculate("divide", "7", "2") == Decimal("3.5")


@pytest.mark.parametrize("operator", ["modulo", "", "ADD", None])
def test_calculate_unknown_operator(operator):
    with pytest.raises(InvalidOperationError):
        calculate(operator, "1", "2")


def test_calculate_missing_operand():
    with pytest.raises(InvalidOperationError):
        calculate("add", "1")


def test_error_hierarchy():
    assert issubclass(DivisionByZeroError, CalculatorError)
    assert issubclass(InvalidOperationError, CalculatorError)
