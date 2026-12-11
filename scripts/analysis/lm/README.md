# analysis/lm/ — языковые модели

| файл | что делает |
|---|---|
| `r0_contract.py` | R0: корпус, слоги/слова, folio-split, OOV и count baseline; запись в `results/lm/r0_contract.md` |
| `r1_neural_bigram.py` | R1/R1b: full-rank neural bigram против count; `--gate r1b` для исправленного гейта |
| `r2_mlp_window.py` | R2: MLP с окном 5/10 против neural bigram, 5-граммы и перемешивания |

Запуск:

```bash
./run -m scripts.analysis.lm.r0_contract
./run -m scripts.analysis.lm.r1_neural_bigram
./run -m scripts.analysis.lm.r1_neural_bigram --seed 20261212 --gate r1b --out r1b_gate.md --label R1b
./run -m scripts.analysis.lm.r2_mlp_window
```

R0 — контракт данных, а не приговор языку. Пре-регистрация:
`results/lm/r0_prereg.md`; порядок ступеней — `docs/rfc/0001-lm-ladder.md`.
