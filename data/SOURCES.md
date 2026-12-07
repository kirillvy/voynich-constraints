# Источники данных

Все тексты в `third_party/` — чужие. Мы их не публикуем: файлы лежат только локально,
в git их нет. Здесь — откуда взято, на каких условиях и как получить заново.
Колонка «лицензия» заполнена там, где условие известно; «уточнить» значит, что мы
не нашли явной лицензии и файл нельзя перепубликовать.

## Рукопись

| файл | источник | лицензия | как получить |
|---|---|---|---|
| `timm_selfcitation.txt` | вывод SelfCitationTextGenerator v1.0.1 (Timm), 4300 строк, seed 19 | MIT (Zenodo 10.5281/zenodo.2531632) | `scripts/experiments/probes/letters/timm_selfcitation.py`; 38 833 слова |
| `tanach_hebrew.txt` | ТаНаХ, OSHB (WLC), без огласовок, конечные формы сведены | CC BY 4.0 | `./run -m scripts.corpora.fetch_hebrew`; 306 801 слово, sha256 bc682c04… |
| `eva_lines.jsonl` | ZL-транслитерация (R. Zandbergen, voynich.nu), разбор на строки | уточнить (для исследований) | скачать ZL3b-n.txt с voynich.nu, разобрать в jsonl (`scripts/corpora/build_zl.py`) |

## Справочники

