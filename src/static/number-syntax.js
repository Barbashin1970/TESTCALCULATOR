"use strict";

/* Синтаксис чисел для браузера — зеркало src/number_syntax.py.
   Файл подключается до app.js и доступен как window.NumberSyntax;
   в Node тот же модуль импортируется через require() и сверяется
   с Python по общему корпусу tests/data/number_syntax_cases.json. */

(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  } else {
    root.NumberSyntax = api;
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  const GROUPING_SEPARATORS = [" ", "\u00a0", "\u202f"];
  const SEP_CLASS = GROUPING_SEPARATORS.join("");
  const MAX_EXPONENT = 999;
  const SPECIAL_VALUES = new Set(["nan", "snan", "inf", "infinity"]);

  const NUMBER_PATTERN = new RegExp(
    "^[+-]?" +
      "(?:" +
      "(?:[0-9]{1,3}(?:[" +
      SEP_CLASS +
      "][0-9]{3})+|[0-9]+)(?:[.,][0-9]*)?" +
      "|[.,][0-9]+" +
      ")" +
      "(?:[eE][+-]?[0-9]{1,3})?$"
  );

  const EXPONENT_TAIL = /[eE][+-]?[0-9]+$/;

  function failureReason(text) {
    if (text.includes("_")) {
      return "underscore";
    }
    if (/\s/.test(text)) {
      return "grouping";
    }
    const tail = EXPONENT_TAIL.exec(text);
    if (tail && tail[0].length > 4) {
      return "exponent";
    }
    return "shape";
  }

  function messageFor(text, reason) {
    if (reason === "empty") {
      return "Пустая строка не является числом";
    }
    if (reason === "special") {
      return "NaN и бесконечность не поддерживаются";
    }
    const detail = {
      underscore: "подчёркивания не поддерживаются",
      grouping: "пробел допустим только между группами по три цифры",
      exponent: "порядок ограничен ±" + MAX_EXPONENT,
      shape: "",
    }[reason];
    const base = "«" + text + "» не является числом";
    return detail ? base + ": " + detail : base;
  }

  function normalize(raw) {
    const text = raw.trim();
    let result = text;
    for (const separator of GROUPING_SEPARATORS) {
      result = result.split(separator).join("");
    }
    return result.replace(",", ".");
  }

  /**
   * Проверить запись числа.
   * @param {string} raw
   * @returns {{ok: true, value: string} | {ok: false, reason: string, message: string}}
   */
  function validate(raw) {
    const text = raw.trim();

    if (text === "") {
      return { ok: false, reason: "empty", message: messageFor(text, "empty") };
    }

    if (SPECIAL_VALUES.has(text.replace(/^[+-]/, "").toLowerCase())) {
      return {
        ok: false,
        reason: "special",
        message: messageFor(text, "special"),
      };
    }

    if (!NUMBER_PATTERN.test(text)) {
      const reason = failureReason(text);
      return { ok: false, reason: reason, message: messageFor(text, reason) };
    }

    return { ok: true, value: normalize(text) };
  }

  return { GROUPING_SEPARATORS, MAX_EXPONENT, normalize, validate };
});
