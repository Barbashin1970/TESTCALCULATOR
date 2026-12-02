"use strict";

/* Parity-тест: JS-валидатор должен принимать и отклонять ровно те же строки,
   что и серверный Python-валидатор (общий корпус в tests/data). */

const fs = require("node:fs");
const path = require("node:path");

const { validate } = require("../../src/static/number-syntax.js");

const corpusPath = path.join(__dirname, "..", "data", "number_syntax_cases.json");
const cases = JSON.parse(fs.readFileSync(corpusPath, "utf8"));

let failed = 0;
let checked = 0;

for (const item of cases) {
  checked += 1;
  const label = JSON.stringify(item.input);
  const result = validate(item.input);

  if (item.valid) {
    if (!result.ok) {
      console.error(`FAIL ${label}: ожидалось валидное значение, получено «${result.reason}»`);
      failed += 1;
      continue;
    }
    if (Number.isFinite(Number(item.canonical))) {
      if (Number(result.value) !== Number(item.canonical)) {
        console.error(`FAIL ${label}: «${result.value}» != «${item.canonical}»`);
        failed += 1;
      }
    }
  } else if (result.ok) {
    console.error(`FAIL ${label}: ожидался отказ, значение принято`);
    failed += 1;
  } else if (result.reason !== item.reason) {
    console.error(`FAIL ${label}: причина «${result.reason}» вместо «${item.reason}»`);
    failed += 1;
  }
}

if (failed === 0) {
  console.log(`OK: ${checked} кейсов синтаксиса чисел совпали с сервером`);
}

process.exit(failed === 0 ? 0 : 1);
