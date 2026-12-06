# Подписи банок и слова абзацев: f88r

| подпись | ближайшие слова абзацев |
|---|---|
| `otorchety` | `dorsheoy` (4), `qockhey` (5) |
| `osal` | `ofal` (1), `dal` (2) |
| `orald` | `ofal` (2), `ral` (2) |
| `oldar` | `oldal` (1), `dar` (2) |
| `otoky` | `oky` (2), `chody` (3) |
| `otaly` | `ofal` (2), `otam` (2) |
| `otaldy` | `okoldy` (2), `oldy` (2) |
| `oram` | `otam` (1), `ofal` (2) |
| `dary` | `dar` (1), `dory` (1) |
| `okol` | `okol` (0), `qokol` (1) |
| `sorory` | `dory` (3), `qokor` (3) |
| `otyda` | `oky` (3), `oldal` (3) |
| `ofyskydal` | `chosals` (7), `olsheody` (7) |
| `otor` | `oteor` (1), `chor` (2) |
| `am` | `ar` (1), `om` (1) |
| `ofaldo` | `ofal` (2), `okoldy` (3) |

## Замены одного знака по всему корпусу

Пары типов, различающиеся ровно одним знаком:

| замена | пар |
|---|---|
| a→o | 796 |
| k→t | 743 |
| c→s | 652 |
| l→r | 650 |
| e→o | 642 |
| o→y | 624 |
| d→e | 439 |
| d→k | 426 |
| d→l | 380 |
| d→s | 352 |

Всего пар: 17044; типов с начальным `q`: 835 из 8176.

Вывод: подписи часто отличаются от слов абзаца одним знаком (`oldar` → `oldal`, `oram` → `otam`, `otor` → `oteor`), а по корпусу среди замен лидируют a↔o, k↔t, c↔s, l↔r, e↔o, o↔y — то есть однознаковой вариативности много, и она не обязательно «нулевая».

<!-- provenance -->
*Команда:* `./run -m scripts.analysis.text.labels.label_matches` · *HEAD:* `dc877504559e8cf88a0796f5f6055e5307065214` · *Дата:* `2026-12-04T10:29:03+03:00` · *Восстановлено:* по git
