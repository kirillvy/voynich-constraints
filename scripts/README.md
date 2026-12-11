# Карта `scripts/`

Запуск из корня репозитория:

```
./run scripts/<путь>/<скрипт>.py
```

Все скрипты запускаются из корня репозитория; bootstrap сам подключает `lib/` и соседние модули.

Каждая папка описывает себя сама:

| папка | что внутри |
|---|---|
| [`lib/`](lib/README.md) | общее ядро: импортируется другими, напрямую не запускается — скрипты |
| [`analysis/`](analysis/README.md) | измерения и проверки, четыре группы по назначению — blind, device, numbers, text |
| [`mechanisms/`](mechanisms/README.md) | генераторы и шифры-кандидаты — ciphers, disks, generators, paths, wheels |
| [`experiments/`](experiments/README.md) | атаки и разовые опыты — attacks, cracking, cribs, probes, schemes |
| [`learning/`](learning/README.md) | учебные игрушки на синтетике; записи — в `results/lm/edu/` |
| [`corpora/`](corpora/README.md) | сборка текстов — скрипты |
| [`tools/`](tools/) | утилиты: `doctor.py` (окружение), `canon_doc.py` (таблица канона в документации), `figures.py` (рисунки для README) |

Общие модули (`lib/`) подключены во все скрипты через bootstrap: он поднимается
до `scripts/` и добавляет нужные пути, поэтому скрипт работает с любой глубины.

## Правило

Скрипт без записи в `results/` результатом не считается; запись без скрипта — тоже (см. `docs/PROTOCOL.md`).
