"use strict";

/* Логика формы калькулятора: состояния, валидация, доступность.
   Сетевой контракт остаётся единственным источником истины — сервер
   всё равно валидирует данные, клиент лишь экономит запросы.
   Синтаксис чисел берётся из общего с сервером модуля number-syntax.js. */

const form = document.getElementById("calculator-form");
const aInput = document.getElementById("a");
const bInput = document.getElementById("b");
const bField = document.getElementById("b-field");
const operatorSelect = document.getElementById("operator");
const submitButton = document.getElementById("submit");
const resultValue = document.getElementById("result");
const resultMessage = document.getElementById("result-message");
const resultError = document.getElementById("result-error");
const aError = document.getElementById("a-error");
const bError = document.getElementById("b-error");

const UNARY_OPERATORS = new Set(["sqrt"]);
const MAX_LENGTH = 64;
const IDLE_MESSAGE = "Введите числа и нажмите «Вычислить».";

// Модуль синтаксиса подключается отдельным <script> до этого файла.
// Если его нет (устаревший кэш страницы), проверку выполнит сервер.
const syntax = typeof NumberSyntax === "undefined" ? null : NumberSyntax;

let isSubmitting = false;

function isUnary() {
  return UNARY_OPERATORS.has(operatorSelect.value);
}

function setFieldError(input, errorNode, message) {
  errorNode.textContent = message;
  if (message) {
    input.setAttribute("aria-invalid", "true");
  } else {
    input.removeAttribute("aria-invalid");
  }
}

function validateField(input, errorNode) {
  const raw = input.value.trim();
  if (!raw) {
    setFieldError(input, errorNode, "Введите число.");
    return false;
  }
  if (raw.length > MAX_LENGTH) {
    setFieldError(input, errorNode, `Не длиннее ${MAX_LENGTH} символов.`);
    return false;
  }
  if (syntax) {
    const result = syntax.validate(raw);
    if (!result.ok) {
      // Текст подсказки совпадает с ответом API: причина одна и та же.
      setFieldError(input, errorNode, result.message);
      return false;
    }
  }
  setFieldError(input, errorNode, "");
  return true;
}

function validateForm() {
  const aValid = validateField(aInput, aError);
  const bValid = isUnary() || validateField(bInput, bError);
  return aValid && bValid;
}

function syncOperands() {
  const unary = isUnary();
  bField.hidden = unary;
  bInput.disabled = unary;
  bInput.required = !unary;
  if (unary) {
    setFieldError(bInput, bError, "");
  }
}

function setLoading(loading) {
  isSubmitting = loading;
  submitButton.disabled = loading;
  submitButton.setAttribute("aria-busy", String(loading));
  form.classList.toggle("form--loading", loading);
}

function playValueAnimation() {
  resultValue.classList.remove("is-updating");
  // Принудительный reflow перезапускает короткую анимацию появления.
  void resultValue.offsetWidth;
  resultValue.classList.add("is-updating");
}

function showValue(value) {
  resultValue.textContent = value;
  resultMessage.textContent = "";
  resultError.textContent = "";
  playValueAnimation();
}

function showMessage(text) {
  resultValue.textContent = "—";
  resultValue.classList.remove("is-updating");
  resultError.textContent = "";
  resultMessage.textContent = text;
}

function showError(text) {
  resultValue.textContent = "—";
  resultValue.classList.remove("is-updating");
  resultMessage.textContent = "";
  resultError.textContent = text;
}

async function submitForm() {
  if (isSubmitting) {
    return;
  }
  if (!validateForm()) {
    const firstInvalid = form.querySelector('[aria-invalid="true"]');
    if (firstInvalid) {
      firstInvalid.focus();
    }
    showMessage("Проверьте выделенные поля.");
    return;
  }

  setLoading(true);
  showMessage("Считаю…");

  const payload = { operator: operatorSelect.value, a: aInput.value.trim() };
  if (!isUnary()) {
    payload.b = bInput.value.trim();
  }

  try {
    const response = await fetch("/calculate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      showError(data.error || "Сервер вернул ошибку. Попробуйте ещё раз.");
      return;
    }
    showValue(data.result);
  } catch (error) {
    showError("Нет связи с сервером. Проверьте, что он запущен, и повторите.");
  } finally {
    setLoading(false);
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  submitForm();
});

for (const [input, errorNode] of [
  [aInput, aError],
  [bInput, bError],
]) {
  // Валидация по завершении ввода, а не на каждый символ.
  input.addEventListener("blur", () => {
    if (input.disabled) {
      return;
    }
    const hasContent = input.value.trim() !== "";
    const wasInvalid = input.getAttribute("aria-invalid") === "true";
    if (hasContent || wasInvalid) {
      validateField(input, errorNode);
    }
  });

  // Ошибка снимается сразу, как только ввод стал корректным.
  input.addEventListener("input", () => {
    if (input.getAttribute("aria-invalid") === "true") {
      validateField(input, errorNode);
    }
  });

  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !isUnary() && input === aInput) {
      event.preventDefault();
      bInput.focus();
    }
  });
}

operatorSelect.addEventListener("change", () => {
  syncOperands();
  if (!isUnary() && resultMessage.textContent === IDLE_MESSAGE) {
    showMessage("Введите число B и нажмите «Вычислить».");
  }
});

for (const chip of document.querySelectorAll(".chip")) {
  chip.addEventListener("click", () => {
    aInput.value = chip.dataset.a || "";
    bInput.value = chip.dataset.b || "";
    operatorSelect.value = chip.dataset.operator;
    syncOperands();
    setFieldError(aInput, aError, "");
    setFieldError(bInput, bError, "");
    submitForm();
  });
}

syncOperands();
