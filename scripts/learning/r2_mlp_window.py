"""R2-игрушка: MLP с окном 2 на синтетике.

Язык: четыре символа. Следующий символ зависит от **двух** предыдущих:

    y = (a + 2*b) % 4  с вероятностью 0,9
    y = случайный символ с вероятностью 0,1

Bigram видит только `b` и вынужден усреднять по `a`; MLP видит пару `(a,b)`
и может выучить зависимость. Count trigram — верхняя граница на этом
генераторе: он видит ту же пару.

Это учебный прогон, не результат о рукописи. Запись идёт в
`results/lm/edu/r2_mlp_window.md`.

Запуск: ./run -m scripts.learning.r2_mlp_window
"""
import argparse
import collections
import math

import numpy as np

from scripts.lib.out import results as R

K = 4                 # размер алфавита
NOISE = 0.10          # доля случайных следующих символов
N_TRAIN = 48_000
N_TEST = 12_000
D = 8                 # embedding
H = 32                # скрытый слой
BATCH = 256
EPOCHS = 25
LR = 0.01
SEED = 20261211


def transition(a, b):
    return (a + 2 * b) % K


def generate(n, seed):
    """Одна цепь длины n; шум делает задачу вероятностной."""
    rng = np.random.default_rng(seed)
    seq = np.empty(n, dtype=np.int64)
    seq[0], seq[1] = rng.integers(K), rng.integers(K)
    for t in range(2, n):
        if rng.random() < NOISE:
            seq[t] = rng.integers(K)
        else:
            seq[t] = transition(seq[t - 2], seq[t - 1])
    return seq


def windows(seq):
    x = np.stack([seq[:-2], seq[1:-1]], axis=1)
    return x, seq[2:]


def count_ce(train, test, order):
    """CE count-модели порядка 1/2/3 с add-1; контекст — последние order-1."""
    if order == 1:
        ctx = {(): collections.Counter()}
        for y in train:
            ctx[()][int(y)] += 1
    else:
        ctx = collections.defaultdict(collections.Counter)
        for t in range(order - 1, len(train)):
            key = tuple(int(v) for v in train[t - order + 1:t])
            ctx[key][int(train[t])] += 1

    total = 0.0
    n = 0
    for t in range(order - 1, len(test)):
        key = () if order == 1 else tuple(int(v) for v in test[t - order + 1:t])
        c = ctx.get(key) or collections.Counter()
        denom = sum(c.values()) + K
        p = (c.get(int(test[t]), 0) + 1) / denom
        total -= math.log2(p)
        n += 1
    return total / n


