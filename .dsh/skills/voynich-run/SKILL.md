---
name: voynich-run
description: Запуск любого скрипта проекта: окружение, корень, куда пишется результат и как проверить успех.
when-to-use: Когда нужно прогнать скрипт репозитория или непонятно, чем запускать и где искать вывод.
---

# Запуск скрипта

## 1. Корень и окружение

Все скрипты читают `data/...` (включая `data/device/`) и пишут в `results/...` относительно
текущего каталога. Сначала встань в корень:

```bash
cd "$(git rev-parse --show-toplevel)"
```

| что запускаешь | чем |
|---|---|
| всё | `./run -m scripts.…` — python 3.15 из `.venv`, системный не годится |
| проверка окружения | `./run -m scripts.tools.doctor` |

`.venv` собирается один раз: `uv venv --python 3.15 .venv && uv pip install -r requirements.txt`.
Системный `python3` (3.9) и brew-3.12 больше не используются — тест `test_env` это ловит.

## 2. Команда

```bash
./run -m scripts.<папка>.<скрипт> [аргументы]
./run -m scripts.corpora.emlap_lemmas ../corpora/EMLAP_ETL
```

Bootstrap встроен в каждый скрипт: он поднимается до `scripts/` и добавляет
`lib/`, `mechanisms/`, `experiments/`, `corpora/`. Поэтому `PYTHONPATH` для импортов
не нужен, но относительные пути к данным требуют запуска из корня.

## 3. Точки входа

```bash
./run -m scripts.analysis.numbers.baseline                  # восемь чисел по корпусам
./run -m scripts.analysis.numbers.glyph_rebase              # то же на глифах
./run -m scripts.analysis.numbers.corpus_check data/third_party/medit.txt
./run -m scripts.analysis.numbers.subset_matrix             # матрица по группам
./run -m scripts.analysis.numbers.subset_matrix core        # коридор ядра
./run -m scripts.analysis.numbers.subset_matrix score data/third_party/medit.txt
./run -m scripts.analysis.numbers.claims                    # проверка заявленных чисел
./run -m scripts.analysis.blind.blind_device self           # подогнанный тест устройства
./run -m scripts.analysis.blind.blind_morpheme              # слепой тест морфем
./run -m scripts.analysis.device.source_fit                 # устройство из чужого текста
./run -m scripts.analysis.device.tune_foreign               # перенос на чужие корпуса
./run -m scripts.lib.cipher.roundtrip                              # обратимость шифра
```

Долгие переборы (`blind_device.py`, `tune_foreign.py`) запускай в фоне и не дублируй:
```bash
mkdir -p results/raw
./run -m scripts.analysis.blind.blind_device blind 2>&1 | tee results/raw/blind_device_repro.txt
echo "exit=${PIPESTATUS[0]}"
```

## 4. Куда пишется результат

- По умолчанию — только в stdout: таблица или строка чисел.
- `results/raw/*.txt|json|tsv` пишут скрипты `decisive.py`, `holdout.py`, `tune_*.py`,
  `anneal.py`, `subset_matrix.py`, `emlap_lemmas.py`.
- Три скрипта **перезаписывают** markdown: `glyph_rebase.py` →
  `results/numbers/rebase/glyph_rebase.md`, `subset_matrix.py` без аргументов →
  `results/numbers/baseline/subsets.md`, `shorthand.py` → `results/mechanisms/codes/word_cipher/shorthand.md`.
  Перед запуском проверь `git status --short`, чтобы не потерять ручную правку.
- Остальные ничего не записывают: результат оформляй по `voynich-result`.

## 5. Признак успеха

```bash
./run -m scripts.analysis.numbers.baseline; echo "exit=$?"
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
./run -m scripts.analysis.numbers.baseline | head -3
git status --short
```

Если `FileNotFoundError: data/...` — запущено не из корня. Если `ModuleNotFoundError` —
запущено не тем Python или без `PYTHONPATH` для parquet.
