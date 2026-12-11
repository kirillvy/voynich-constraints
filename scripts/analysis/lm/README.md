# analysis/lm/ — языковые модели

| файл | что делает |
|---|---|
| `r0_contract.py` | R0: корпус, слоги/слова, folio-split, OOV и count baseline; запись в `results/lm/r0_contract.md` |

Запуск:

```bash
./run -m scripts.analysis.lm.r0_contract
```

R0 — контракт данных, а не приговор языку. Пре-регистрация:
`results/lm/r0_prereg.md`; порядок ступеней — `docs/rfc/0001-lm-ladder.md`.
