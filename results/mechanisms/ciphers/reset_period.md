# Счётчик: сквозной или с начала абзаца

| сброс каждые | типы | гапакс | длина | h2 | продолж. | топ-10 | внутри |
|---|---|---|---|---|---|---|---|
| сквозной | 4106 | 77.6 | 5.07 | 2.23 | 8.04 | 35.4 | 1.66 |
| 10 | 3690 | 71.8 | 5.06 | 2.24 | 7.89 | 35.8 | 1.67 |
| 20 | 3856 | 72.7 | 5.06 | 2.24 | 8.03 | 35.8 | 1.67 |
| 30 | 3945 | 74.6 | 5.06 | 2.24 | 8.10 | 35.6 | 1.66 |
| 40 | 3963 | 74.6 | 5.06 | 2.23 | 8.04 | 35.5 | 1.67 |
| травник | 3 324 | 68,7 | 4,77 | 2,40 | 7,98 | 35,66 | 1,60 |

**Как воспроизвести таблицу.**

```bash
./run -m scripts.experiments.cribs.control.reset_period  # все строки-варианты
./run -m scripts.analysis.numbers.herbal_target  # цель «травник»
```


## Семя по строкам (травяная латынь, 11 645 слов)

Абзац начинается с нуля; каждая строка сдвигает метку на k.

| сдвиг за строку | типы | гапакс | длина | h2 | продолж. | топ-10 | внутри |
|---|---|---|---|---|---|---|---|
| +1 | 3761 | 69.9 | 4.87 | 2.20 | 7.66 | 35.8 | 1.69 |
| +2 | 3833 | 70.0 | 4.85 | 2.22 | 7.92 | 35.5 | 1.68 |
| +5 | 3849 | 70.4 | 4.86 | 2.22 | 7.85 | 35.7 | 1.68 |
| травник | 3 324 | 68,7 | 4,77 | 2,40 | 7,98 | 35,66 | 1,60 |

Лучший сдвиг +2: типы 3 833 против 3 324, продолжения 7,92 против 7,98;
длина 4,85 против 4,77 — структурная разница, не счётчик.

## Пример: травник, сдвиг +2 за строку

```
arhim al imshom qoqoamchom orolor ch ch shinalor chimom olaror alchqo omchqo ch ollolal chkol corchor amin ollqoeeee ch ominqoinom ee amom arir eeeeom in irom dyomor alomomor iralqo eeee omirar imch imar am alir aree ol inor irim eeir
```

Для сравнения — рукопись:

```
kchsy.chydaiin.ol.o,l,tchey.char.cfhar,am
yteey.char.or.ochy.dcho.lkody.okodar.chody
da,ckhy.ckhockhy.shy.dksheey.cthy.kotchody.dal
```

<!-- provenance -->
*Команда:* `./run -m scripts.experiments.cribs.control.reset_period` · *HEAD:* `e8a6beb4de2e1a55f4d0f655efe80855d2a7f7c2` · *Дата:* `2026-12-07T00:07:28+03:00`
