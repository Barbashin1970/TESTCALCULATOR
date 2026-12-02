"""Синтаксис чисел: одно правило для сервера и браузера.

Модуль отвечает только за разбор *записи* числа, а не за вычисления, и
намеренно не знает про Flask. Те же правила продублированы в
``src/static/number-syntax.js``; равенство поведения проверяется общим
корпусом ``tests/data/number_syntax_cases.json``.

Грамматика::

    number   := sign? mantissa exponent?
    mantissa := digit{1,3} (sep digit{3})+ | digit+
    fraction := ('.' | ',') digit*
    exponent := ('e'|'E') sign? digit{1,3}
    sep      := ' ' | U+00A0 | U+202F

Примеры допустимых записей: ``1 000 000``, ``2,5``, ``1e3``, ``1 000,5``,
``+1``, ``.5``, ``1.``. Пробел — только разделитель групп по три цифры,
поэтому ``1 2``, ``1\\n2`` и ``1_000`` отклоняются: ``Decimal`` молча
превратил бы их в другое число.
"""

from __future__ import annotations

import re

__all__ = [
    "GROUPING_SEPARATORS",
    "MAX_EXPONENT",
    "NUMBER_PATTERN",
    "NumberSyntaxError",
    "normalize_number",
    "validate_number",
]

#: Символы, допустимые только как разделители групп по три цифры.
GROUPING_SEPARATORS = (" ", "\u00a0", "\u202f")

#: Граница порядка: защита от «1e999999999» и подобных записей.
MAX_EXPONENT = 999

_SEP_CLASS = "".join(GROUPING_SEPARATORS)

#: Запись числа целиком (ASCII-цифры: как в JSON, так и в браузере).
NUMBER_PATTERN = re.compile(
    r"[+-]?"
    r"(?:"
    r"(?:[0-9]{1,3}(?:[" + _SEP_CLASS + r"][0-9]{3})+|[0-9]+)(?:[.,][0-9]*)?"
    r"|[.,][0-9]+"
    r")"
    r"(?:[eE][+-]?[0-9]{1,3})?"
)

_EXPONENT_TAIL = re.compile(r"[eE][+-]?[0-9]+$")
_SPECIAL_VALUES = frozenset({"nan", "snan", "inf", "infinity"})


class NumberSyntaxError(ValueError):
    """Запись числа не соответствует грамматике.

    :attr:`reason` — машинный код причины (``empty``, ``special``,
    ``underscore``, ``grouping``, ``exponent``, ``shape``); по нему же
    сверяется JS-реализация.
    """

    def __init__(self, message: str, reason: str) -> None:
        super().__init__(message)
        self.reason = reason


def _quoted(text: str) -> str:
    return f"«{text}»"


def _failure_reason(text: str) -> str:
    """Уточнить причину отказа, чтобы подсказка была полезной."""
    if "_" in text:
        return "underscore"
    if any(char.isspace() for char in text):
        return "grouping"
    tail = _EXPONENT_TAIL.search(text)
    if tail and len(tail.group(0)) > 4:
        return "exponent"
    return "shape"


def validate_number(value: str) -> None:
    """Проверить запись числа, ничего не возвращая.

    :raises NumberSyntaxError: запись недопустима; сообщение готово к показу
        пользователю.
    """
    text = value.strip()
    if not text:
        raise NumberSyntaxError("Пустая строка не является числом", "empty")

    if text.lstrip("+-").lower() in _SPECIAL_VALUES:
        raise NumberSyntaxError(
            "NaN и бесконечность не поддерживаются", "special"
        )

    if NUMBER_PATTERN.fullmatch(text):
        return

    reason = _failure_reason(text)
    detail = {
        "underscore": "подчёркивания не поддерживаются",
        "grouping": "пробел допустим только между группами по три цифры",
        "exponent": f"порядок ограничен ±{MAX_EXPONENT}",
        "shape": "",
    }[reason]
    message = f"{_quoted(text)} не является числом"
    if detail:
        message = f"{message}: {detail}"
    raise NumberSyntaxError(message, reason)


def normalize_number(value: str) -> str:
    """Привести запись к формату, понятному :class:`~decimal.Decimal`.

    Убирает разделители групп и заменяет запятую на точку: ``1 000,5`` →
    ``1000.5``. Перед нормализацией запись обязательно проверяется, поэтому
    удалять можно все разделители без риска склеить разные числа.

    :raises NumberSyntaxError: запись недопустима.
    """
    validate_number(value)

    text = value.strip()
    for separator in GROUPING_SEPARATORS:
        text = text.replace(separator, "")
    return text.replace(",", ".")
