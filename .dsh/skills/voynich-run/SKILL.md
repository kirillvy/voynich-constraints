---
name: voynich-run
description: Запуск любого скрипта проекта: окружение, корень, куда пишется результат и как проверить успех.
when-to-use: Когда нужно прогнать скрипт репозитория или непонятно, чем запускать и где искать вывод.
---

# Запуск скрипта

## 1. Корень и окружение

Все скрипты читают `data/...`, `device/...` и пишут в `results/...` относительно
текущего каталога. Сначала встань в корень:

```bash
cd "$(git rev-parse --show-toplevel)"
```

| что запускаешь | чем |
|---|---|
| обычные скрипты `analysis`, `mechanisms`, `experiments` | `python3` (3.9+) |
| parquet/pandas (`corpora/emlap_lemmas.py`) | `PYTHONPATH=.pylibs /opt/homebrew/bin/python3.12` |
| `experiments/probes/nn_probe.py` | Python 3.12 с `mlx` на Apple Silicon |

`.pylibs/` лежит в корне и в git не входит. Если его нет, обычные скрипты работают;
падают только читающие parquet. Не создавай venv и не подменяй `PYTHONPATH` без нужды.

## 2. Команда

```bash
python3 scripts/<папка>/<скрипт>.py [аргументы]
PYTHONPATH=.pylibs /opt/homebrew/bin/python3.12 scripts/corpora/emlap_lemmas.py ../corpora/EMLAP_ETL
```

Bootstrap встроен в каждый скрипт: он поднимается до `scripts/` и добавляет
`lib/`, `mechanisms/`, `experiments/`, `corpora/`. Поэтому `PYTHONPATH` для импортов
не нужен, но относительные пути к данным требуют запуска из корня.

## 3. Точки входа

```bash
python3 scripts/analysis/numbers/baseline.py                  # восемь чисел по корпусам
python3 scripts/analysis/numbers/glyph_rebase.py              # то же на глифах
python3 scripts/analysis/numbers/corpus_check.py data/medit.txt
python3 scripts/analysis/numbers/subset_matrix.py             # матрица по группам
python3 scripts/analysis/numbers/subset_matrix.py core        # коридор ядра
python3 scripts/analysis/numbers/subset_matrix.py score data/medit.txt
python3 scripts/analysis/numbers/claims.py                    # проверка заявленных чисел
python3 scripts/analysis/blind/blind_device.py self           # подогнанный тест устройства
python3 scripts/analysis/blind/blind_morpheme.py              # слепой тест морфем
python3 scripts/analysis/device/source_fit.py                 # устройство из чужого текста
python3 scripts/analysis/device/tune_foreign.py               # перенос на чужие корпуса
python3 scripts/lib/roundtrip.py                              # обратимость шифра
```

Долгие переборы (`blind_device.py`, `tune_foreign.py`) запускай в фоне и не дублируй:
```bash
mkdir -p results/raw
python3 scripts/analysis/blind/blind_device.py blind 2>&1 | tee results/raw/blind_device_repro.txt
echo "exit=${PIPESTATUS[0]}"
```

## 4. Куда пишется результат

- По умолчанию — только в stdout: таблица или строка чисел.
- `results/raw/*.txt|json|tsv` пишут скрипты `decisive.py`, `holdout.py`, `tune_*.py`,
  `anneal.py`, `subset_matrix.py`, `emlap_lemmas.py`.
- Три скрипта **перезаписывают** markdown: `glyph_rebase.py` →
  `results/numbers/glyph_rebase.md`, `subset_matrix.py` без аргументов →
  `results/numbers/subsets.md`, `shorthand.py` → `results/mechanisms/shorthand.md`.
  Перед запуском проверь `git status --short`, чтобы не потерять ручную правку.
- Остальные ничего не записывают: результат оформляй по `voynich-result`.

## 5. Признак успеха

```bash
python3 scripts/analysis/numbers/baseline.py; echo "exit=$?"
```

Успех — это одновременно:
1. код возврата `0`, без traceback;
2. осмысленная таблица: для батареи — шапка `| корпус | токенов | типов | ... |`
   и строка рукописи `34960 / 7045 / 68.0%`;
3. для пишущих скриптов — непустой файл и путь к нему в выводе
   (`glyph_rebase.py` печатает `записано results/...`);
4. `git status --short` показывает только ожидаемые файлы.

## Проверка
```bash
test -f scripts/analysis/numbers/baseline.py && echo ok
python3 scripts/analysis/numbers/baseline.py | head -3
git status --short
```

Если `FileNotFoundError: data/...` — запущено не из корня. Если `ModuleNotFoundError` —
запущено не тем Python или без `PYTHONPATH` для parquet.
