"""Синтаксис чисел: единый корпус кейсов для Python и JavaScript.

Корпус ``tests/data/number_syntax_cases.json`` — исполняемая спецификация:
его читают и ``pytest``, и Node-тест ``tests/js/number_syntax.test.cjs``.
Сервер и браузер обязаны принимать и отклонять ровно одно и то же.
"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest

from src.calculator import InvalidOperationError, parse_number
from src.number_syntax import NumberSyntaxError, validate_number

CASES_PATH = Path(__file__).resolve().parent / "data" / "number_syntax_cases.json"
CASES = json.loads(CASES_PATH.read_text(encoding="utf-8"))
VALID_CASES = [case for case in CASES if case["valid"]]
INVALID_CASES = [case for case in CASES if not case["valid"]]

#: Фрагмент сообщения, по которому пользователь поймёт причину отказа.
FRAGMENTS = {
    "empty": "Пустая строка",
    "special": "не поддерживаются",
    "underscore": "подчёркивания",
    "grouping": "группами по три",
    "exponent": "порядок ограничен",
    "shape": "не является числом",
}


def _id(case: dict) -> str:
    return repr(case["input"])


def test_corpus_is_not_empty():
    assert VALID_CASES and INVALID_CASES


@pytest.mark.parametrize("case", VALID_CASES, ids=_id)
def test_valid_number_is_parsed(case):
    assert parse_number(case["input"]) == Decimal(case["canonical"])


@pytest.mark.parametrize("case", INVALID_CASES, ids=_id)
def test_invalid_number_is_explained(case):
    with pytest.raises(NumberSyntaxError) as excinfo:
        validate_number(case["input"])

    assert excinfo.value.reason == case["reason"]
    assert FRAGMENTS[case["reason"]] in str(excinfo.value)


@pytest.mark.parametrize("case", INVALID_CASES, ids=_id)
def test_invalid_number_fails_in_core(case):
    with pytest.raises(InvalidOperationError):
        parse_number(case["input"])


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        (None, "type"),
        (True, "type"),
        (False, "type"),
        ([], "type"),
        ({}, "type"),
    ],
)
def test_non_string_values(value, reason):
    with pytest.raises(InvalidOperationError):
        parse_number(value)

    assert reason == "type"  # тип проверяется до синтаксиса строки
