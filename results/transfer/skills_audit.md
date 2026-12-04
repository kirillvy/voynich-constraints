# Аудит команд в скиллах и ролях

Дата: 2026-12-03, коммит `1225e64`. Задача ADR-0008: «сверить все команды
в скиллах и ролях с текущим кодом».

## Метод

Из `.dsh/skills/*/SKILL.md` и `.dsh/agents/*.md` выписаны все вызовы `./run ...`,
проверено, что модули существуют, и каждая команда выполнена из корня репозитория.

## Что запускается

| команда | где | итог |
|---|---|---|
| `scripts.tools.doctor` | voynich-run | 0, ок |
| `scripts.analysis.numbers.claims` | voynich-run | 0, ок |
| `scripts.tools.canon_doc --check` | — | 0, таблица совпадает |
| `scripts.analysis.numbers.subset_matrix core` | voynich-blind-test | 0, ок |
| `scripts.analysis.blind.blind_morpheme` | voynich-blind-test | 0, ок |
| `scripts.lib.cipher.roundtrip` | voynich-run | 0, ок |
| `scripts.analysis.numbers.corpus_check data/third_party/medit.txt` | voynich-run (после правки) | 0, ок |
| `scripts.analysis.numbers.baseline` | voynich-run | 0, ок |
| `scripts.analysis.numbers.glyph_rebase` | voynich-run | 0, ок |
| `scripts.analysis.blind.blind_device self` | voynich-run | 0, ~81 с |
| `scripts.analysis.blind.blind_device blind` | voynich-blind-test | 0, ~81 с |
| `scripts.analysis.device.source_fit` | voynich-blind-test | 0, ок |
| `scripts.analysis.device.tune_foreign` | voynich-blind-test | 0, ок |
| `scripts.corpora.emlap_lemmas ../corpora/EMLAP_ETL` | voynich-run (после правки) | требует внешний каталог |
| `scripts.corpora.build_emlap` | voynich-corpus | работает без аргумента (берёт свой источник) |
| `scripts.corpora.extract` | voynich-corpus | требует каталог ALTO |
| `scripts.corpora.fetch_all` | — | печатает источники, часть качает |

## Найденные и исправленные дефекты

1. **Прямой запуск скрипта.** В `voynich-run` было
   `./run scripts/corpora/emlap_lemmas.py …` — падает с
   `ModuleNotFoundError: No module named 'scripts'` (проект требует `-m`).
   Заменено на `./run -m scripts.corpora.emlap_lemmas …`.
2. **Старый `sys.path`.** В `voynich-corpus` и `corpus-builder` была команда
   `sys.path.insert(0,'scripts/lib'); import metrics` — падает с
   `ModuleNotFoundError: No module named 'metrics'` (lib разбит на core/text/out).
   Заменено на `from scripts.lib.core import metrics`.
3. **Путь к корпусу.** `corpus_check data/medit.txt` — файла нет; чужие корпуса
   лежат в `data/third_party/`. Путь исправлен в `voynich-run`.
4. **Перезапись записи слепого теста.** `blind_device self` писал в ту же
   запись `results/data/blind_device.*`, что и `blind`, и затирал её.
   Добавлена отдельная запись `blind_device_self` (`results.RECORDS`,
   `outputs.KNOWN`); `blind` пишет только `blind_device`.
5. **Дрейф числа слепого теста.** Записи говорили «тест 34,6%», но текущий
   скрипт детерминированно даёт **обучение 36,8% / тест 39,9%**, а коммит
   `671c7ee` (с которого запись когда-то снята) — 36,2%. Ни один прогон не даёт
   34,6%. Запись пересчитана, ссылки в `ADR-0002`, отчёте (RU/EN), `TODO.md`
   и `results/device/blind_device.md` обновлены; вывод не изменился (устройство
   не переносится с чужого корпуса).

## Ограничения проверки

- `build_emlap` без аргумента собирает из своего источника; полный прогон с
  `../corpora/EMLAP_ETL` не проверялся — каталога на машине нет.
- `extract` и `emlap_lemmas` требуют внешних данных, которых нет в репозитории.
- `source_fit`/`tune_foreign` — минуты, проверены на текущих данных.

## Вывод

Все команды из скиллов и ролей, которые можно выполнить на текущих данных,
выполняются после четырёх правок путей/импортов. Единственный содержательный
дефект — перезапись записи и устаревшее число слепого теста; оба закрыты,
вердикт ADR-0002 не изменился.

<!-- provenance -->
*Команда:* `не сохранилась` · *HEAD:* `34b50eadadbea8ef6aa5e49fdf1cb7d2ecfb24e7` · *Дата:* `2026-12-03T13:34:36+03:00` · *Восстановлено:* по git
