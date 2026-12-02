# Карта `scripts/`

Запуск из корня репозитория:

```
PYTHONPATH=.pylibs /opt/homebrew/bin/python3.12 scripts/<папка>/<скрипт>.py
```

`PYTHONPATH` нужен только скриптам, которые читают parquet (`emlap_lemmas.py`). Остальные — на любом Python 3.

## `lib/` — общее ядро (не запускается напрямую)

| файл | что делает |
|---|---|
| `voynich_cipher_compare.py` | `metrics()` — восемь чисел в одной реализации; нормализация текста |
| `voynich_decode.py` | обратимая таблица 84 кода (21 буква → 4 слога) + `encode`/`decode` |
| `voynich_device_run.py` | генератор «список + таблица переходов + очередь» из `device/` |
| `voynich_encode.py` | старый необратимый кодировщик (59 слогов на 84 слота) — исторический |
| `voynich_layout.py` | раскладка строк по ширине абзаца (проверка «длины задаёт рисунок») |
| `voynich_roundtrip.py` | сквозной круг «берег → текст» с возвратом пробелов по словарю |
| `voynich_syllables.py` | загрузка рукописи (`S.load_manuscript`), слоговой разбор, генерация слогов |

## `analysis/` — Анализ: измерения и проверки

| файл | что делает |
|---|---|
| `glyph_rebase.py` | все восемь чисел на глифах (31 знак) для рукописи и корпусов |
| `voynich_ab.py` | Currier A/B (перекрёстный перенос, контроль жанра) |
| `voynich_alpha_test.py` | упорядочены ли подписи по инициалу |
| `voynich_baseline.py` | эталонная батарея по корпусам одной функцией |
| `voynich_blind_device.py` | слепой тест устройства (72 конфигурации; чужой источник и self) |
| `voynich_blind_test.py` | слепой тест морфемного кода (обучение/тест раздельно) |
| `voynich_claims.py` | перепроверка заявленных чисел с контролями |
| `voynich_class_bounds.py` | арифметические границы трёх классов шифра |
| `voynich_corpus_check.py` | сверка корпусов между собой |
| `voynich_decisive_test.py` | предсказательный тест «язык или механизм» |
| `voynich_device_tune.py` | ранняя подгонка параметров устройства (черновик) |
| `voynich_device_tune2.py` | сетка C/r/eps/share по пяти метрикам |
| `voynich_device_tune3.py` | то же, но источник — чужой корпус (проверка переноса) |
| `voynich_holdout.py` | проверка на отложенных страницах |
| `voynich_lexicon.py` | открытость словаря (Chao1, накопление типов) |
| `voynich_paragraphs.py` | статистика абзацев (повторы, перекрытия) |
| `voynich_phonotactics.py` | начала/хвосты слогов, кластеры |
| `voynich_queue_sweep.py` | свип «закрытый класс + очередь» |
| `voynich_reset_test.py` | сброс таблицы на начале строки |
| `voynich_section_check.py` | разделы: словарь и его устойчивость |
| `voynich_section_xent.py` | разделы: взаимная информация с разделом |
| `voynich_segment.py` | сегментация сплошного потока по словарю |
| `voynich_source_fit.py` | устройство, построенное из чужого текста |
| `voynich_syll_bound.py` | граница слоговой биекции (односложные типы) |
| `voynich_temper.py` | темперирование таблицы переходов |
| `voynich_tune_cucina.py` | подгонка под Cucina (144 точки) |
| `voynich_within_profile.py` | профиль MI по позициям внутри строки |

## `mechanisms/` — Механизмы: генераторы и шифры-кандидаты

| файл | что делает |
|---|---|
| `voynich_cipher_v2.py` | омофоны равной длины + таблица стыка |
| `voynich_disk_chain.py` | диск с цепным сдвигом указателя |
| `voynich_disk_search.py` | перебор раздач омофонов |
| `voynich_disk_v3.py` | диск омофонов с раздачей по частотам |
| `voynich_list_generator.py` | список + таблица (двухуровневое устройство) |
| `voynich_morpheme.py` | морфемный код (начала/концы отдельным знаком) |
| `voynich_path_final.py` | проход по таблице путей (финальный вариант) |
| `voynich_path_table.py` | таблица путей 12×13 с одной стрелкой |
| `voynich_path_table2.py` | таблица путей с ветвлением |
| `voynich_path_table3.py` | таблица путей с явными адресами 12×12×7 |
| `voynich_rot_cipher.py` | ротация кода по предыдущему слову |
| `voynich_section_generator.py` | генерация по разделам |
| `voynich_shorthand.py` | сокращённое письмо (оборванные окончания, лигатуры) |
| `voynich_trie_gen.py` | генератор по префиксному дереву |
| `voynich_twocol.py` | две колонки из рукописи + чужая середина |
| `voynich_twocomp.py` | двухкомпонентное распределение (IPF) |
| `voynich_twolevel.py` | склейка частых пар vs сжатие алфавита |
| `voynich_twowheel.py` | два колеса по Фанти (счётное + подстановочное) |
| `voynich_wheel.py` | раннее колесо слогов |
| `voynich_wheel_final.py` | финальное колесо (слоги, омофоны, шум на стыке) |
| `voynich_wheel_table.py` | колесо + таблица переходов |
| `voynich_wheelcipher.py` | колесо слогов с маркером гласной |
| `voynich_wordcipher.py` | слово = 1–2 кода из таблицы |

## `corpora/` — Корпуса: сборка текстов

| файл | что делает |
|---|---|
| `build_device.py` | извлечение подписей → `device/*.tsv` |
| `build_emlap.py` | parquet EMLAP → текст |
| `build_voynich_table.py` | строит `voynich_words.xlsx` |
| `emlap_lemmas.py` | лемматизация EMLAP (нужен PYTHONPATH=.pylibs) |
| `extract.py` | ALTO → текст (cremma, medieval-latin/italian/occitan) |
| `fetch_tractatus.py` | Tractatus de herbis (ancientlibrary) |

## `experiments/` — Эксперименты: атаки и разовые опыты

| файл | что делает |
|---|---|
| `voynich_anneal.py` | отжиг отображения «слог → слог» на итальянский |
| `voynich_attack.py` | атака без ключа (кластеры контекстов, привязка к буквам) |
| `voynich_boundary_codes.py` | таблица стыка на кодах |
| `voynich_cipher_test.py` | ранний тест схем шифра |
| `voynich_crack_crib.py` | взлом нашего шифра известным текстом (крибом) |
| `voynich_crack_self.py` | взлом нашего шифра статистикой |
| `voynich_crack_self2.py` | то же, другой инициализацией |
| `voynich_edge_decode.py` | расшифровка по краям слов |
| `voynich_lm_probe.py` | n-граммные языковые модели, диагностика невиденных n-грамм |
| `voynich_mlx_probe.py` | нейросетевой зонд на MLX (char-трансформер) |
| `voynich_real_attack.py` | атака на настоящую рукопись |
| `voynich_simon_crib2.py` | криб по именам Simon of Genoa (буквенный отжиг) |
| `voynich_simon_syll.py` | криб по именам Simon of Genoa (слоговой отжиг) |
| `voynich_syllabary_simple.py` | простейший силлабарий (N частых слогов) |

---

## Правило

Скрипт без записи в `results/` результатом не считается; запись без скрипта — тоже (см. `docs/PROTOCOL.md`).
