# Документы: что где

Карта папки `docs/`. Точка входа в проект — [`INDEX.md`](INDEX.md); здесь —
что лежит рядом и зачем.

## С чего начать

| файл | что | когда читать |
|---|---|---|
| [`INDEX.md`](INDEX.md) / [`INDEX.ru.md`](INDEX.ru.md) | навигатор «с чего начать» + канонические числа (EN/RU) | в первый раз |
| [`PROTOCOL.md`](PROTOCOL.md) | обязательный порядок проверки новой идеи | перед любой работой |
| [`basis.md`](basis.md) | базис: что установлено и в чём проверять механизмы | когда берёте задачу |
| [`adr/`](adr/README.md) | решения о линиях работы: что решено, что открыто | когда берёте задачу |

## Предложения (RFC)

Черновики, которые ещё не стали решением. RFC не заменяет ADR и не меняет
канонические числа.

| файл | что | когда читать |
|---|---|---|
| [`rfc/0001-lm-ladder.md`](rfc/0001-lm-ladder.md) | лестница R0–R4: научная и учебная траектория; данные → neural bigram → MLP → GRU → mini-GPT; критерии остановки | перед работой над VoynichLM |
| [`rfc/0002-tokenizer-matrix.md`](rfc/0002-tokenizer-matrix.md) | токенизация как переменная: контракт кандидатов, инвариантные метрики, матрица «модель × токенизатор», T0–T2 | перед выбором токенизации и интерпретацией LM-результатов |

## Обучение

Учебный журнал: разбор ступеней RFC без приёмки и без изменения канонических
чисел. Сейчас готовы R0–R2.

| файл | что | когда читать |
|---|---|---|
| [`learning/README.md`](learning/README.md) | как устроен учебный маршрут, правила и связь с RFC/ADR | перед R0 |
| [`learning/lm-r0.md`](learning/lm-r0.md) | next-token, CE, split по фолио, OOV; упражнения | перед R0 |
| [`learning/lm-r1.md`](learning/lm-r1.md) | марковская цепь, count bigram, neural bigram, softmax/CE | перед R1 |
| [`learning/lm-r2.md`](learning/lm-r2.md) | MLP с окном, скрытый слой, нелинейность, контроль на перемешанных метках | перед R2 |

## Устройства и механизмы

Как устроены механизмы, которые пытались воспроизвести рукопись, и чем кончились
попытки. Русская и английская версии лежат рядом.

| файл | что |
|---|---|
| [`mechanisms/device-history.md`](mechanisms/device-history.md) | первое устройство: список + колесо + табличка (EN: `device-history.en.md`) |
| [`mechanisms/second-device.md`](mechanisms/second-device.md) | второе устройство: «два колеса» (EN: `second-device.en.md`) |
| [`mechanisms/mechanism-timm.md`](mechanisms/mechanism-timm.md) | механизм «Тимм-код»: слоги латинского слова → пара знаков |
| [`mechanisms/cipher-explained.md`](mechanisms/cipher-explained.md) | шифр «таблица 25» и его дешифровка ключом |
| [`mechanisms/nullable-cypher.md`](mechanisms/nullable-cypher.md) | два механизма: шифрация и нулевые ядра |
| [`mechanisms/syllable-generator.md`](mechanisms/syllable-generator.md) | слоговой генератор: что он дал и чем помогает расшифровке (итог 0018–0026) |

## Рисунки

[`figures/`](figures/) — схемы для README, статьи и отчёта: устройство и колесо
(`device.png`, `device.svg`, `device.en.png`, `device.en.svg`, `tool.png`).
Пересобираются `./run -m scripts.tools.figures`.

## То, что публикуем

Черновики статьи и отчёта. Английская и русская версии — рядом, не в разных папках.

| файл | что |
|---|---|
| [`papers/article.md`](papers/article.md) | статья: три ограничения на классы объяснений (EN: `article.en.md`) |
| [`papers/report.md`](papers/report.md) | отчёт: точное описание, а не объяснение (EN: `report.en.md`) |
| [`research/publications.md`](research/publications.md) | обзор литературы: все публикации на одной линейке |

`research/papers/` — скачанные PDF чужих работ; в git не попадают (см.
[`.gitignore`](../.gitignore)).

## Правила

- Документация и отчёты — по-русски, короткими абзацами.
- Двуязычные пары (`*.md` и `*.en.md`) держим в одной папке: `papers/`,
  `mechanisms/`, корень репозитория (`README.md` / `README.ru.md`,
  `RESULTS.md` / `RESULTS.ru.md`).
- Числа — только из [`scripts/lib/core/canon.py`](../scripts/lib/core/canon.py);
  таблица в [`INDEX.md`](INDEX.md) генерируется, руками не правится.
- Старый файл не удаляем молча: либо переносим через `git mv` и правим ссылки,
  либо помечаем сверху строкой об устаревании.

| [roadmap-decipherment.md](roadmap-decipherment.md) | что собрать для расшифровки: корни, крибы, стенд ключа |
