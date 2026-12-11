"""R1: neural bigram на реальных слогах против count bigram.

Контракт R0: 5 фолдов по фолио, автоматическая `syllabify()`, только
`paragraph`. R1 проверяет не язык и не SOTA, а сходимость оптимизации:
full-rank таблица переходов, обученная градиентом, должна воспроизвести
count bigram с add-1.

Запуск: ./run -m scripts.analysis.lm.r1_neural_bigram
"""
import argparse
import math
import statistics

import numpy as np

from scripts.analysis.lm import r0_contract as r0
from scripts.lib.out import results as R
from scripts.lib.text.syllables import syllabify

UNK = r0.UNK
BOS = r0.BOS
EPS = 0.01          # label smoothing для основного режима
STEPS = 200
LR = 0.1
MODEL_SEEDS = (20261211, 20261212, 20261213)


def encode(seqs, index):
    return [[index.get(t, index[UNK]) for t in seq] for seq in seqs]


def counts_matrix(train_seqs, index, v):
    bos = v
    c = np.zeros((v + 1, v), dtype=np.float64)
    for seq in train_seqs:
        prev = bos
        for y in seq:
            c[prev, y] += 1.0
            prev = y
    return c


def softmax_rows(w):
    z = w - w.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def train_model(c, mode, seed, steps=STEPS, lr=LR):
    """Full-batch Adam по count-матрице; E=I, W — logits."""
    n = c.sum(axis=1)
    seen = n > 0
    v = c.shape[1]
    if mode == "soft":
        q = (c + 1.0) / (n[:, None] + v)
    elif mode == "hard":
        q = c / np.maximum(n[:, None], 1.0)
        q = (1.0 - EPS) * q + EPS / v
    else:
        raise ValueError(mode)
    # Невиданные контексты остаются равномерными: W=0.
    rng = np.random.default_rng(seed)
    w = np.zeros_like(c)
    w[seen] = rng.normal(0.0, 0.01, size=(int(seen.sum()), v))
    m = np.zeros_like(w)
    vv = np.zeros_like(w)
    b1, b2, eps = 0.9, 0.999, 1e-8
    total = n.sum()
    for t in range(1, steps + 1):
        p = softmax_rows(w)
        g = (p - q) * n[:, None] / total
        g[~seen] = 0.0
        m = b1 * m + (1 - b1) * g
        vv = b2 * vv + (1 - b2) * g * g
        mh = m / (1 - b1 ** t)
        vh = vv / (1 - b2 ** t)
        w -= lr * mh / (np.sqrt(vh) + eps)
        w[~seen] = 0.0
    return w


def eval_model(w, c, test_seqs):
    """CE, log-prob корреляции и число unseen contexts."""
    n = c.sum(axis=1)
    v = c.shape[1]
    bos = v
    p_model = softmax_rows(w)
    p_count = (c + 1.0) / (n[:, None] + v)
    p_count[n == 0] = 1.0 / v
    logp_m = np.log2(p_model)
    logp_c = np.log2(p_count)
    ce_m = ce_c = 0.0
    nn = 0
    unseen = 0
    lm = []
    lc = []
    for seq in test_seqs:
        prev = bos
        for y in seq:
            if n[prev] == 0:
                unseen += 1
            ce_m -= logp_m[prev, y]
            ce_c -= logp_c[prev, y]
            lm.append(logp_m[prev, y])
            lc.append(logp_c[prev, y])
            nn += 1
            prev = y
    lm = np.asarray(lm)
    lc = np.asarray(lc)
    pear = float(np.corrcoef(lm, lc)[0, 1]) if nn > 1 else 0.0
    # Spearman без scipy: средние ранги.
    def rank(a):
        order = np.argsort(a, kind="mergesort")
        r = np.empty(len(a), dtype=np.float64)
        sa = a[order]
        i = 0
        while i < len(a):
            j = i
            while j + 1 < len(a) and sa[j + 1] == sa[i]:
                j += 1
            r[order[i:j + 1]] = (i + j) / 2.0 + 1.0
            i = j + 1
        return r
    spea = float(np.corrcoef(rank(lm), rank(lc))[0, 1]) if nn > 1 else 0.0
    return {
        "ce": ce_m / nn if nn else 0.0,
        "ce_count": ce_c / nn if nn else 0.0,
        "pearson": pear,
        "spearman": spea,
        "unseen": unseen,
        "n": nn,
    }


