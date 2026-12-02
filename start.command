#!/bin/bash
# TESTCALCULATOR — запуск одним кликом (macOS).
# Двойной клик в Finder поднимает сервер и открывает приложение в браузере.
#
# Переменные окружения:
#   PORT=5100       — начальный порт (по умолчанию 5000, занятый порт пропускается)
#   NO_BROWSER=1    — не открывать браузер автоматически

set -e
cd "$(dirname "$0")"

PORT="${PORT:-5000}"
NO_BROWSER="${NO_BROWSER:-0}"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Не найден python3. Установите Python 3 или выполните: xcode-select --install"
  exit 1
fi

echo "TESTCALCULATOR · подготовка окружения…"

if [ ! -x ".venv/bin/python" ]; then
  echo "Создаю виртуальное окружение .venv…"
  python3 -m venv .venv
fi

if ! .venv/bin/python -c "import flask" >/dev/null 2>&1; then
  echo "Устанавливаю зависимости из requirements.txt…"
  .venv/bin/python -m pip install --quiet --upgrade pip
  .venv/bin/python -m pip install --quiet -r requirements.txt
fi

while lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; do
  PORT=$((PORT + 1))
done

URL="http://127.0.0.1:$PORT/"
echo "Запускаю сервер: $URL"
echo "Остановить: Ctrl+C"

.venv/bin/python -m flask --app src.app run --port "$PORT" &
SERVER_PID=$!

cleanup() {
  kill "$SERVER_PID" >/dev/null 2>&1 || true
}
trap cleanup EXIT INT TERM

READY=0
for _ in $(seq 1 60); do
  if curl -fsS "$URL" >/dev/null 2>&1; then
    READY=1
    break
  fi
  sleep 0.25
done

if [ "$READY" -eq 1 ]; then
  echo "Готово: $URL"
  if [ "$NO_BROWSER" != "1" ]; then
    open "$URL"
  fi
else
  echo "Сервер не ответил за 15 секунд — смотрите сообщения выше."
fi

wait "$SERVER_PID"
