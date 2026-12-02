# `experiments/` — атаки и разовые опыты

Запуск из корня репозитория:

```
PYTHONPATH=.pylibs /opt/homebrew/bin/python3.12 scripts/<путь>/<скрипт>.py
```

Все скрипты запускаются из корня репозитория; bootstrap сам подключает `lib/` и соседние модули.

| папка | что внутри |
|---|---|
| [`attacks/`](attacks/README.md) | атаки без ключа |
| [`cracking/`](cracking/README.md) | взлом собственного шифра |
| [`cribs/`](cribs/README.md) | крибы по внешним источникам |
| [`probes/`](probes/README.md) | зонды и модели |
| [`schemes/`](schemes/README.md) | схемы кодирования |

Описание файлов — в README каждой папки.
