# `cribs/` — крибы по внешним источникам

Запуск из корня репозитория:

```
PYTHONPATH=.pylibs /opt/homebrew/bin/python3.12 scripts/<путь>/<скрипт>.py
```

Все скрипты запускаются из корня репозитория; bootstrap сам подключает `lib/` и соседние модули.

| файл | что делает |
|---|---|
| `crib_simon_letters.py` | криб по именам Simon of Genoa, буквенный отжиг |
| `crib_simon_syllables.py` | то же, слоговой отжиг |
