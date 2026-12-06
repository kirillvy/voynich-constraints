#!/usr/bin/env bash
# Собрать образ JupyterLab (ADR-0013). Запускать из любого каталога.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(dirname "${HERE}")"
IMAGE="${VOYNICH_JUPYTER_IMAGE:-voynich-jupyter:local}"

docker build \
  --build-arg "UID=$(id -u)" \
  -t "${IMAGE}" \
  -f "${HERE}/Dockerfile" \
  "${ROOT}"

echo "образ ${IMAGE} собран"
