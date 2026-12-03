# `lib/` — общее ядро: импортируется другими, напрямую не запускается

Импортируется как модуль: `import metrics`, `import syllables`.

| файл | что делает |
|---|---|
| `inventory.py` | инвентари слогов: `MULTI`, `VOWELS`, `ONS_FULL/VOW/COD`, `ONS/COD_BASE`, `ONS_PATH`, `ONS_CIPHER`, `ONS_MORPH`, `ONS_DECODE` |
| `tables.py` | единое оформление таблиц: `METRICS`, `HEAD`, `FMT`, `show` |
| `corpora.py` | реестр корпусов: `CORPORA`, `load`, `sample`, `table`, `pairs` |
| `canon.py` | **единственный источник** целевых чисел: `EVA`, `GLYPH`, `CORRIDOR` |
| `target.py` | отклонения и приёмка: `dev`, `report`, `check` |
| `accept.py` | совместимость со старым именем (реэкспорт из `target`) |
| `decode.py` | обратимая таблица 84 кода + `encode`/`decode` |
| `device.py` | генератор «список + таблица + очередь» из `device/` |
| `encode_old.py` | старый необратимый кодировщик (исторический) |
| `layout.py` | раскладка строк по ширине абзаца |
| `metrics.py` | `metrics()` — восемь чисел в одной реализации; нормализация |
| `roundtrip.py` | сквозной круг «берег → текст» с возвратом пробелов |
| `syllables.py` | загрузка рукописи, слоговой разбор, генерация слогов |
