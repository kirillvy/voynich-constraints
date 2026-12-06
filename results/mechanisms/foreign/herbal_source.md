# Шифр на травяной латыни

Источник — Cucina + Martino (11 645 слов, как травник рукописи).

| q | типы | гапакс | длина | h2 | продолж. | топ-10 | внутри |
|---|---|---|---|---|---|---|---|
| 0.05 | 4187 | 75.1 | 4.94 | 2.22 | 7.98 | 35.5 | 1.68 |
| 0.1 | 4558 | 77.1 | 4.84 | 2.34 | 8.82 | 34.7 | 1.62 |
| 0.15 | 4803 | 78.2 | 4.74 | 2.45 | 9.60 | 34.0 | 1.57 |
| травник | 3 324 | 68,7 | 4,77 | 2,40 | 7,98 | 35,66 | 1,60 |

**Как воспроизвести таблицу.**

```bash
./run -m scripts.experiments.cribs.herbal.herbal_source  # все строки-варианты
./run -m scripts.analysis.numbers.herbal_target  # цель «травник»
```


Вывод: травяная латынь лучше Трактата по продолжениям и стыку
(7,98 против 8,44 при цели 7,98), но типы выше на 8% и длина ниже
на 5%. h2 подтягивается только вместе с продолжениями (q=0,15).

## Как выглядит травник, закодированный в него

Мартино, q=0,05, семя 0:

```
ch omshim qosh in olgamch or olee orqody inorqo olqo iram alsh ch inom dyamor qoimin
amim dy imeech dyircharchar chqo ardyim alar orin ch eearshomch irom qo olir alqoalalar
```

Рукопись, травник (для сравнения):

```
kchsy.chydaiin.ol.o,l,tchey.char.cfhar,am
yteey.char.or.ochy.dcho.lkody.okodar.chody
da,ckhy.ckhockhy.shy.dksheey.cthy.kotchody.dal
```

Форма слов похожа: короткие блоки по 1–3 знака и длинные цепочки пар.
Отличие — в рукописи больше одиночных знаков и точек-разделителей;
наш код почти не даёт «пустых» слов из одного знака.

<!-- provenance -->
*Команда:* `./run -m scripts.experiments.cribs.herbal.herbal_source` · *HEAD:* `4dd0af1e22db7d068e175703eeb9f3c948dc6129` · *Дата:* `2026-12-04T12:00:12+03:00` · *Восстановлено:* по git
