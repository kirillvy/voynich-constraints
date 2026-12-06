# Порт генератора Timm & Schinner

Точный порт Java-генератора «самоцитирования» (Timm & Schinner, 2019–2020,
v1.0.1, MIT) на Python: при `seed=19` и настройках по умолчанию выдаёт
**байт-в-байт** тот же текст, что джар (4300 строк из 4300, ноль расхождений).

## Зачем

- воспроизводимость без Java (артефакт, CI, чужие машины);
- возможность менять внутренние шаги, чего в джаре нет;
- независимая перереализация как проверка: числа джара — не артефакт сборки.

## Устройство

| модуль | за что отвечает | класс в Java |
|---|---|---|
| `constants.py` | параметры `conf.properties` и таблицы глифов | — |
| `java.py` | `JavaMap`, `java.util.Random` (48-битный LCG), `String.hashCode` | — |
| `glyph.py` | разбор слова на глифы, правки глифов | `Glyph`, `GlyphGroup` |
| `canfollow.py` | что может стоять до/после глифа | `CurveLineCanFollow` |
| `statistics.py` | статистика для выбора источника | `StatisticHelper` |
| `morph.py` | морфинг скопированного слова | `SlimGroupMorpher` |
| `source.py` | выбор источника по странице | `PageSourceGroupChooser` |
| `generator.py` | строки, абзацы, главный цикл | `SelfCitationTextGenerator` |
| `__main__.py` | CLI и сверка с джаром | — |

## Запуск

```bash
./run -m scripts.mechanisms.generators.timm --lines 4300 --seed 19
```

Из кода:

```python
from scripts.mechanisms.generators import timm
words = timm.generate_words(lines=4300, seed=19)
```

## Отличия от оригинала

- **Таблицы `VoynichGroups*` не перенесены** — это 8 100 строк словарей для
  неиспользуемых режимов `canFollow`.
- **Порядок `HashMap` эмулируется** (хеш-корзины, порог 12, `clear()` в Java 8
  сохраняет таблицу) — иначе повторяемость зависела бы от JVM.
- **`HashSet` заменён детерминированным списком** там, где порядок в Java
  не специфицирован; на байтовое совпадение это не повлияло.

## Проверка

- `tests/test_timm.py`: детерминизм и совпадение первых строк с выводом джара.
- Запись эксперимента: `results/mechanisms/generators/timm/timm_selfcitation.md`.
