# Пересечение словарей разделов

| раздел | типов |
|---|---|
| herbal | 3641 |
| pharmaceutical | 1183 |
| astronomical | 608 |
| zodiac | 795 |
| cosmological | 1142 |
| biological | 1628 |
| stars | 3619 |
| text_only | 1025 |

## Сколько разделов делят тип

| носителей | типов |
|---|---|
| 1 | 7197 |
| 2 | 1000 |
| 3 | 425 |
| 4 | 254 |
| 5 | 162 |
| 6 | 88 |
| 7 | 65 |
| 8 | 45 |

## Парные пересечения (Jaccard)

| | herbal | pharmaceutical | astronomical | zodiac | cosmological | biological | stars | text_only |
|---|---|---|---|---|---|---|---|---|
| herbal | 1.000 | 0.116 | 0.069 | 0.067 | 0.109 | 0.126 | 0.155 | 0.119 |
| pharmaceutical | 0.116 | 1.000 | 0.104 | 0.096 | 0.119 | 0.100 | 0.101 | 0.121 |
| astronomical | 0.069 | 0.104 | 1.000 | 0.097 | 0.119 | 0.072 | 0.062 | 0.097 |
| zodiac | 0.067 | 0.096 | 0.097 | 1.000 | 0.117 | 0.072 | 0.071 | 0.090 |
| cosmological | 0.109 | 0.119 | 0.119 | 0.117 | 1.000 | 0.118 | 0.108 | 0.143 |
| biological | 0.126 | 0.100 | 0.072 | 0.072 | 0.118 | 1.000 | 0.150 | 0.158 |
| stars | 0.155 | 0.101 | 0.062 | 0.071 | 0.108 | 0.150 | 1.000 | 0.127 |
| text_only | 0.119 | 0.121 | 0.097 | 0.090 | 0.143 | 0.158 | 0.127 | 1.000 |

## Общие типы по парам, топ

| типов | пара |
|---|---|
| 975 | herbal — stars |
| 685 | biological — stars |
| 591 | herbal — biological |
| 523 | stars — text_only |
| 501 | herbal — pharmaceutical |
| 496 | herbal — text_only |
| 469 | herbal — cosmological |
| 464 | cosmological — stars |
| 440 | pharmaceutical — stars |
| 362 | biological — text_only |

## Самые частые носители

| носители | типов |
|---|---|
| herbal | 2220 |
| stars | 2155 |
| biological | 756 |
| pharmaceutical | 558 |
| cosmological | 502 |
| zodiac | 397 |
| text_only | 364 |
| astronomical | 245 |
| herbal, stars | 219 |
| biological, stars | 138 |

<!-- provenance -->
*Команда:* `./run -m scripts.analysis.text.sections.section_vocab_overlap` · *HEAD:* `aaf1c6a2f1913409fde9efc53a326052e996e21e` · *Дата:* `2026-12-03T18:07:35+03:00` · *Восстановлено:* по git
