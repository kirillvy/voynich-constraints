# Три пары пулов по 20 слов

Проверка согласованной замены: паросочетание 20×20, буква → знак —
функция, длины слов равны. До трёх решений, до 400 000 узлов.

## травник — Tractatus

Рукопись: `daiin`, `chol`, `chor`, `s`, `shol`, `dar`, `or`, `dy`, `chy`, `cthy`, `dain`, `sho`, `aiin`, `chey`, `ol`, `shor`, `chedy`, `okaiin`, `ar`, `shy`

Латынь: `mire`, `quia`, `decoctionis`, `uirtutem`, `postea`, `oleo`, `suco`, `dicitur`, `aceto`, `dragm`, `calida`, `melle`, `bene`, `qui`, `hoc`, `sed`, `potest`, `puluere`, `radix`, `uero`

Решений: **0**, узлов: 1.

## звёзды+астрономия — Альмагест

Рукопись: `chedy`, `qokeey`, `aiin`, `ar`, `qokeedy`, `daiin`, `qokaiin`, `shedy`, `chey`, `qokain`, `okeey`, `okaiin`, `al`, `ol`, `otaiin`, `shey`, `okain`, `cheey`, `oteey`, `chol`

Латынь: `medium`, `tempus`, `gradus`, `sed`, `centrum`, `e`, `proportio`, `propter`, `de`, `ut`, `d`, `equalis`, `uel`, `sunt`, `equales`, `motum`, `linea`, `minuta`, `epicicli`, `arcum`

Решений: **0**, узлов: 3.

## общие всех разделов — общие трёх жанров

Рукопись: `daiin`, `chedy`, `ol`, `chol`, `aiin`, `qokeey`, `chey`, `dar`, `or`, `ar`, `shey`, `s`, `dal`, `dy`, `okeey`, `al`, `cheey`, `cheol`, `oteey`, `okal`

Латынь: `et`, `in`, `est`, `ad`, `cum`, `per`, `ex`, `quod`, `non`, `de`, `a`, `ut`, `si`, `que`, `qui`, `uel`, `uero`, `sunt`, `hoc`, `sed`

Решений: **0**, узлов: 1.

## Вывод

Если верных пар нет, поиск даёт 0 при тысячах узлов; если есть —
согласованная карта находится. Это дешёвая проверка гипотезы
«топ-слова соответствуют дословно», без перебора 1200 вариантов.

<!-- provenance -->
*Команда:* `./run -m scripts.experiments.cribs.control.crib_three_pools` · *HEAD:* `e8a6beb4de2e1a55f4d0f655efe80855d2a7f7c2` · *Дата:* `2026-12-07T00:07:28+03:00`
