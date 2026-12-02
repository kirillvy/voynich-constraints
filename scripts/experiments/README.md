# experiments/ — атаки и разовые опыты

Запуск из корня репозитория:

```
PYTHONPATH=.pylibs /opt/homebrew/bin/python3.12 scripts/<путь>/<скрипт>.py
```

Все скрипты запускаются из корня репозитория; bootstrap сам подключает `lib/` и соседние модули.

| подпапка | файл | что делает |
|---|---|---|
| `attacks/` | `attack.py` | атака без ключа (кластеры контекстов) |
| `attacks/` | `attack_real.py` | атака на настоящую рукопись |
| `cracking/` | `crack_crib.py` | взлом известным текстом (крибом) |
| `cracking/` | `crack_self.py` | взлом нашего шифра статистикой |
| `cracking/` | `crack_self2.py` | то же, другой инициализацией |
| `cribs/` | `crib_simon_letters.py` | криб по именам Simon of Genoa, буквенный отжиг |
| `cribs/` | `crib_simon_syllables.py` | то же, слоговой отжиг |
| `probes/` | `lm_probe.py` | n-граммные модели, невиденные n-граммы |
| `probes/` | `nn_probe.py` | нейросетевой зонд на MLX |
| `schemes/` | `anneal.py` | отжиг отображения «слог → слог» на итальянский |
| `schemes/` | `boundary_codes.py` | таблица стыка на кодах |
| `schemes/` | `cipher_schemes.py` | ранний тест схем шифра |
| `schemes/` | `decode_edges.py` | расшифровка по краям слов |
| `schemes/` | `syllabary_simple.py` | простейший силлабарий (N частых слогов) |
