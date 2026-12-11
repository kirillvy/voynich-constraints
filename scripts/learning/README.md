# Учебные прогоны

Игрушки на синтетике: проверяют механику обучения, а не текст Войнича.
Записи идут в `results/lm/edu/` и не меняют канонические числа.

```bash
./run -m scripts.learning.r1_markov_bigram
./run -m scripts.learning.r2_mlp_window
```

| скрипт | что проверяет |
|---|---|
| `r1_markov_bigram.py` | neural bigram без скрытого слоя восстанавливает матрицу переходов марковской цепи |
| `r2_mlp_window.py` | MLP с окном 2 на синтетике: зависимость от пары против bigram/trigram |
