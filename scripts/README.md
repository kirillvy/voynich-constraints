# Скрипты

Запускать **из корня репозитория** (скрипты читают `data/`, пишут `results/`).
Пути к общим модулям решает bootstrap в первых строках каждого файла — он добавляет
`scripts/lib/` в `sys.path` и умеет находить модули из других подпапок.

Протокол проверки новой идеи — [`docs/PROTOCOL.md`](../docs/PROTOCOL.md).

## Где что лежит

| папка | что там | правило |
|---|---|---|
| `lib/` | общие модули, которые импортируют остальные | менять осторожно: это база всех чисел |
| `analysis/` | измерения и проверки: батареи, тесты, профили | сюда кладут новые проверки |
| `mechanisms/` | генераторы и шифры: то, что порождает текст | каждая схема — отдельный файл, вывод — слова |
| `corpora/` | сборка корпусов из внешних источников | результат кладётся в `data/` |
| `experiments/` | разовые прогоны: атаки, отжиг, крибы | не переиспользуется, но хранится |

## Точки входа (то, что нужно запускать чаще всего)

| что | команда | что даёт |
|---|---|---|
| эталонная батарея | `python3 scripts/analysis/voynich_baseline.py` | восемь чисел для рукописи и всех корпусов |
| проверка утверждений | `python3 scripts/analysis/voynich_claims.py` | таблица «утверждение против контроля» |
| сборка устройства | `python3 scripts/corpora/build_device.py` | `device/*.tsv` из рукописи |
| прогон устройства | `python3 scripts/lib/voynich_device_run.py` | текст устройства + его числа |
| шифр и декодер | `python3 scripts/lib/voynich_decode.py` | обратимая таблица 84 кода |
| пересчёт на глифах | `python3 scripts/analysis/glyph_rebase.py` | те же числа на 31-знаковом алфавите |
| слепой тест механизма | `python3 scripts/analysis/voynich_blind_test.py` | обучающие и тестовые числа раздельно |

## lib/ (7)

`voynich_syllables.py` — загрузка рукописи, слоговой разбор, генерация.
`voynich_cipher_compare.py` — `metrics()`: восемь чисел; кодировщики.
`voynich_decode.py` — обратимая таблица 84 кода, `encode/decode`.
`voynich_encode.py` — старый кодировщик (необратимый, оставлен для истории).
`voynich_roundtrip.py` — полный круг «текст → шифр → текст» с возвратом пробелов.
`voynich_layout.py` — раскладка строк по ширине абзаца.
`voynich_device_run.py` — генератор «список + таблица + очередь».

## analysis/ (24)

`voynich_baseline.py` — эталонная батарея (одна выгрузка, все корпуса).
`voynich_claims.py` — проверка заявленных чисел против контролей.
`voynich_class_bounds.py` — арифметические границы трёх классов (слог/буква/слово).
`voynich_syll_bound.py` — граница слоговой биекции.
`voynich_alpha_test.py` — алфавитный порядок подписей.
`voynich_carrier_test.py` — проверка «носителя» на рукописи.
`voynich_reset_test.py` — сброс таблицы на границе строки.
`voynich_within_profile.py` — профиль связи по позициям внутри строки.
`voynich_decay.py` — затухание связи по позициям.
`voynich_temper.py` — темперирование таблицы переходов.
`voynich_queue_sweep.py` — свип закрытого класса и возврата слов.
`voynich_device_tune.py`, `voynich_device_tune2.py`, `voynich_device_tune3.py` — подгонка и перенос на чужие корпуса.
`voynich_tune_cucina.py`, `voynich_tune_emlap.py`, `voynich_tune_nouns.py` — подгонка под конкретные корпуса.
`voynich_holdout.py` — проверка на отложенных страницах.
`voynich_source_fit.py` — устройство из чужого текста.
`voynich_segment.py` — сегментация сплошного потока по словарю.
`voynich_decisive_test.py` — предсказательный тест «язык или механизм».
`voynich_phonotactics.py` — начала/хвосты слогов.
`voynich_lexicon.py` — открытость словаря.
`voynich_paragraphs.py` — статистика абзацев.
`voynich_section_check.py`, `voynich_section_xent.py` — разделы.
`voynich_corpus_check.py` — сверка корпусов (оверлап, OCR, объёмы).
`voynich_ab.py` — Currier A/B.
`glyph_rebase.py` — пересчёт всех чисел на глифах.
`voynich_blind_test.py` — слепой тест (4 обучающих / 4 тестовых числа).

## mechanisms/ (22)

Колесо и таблица: `voynich_wheel.py`, `voynich_wheel_final.py`, `voynich_wheel_table.py`,
`voynich_path_table.py`, `voynich_path_table2.py`, `voynich_path_table3.py`, `voynich_path_final.py`.
Диск омофонов: `voynich_disk_v3.py`, `voynich_disk_search.py`, `voynich_disk_chain.py`.
Двухуровневые: `voynich_twolevel.py`, `voynich_twocomp.py`, `voynich_twocol.py`, `voynich_twowheel.py`.
Списки и разделы: `voynich_list_generator.py`, `voynich_section_generator.py`, `voynich_trie_gen.py`.
Шифры: `voynich_cipher_v2.py`, `voynich_cipher_test.py`, `voynich_wordcipher.py`,
`voynich_wheelcipher.py`, `voynich_rot_cipher.py`, `voynich_shorthand.py`.
`voynich_morpheme.py` — морфемный код (начала/концы отдельным знаком).

## corpora/ (6)

`extract.py` — ALTO → текст (cremma, medit, medlat, occit).
`build_emlap.py` — EMLAP → текст.
`emlap_lemmas.py` — леммы и POS из parquet EMLAP.
`build_device.py` — устройство из рукописи в `device/`.
`build_voynich_table.py` — таблица словоформ в xlsx.
`fetch_tractatus.py` — Tractatus de herbis с ancientlibrary.net.

## experiments/ (14)

`voynich_anneal.py` — отжиг отображения глифов на итальянский.
`voynich_attack.py` — атака без ключа (кластеры).
`voynich_real_attack.py` — атака на настоящую рукопись.
`voynich_crack_self.py`, `voynich_crack_self2.py` — взлом своего шифра статистикой.
`voynich_crack_crib.py` — взлом своего шифра крибом.
`voynich_simon_crib2.py`, `voynich_simon_syll.py` — криб по именам Simon of Genoa.
`voynich_edge_decode.py` — расшифровка по краям слов.
`voynich_syllabary_simple.py` — простейший силлабарий.
`voynich_boundary_codes.py` — таблица стыка на кодах.
`voynich_lm_probe.py`, `voynich_mlx_probe.py` — языковые модели.
`voynich_cipher_test.py` — ранний тест схем.
