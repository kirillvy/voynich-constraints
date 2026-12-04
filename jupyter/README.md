# Jupyter-среда (ADR-0013)

Ручные этапы: словарь (`01_dictionary`), правка банок (`02_jars`, после этапа 1),
дизайн механизма (`03_mechanism`, форма TBD). Ноутбук — среда, а не доказательство:
числа и выводы по-прежнему пишутся скриптами в `results/`.

## Docker

```bash
./jupyter/up.sh
# JupyterLab: http://127.0.0.1:8888/lab?token=voynich
```

Скрипт собирает образ при первом запуске, поднимает контейнер, монтирует
репозиторий в `/work` и ждёт ответа сервера. Данные — те же файлы, что на хосте:
`data/annotations/vocabulary.tsv` переживает `docker stop` и повторный `up.sh`.

Переменные: `JUPYTER_PORT` (8888), `JUPYTER_TOKEN` (voynich; без токена сервер не
запускается), `VOYNICH_JUPYTER_IMAGE`, `VOYNICH_JUPYTER_CONTAINER`.

Остановить: `docker stop voynich-jupyter`; повторный `up.sh` уберёт остановленный
контейнер, поднимет новый и снова напечатает адрес. Пересобрать после изменения
`requirements.txt`: `./jupyter/build.sh`.

Внутри контейнера рабочий python — `/opt/venv/bin/python`; скрипты запускаются
как `python -m scripts...` из `/work`. `./run` внутри контейнера не работает:
`.venv` примонтирован с хоста и ссылается на хостовый `.uvpython`.

## Локально, без Docker

```bash
./bootstrap.sh                     # один раз: python 3.15 и .venv
./run -m jupyter lab jupyter/      # наш jupyter/__main__.py, не метапакет PyPI
```

## Что где

- `01_dictionary.ipynb` — поток слов раздела, карточка слова, срез «строка в
  контексте», сравнение с чужими текстами, финальный прогон ворот.
- `voynich.py` — хелперы: загрузка корпуса, сохранение `vocabulary.tsv`, показ.
  Числа считают `scripts/lib/core/metrics.py` и `scripts/lib/core/target.py`;
  своих формул здесь нет. `split_check`/`glyph_units` проверяют, что разбор не
  режет слово внутри глифа (`ch/sh/cth/ckh/cfh/cph` — один знак); в карточке
  это строка «глифы · разрез».
- `data/annotations/vocabulary.tsv` — единственное состояние этапа 1.
- Этап 1 только делит слова и назначает значения; вычисление нулевых ядер —
  отдельный раунд после деления (`docs/adr/0014-нулевые-ядра.md`).
- Переключатель **строки** в ноутбуке: `только абзацы` (по умолчанию — словарь
  строится по прозе), `все строки` или `только подписи` к рисункам. Подписи —
  отдельный слой (ADR-0010): их разбор не обязан совпадать с прозой, и по
  умолчанию они в поток слов не попадают.

## Словарь

Колонки: `type, prefix, core, ending, meaning, confidence, source, pages, updated`.
`confidence`: `unknown` — решения нет, `guess` — догадка, `confirmed` — значение
подтверждено внешним источником (список/рисунок; в `source` — чем).
Слово с пустым `meaning` считается неназначенным.

Ворота: кнопка «Финальный прогон» читает TSV и печатает покрытие и сверку с
`CORE_BAND`. Пороги — `GATE` в `voynich.py`, взяты из ADR-0010 (≥1 000
подтверждённых типов, ≥50% токенов); меняются только через ADR.

## Тест

```bash
./run tests/test_jupyter.py    # сохранение/чтение TSV, ворота, исполнение ноутбука
```

## Если macOS не пускает Docker к репозиторию

`./jupyter/up.sh` может упасть так:

```
docker: Error response from daemon: error while creating mount source path
'/Users/.../voynich-repo': mkdir /Users/.../Documents: operation not permitted
```

Это не ошибка проекта: colima (virtiofs) не читает `~/Documents` без разрешения
macOS. Выдайте Full Disk Access программе `colima`
(`/opt/homebrew/bin/colima`, при необходимости ещё `limactl`) в
«Системные настройки → Конфиденциальность и безопасность → Полный доступ к диску»
и повторите `./jupyter/up.sh`. Если не помогло — перезапустите colima
(`colima stop && colima start`); это остановит и другие контейнеры.

Пока доступ не выдан, тот же ноутбук работает локально:
`./run -m jupyter lab jupyter/`.
