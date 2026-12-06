# Основа + окончание; словари разделов

Типов 7045; десять частых окончаний покрывают 68% типов и 82% токенов; основ после снятия окончания — 3311;

| окончаний у основы | основ |
|---|---|
| 1 | 2692 |
| 2 | 305 |
| 3 | 118 |
| 4 | 71 |
| 5 | 53 |
| 6 | 39 |
| 7 | 23 |
| 8 | 10 |

| раздел | слов | типов |
|---|---|---|
| astronomical | 850 | 614 |
| biological | 5952 | 1633 |
| cosmological | 2070 | 1159 |
| herbal | 10801 | 3655 |
| pharmaceutical | 2405 | 1188 |
| stars | 10781 | 3626 |
| text_only | 2185 | 1040 |
| zodiac | 1194 | 800 |

| пара разделов | Jaccard |
|---|---|
| biological / text_only | 0.16 |
| herbal / stars | 0.16 |
| biological / stars | 0.15 |
| cosmological / text_only | 0.15 |
| stars / text_only | 0.13 |
| biological / herbal | 0.13 |
| pharmaceutical / text_only | 0.12 |
| herbal / text_only | 0.12 |

Средний Jaccard между разделами 0.109 против 0.082 при независимом выборе того же объёма.

<!-- provenance -->
*Команда:* `./run -m scripts.analysis.text.sections.stems_sections` · *HEAD:* `8300a6aea73a1062268f42f439095696c87b884a` · *Дата:* `2026-12-03T17:56:50+03:00` · *Восстановлено:* по git
