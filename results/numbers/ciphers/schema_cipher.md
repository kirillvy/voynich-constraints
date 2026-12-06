# Телеграфная схема статьи через шифраторы

Статья DE AGARICO: 338 слов, после удаления служебных — 231;
в шифратор уходят первые 80 (слоты «свойство → где → вид → применение»).

## Вход

```
agarico agaricus calidus siccus secundo gradu agaricus fungus crescens radicem abietis crescit maxime lumbardia due species scilicet masculinum femininum femininum melius habet rotundam formam desiccatur fit albissimum masculinum habet substantiam oblongam adeo album femininum album frangibile leue habet quosdam tuberositates intus quedam frustula quasi diuisa masculum habet adeo frangibile continuum album leuitas tantum potest esse bonitate manibus tractatur facilissime puluerizatur manus inde puluerizata bonitate potest conseruari quatuor annos multa efficacia principaliter purgat flegma secundo melancolia cotidianam quartanam flegmate naturali ponatur
```

## Числа

| вариант | слов | типы | гапакс | длина | h2 | прод. | топ-10 | внутри | стык | вне ядра |
|---|---|---|---|---|---|---|---|---|---|---|
| замена, режим letter | 291 | 213 | 73.2% | 6.32 | 2.28 | 10.4 | 40.1% | 1.57 | 0.083 | **5** |
| замена, режим plus1 | 291 | 175 | 60.6% | 6.23 | 2.31 | 9.0 | 38.9% | 1.62 | 0.151 | **2** |
| ротор rot_cipher | 80 | 76 | 94.7% | 22.25 | 2.31 | 7.4 | 39.2% | 1.46 | 0.676 | **4** |
| wheel_cipher | 80 | 64 | 82.8% | 3.96 | 2.83 | 7.3 | 18.7% | 1.41 | 0.943 | **6** |

Рукопись (EVA): 7045 | 68.0% | 4.98 | 2.32 | 8.2 | 35.6% | 1.67 | 0.164.

Нуль: те же слоты обычной прозой (латинские слова как есть) — типы 6298, гапакс 68.0%, длина 4.95, h2 2.34, прод. 8.2, топ-10 35.1%, внутри 1.66, стык 0.156.

## Весь травник без служебных слов (30 000 слов входа)

| вариант | слов | типы | гапакс | длина | h2 | прод. | топ-10 | внутри | стык | вне ядра |
|---|---|---|---|---|---|---|---|---|---|---|
| замена letter | 30000 | 1110 | 8.2% | 6.38 | 2.32 | 11.6 | 40.0% | 1.51 | 0.060 | **5** |
| замена plus1 | 30000 | 580 | 5.9% | 6.37 | 2.33 | 9.9 | 39.5% | 1.54 | 0.125 | **2** |
| ротор | 30000 | 12452 | 63.5% | 21.98 | 2.32 | 11.5 | 39.7% | 1.43 | 0.001 | **4** |

## Вердикт

Лучший вариант — «замена, режим plus1»: вне ядра 2 из 7 (hapax, length). Телеграфный вход сам по себе числами рукопись не объясняет; главный блок — длина: наши коды дают 6,3–6,4 знака на слово против 4,98 у рукописи, а режим letter сдувает словарь (1 110 типов на 30 000 слов вместо 7 045). Чтобы длина сошлась, коды должны быть короче или несколько кодов сливаться в один знак — это уже не подстановка, а сжатие.

<!-- provenance -->
*Команда:* `./run -m scripts.experiments.cribs.codes.schemes.schema_cipher` · *HEAD:* `e8ecb684e8a18978ecafd173d91ac848bd0f009a` · *Дата:* `2026-12-03T16:38:17+03:00` · *Восстановлено:* по git
