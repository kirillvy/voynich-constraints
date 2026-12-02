# `corpora/` — сборка текстов

Запуск из корня репозитория:

```
PYTHONPATH=.pylibs /opt/homebrew/bin/python3.12 scripts/<путь>/<скрипт>.py
```

`PYTHONPATH` нужен только скриптам, которые читают parquet (`corpora/emlap_lemmas.py`).

| файл | что делает |
|---|---|
| `build_device.py` | извлечение подписей → `device/*.tsv` |
| `build_emlap.py` | parquet EMLAP → текст |
| `build_words_xlsx.py` | строит `voynich_words.xlsx` |
| `emlap_lemmas.py` | лемматизация EMLAP (нужен `PYTHONPATH=.pylibs`) |
| `extract.py` | ALTO → текст (cremma, medieval-latin/italian/occitan) |
| `fetch_tractatus.py` | Tractatus de herbis (ancientlibrary) |
