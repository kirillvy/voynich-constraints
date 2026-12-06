#!/usr/bin/env bash
# Поднять JupyterLab в Docker (ADR-0013): собрать образ при необходимости,
# запустить контейнер и напечатать адрес. Репозиторий монтируется в /work.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(dirname "${HERE}")"
IMAGE="${VOYNICH_JUPYTER_IMAGE:-voynich-jupyter:local}"
NAME="${VOYNICH_JUPYTER_CONTAINER:-voynich-jupyter}"
PORT="${JUPYTER_PORT:-8888}"
TOKEN="${JUPYTER_TOKEN:-voynich}"

if ! command -v docker >/dev/null 2>&1; then
  echo "нужен Docker (https://docs.docker.com/get-docker/)" >&2
  exit 1
fi

if ! docker image inspect "${IMAGE}" >/dev/null 2>&1; then
  "${HERE}/build.sh"
fi

# Старый остановленный контейнер убираем: он держит имя и старый токен.
# Запущенный не трогаем — иначе можно потерять чужую работу.
if docker container inspect "${NAME}" >/dev/null 2>&1; then
  if [ "$(docker inspect -f '{{.State.Running}}' "${NAME}")" = "true" ]; then
    echo "контейнер ${NAME} уже запущен: docker stop ${NAME}" >&2
    exit 1
  fi
  docker rm "${NAME}" >/dev/null
fi

docker run -d \
  --name "${NAME}" \
  -p "127.0.0.1:${PORT}:8888" \
  -e "JUPYTER_TOKEN=${TOKEN}" \
  -v "${ROOT}:/work" \
  "${IMAGE}" >/dev/null

URL="http://127.0.0.1:${PORT}/lab?token=${TOKEN}"
for _ in $(seq 1 60); do
  if curl -fsS -o /dev/null "http://127.0.0.1:${PORT}/lab" 2>/dev/null; then
    echo "JupyterLab: ${URL}"
    echo "каталог: ${ROOT} (в контейнере /work); остановить: docker stop ${NAME}"
    exit 0
  fi
  sleep 1
done

echo "JupyterLab не ответил за 60 с; логи контейнера ${NAME}:" >&2
docker logs "${NAME}" 2>&1 | tail -20 >&2
exit 1