def summarize(vals):
    m = statistics.mean(vals)
    return {
        "mean": m,
        "min": min(vals),
        "max": max(vals),
        "sd": statistics.stdev(vals) if len(vals) > 1 else 0.0,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=r0.SEED)
    ap.add_argument("--steps", type=int, default=STEPS)
    ap.add_argument("--gate", choices=("r1", "r1b"), default="r1")
    ap.add_argument("--out", default="r1_neural_bigram.md")
    ap.add_argument("--label", default="R1")
    args = ap.parse_args(argv)

    records = r0.load_records()
    folds, _ = r0.assign_folds(records, args.seed)
    pages = r0.page_sequences(records)
    folio_of_page = {r["page_id"]: r["folio"] for r in records}

    rows = []
    for k, fs in enumerate(folds):
        fs_set = set(fs)
        test_pages = sorted(p for p in pages if folio_of_page[p] in fs_set)
        train_pages = sorted(p for p in pages if folio_of_page[p] not in fs_set)
        train_seqs = [[s for w in pages[p] for s in syllabify(w)] for p in train_pages]
        test_seqs = [[s for w in pages[p] for s in syllabify(w)] for p in test_pages]
        base = r0.baseline_metrics(train_seqs, test_seqs, topk=False)
        train_flat = [t for seq in train_seqs for t in seq]
        vtrain = set(train_flat)
        vocab = sorted(vtrain | {UNK})
        index = {t: i for i, t in enumerate(vocab)}
        v = len(vocab)
        train_m = encode(train_seqs, index)
        test_m = encode(test_seqs, index)
        c = counts_matrix(train_m, index, v)
        hard = []
        for seed in MODEL_SEEDS:
            w = train_model(c, "hard", seed, steps=args.steps)
            hard.append(eval_model(w, c, test_m))
        soft = eval_model(train_model(c, "soft", MODEL_SEEDS[0], steps=args.steps), c, test_m)
        rows.append({
            "k": k + 1, "folios": len(fs), "pages": len(test_pages),
            "v": v, "oov": base["oov_rate"], "count_ce": base["ce_bi"],
            "hard": hard, "soft": soft,
        })

    # Агрегаты.
    h_ce = [r["hard"][0]["ce"] for r in rows]
    h_delta = [r["hard"][0]["ce"] - r["count_ce"] for r in rows]
    h_spear = [r["hard"][0]["spearman"] for r in rows]
    s_delta = [r["soft"]["ce"] - r["count_ce"] for r in rows]
    s_spear = [r["soft"]["spearman"] for r in rows]

    def fmt(x):
        return f"{x:.4f}"

    lines = []
    lines.append(f"# {args.label} — neural bigram на реальных слогах\n")
    if args.gate == "r1b":
        lines.append("**Статус:** post-hoc проверка гейта после R1; новый split seed "
                     f"`{args.seed}`, не подтверждающий эксперимент.\n")
    else:
        lines.append("**Статус:** проверка оптимизации; не языковой вывод и не SOTA.\n")
    if args.gate == "r1b":
        lines.append("**Вопрос:** не хуже ли hard-модель count bigram с add-1 на folio-фолдах "
                     f"нового split seed `{args.seed}`, без настройки на test?\n")
    else:
        lines.append("**Вопрос:** воспроизводит ли full-rank neural bigram count bigram "
                     "с add-1 на тех же folio-фолдах, без настройки на test?\n")
    lines.append("## 1. Tokenization\n")
    lines.append("Основная — автоматическая `syllabify()`: позиционная CV-сегментация, "
                 "одна для всех слов, не зависит от test. Ручные "
                 "`data/words/decompositions.tsv` — только контроль (237/237 в R0), "
                 f"не корпус {args.label}. **Stem+tail не используется:** это отдельная "
                 "морфологическая модель, а не нейтральная tokenization; её абляция — "
                 "после R1.\n")
    lines.append("## 2. Модель\n")
    lines.append("- `E = I` (`V×V`), `W` (`V×V`), без bias: `logits = W[prev]`, "
                 "`p = softmax(logits)`. Это полная таблица переходов, обучаемая градиентом.")
    lines.append(f"- Adam, `lr={LR}`, {args.steps} полных шагов, 3 seed'а; "
                 "основной режим — hard targets + label smoothing 0.01.")
    lines.append("- Контроль — soft targets = add-1 count; проверяет оптимизатор, "
                 "не является приёмкой.\n")
    lines.append("## 3. Результаты по фолдам\n")
    lines.append("| фолд | фолио | страниц | V | OOV | count CE | neural CE | Δ | Pearson | Spearman | unseen ctx |")
    lines.append("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in rows:
        h = r["hard"][0]
        lines.append(f"| {r['k']} | {r['folios']} | {r['pages']} | {r['v']} | "
                     f"{r['oov']*100:.2f}% | {fmt(r['count_ce'])} | {fmt(h['ce'])} | "
                     f"{fmt(h['ce']-r['count_ce'])} | {h['pearson']:.4f} | "
                     f"{h['spearman']:.4f} | {h['unseen']} |")
    lines.append("")
    lines.append("| агрегат | count | neural (hard) | Δ | Spearman |")
    lines.append("|---|---:|---:|---:|---:|")
    lines.append(f"| среднее | {fmt(statistics.mean([r['count_ce'] for r in rows]))} | "
                 f"{fmt(statistics.mean(h_ce))} | {fmt(statistics.mean(h_delta))} | "
                 f"{statistics.mean(h_spear):.4f} |")
    lines.append(f"| min | {fmt(min(r['count_ce'] for r in rows))} | {fmt(min(h_ce))} | "
                 f"{fmt(min(h_delta))} | {min(h_spear):.4f} |")
    lines.append(f"| max | {fmt(max(r['count_ce'] for r in rows))} | {fmt(max(h_ce))} | "
                 f"{fmt(max(h_delta))} | {max(h_spear):.4f} |")
    lines.append("")
    lines.append("### 3 seed'а (hard), CE по фолдам\n")
    lines.append("| фолд | seed 1 | seed 2 | seed 3 | min | max |")
    lines.append("|---:|---:|---:|---:|---:|---:|")
    for r in rows:
        ce = [x["ce"] for x in r["hard"]]
        lines.append(f"| {r['k']} | " + " | ".join(fmt(x) for x in ce) +
                     f" | {fmt(min(ce))} | {fmt(max(ce))} |")
    lines.append("")
    lines.append("### Контроль soft targets\n")
    lines.append("| фолд | soft CE | Δ к count | Spearman |")
    lines.append("|---:|---:|---:|---:|")
    for r in rows:
        lines.append(f"| {r['k']} | {fmt(r['soft']['ce'])} | "
                     f"{fmt(r['soft']['ce']-r['count_ce'])} | {r['soft']['spearman']:.4f} |")
    lines.append("")
    ok_gap = all(abs(x) <= 0.02 for x in h_delta)
    ok_spear = all(x >= 0.99 for x in h_spear)
    ok_soft = all(abs(x) <= 0.005 for x in s_delta)
    ok_seeds = all(all(abs(x["ce"] - r["count_ce"]) <= 0.02 for x in r["hard"]) for r in rows)
    if args.gate == "r1b":
        ok_gap = all(x <= 0.02 for x in h_delta)
        ok_seeds = all(all(x["ce"] - r["count_ce"] <= 0.02 for x in r["hard"]) for r in rows)
        verdict = ok_gap and ok_seeds and ok_soft
        lines.append("## 4. Критерии R1b (post-hoc)\n")
        lines.append(f"- Все фолды `hard − count ≤ +0.02` (хуже не более чем на 0.02): "
                     f"**{'да' if ok_gap else 'нет'}**.")
        lines.append(f"- 3 seed'а не хуже count на +0.02: **{'да' if ok_seeds else 'нет'}**.")
        lines.append(f"- Soft-контроль `|Δ| ≤ 0.005`: **{'да' if ok_soft else 'нет'}**.")
        lines.append(f"- **Вердикт R1b:** {'пройден' if verdict else 'не пройден'}.")
        lines.append("- Критерий «hard = count» снят: он проверял не оптимизацию, а "
                     "совпадение разных оценок сглаживания; Spearman hard не используется.\n")
    else:
        ok_gap = all(abs(x) <= 0.02 for x in h_delta)
        ok_spear = all(x >= 0.99 for x in h_spear)
        ok_seeds = all(all(abs(x["ce"] - r["count_ce"]) <= 0.02 for x in r["hard"]) for r in rows)
        verdict = ok_gap and ok_spear and ok_seeds and ok_soft
        lines.append("## 4. Критерии\n")
        lines.append(f"- Все фолды `|Δ| ≤ 0.02`: **{'да' if ok_gap else 'нет'}**.")
        lines.append(f"- Все фолды `Spearman ≥ 0.99`: **{'да' if ok_spear else 'нет'}**.")
        lines.append(f"- 3 seed'а дают тот же вердикт: **{'да' if ok_seeds else 'нет'}**.")
        lines.append(f"- Soft-контроль `|Δ| ≤ 0.005`: **{'да' if ok_soft else 'нет'}**.")
        lines.append(f"- **Вердикт R1:** {'пройден' if verdict else 'не пройден'}.\n")
        if not verdict:
            lines.append("R1 не переходит в R2: сначала разбор. Если soft-контроль прошёл, "
                         "а hard — нет, это разница сглаживания/данных, а не баг; если не прошёл "
                         "soft — баг реализации.\n")
    lines.append("## 5. Что это значит\n")
    if args.gate == "r1b":
        lines.append("R1b — не подтверждающий эксперимент: R1 уже показал числа, поэтому "
                     "критерий исправлен после результата. Он проверяет только, что hard-модель "
                     "не хуже count на новом split, а soft-контроль остаётся точным. "
                     "Если R1b пройден, это разрешает R2 как отдельный шаг, но не делает R1 "
                     "подтверждённым.\n")
    else:
        lines.append("R1 отвечает только на вопрос «работает ли градиентный bigram на реальном "
                     "слоговом корпусе так же, как таблица частот». Он не говорит, какая модель "
                     "лучше описывает рукопись, и не является приёмкой языка. Даже при успехе "
                     "R2 должен сравниваться с count baseline на тех же фолдах.\n")
    lines.append("## 6. Как воспроизвести\n")
    lines.append("```bash\n./run -m scripts.analysis.lm.r1_neural_bigram --seed "
                 f"{args.seed} --gate {args.gate} --out {args.out} --label {args.label}\n```\n")
    link = "r1b_prereg.md" if args.gate == "r1b" else "r1_prereg.md"
    lines.append(f"Пре-регистрация: [`{link}`]({link}).\n")
    md = "\n".join(lines)
    p = R.write(R.LM, args.out, md)
    print(f"{args.label}: count={statistics.mean([r['count_ce'] for r in rows]):.4f} "
          f"neural={statistics.mean(h_ce):.4f} Δ={statistics.mean(h_delta):+.4f} "
          f"verdict={'ok' if verdict else 'fail'}")
    print("запись:", p)


if __name__ == "__main__":
    main()
