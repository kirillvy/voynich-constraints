# Чтения с k/t-нулями на фоне альтернативных транслитераций

Для слов, где `convert()` снимает k/t, ищется ближайшее слово в той же
строке у IT/RF/VT. `same` — та же поверхность; `kt_swap` — только k↔t;
`null_dropped` — альтернатива реально потеряла k/t; `other` — прочее.

| источник | слов | same | kt_swap | null_dropped | other |
|---|---:|---:|---:|---:|---:|
| IT2a-n | 8315 | 7524 (90.5%) | 52 | 1 | 738 |
| RF1b-er | 8320 | 7496 (90.1%) | 75 | 1 | 748 |
| RF1b-e | 8320 | 6844 (82.3%) | 90 | 1 | 1385 |
| VT0e-n | 8315 | 7743 (93.1%) | 49 | 1 | 522 |

## Вывод

Альтернативы в 82–93% случаев пишут ту же поверхность; k/t почти никогда
не исчезают. Значит, нулевое чтение — интерпретация, а не то, что видно
в другой транслитерации. Проверять его надо позиционно (liaison),
а не ждать пропуска буквы у другого транскрибера.

- IT2a-n: `okaiin` → `otaiin` (kt_swap); `qokchy` → `qotchy` (kt_swap); `okchy` → `otchy` (kt_swap); `oty` → `oky` (kt_swap); `ky` → `y` (null_dropped)
- RF1b-er: `okchy` → `otchy` (kt_swap); `otaiin` → `okaiin` (kt_swap); `ky` → `y` (null_dropped); `ky` → `ty` (kt_swap); `okaiin` → `otaiin` (kt_swap)
- RF1b-e: `okchy` → `otchy` (kt_swap); `otaiin` → `okaiin` (kt_swap); `ky` → `ty` (kt_swap); `okaiin` → `otaiin` (kt_swap); `otedy` → `okedy` (kt_swap)
- VT0e-n: `okaiin` → `otaiin` (kt_swap); `qokchy` → `qotchy` (kt_swap); `oty` → `oky` (kt_swap); `ky` → `y` (null_dropped); `okaiin` → `otaiin` (kt_swap)

<!-- provenance -->
*Команда:* `./run -m scripts.analysis.annotations.translit_readings` · *HEAD:* `4a53262cdf52e6ca15ea48d713ec9cf81b6372dd` · *Дата:* `2026-12-06T18:17:06+03:00`
