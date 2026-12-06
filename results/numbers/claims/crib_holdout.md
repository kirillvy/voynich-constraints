# Криб: leave-one-out по банкам

Статус: наблюдение. Не приёмка механизма и не доказательство криба.

Пар без `guess`: 32; уникальных баз: 28.
Top-1 без ожидаемой базы: 0/32 (0%); top-3: 0/32 (0%); случайный top-1: 3.7%.
Top-1 с полным пулом (база разрешена): 12/32 (38%).

## Промахи

| подпись | ожидаемая база | кандидаты (top-3) |
|---|---|---|
| `choeesy` | `choees` |  |
| `chosaroshol` | `chosar` |  |
| `daarod` | `da` |  |
| `daramdal` | `daram` |  |
| `darolaly` | `dar` |  |
| `keoraiiin` | `keor` |  |
| `kodaiig` | `kodaiin` |  |
| `korainy` | `korain` |  |
| `odory` | `odor` |  |
| `okain` | `okain` | `ok` |
| `okalyd` | `okaly` |  |
| `okaramy` | `okaram` |  |
| `okchshy` | `ok` |  |
| `okeeos` | `okeeo` |  |
| `okolaly` | `okol` |  |
| `okoldody` | `okol` |  |
| `okolky` | `okol` |  |
| `okoraldy` | `okor` |  |
| `oparal` | `opar` |  |
| `oralas` | `oral` |  |
| `otaldy` | `otaldy` | `otoldy` |
| `otold` | `otoldy` |  |
| `otoram` | `otor` |  |
| `otorchety` | `otor` |  |
| `otory` | `otor` |  |
| `porshols` | `por` |  |
| `sairaly` | `sair` |  |
| `tolchd` | `tol` |  |
| `tsholdy` | `sholdy` |  |
| `ykocfhy` | `yko` |  |
| `ykyd` | `yky` |  |
| `yteoldy` | `yteody` |  |

## Что это значит

0/32 — не провал криба, а свойство теста: если убрать ожидаемую базу из пула, её нечем найти; пары не задают правило, а являются списком. Полный пул находит базу гораздо чаще — кандидаты работают, но leave-one-out без механизма невозможен. Это подтверждает, что 25 пар — не модель, а provisional-криб.

Следующий шаг: заменить часть баз внешними названиями (Tractatus/ботаника) и повторить leave-one-out на них; только потом ADR-0012.

<!-- provenance -->
*Команда:* `./run -m scripts.analysis.annotations.crib_holdout` · *HEAD:* `6ac9514b9d9f351399f6940ad95b1b0354a91055` · *Дата:* `2026-12-06T17:49:43+03:00`
