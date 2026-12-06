# JupyterLab-среда для ручных этапов (ADR-0013).
# Собирать из корня репозитория: notebooks/build.sh
FROM python:3.15-slim

ARG UID=1000
ARG NB_USER=voynich

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    VENV=/opt/venv

# Пользователь с UID хоста: файлы репозитория остаются доступными на запись.
# Группа создаётся автоматически: на macOS GID 20 занят, брать GID хоста нельзя.
RUN useradd --uid "${UID}" --create-home --shell /bin/bash "${NB_USER}"

# Зависимости — из корневого requirements.txt: один список на проект.
COPY requirements.txt /tmp/requirements.txt
RUN python -m venv "${VENV}" \
 && "${VENV}/bin/pip" install --upgrade pip \
 && "${VENV}/bin/pip" install -r /tmp/requirements.txt \
 && rm /tmp/requirements.txt

COPY notebooks/start-lab.sh /usr/local/bin/start-lab.sh
RUN chmod 0755 /usr/local/bin/start-lab.sh

WORKDIR /work
USER ${NB_USER}
ENV PATH="${VENV}/bin:${PATH}" \
    HOME="/home/${NB_USER}"

EXPOSE 8888
ENTRYPOINT ["/usr/local/bin/start-lab.sh"]
