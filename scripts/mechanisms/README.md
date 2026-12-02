# `mechanisms/` — генераторы и шифры-кандидаты

Запуск из корня репозитория:

```
PYTHONPATH=.pylibs /opt/homebrew/bin/python3.12 scripts/<путь>/<скрипт>.py
```

Все скрипты запускаются из корня репозитория; bootstrap сам подключает `lib/` и соседние модули.

| папка | что внутри |
|---|---|
| [`ciphers/`](ciphers/README.md) | схемы записи и шифры |
| [`disks/`](disks/README.md) | диски омофонов |
| [`generators/`](generators/README.md) | генераторы текста |
| [`paths/`](paths/README.md) | таблицы путей |
| [`wheels/`](wheels/README.md) | колёса и таблицы слогов |

Описание файлов — в README каждой папки.
