# Стык по разделам

MI последний знак → первый знак, минус перемешанный нуль, по разделам. Разные значения — разные правила на границе слов.

| раздел | строки | токенов | стык |
|---|---|---|---|
| cosmological | circle | 1121 | 0.257 |
| stars | paragraph | 11667 | 0.243 |
| biological | paragraph | 6277 | 0.233 |
| cosmological | paragraph | 710 | 0.220 |
| text_only | paragraph | 2303 | 0.199 |
| zodiac | circle | 969 | 0.181 |
| pharmaceutical | paragraph | 2351 | 0.170 |
| herbal | paragraph | 11614 | 0.140 |
| вся рукопись | — | 39143 | 0.174 |

Слабейший — травник, сильнейший — звёзды и космология (круги).

<!-- provenance -->
*Команда:* `./run -m scripts.analysis.text.sections.boundary_sections` · *HEAD:* `50526da26ed3703257b5e250e11234012ef766f5` · *Дата:* `2026-12-03T17:01:51+03:00` · *Восстановлено:* по git
