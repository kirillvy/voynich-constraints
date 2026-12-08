# Зачины строк по разделам и диалектам

## Вопрос

Один ли инвентарь зачинов у разделов и у Currier A/B, или у каждого свой?

## Предсказание

Если зачины — формулы, у разделов будут частично совпадать, частично
различаться; A/B, возможно, различаются сильнее.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/openers.py`: первое слово каждой строки-абзаца,
разбивка по (раздел, Currier), топ-5 и доля топ-5.

## Числа

| раздел / Currier | строк | разных | топ-5 | зачины |
|---|---|---|---|---|
| astronomical / ? | 56 | 56 | 9% | teeodaiin 1, daiir 1, ycheo 1, cheodaiin 1, opodchol 1 |
| biological / B | 745 | 361 | 13% | qokeedy 23, sol 23, qokain 21, daiin 17, dshedy 16 |
| cosmological / B | 74 | 66 | 15% | tol 3, sain 2, daiin 2, or 2, tchedy 2 |
| herbal / A | 1225 | 687 | 9% | daiin 42, sho 28, or 15, qotchy 15, qokchy 12 |
| herbal / B | 377 | 281 | 11% | daiin 17, saiin 6, dar 6, tar 6, y 5 |
| pharmaceutical / A | 224 | 166 | 13% | daiin 13, dar 6, tol 4, sol 4, qokol 3 |
| stars / A | 80 | 74 | 14% | daiin 3, todal 2, y 2, tol 2, taiin 2 |
| stars / B | 1084 | 648 | 13% | daiin 48, y 30, saiin 26, dain 20, sain 19 |
| text_only / B | 198 | 159 | 12% | daiin 7, qokaiin 6, saiin 4, sair 3, shor 3 |

Общий топ-10: daiin 158, y 65, saiin 56, dain 49, dar 37, sol 36, sain 35, qokeey 32, or 32, qokeedy 32.

## Итог

Смотреть, совпадают ли зачины между разделами: общий зачин = общая формула,
разные = раздел диктует свой набор.

<!-- provenance -->
*Команда:* `./run -m scripts.experiments.classes.openers` · *HEAD:* `c31583cb0eccd7a9881eb0883e09c05147a7f9d1` · *Дата:* `2026-12-08T15:05:15+03:00`
