---
name: voynich-corpus
description: Добавление корпуса: нормализация, минимум 30 000 токенов, регистрация в скриптах и запись в results/numbers/.
when-to-use: Когда добавляешь новый текст в data/ или пересобираешь существующий корпус для сравнения с рукописью.
---

# Добавление корпуса
## 1. Файл и сборка
Корпус — один UTF-8 файл `data/<name>.txt`, по одному токену через пробел, без
разметки, колонтитулов и служебных блоков. Сборку оформляй скриптом
`scripts/corpora/build_<name>.py`: он читает источник, пишет `data/<name>.txt`
и печатает число файлов, слов и символов.

```bash
python3 -m scripts.corpora.build_emlap ../corpora/EMLAP_ETL
python3 -m scripts.corpora.extract <каталог-ALTO> data/<name>.txt
```

Скрипт запускается из корня, путь к источнику — аргументом. Исходный 37-МБ
корпус в git не кладётся: `data/emlap.txt` уже в `.gitignore`.

## 2. Нормализация
Только функцией проекта, не своим regex:

```bash
python3 -c "import sys; sys.path.insert(0,'scripts/lib'); import metrics as C; print(C.norm('Vinum & JACTARE'))"
# uinumiactare
```

`metrics.norm()`: нижний регистр, `v → u`, `j → i`, всё вне `AL` отбрасывается.
Это линейка латинских и итальянских корпусов.

- `syllables.load_manuscript()` для рукописи **не** применяет `norm`: EVA-`y`
  там гласная, а `norm` её удалит. Не прогоняй рукопись через `C.norm`.
- `syllables.load_latin()` делает обратное — `u → v`, `j → i`. Числа после
  разных нормализаций несравнимы; фиксируй, какая функция применена.
- Не расширяй `AL` и не добавляй диакритику молча: это меняет алфавит и все
  восемь чисел. Если без этого нельзя — запиши это в отчёте.

## 3. Объём: 30 000 токенов
Сравнение с рукописью — только на равном объёме. Считай токены **после**
нормализации и бери первые 30 000:

```bash
python3 - <<'PY'
import sys
sys.path.insert(0, "scripts/lib")
import metrics as C
toks = [C.norm(w) for w in open("data/<name>.txt", encoding="utf-8").read().split()]
toks = [w for w in toks if w]
print("токенов:", len(toks), "| 30k:", "да" if len(toks) >= 30000 else "нет")
PY
```

Если текст короче 30 000, пиши фактическое число и помечай сравнение как
неравное; набивать объём повторами нельзя. `glyph_rebase.py` режет каждый корпус
до 40k, `subset_matrix.py score` — тоже до 40k; для приёмки подавай `score` уже
нарезанную 30k-выгрузку, а не полный файл.

## 4. Регистрация в скриптах
Добавь корпус в обе батареи, иначе он не попадёт в таблицы:

- `scripts/analysis/numbers/baseline.py` — строка в `FILES`;
- `scripts/analysis/numbers/glyph_rebase.py` — строка в `CORPORA`;
- `scripts/corpora/README.md` — строка о сборщике;
- при новом скрипте — строка в `scripts/README.md` (правило `docs/PROTOCOL.md`).

```bash
grep -n "data/<name>.txt" scripts/analysis/numbers/baseline.py scripts/analysis/numbers/glyph_rebase.py
```

## 5. Прогон и запись
```bash
python3 -m scripts.analysis.numbers.corpus_check data/<name>.txt
python3 -m scripts.analysis.numbers.baseline
python3 -m scripts.analysis.numbers.subset_matrix score data/<name>.txt
python3 -m scripts.analysis.numbers.glyph_rebase
```

Результат — `results/numbers/corpus_<name>.md` по `voynich-result`: вопрос,
команда сборки и прогона, число токенов, таблица восьми чисел, статус, раздел
«что это опровергнет». Затем строка в `results/INDEX.md`. Канонические числа
не переписывай из одного прогона: новый корпус остаётся `опыт`, пока его не
сверили с `docs/INDEX.md` и `results/numbers/compare.md`.

## Проверка
```bash
test -f data/<name>.txt && wc -w data/<name>.txt
git diff --stat -- data/ scripts/
grep -n "<name>" results/INDEX.md
python3 -m scripts.analysis.numbers.baseline | grep "<name>"
```

Если строки корпуса нет в таблице — забыта регистрация в `FILES`. Если токенов
меньше 30 000 — сравнение с рукописью невалидно, это пишется в отчёте.
