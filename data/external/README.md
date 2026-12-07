# data/external — внешние списки, приведённые к таблице

Здесь лежат данные из чужих источников, которые нам нужны для крибов и сопоставлений.
Тексты изданий сюда не кладутся (они в `data/third_party/`, и то не всегда):
в git попадают только короткие списки имён и соответствий. Происхождение — в
`data/SOURCES.md`.

## Симон Генуэзский (`simon_items.txt`, `simon_items.tsv`, `simon_names.tsv`, `simon_plants.txt`)

- `simon_items.txt` — исходный список «Голова: синоним1, синоним2», по строке на голову.
- `simon_items.tsv` — `name, group, kind`: 2489 имён и синонимов, собирает
  `scripts/analysis/annotations/simon_items.py`.
- `simon_names.tsv` — имена, выбранные для криба по банкам (89 латинских названий).
- `simon_plants.txt` — список растений Симона, как в источнике.

## Tractatus de herbis (`tractatus_titles.tsv`)

Названия статей из оглавления: `order, title, name, group, kind, line, source` —
441 статья, 440 уникальных имён. Собирает
`scripts/analysis/annotations/tractatus_titles.py`. Это **не** перевод и не текст
статей: только внешний список названий для криба по банкам (ADR-0011).

## Отождествления растений (`botanical_list.json`)

127 названий растений для фолио 1r–101v1 (отождествления Sherwood / Scott / D.).
Используется в линии формы корня (ADR-0017): имена подставляются к травнику,
а не читаются из подписи.

`plant_identifications.tsv` — свод всех трёх наборов: Vatne 2022 (127 фолио),
Tucker & Talbert 2013 (37, HerbalGram 100) и `botanical_list.json`. Колонки:
`source, folio, taxon, common, local_name, other_names, note`; 291 строка,
138 фолио. Согласие по genus — 5–16% (ADR-0029): как криб наборы не годятся.

`vatne_names.tsv` — таблица имён из «A list of the Names…» (Vatne 2022):
`folio, cipher, translit, eva, in_page, at_line_start`; 226 строк. Шифр переведён
в EVA по `v101_alphabet.tsv`; флаги пересчитывает
`scripts/experiments/cribs/plants/vatne_names.py`.

## Алфавит v101 (`v101_alphabet.tsv`)

`v101, eva, raw, family, note` — соответствия транслитерации Glen Claston (v101)
и EVA. Источник: [voynichtranscription.co.uk/mappings.php](https://voynichtranscription.co.uk/mappings.php).

Полный каталог — 283 строки (140 raw-знаков); в файл внесены только основные знаки,
нужные для слогов словаря (`ch → 1`, `sh → 2`, `iin → m`, `qo → 4o`). Редкие
варианты одного знака не нужны: они различают почерк, а не слог. Сборка слогов —
`scripts/analysis/annotations/v101_map.py` → `results/numbers/rebase/v101_map.md`.

## Печатные страницы «Nuovo metodo» (`nuovo_metodo.tsv`)

`folio, author, title, note` — что за текст на отсканированных печатных страницах
(не растительные отождествления). 10 фолио: Canones universales (Псевдо-Мезуэ /
Мезуэ), De simplicium medicamentorum (Гален), Antidotarium (Разес), фрагменты.
`f12v` — текст есть, имени не видно. Сделано по текстовому слою PDF (AmFu 000633251);
если есть факсимиле, сверяются четыре строки — `f9r`, `f12v`, `f17r`, `f18r`.
