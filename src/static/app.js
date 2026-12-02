"use strict";

const form = document.getElementById("calculator-form");
const aInput = document.getElementById("a");
const bInput = document.getElementById("b");
const bField = document.getElementById("b-field");
const operatorSelect = document.getElementById("operator");
const resultBox = document.getElementById("result");

const UNARY_OPERATORS = new Set(["sqrt"]);

function isUnary() {
  return UNARY_OPERATORS.has(operatorSelect.value);
}

function syncOperands() {
  const unary = isUnary();
  bField.classList.toggle("hidden", unary);
  bInput.disabled = unary;
  bInput.required = !unary;
}

function showResult(text, state) {
  resultBox.className = "result";
  if (state) {
    resultBox.classList.add(state);
  }
  resultBox.textContent = text;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const payload = {
    a: aInput.value,
    operator: operatorSelect.value,
  };
  if (!isUnary()) {
    payload.b = bInput.value;
  }

  showResult("Считаю…", null);

  try {
    const response = await fetch("/calculate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();

    if (!response.ok) {
      showResult(`Ошибка: ${data.error}`, "error");
      return;
    }
    showResult(`Результат: ${data.result}`, "success");
  } catch (error) {
    showResult("Не удалось связаться с сервером", "error");
  }
});

operatorSelect.addEventListener("change", syncOperands);
syncOperands();
