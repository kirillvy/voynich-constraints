#!/usr/bin/env bash
# Запуск JupyterLab внутри контейнера. Токен обязателен: без него сервер не поднимается.
set -euo pipefail

: "${JUPYTER_TOKEN:?JUPYTER_TOKEN не задан: без токена JupyterLab не запускается}"
REPO_DIR="${1:-/work}"

exec jupyter lab \
  --no-browser \
  --ip=0.0.0.0 \
  --port=8888 \
  --ServerApp.root_dir="${REPO_DIR}" \
  --IdentityProvider.token="${JUPYTER_TOKEN}" \
  --ServerApp.default_url="/lab/tree/notebooks/01_dictionary.ipynb" \
  --ServerApp.allow_remote_access=True
