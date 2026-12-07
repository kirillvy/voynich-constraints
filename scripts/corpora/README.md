# `scripts/corpora` — сборка данных

Запуск из корня: `./run -m scripts.corpora.<имя>`.

| файл | что делает |
|---|---|
| `build_device.py` | собрать data/device/*.tsv из рукописи (список, таблица, длины, ширины) |
| `build_emlap.py` | parquet EMLAP → data/emlap.txt (тяжёлый, нужен python 3.15 из `.venv` + pyarrow) |
| `build_words_xlsx.py` | словоформы и аффиксы рукописи → voynich_words.xlsx |
| `emlap_lemmas.py` | леммы и части речи EMLAP → results/raw/emlap_lemmas.tsv (нужен pandas) |
| `extract.py` | ALTO-разметка HTRomance → текст (medit.txt / medlat.txt) |
| `fetch_all.py` | скачать всё, что качается автоматически; печатает список ручного |
| `fetch_tractatus.py` | страницы ancientlibrary.net → data/tractatus.txt |
| `german.py` | библиотека Augustana → data/third_party/oswald_tyrol.txt, mhg_parzival.txt (немецкий/тирольский тест) |
