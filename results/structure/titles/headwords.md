# Заголовки записей: регистр и общая основа

Гипотеза: текст — каталог с базой из ~200 имён, к которым по ходу
добавляли слова свойств. Следствия и предсказания записаны в docstring
`scripts/analysis/text/lexicon/headwords.py`.

## Регистр заголовков по разделам

| раздел | абзацев | 1-е слово: длина | гапакс | на o | на q | тело: длина | тело: на o |
|---|---|---|---|---|---|---|---|
| astronomical | 17 | 6.41 | 100% | 29.4% | 0.0% | 4.94 | 22.2% |
| biological | 29 | 6.24 | 96% | 6.9% | 13.8% | 4.97 | 21.2% |
| cosmological | 22 | 5.41 | 90% | 31.8% | 0.0% | 4.90 | 21.4% |
| herbal | 126 | 6.06 | 96% | 3.2% | 0.0% | 4.73 | 17.5% |
| pharmaceutical | 36 | 5.94 | 94% | 0.0% | 8.3% | 4.90 | 22.0% |
| stars | 25 | 6.08 | 96% | 0.0% | 0.0% | 5.20 | 22.7% |
| text_only | 6 | 7.67 | 100% | 0.0% | 0.0% | 4.90 | 22.1% |

## Весь текст

| | слов | типов | гапакс | длина | на o | на q |
|---|---|---|---|---|---|---|
| заголовки | 261 | 234 | 94.0% | 6.07 | 6.9% | 2.7% |
| тело | 34915 | 6969 | 67.8% | 4.96 | 20.6% | 15.2% |

## Группы заголовков с общим началом (3 знака)

Групп с ≥2 словами: 34 из 90 трёхзначных начал.

| начало | заголовки |
|---|---|
| pch | pcha, pchar, pchdar, pchdlar, pchdoiin, pchdol, pchedain, pchedal, pchedar, pchedeey, pchedy, pcheocphy, pcheodar, pcheodchy, pcheody, pcheoepchy, pcheol, pcheor, pches, pchey, pcheypchdar, pcho, pchocthy, pchodar, pchodol, pchooiin, pchor, pchroiin |
| tsh | tshdar, tshdch, tshedal, tshedor, tshedy, tsheeor, tsheos, tsho, tshodpy, tshody, tshol, tsholdchy, tshor |
| pol | polaiin, polairy, polarar, polchoy, poldaky, poldarais, poldchody, poldshedy, poleeol, polyshy |
| psh | pshdaiin, pshdal, pshdar, psheessheeor, psheoky, psheor, psheot, pshey, pshodaiin, pshol |
| tch | tchedol, tchedor, tchedy, tcheeos, tcheol, tchodar, tchody, tchol, tchy |
| kch | kchdpy, kcheat, kchedykary, kcheedchdy, kcheodaiin, kchody, kcholchdar, kchsy |
| kol | kolchdy, kolches, koldal, kolkedy, kolor |
| oke | okeal, okeeesy, okees, okeey, okeodof |
| pod | podaiin, podair, podairol, podeesho, pody |
| tol | tolchor, told, toldshy, tolor, tolsheor |
| koa | koaiin, koaiphhy, koair, koary |
| kod | kodaiin, kodalchy, kodam, kodshol |

## Нуль: случайные 234 слова из тела (та же длина, без o/q)

Наблюдение: 68.4% заголовков в группах с общим началом.
Нуль: среднее 73.3%, 5–95% 69.7–77.8%.


## Вердикт

Регистр заголовков устойчив: во всех разделах первое слово абзаца длиннее
и уникальнее тела, реже начинается с `o` и `q`. Это согласуется с
каталогом записей, а не с потоком фраз.

Группы по общему трёхзначному началу есть (34 групп, 68% заголовков), но это свойство всего словаря EVA, а не каталога: у случайных 234 слов из тела с теми же длинами групп не меньше. Общей словообразовательной основы у имён нет — каждое имя новое, как и ожидается у перечня названий.

<!-- provenance -->
*Команда:* `./run -m scripts.analysis.text.lexicon.headwords` · *HEAD:* `c5de5736c2dec7523ac01985a3f8b6bd3c9e216a` · *Дата:* `2026-12-03T16:27:24+03:00` · *Восстановлено:* по git
