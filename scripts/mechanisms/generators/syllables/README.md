# Генератор на слогах (ADR-0018)

Слово — цепочка слогов; `(k)`/`(t)` — вставной буфер на стыке, в чтение не
входит. Части: чтения `decompositions.tsv`, части `vocabulary.tsv`, колесо
`scripts/lib/text/inventory.py` или весь словарь рукописи, жадно разложенный
на размеченные слоги (`learned`). Ручки — `Config` в `config.py`.

| файл | что |
|---|---|
| `config.py` | `Config` и имена частей (`MODELS`, `CONTROLS`, …) |
| `inventory.py` | чтения, части словаря, колесо, `learned`; веса по частоте |
| `model.py` | таблица переходов, порядок 0/1, k/t-буфер, контроли |
| `report.py` | образец, паспорт выборки, восемь чисел |
| `cli.py`, `__main__.py` | запуск `./run -m scripts.mechanisms.generators.syllables` |

Это инструмент, а не опыт: в `results/` ничего не пишет. Научный прогон
(обучение/слепые страницы/перенос) — отдельная задача ADR-0018.

```bash
./run -m scripts.mechanisms.generators.syllables
./run -m scripts.mechanisms.generators.syllables --model vocabulary --length 2,3
./run -m scripts.mechanisms.generators.syllables --buffer 0 --control shuffle
./run -m scripts.mechanisms.generators.syllables --model learned --count 30000
```
