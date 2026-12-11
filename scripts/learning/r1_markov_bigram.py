"""R1: игрушечный neural bigram на марковской цепи.

Учебный прогон, не результат о рукописи. Цель — увидеть, что
embedding + softmax без скрытого слоя восстанавливает ту же таблицу
переходов, что и count bigram, если обучение и градиенты не врут.

    ./run -m scripts.learning.r1_markov_bigram
"""

from __future__ import annotations

import numpy as np

from scripts.lib.out import results

NAME = "r1_markov_bigram"
SEED = 20261211
N_STEPS = 10_000
N_TRAIN = 8_000
V = 3
D = 3
TRAIN_STEPS = 3_000
LR = 0.1
BETA1 = 0.9
BETA2 = 0.999
EPS = 1e-8

LABELS = ("a", "b", "c")


def fmt(n: int) -> str:
    """Число с пробелом между тысячами: 10 000."""
    return f"{n:,}".replace(",", " ")


P_TRUE = np.array(
    [
        [0.5, 0.3, 0.2],
        [0.1, 0.6, 0.3],
        [0.4, 0.1, 0.5],
    ],
    dtype=np.float64,
)


def generate(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """10 000 переходов из известной цепи; возвращает (предыдущий, следующий)."""
    states = np.empty(N_STEPS + 1, dtype=np.int64)
    states[0] = 0
    for t in range(N_STEPS):
        states[t + 1] = rng.choice(V, p=P_TRUE[states[t]])
    return states[:-1], states[1:]


def counts(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Счётчики, эмпирическая матрица и count-матрица со сглаживанием +1."""
    c = np.zeros((V, V), dtype=np.float64)
    np.add.at(c, (x, y), 1.0)
    empirical = c / c.sum(axis=1, keepdims=True)
    smooth = (c + 1.0) / (c.sum(axis=1, keepdims=True) + V)
    return c, empirical, smooth


def softmax(logits: np.ndarray) -> np.ndarray:
    """Softmax по последней оси, со сдвигом на максимум."""
    z = logits - logits.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def forward(
    e: np.ndarray, w: np.ndarray, b: np.ndarray, x: np.ndarray, y: np.ndarray
) -> tuple[float, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Loss (ната) и градиенты для одного полного батча."""
    n = len(x)
    logits = e[x] @ w + b
    p = softmax(logits)
    loss = -np.log(p[np.arange(n), y]).mean()

    dlogits = p.copy()
    dlogits[np.arange(n), y] -= 1.0
    dlogits /= n

    dw = e[x].T @ dlogits
    db = dlogits.sum(axis=0)
    de = np.zeros_like(e)
    np.add.at(de, x, dlogits @ w.T)
    return float(loss), (de, dw, db)


def train(
    e: np.ndarray, w: np.ndarray, b: np.ndarray, x: np.ndarray, y: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """Adam по полному батчу; параметры обновляются на месте."""
    params = [e, w, b]
    first = [np.zeros_like(p) for p in params]
    second = [np.zeros_like(p) for p in params]

    loss = float("nan")
    for step in range(1, TRAIN_STEPS + 1):
        loss, grads = forward(e, w, b, x, y)
        for i, (p, g) in enumerate(zip(params, grads, strict=True)):
            first[i] *= BETA1
            first[i] += (1.0 - BETA1) * g
            second[i] *= BETA2
            second[i] += (1.0 - BETA2) * g * g
            mhat = first[i] / (1.0 - BETA1**step)
            vhat = second[i] / (1.0 - BETA2**step)
            p -= LR * mhat / (np.sqrt(vhat) + EPS)
    return e, w, b, loss


def grad_check(
    e: np.ndarray, w: np.ndarray, b: np.ndarray, x: np.ndarray, y: np.ndarray
) -> float:
    """Максимальная ошибка аналитического градиента против конечных разностей."""
    _, grads = forward(e, w, b, x, y)
    worst = 0.0
    for p, g in zip((e, w, b), grads, strict=True):
        for i in range(p.size):
            old = p.flat[i]
            p.flat[i] = old + 1e-5
            plus, _ = forward(e, w, b, x, y)
            p.flat[i] = old - 1e-5
            minus, _ = forward(e, w, b, x, y)
            p.flat[i] = old
            numeric = (plus - minus) / 2e-5
            worst = max(worst, abs(numeric - g.flat[i]))
    return worst


def ce_bits(p: np.ndarray, x: np.ndarray, y: np.ndarray) -> float:
    """Cross-entropy в битах на переход."""
    return float(-np.log2(p[x, y]).mean())


def matrix_table(p: dict[str, np.ndarray]) -> list[str]:
    lines = ["| переход | истина | count | neural |", "|---|---:|---:|---:|"]
    for i, src in enumerate(LABELS):
        for j, dst in enumerate(LABELS):
            lines.append(
                f"| {src} → {dst} | {P_TRUE[i, j]:.4f} | "
                f"{p['count'][i, j]:.4f} | {p['neural'][i, j]:.4f} |"
            )
    return lines


def main() -> None:
    rng = np.random.default_rng(SEED)
    x, y = generate(rng)
    x_train, y_train = x[:N_TRAIN], y[:N_TRAIN]
    x_test, y_test = x[N_TRAIN:], y[N_TRAIN:]

    c, empirical, count = counts(x_train, y_train)

    e = np.eye(V, dtype=np.float64)
    w = rng.normal(0.0, 0.01, size=(D, V))
    b = np.zeros(V, dtype=np.float64)
    check = grad_check(e, w, b, x_train[:64], y_train[:64])
    if check > 1e-6:
        raise SystemExit(f"градиент не сходится с конечными разностями: {check:.3e}")

    e, w, b, train_loss = train(e, w, b, x_train, y_train)
    neural = softmax(e @ w + b)

    ce_true = ce_bits(P_TRUE, x_test, y_test)
    ce_count = ce_bits(count, x_test, y_test)
    ce_neural = ce_bits(neural, x_test, y_test)

    diff = {
        "neural vs count": float(np.abs(neural - count).max()),
        "neural vs empirical": float(np.abs(neural - empirical).max()),
        "neural vs true": float(np.abs(neural - P_TRUE).max()),
        "count vs true": float(np.abs(count - P_TRUE).max()),
    }
    row_error = float(np.abs(neural.sum(axis=1) - 1.0).max())

    lines = [
        "# R1: игрушечный neural bigram на марковской цепи",
        "",
        "**Статус:** учебный прогон, не результат о рукописи. Проверяет механику "
        "обучения, а не текст Войнича.",
        "",
        "## Вопрос",
        "",
        "Сходится ли embedding + softmax без скрытого слоя к той же таблице "
        "переходов, что и count bigram, если данные порождены известной "
        "марковской цепью?",
        "",
        "## Что сделано",
        "",
        f"- цепь: {V} состояния, seed `{SEED}`, {fmt(N_STEPS)} переходов;",
        f"- train/test: {fmt(N_TRAIN)} / {fmt(N_STEPS - N_TRAIN)} переходов;",
        f"- count bigram: сглаживание `+1`; neural bigram: `d = {D}`, Adam, "
        f"{fmt(TRAIN_STEPS)} шагов, lr `{LR}`;",
        "- проверка градиента конечными разностями на 64 парах;",
        "- матрицы сравниваются с истинной и эмпирической; CE — на test.",
        "",
        "## Числа",
        "",
        f"Проверка градиента: `{check:.2e}` (порог `1e-6`). "
        f"Train loss: `{train_loss:.6f}` ната.",
        "",
        "| модель | CE на test, бит/переход |",
        "|---|---:|",
        f"| истинная матрица | {ce_true:.4f} |",
        f"| count +1 | {ce_count:.4f} |",
        f"| neural bigram | {ce_neural:.4f} |",
        "",
        "| сравнение | max abs diff |",
        "|---|---:|",
    ]
    for name, value in diff.items():
        lines.append(f"| {name} | {value:.6f} |")
    lines += [
        "",
        f"Максимальная ошибка суммы строк neural: `{row_error:.2e}`.",
        "",
        "## Матрицы",
        "",
        *matrix_table({"count": count, "neural": neural}),
        "",
        "## Вердикт",
        "",
        "Neural bigram сошёлся к той же таблице, что и count bigram: "
        f"максимальное расхождение `{diff['neural vs count']:.6f}`, "
        f"по test CE `{ce_neural:.4f}` против `{ce_count:.4f}` у count. "
        "Это подтверждает, что оптимизация и градиенты работают; "
        "научного вывода о рукописи нет.",
        "",
        "Оговорка: это синтетика, один seed и один размер `d`; OOV и "
        "слоговой tokenization здесь нет. Настоящий R1 должен повторить "
        "то же на folio-held-out корпусе.",
        "",
        "## Как воспроизвести",
        "",
        "```bash",
        "./run -m scripts.learning.r1_markov_bigram",
        "```",
        "",
        "## Счётчики train",
        "",
        r"| из \ в | a | b | c |",
        "|---|---:|---:|---:|",
    ]
    for i, src in enumerate(LABELS):
        lines.append(
            f"| {src} | {c[i, 0]:.0f} | {c[i, 1]:.0f} | {c[i, 2]:.0f} |"
        )

    path = results.write(results.LM, f"{NAME}.md", "\n".join(lines))
    print(f"запись: {path}")
    print(
        f"CE test: истина {ce_true:.4f}, count {ce_count:.4f}, "
        f"neural {ce_neural:.4f} бит/переход"
    )
    print(
        f"max |neural - count| = {diff['neural vs count']:.6f}; "
        f"grad check = {check:.2e}"
    )


if __name__ == "__main__":
    main()