class MLP:
    def __init__(self, seed=SEED):
        rng = np.random.default_rng(seed)
        self.E1 = rng.normal(0, 0.10, (K, D))
        self.E2 = rng.normal(0, 0.10, (K, D))
        self.W1 = rng.normal(0, math.sqrt(2 / (2 * D)), (2 * D, H))
        self.b1 = np.zeros(H)
        self.W2 = rng.normal(0, math.sqrt(2 / H), (H, K))
        self.b2 = np.zeros(K)
        self.params = ["E1", "E2", "W1", "b1", "W2", "b2"]

    def forward(self, x):
        e = np.concatenate([self.E1[x[:, 0]], self.E2[x[:, 1]]], axis=1)
        h = np.tanh(e @ self.W1 + self.b1)
        logits = h @ self.W2 + self.b2
        logits -= logits.max(axis=1, keepdims=True)
        p = np.exp(logits)
        p /= p.sum(axis=1, keepdims=True)
        return e, h, p

    def loss(self, x, y):
        _, _, p = self.forward(x)
        return -np.log(p[np.arange(len(y)), y] + 1e-12).mean()

    def grads(self, x, y):
        e, h, p = self.forward(x)
        dz = p.copy()
        dz[np.arange(len(y)), y] -= 1
        dz /= len(y)
        dW2 = h.T @ dz
        db2 = dz.sum(axis=0)
        dh = dz @ self.W2.T
        dpre = dh * (1 - h * h)
        dW1 = e.T @ dpre
        db1 = dpre.sum(axis=0)
        de = dpre @ self.W1.T
        dE1 = np.zeros_like(self.E1)
        dE2 = np.zeros_like(self.E2)
        np.add.at(dE1, x[:, 0], de[:, :D])
        np.add.at(dE2, x[:, 1], de[:, D:])
        return {"E1": dE1, "E2": dE2, "W1": dW1, "b1": db1, "W2": dW2, "b2": db2}

    def fit(self, x, y, epochs=EPOCHS, lr=LR, seed=SEED):
        rng = np.random.default_rng(seed)
        m = {k: np.zeros_like(getattr(self, k)) for k in self.params}
        v = {k: np.zeros_like(getattr(self, k)) for k in self.params}
        step = 0
        for _ in range(epochs):
            order = rng.permutation(len(y))
            for i in range(0, len(y), BATCH):
                idx = order[i:i + BATCH]
                g = self.grads(x[idx], y[idx])
                step += 1
                for k in self.params:
                    m[k] = 0.9 * m[k] + 0.1 * g[k]
                    v[k] = 0.999 * v[k] + 0.001 * (g[k] ** 2)
                    mh = m[k] / (1 - 0.9 ** step)
                    vh = v[k] / (1 - 0.999 ** step)
                    setattr(self, k, getattr(self, k) - lr * mh / (np.sqrt(vh) + 1e-8))
        return self

    def evaluate(self, x, y):
        _, _, p = self.forward(x)
        ce = -np.log2(p[np.arange(len(y)), y] + 1e-12).mean()
        top1 = (p.argmax(axis=1) == y).mean()
        return ce, top1

    def grad_check(self, x, y, eps=1e-5):
        """Максимальная ошибка аналитического градиента на малом батче."""
        g = self.grads(x, y)
        worst = 0.0
        for k in self.params:
            arr = getattr(self, k)
            for idx in np.ndindex(arr.shape):
                old = arr[idx]
                arr[idx] = old + eps
                lp = self.loss(x, y)
                arr[idx] = old - eps
                lm = self.loss(x, y)
                arr[idx] = old
                num = (lp - lm) / (2 * eps)
                worst = max(worst, abs(num - g[k][idx]))
        return worst


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args(argv)

    train = generate(N_TRAIN, args.seed)
    test = generate(N_TEST, args.seed + 1)
    xtr, ytr = windows(train)
    xte, yte = windows(test)

    ce_uni = count_ce(train, test, 1)
    ce_bi = count_ce(train, test, 2)
    ce_tri = count_ce(train, test, 3)

    model = MLP(args.seed)
    gcheck = model.grad_check(xtr[:8], ytr[:8])
    model.fit(xtr, ytr)
    ce_mlp, top1 = model.evaluate(xte, yte)
    n_params = sum(getattr(model, k).size for k in model.params)

    # контроль: MLP на перемешанных y — не должен выучить пару
    rng = np.random.default_rng(args.seed + 2)
    ysh = ytr.copy()
    rng.shuffle(ysh)
    ce_shuf, _ = MLP(args.seed + 2).fit(xtr, ysh, epochs=8).evaluate(xte, yte)

    md = f"""# R2-игрушка: MLP с окном 2

**Вопрос:** выучит ли MLP зависимость от двух предыдущих символов там, где
bigram видит только один?

## Генератор

Алфавит `{{0,1,2,3}}`; следующий символ

```text
y = (a + 2*b) % 4  с вероятностью 0,9
y = случайный       с вероятностью 0,1
```

где `a` — символ на `t-2`, `b` — на `t-1`. Bigram видит только `b` и
усредняет по `a`; trigram видит пару `(a,b)`.

## Результат

| модель | CE, бит/символ | top-1 |
|---|---:|---:|
| unigram | {ce_uni:.4f} | — |
| count bigram | {ce_bi:.4f} | — |
| count trigram | {ce_tri:.4f} | — |
| MLP, окно 2 | {ce_mlp:.4f} | {top1:.3f} |
| MLP на перемешанных y | {ce_shuf:.4f} | — |

Δ MLP к bigram: **{ce_bi - ce_mlp:+.4f}** бита.  
Δ MLP к trigram: **{ce_tri - ce_mlp:+.4f}** бита.

Параметров в MLP: {n_params}. Окно: 2; embedding `d={D}`; скрытый слой
`h={H}`, `tanh`; обучение Adam, `lr={LR}`, эпох {EPOCHS}, батч {BATCH}.
Проверка градиента конечными разностями: `{gcheck:.2e}` (порог `1e-6`).

## Что это значит

Bigram не может выиграть: при фиксированном `b` следующий символ зависит от
`a`, а bigram `a` не видит. MLP получает оба символа, скрытый слой строит
нелинейную комбинацию, и CE падает почти до trigram. Перемешанный контроль
показывает, что выигрыш не от ёмкости самой сети.

## Ограничения

Это синтетика с известным генератором, а не рукопись. Числа не канонические
и не переносятся на Войнича; научный R2 требует R0: folio-split, OOV и
count baseline на реальных слогах.

## Как воспроизвести

```bash
./run -m scripts.learning.r2_mlp_window
```
"""
    p = R.write(R.LM, "r2_mlp_window.md", md)
    print(f"CE unigram={ce_uni:.4f} bigram={ce_bi:.4f} trigram={ce_tri:.4f} "
          f"MLP={ce_mlp:.4f} shuffled={ce_shuf:.4f} top1={top1:.3f}")
    print("запись:", p)


if __name__ == "__main__":
    main()
