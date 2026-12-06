#!/bin/sh
# Собрать окружение проекта: python 3.15 + зависимости + проверка данных.
#
#   ./bootstrap.sh            обычная сборка
#   PY=3.14 ./bootstrap.sh    если 3.15 недоступна
#
# Ничего системного не трогает: интерпретатор ставится рядом с репозиторием
# (../.uvpython), пакеты — в .venv.
set -e
here=$(cd "$(dirname "$0")" && pwd)
cd "$here"
PY=${PY:-3.15}
UV=${UV:-uv}
command -v "$UV" >/dev/null 2>&1 || { echo "нужен uv (https://docs.astral.sh/uv/)"; exit 2; }

# 1. интерпретатор: uv кладёт его в UV_PYTHON_INSTALL_DIR, по умолчанию рядом с репо
if [ -z "$UV_PYTHON_INSTALL_DIR" ]; then
  UV_PYTHON_INSTALL_DIR="$(cd .. && pwd)/.uvpython"; export UV_PYTHON_INSTALL_DIR
fi
if [ -z "$UV_CACHE_DIR" ]; then
  UV_CACHE_DIR="${TMPDIR:-/tmp}/uvcache"; export UV_CACHE_DIR
fi
mkdir -p "$UV_PYTHON_INSTALL_DIR" "$UV_CACHE_DIR"
"$UV" python install "$PY"
PYBIN=$(ls -d "$UV_PYTHON_INSTALL_DIR"/cpython-"$PY"*/bin/python"$PY" 2>/dev/null | head -1)
if [ -z "$PYBIN" ] || [ ! -x "$PYBIN" ]; then
  PYBIN=$("$UV" python find --no-project "$PY")
fi
echo "интерпретатор: $PYBIN"

# 2. venv (чистый)
rm -rf .venv
"$UV" venv --python "$PYBIN" .venv
echo "venv: $here/.venv"

# 3. зависимости
"$UV" pip install --python .venv/bin/python -r requirements.txt
# 3a. инструменты разработки (линтер); в Docker не нужны
if [ -f requirements-dev.txt ]; then
  "$UV" pip install --python .venv/bin/python -r requirements-dev.txt
fi

# 4. проверка
./run -m scripts.tools.doctor
