# `ok`/`ot` как `o` + k/t

Статус: наблюдение. Словарь и канон не меняются; проверяется переразбор статей с `ok`/`ot`.

Статей с `ok`/`ot`: **26**; из них станут 4+ слогами: **2**.

## Покрытие

| набор единиц | типов | токенов | 4+ типов |
|---|---:|---:|---:|
| старый (с `ok`/`ot`) | 6933 | 34848 | 3534 |
| новый (без `ok`/`ot`) | 6933 | 34848 | 3732 |

## Статьи, которые станут 4+

| слово | частота | сейчас | разложение | после |
|---|---:|---|---|---|
| `otchedy` | 33 | ot·ch·edy | o·t·ch·edy | o·t·ch·edy |
| `otchey` | 31 | ot·ch·ey | o·t·ch·ey | o·t·ch·ey |

## Остальные статьи с `ok`/`ot`

| слово | частота | сейчас | разложение | после |
|---|---:|---|---|---|
| `okaiin` | 204 | ok·a·iin | o·k·a·iin | o·ka·iin |
| `okeey` | 159 | ok·e·ey | o·k·e·ey | o·ke·ey |
| `otaiin` | 141 | ot·a·iin | o·t·a·iin | o·ta·iin |
| `otedy` | 140 | ot·edy | o·t·edy | o·t·edy |
| `okal` | 134 | ok·al | o·k·al | o·k·al |
| `otar` | 126 | ot·ar | o·t·ar | o·t·ar |
| `otal` | 125 | ot·al | o·t·al | o·t·al |
| `okar` | 123 | ok·ar | o·k·ar | o·k·ar |
| `okedy` | 109 | ok·edy | o·k·edy | o·k·edy |
| `oteey` | 108 | ot·e·ey | o·t·e·ey | o·te·ey |
| `okeedy` | 105 | ok·e·edy | o·k·e·edy | o·ke·edy |
| `oty` | 103 | ot·y | o·t·y | o·t·y |
| `otain` | 94 | ot·ain | o·t·ain | o·t·ain |
| `oky` | 91 | ok·y | o·k·y | o·ky |
| `oteedy` | 90 | ot·e·edy | o·t·e·edy | o·te·edy |
| `otol` | 65 | ot·ol | o·t·ol | o·t·ol |
| `okol` | 64 | ok·ol | o·k·ol | o·k·ol |
| `okey` | 55 | ok·ey | o·k·ey | o·k·ey |
| `otam` | 45 | ot·a·m | o·t·a·m | o·ta·m |
| `otey` | 43 | ot·ey | o·t·ey | o·t·ey |
| `otchy` | 42 | ot·chy | o·t·chy | o·t·chy |
| `otor` | 32 | ot·or | o·t·or | o·t·or |
| `okchey` | 31 | ok·ch·ey | o·k·ch·ey | o·kch·ey |
| `okchy` | 24 | ok·chy | o·k·chy | o·k·chy |

## Вывод

- Покрытие не падает: `o`, `k`, `t` и слоги `ka/ta/ke/te` уже есть в инвентаре.
- Если k/t приклеивать к следующему гласному, почти всё остаётся ≤3: `okaiin → o·ka·iin`, `otaiin → o·ta·iin`, `okeedy → o·ke·edy`, `oteedy → o·te·edy`.
- 4+ остаются только 2 статьи: `otchey` и `otchedy` (нет `tch`/`chedy` как слога).
- Поэтому `ok`/`ot` можно убрать из инвентаря, если k/t считать началом следующего слога; для двух слов — отдельное решение (вернуть `tch` или разрешить 4).

<!-- provenance -->
*Команда:* `./run -m scripts.experiments.probes.letters.okot_reparse` · *HEAD:* `fe783260c1c0a6a8f2dd3c22fb78dae3cd5e1de4` · *Дата:* `2026-12-06T17:10:22+03:00`
