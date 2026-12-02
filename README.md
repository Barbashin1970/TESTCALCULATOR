# TESTCALCULATOR

Калькулятор на Python + Flask с точной десятичной арифметикой и полным набором
тестов на `pytest`.

## Возможности

- Операции: `add` (+), `subtract` (−), `multiply` (×), `divide` (÷),
  `power` (^), `sqrt` (√).
- Вычисления в `decimal.Decimal` (28 значащих цифр), поэтому
  `0.1 + 0.2 = 0.3`, а не `0.30000000000000004`.
- Веб-интерфейс и JSON-API.
- Понятные ошибки: деление на ноль и корень из отрицательного числа
  возвращаются с кодом `422`, некорректный запрос — `400`.
- Ввод принимает `1e3`, `1 000 000`, `2,5` (запятая как разделитель).

## Структура

```
src/
├── calculator.py     # чистое ядро: вычисления и валидация, без Flask
├── app.py            # create_app(), роуты, формат ошибок
├── templates/index.html
└── static/           # style.css, app.js
tests/
├── conftest.py       # фикстуры app / client
├── test_calculator.py# юнит-тесты ядра
└── test_app.py       # интеграционные тесты HTTP-API
```

## Установка

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Запуск

```bash
flask --app src.app run --debug
# альтернатива
python -m src.app
```

Приложение будет доступно на <http://127.0.0.1:5000/>.

## API

`POST /calculate`, тело — JSON:

```json
{"operator": "add", "a": "0.1", "b": "0.2"}
```

Ответ `200`:

```json
{"operator": "add", "result": "0.3"}
```

Ошибка `422` (деление на ноль, некорректное число):

```json
{"error": "Деление на ноль невозможно", "status": 422}
```

Ошибка `400` (битый JSON, неизвестная операция, нет обязательного поля):

```json
{"error": "Неизвестная операция: «modulo»", "status": 400}
```

Для `sqrt` поле `b` не требуется:

```bash
curl -s -X POST http://127.0.0.1:5000/calculate \
  -H 'Content-Type: application/json' \
  -d '{"operator": "sqrt", "a": "144"}'
```

## Тесты

```bash
pytest -v
pytest --cov=src --cov-report=term-missing
```

## Ограничения

- Веб-интерфейс работает через `fetch`, то есть требует включённого
  JavaScript; сам API от JS не зависит.
- Нет истории вычислений, памяти и скобочных выражений — только одна
  операция за запрос.
- Нет аутентификации и БД: приложение рассчитано на локальный запуск.