| файл | источник | лицензия | как получить |
|---|---|---|---|
| `HANDBOOK_OF_LATIN_PHONETICS_LAS.txt` | T. Spinelli, *Handbook of Latin Phonetics* (2023), DOI [10.17630/19ce37ba-2d35-4920-bd7f-6287977de369](https://doi.org/10.17630/19ce37ba-2d35-4920-bd7f-6287977de369); словарь с делением на слоги в `[áb-di-co]` | CC BY (подтверждено владельцем) | файл от владельца, в git не идёт; 5 758 слов с эталонным делением |

| `bonvesin.txt` | Bonvesin de la Riva, «Liber di Tre Scritti» (ломбардский, XIII в.), локальная копия текста | public domain; источник — локальная копия (`/tmp/bonvesin.txt`), в git не входит | — |
| `middle_english.txt` | «Selections from Early Middle English, 1130–1250», ред. J. Hall (Project Gutenberg 26413, public domain); тексты для проверки версии Vatne — это среднеанглийский или нет | public domain (Gutenberg) | `curl -sL https://www.gutenberg.org/files/26413/26413-8.txt`, затем `me_letters.py` разворачивает `[Gh]`/`[þ/]` |
| `quinte_essence.txt` | «The Book of Quinte Essence» (XV в., `lang="enm"`), Project Gutenberg 17179 | public domain (Gutenberg) | `curl -sL https://www.gutenberg.org/cache/epub/17179/pg17179-images.html`, текст из `class="maintext"`; 16 611 слов |
| `two_cookery_books.txt` | «Two Fifteenth-Century Cookery-Books» (Harleian MS 279, ок. 1420; MS 4016, ок. 1450), изд. T. Austin, 1888; Corpus of Middle English Prose and Verse (Мичиганский университет) | public domain (издание 1888) | PDF сохранён в `docs/research/papers/`; разбор pypdf, 51 897 слов |
| `forme_of_cury.txt` | «The Forme of Cury» (1390), Project Gutenberg 8102, текст из `id="idNNNNN"` | public domain (Gutenberg) | `curl -sL https://www.gutenberg.org/cache/epub/8102/pg8102-images.html`, только строки-рецепты; 2 998 слов |

| `stresyl.zip` | S. Sulpizio, G. Spinelli, C. Burani, *STRESYL: An Italian Stress-in-Syllables database for reading research*, Written Language & Literacy 20(1), 80–103 (2017), DOI [10.1075/wll.20.1.05sul](https://doi.org/10.1075/wll.20.1.05sul); словоформы с фонологическим слогоделением и ударением | лицензии нет (all rights reserved); файл только локально, перепубликация запрещена | файл от владельца, в git не идёт (`data/third_party/`); 51 172 словоформы |

## Корпуса

| файл | источник | лицензия | как получить |
|---|---|---|---|
| `dante.txt` | Divina Commedia, Project Gutenberg #1000 | public domain (текст) | `fetch_all.py` |
| `cucina.txt` | Libro della cucina del sec. XIV, Gutenberg #33954 | public domain | `fetch_all.py` |
| `martino_clean.txt` | Maestro Martino, Libro de arte coquinaria (транскрипция ConstiDami на GitHub) | уточнить (репозиторий) | `fetch_all.py` |
| `martino.txt`, `martino_epub.txt` | то же в издании Faccioli 1966 (EPUB) | **не свободно** (издание XX в.) | вручную; в git не кладём |
| `frati.txt` | Libro di cucina (ed. Frati 1899), страница uni-giessen.de | public domain (издание) | `fetch_all.py` |
| `occit.txt` | HTRomance-Project/medieval-occitan (ALTO) | уточнить (репозиторий) | `fetch_all.py` |
| `medit.txt`, `medlat.txt` | HTRomance-Project/medieval-italian, medieval-latin (ALTO) | уточнить (репозиторий) | `fetch_all.py` |
| `tractatus.txt` | Tractatus de herbis, текст с ancientlibrary.net | уточнить (издание) | `fetch_all.py` |
| `summa_perfectionis.txt` | Summa perfectionis (изд. W. Newman) | **не свободно** (издание) | вручную из PDF владельца; в git не кладём |
| `almagesti_minor.txt` | Anonymous, Almagesti minor (6 книг), ancientlibrary.net | CC BY-SA (текст Perseus) | вручную: `curl` ancientlibrary.net/anonymous-almagesti-minor/{1..6}/, взять `<span class="w">` |
| `manilius.txt` | Manilius, Astronomica (5 книг), The Latin Library | public domain (текст) | вручную: `curl` thelatinlibrary.com/manilius{1..5}.html, снять HTML |
| `pliny.txt` | Plinius, Naturalis historia | public domain (текст) | уточнить источник загрузки |
| `cato.txt` | Cato, De agri cultura | public domain (текст) | уточнить источник загрузки |
| `latin.txt` | Caesar, Bellum Gallicum | public domain (текст) | уточнить источник загрузки |
| `antidot.txt` | латинский антидотарий (поток букв без пробелов) | уточнить | вручную |
| `emlap.txt`, `emlap_early.txt` | EMLAP (Leipzig), латинская алхимия 1515–1648 | уточнить (корпус) | вручную: parquet + сборка `build_emlap.py` |
| `lorem.txt` | lipsum.com (60 абзацев) | свободно | `fetch_all.py` |

## Наше (в git)

| файл | что |
|---|---|
| `corpora/surzhyk.txt` | синтетический суржик латыни и венето, собран нами |
| `device/*.tsv` | устройство v1: список, переходы, длины, колесо, ширины строк; собирает `scripts/corpora/build_device.py` |
| `images/labels.tsv` | 234 подписи фармацевтического раздела, класс объекта |
| `images/*.tsv` | привязка сканов, рамки, вердикты и bbox — ручная разметка, см. `images/README.md` |
| `words/vocabulary.tsv`, `words/decompositions.tsv` | словарь и выбранные разборы на слоги; пишут ноутбуки 01/01b (ADR-0013) |
| `words/jar_interpretations.tsv`, `words/jar_pairs.tsv` | интерпретации подписей банок (ADR-0011) |
| `words/word_parts.tsv` | механический разбор травника на части (ADR-0014) |
| `external/botanical_list.json` | список отождествлений растений (Sherwood/Scott/D.) |
| `external/plant_identifications.tsv` | свод определений растений: Vatne 2022, Tucker/Talbert 2013 (HerbalGram 100), botanical_list; 291 строка |
| `external/vatne_names.tsv` | «A list of the Names…» Vatne 2022: folio, cipher, translit, EVA, найден ли на странице/в начале строки; 226 строк |
| `external/simon_names.tsv`, `external/simon_items.tsv`, `external/simon_items.txt`, `external/simon_plants.txt` | имена из Simon of Genoa и исходный список |
| `external/tractatus_titles.tsv` | названия статей Tractatus de herbis из оглавления (441); текст не перепубликуется |
| `external/v101_alphabet.tsv` | соответствия v101 ↔ EVA, основные знаки |
| `notes/summa_perfectionis.md` | заметка о сборке текста Суммы |

## Если данных нет

`lib/corpus.py` скажет, какого файла не хватает и откуда его взять. Скрипты без
данных не запускаются — это ожидаемо и не считается поломкой.
