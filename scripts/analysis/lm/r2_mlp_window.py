"""R2: MLP с окном 5–10 слогов против bigram и n-gram.

Контракт R0: 5 фолдов по фолио, автоматическая `syllabify()`, только
`paragraph`. R2 спрашивает, есть ли зависимость длиннее пары слогов.
Основной baseline — neural bigram R1: count add-1 уже проиграл hard-модели
на 0.52 бита в R1, поэтому сравнение только с add-1 дало бы ложный выигрыш
за счёт сглаживания.

Запуск: ./run -m scripts.analysis.lm.r2_mlp_window
"""
import argparse
import collections
import math
import statistics

import numpy as np

from scripts.analysis.lm import r0_contract as r0
from scripts.analysis.lm import r1_neural_bigram as r1
from scripts.lib.out import results as R
from scripts.lib.text.syllables import syllabify

PAD = 0
UNK = 1
DIM = 32
HIDDEN = 128
WINDOW = 5
SENS_WINDOW = 10
BATCH = 512
EPOCHS = 8
LR = 0.005
SEEDS = (20261211, 20261212, 20261213)


def build_vocab(seqs):
    toks = sorted({s for seq in seqs for s in seq})
    index = {"<pad>": PAD, "<unk>": UNK}
    for t in toks:
        if t not in index:
            index[t] = len(index)
    return index


def encode(seqs, index):
    return [[index.get(s, UNK) for s in seq] for seq in seqs]


def examples(seqs, window):
    xs, ys = [], []
    for seq in seqs:
        ctx = [PAD] * window
        for y in seq:
            xs.append(ctx[-window:])
            ys.append(y)
            ctx.append(y)
    return np.asarray(xs, dtype=np.int32), np.asarray(ys, dtype=np.int32)


class MLP:
    def __init__(self, v, window, seed, dim=DIM, hidden=HIDDEN):
        rng = np.random.default_rng(seed)
        self.v, self.window = v, window
        self.e = rng.normal(0.0, 0.1, (v, dim)).astype(np.float32)
        self.w1 = (rng.normal(0.0, 1.0 / math.sqrt(window * dim),
                              (window * dim, hidden))).astype(np.float32)
        self.b1 = np.zeros(hidden, dtype=np.float32)
        self.w2 = (rng.normal(0.0, 1.0 / math.sqrt(hidden),
                              (hidden, v))).astype(np.float32)
        self.b2 = np.zeros(v, dtype=np.float32)
        self.params = ["e", "w1", "b1", "w2", "b2"]
        self.m = {k: np.zeros_like(getattr(self, k)) for k in self.params}
        self.vv = {k: np.zeros_like(getattr(self, k)) for k in self.params}

    def logits(self, x):
        emb = self.e[x]                      # B, W, d
        flat = emb.reshape(len(x), -1)
        h = np.tanh(flat @ self.w1 + self.b1)
        return flat, h, h @ self.w2 + self.b2

    def ce(self, xs, ys, batch=2048):
        total, n = 0.0, 0
        for i in range(0, len(xs), batch):
            xb, yb = xs[i:i + batch], ys[i:i + batch]
            _, _, z = self.logits(xb)
            z = z - z.max(axis=1, keepdims=True)
            p = np.exp(z)
            p /= p.sum(axis=1, keepdims=True)
            total -= float(np.log2(p[np.arange(len(yb)), yb] + 1e-12).sum())
            n += len(yb)
        return total / max(n, 1)

    def step(self, xs, ys, t, lr):
        b = len(xs)
        flat, h, z = self.logits(xs)
        z = z - z.max(axis=1, keepdims=True)
        p = np.exp(z)
        p /= p.sum(axis=1, keepdims=True)
        gz = p
        gz[np.arange(b), ys] -= 1.0
        gz /= b
        gw2 = h.T @ gz
        gb2 = gz.sum(axis=0)
        gh = (gz @ self.w2.T) * (1.0 - h * h)
        gw1 = flat.T @ gh
        gb1 = gh.sum(axis=0)
        gflat = gh @ self.w1.T
        ge = np.zeros_like(self.e)
        np.add.at(ge, xs.reshape(-1), gflat.reshape(-1, self.e.shape[1]))
        grads = {"e": ge, "w1": gw1, "b1": gb1, "w2": gw2, "b2": gb2}
        b1, b2, eps = 0.9, 0.999, 1e-8
        for k in self.params:
            g = grads[k]
            self.m[k] = b1 * self.m[k] + (1 - b1) * g
            self.vv[k] = b2 * self.vv[k] + (1 - b2) * g * g
            mh = self.m[k] / (1 - b1 ** t)
            vh = self.vv[k] / (1 - b2 ** t)
            getattr(self, k)[...] -= lr * mh / (np.sqrt(vh) + eps)


def train_mlp(train_seqs, test_seqs, index, window, seed, epochs=EPOCHS, lr=LR):
    v = len(index)
    xs, ys = examples(encode(train_seqs, index), window)
    m = MLP(v, window, seed)
    rng = np.random.default_rng(seed + 1)
    step = 0
    for _ in range(epochs):
        order = rng.permutation(len(xs))
        for i in range(0, len(order), BATCH):
            idx = order[i:i + BATCH]
            step += 1
            m.step(xs[idx], ys[idx], step, lr)
    tx, ty = examples(encode(test_seqs, index), window)
    return m.ce(tx, ty)


def count_bigram_ce(train_seqs, test_seqs):
    return r0.baseline_metrics(train_seqs, test_seqs, topk=False)["ce_bi"]


def neural_bigram_ce(train_seqs, test_seqs, index, seed=SEEDS[0]):
    v = len(index)
    tr = encode(train_seqs, index)
    te = encode(test_seqs, index)
    c = r1.counts_matrix(tr, index, v)
    w = r1.train_model(c, "hard", seed, steps=200, lr=0.1)
    return r1.eval_model(w, c, te)["ce"]


def ngram_counts(seqs, maxn=5):
    cs = [collections.Counter() for _ in range(maxn + 1)]
    totals = [collections.Counter() for _ in range(maxn + 1)]
    for seq in seqs:
        for n in range(1, maxn + 1):
            for i in range(len(seq) - n + 1):
                ctx = tuple(seq[i:i + n - 1])
                y = seq[i + n - 1]
                cs[n][ctx + (y,)] += 1
                totals[n][ctx] += 1
    return cs, totals


def ngram_ce(seqs, model, v, maxn=5):
    cs, totals = model
    total, n = 0.0, 0
    for seq in seqs:
        for i, y in enumerate(seq):
            p = 1.0 / v
            for order in range(1, min(maxn, i + 1) + 1):
                if order == 1:
                    c = cs[1].get((y,), 0)
                    p = (c + 1.0) / (totals[1].get((), 0) + v)
                else:
                    ctx = tuple(seq[i - order + 1:i])
                    den = totals[order].get(ctx, 0)
                    c = cs[order].get(ctx + (y,), 0) if den else 0
                    if den and c:
                        p = (c + 0.5 * p) / (den + 0.5)
            total -= math.log2(p + 1e-12)
            n += 1
    return total / max(n, 1)


def shuffled(seqs, seed):
    rng = np.random.default_rng(seed)
    out = []
    for seq in seqs:
        s = list(seq)
        rng.shuffle(s)
        out.append(s)
    return out


def summarize(vals):
    m = statistics.mean(vals)
    se = statistics.stdev(vals) / math.sqrt(len(vals)) if len(vals) > 1 else 0.0
    return {"mean": m, "min": min(vals), "max": max(vals), "se": se}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=r0.SEED)
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--epochs", type=int, default=EPOCHS)
    ap.add_argument("--out", default="r2_mlp_window_gate.md")
    args = ap.parse_args(argv)

    records = r0.load_records()
    folds, _ = r0.assign_folds(records, args.seed)
    pages = r0.page_sequences(records)
    folio_of_page = {r["page_id"]: r["folio"] for r in records}

    rows = []
    for k, fs in enumerate(folds[:args.folds]):
        fs_set = set(fs)
        test_pages = sorted(p for p in pages if folio_of_page[p] in fs_set)
        train_pages = sorted(p for p in pages if folio_of_page[p] not in fs_set)
        train = [[s for w in pages[p] for s in syllabify(w)] for p in train_pages]
        test = [[s for w in pages[p] for s in syllabify(w)] for p in test_pages]
        index = build_vocab(train)
        v = len(index)

        c_bi = count_bigram_ce(train, test)
        c_uni = r0.baseline_metrics(train, test, topk=False)["ce_uni"]
        n_bi = neural_bigram_ce(train, test, index)
        model = ngram_counts(encode(train, index), maxn=5)
        test_enc = encode(test, index)
        c_5 = ngram_ce(test_enc, model, v, maxn=5)

        mlp5 = [train_mlp(train, test, index, WINDOW, s, epochs=args.epochs) for s in SEEDS]
        mlp10 = train_mlp(train, test, index, SENS_WINDOW, SEEDS[0], epochs=args.epochs)

        tr_s = shuffled(train, SEEDS[0])
        te_s = shuffled(test, SEEDS[0])
        idx_s = build_vocab(tr_s)
        n_bi_s = neural_bigram_ce(tr_s, te_s, idx_s)
        mlp_s = train_mlp(tr_s, te_s, idx_s, WINDOW, SEEDS[0], epochs=args.epochs)

        rows.append({
            "k": k + 1, "folios": len(fs), "pages": len(test_pages), "v": v,
            "c_bi": c_bi, "n_bi": n_bi, "c_5": c_5,
            "mlp5": mlp5, "mlp10": mlp10,
            "n_bi_s": n_bi_s, "mlp_s": mlp_s,
        })
        print(f"фолд {k+1}: uni={c_uni:.4f} count_bi={c_bi:.4f} neural_bi={n_bi:.4f} "
              f"mlp5={statistics.mean(mlp5):.4f} mlp10={mlp10:.4f} "
              f"5gram={c_5:.4f} shuffle mlp={mlp_s:.4f} shuffle Δ={n_bi_s-mlp_s:+.4f}", flush=True)

    m5 = [statistics.mean(r["mlp5"]) for r in rows]
    m10 = [r["mlp10"] for r in rows]
    d_main = [r["n_bi"] - statistics.mean(r["mlp5"]) for r in rows]
    d_add = [r["c_bi"] - statistics.mean(r["mlp5"]) for r in rows]
    d_5 = [r["c_5"] - statistics.mean(r["mlp5"]) for r in rows]
    d_sh = [r["n_bi_s"] - r["mlp_s"] for r in rows]
    d_order = [r["mlp_s"] - statistics.mean(r["mlp5"]) for r in rows]
    sm, sa, s5, ssh = summarize(d_main), summarize(d_add), summarize(d_5), summarize(d_sh)
    so = summarize(d_order)

    def fmt(x):
        return f"{x:.4f}"

    ok_main = sm["mean"] >= 0.05 and sum(x > 0 for x in d_main) >= 4 and (sm["mean"] - 1.96 * sm["se"]) > 0
    ok_seeds = all(all(n - x >= 0 for x in r["mlp5"]) for r, n in ((r, r["n_bi"]) for r in rows))
    ok_shuffle = so["mean"] >= 0.05
    ok_ngram = s5["mean"] > -0.02
    verdict = ok_main and ok_seeds and ok_shuffle and ok_ngram

    lines = []
    lines.append("# R2 — MLP с окном 5–10 слогов\n")
    lines.append("**Статус:** проверка зависимости длиннее пары; не языковой вывод.\n")
    lines.append("**Вопрос:** есть ли Δ к neural bigram R1, которое не объясняется "
                 "сглаживанием, 5-граммой или перемешиванием?\n")
    lines.append("## 1. Данные и модель\n")
    lines.append("R0-контракт: `paragraph`, `syllabify()`, 5 folio-фолдов, "
                 f"split seed `{args.seed}`. Окно {WINDOW}, sensitivity {SENS_WINDOW}; "
                 f"embedding {DIM}, hidden {HIDDEN}, {args.epochs} эпох, lr={LR}; "
                 "3 seed'а для W=5.\n")
    lines.append("## 2. По фолдам\n")
    lines.append("| фолд | фолио | V | count bi | neural bi R1 | MLP5 | MLP10 | 5-gram | Δ к neural bi |")
    lines.append("|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in rows:
        lines.append(f"| {r['k']} | {r['folios']} | {r['v']} | {fmt(r['c_bi'])} | "
                     f"{fmt(r['n_bi'])} | {fmt(statistics.mean(r['mlp5']))} | "
                     f"{fmt(r['mlp10'])} | {fmt(r['c_5'])} | "
                     f"{fmt(r['n_bi']-statistics.mean(r['mlp5']))} |")
    lines.append("")
    lines.append("| агрегат | значение |")
    lines.append("|---|---:|")
    lines.append(f"| MLP5 среднее | {fmt(statistics.mean(m5))} |")
    lines.append(f"| MLP10 среднее | {fmt(statistics.mean(m10))} |")
    lines.append(f"| Δ к neural bigram, среднее | {fmt(sm['mean'])} |")
    lines.append(f"| Δ к neural bigram, 95% интервал | ±{fmt(1.96*sm['se'])} |")
    lines.append(f"| Δ к count add-1, среднее | {fmt(sa['mean'])} |")
    lines.append(f"| Δ к 5-грамме, среднее | {fmt(s5['mean'])} |")
    lines.append(f"| Δ на перемешанных, среднее | {fmt(ssh['mean'])} |")
    lines.append("")
    lines.append("## 3. Критерии\n")
    lines.append(f"- Δ к neural bigram ≥ 0,05: **{'да' if sm['mean'] >= 0.05 else 'нет'}** "
                 f"({fmt(sm['mean'])}).")
    lines.append(f"- 4 из 5 фолдов положительны: **{'да' if sum(x > 0 for x in d_main) >= 4 else 'нет'}**.")
    lines.append(f"- 95% интервал не пересекает 0: **{'да' if (sm['mean'] - 1.96 * sm['se']) > 0 else 'нет'}**.")
    lines.append(f"- 3 seed'а не хуже neural bigram: **{'да' if ok_seeds else 'нет'}**.")
    lines.append(f"- 5-грамма не лучше MLP больше чем на 0,02: **{'да' if ok_ngram else 'нет'}** "
                 f"({fmt(s5['mean'])}).")
    lines.append(f"- Перемешивание ухудшает MLP ≥ 0,05: **{'да' if ok_shuffle else 'нет'}** "
                 f"({fmt(so['mean'])}).")
    lines.append(f"- Δ к neural bigram на перемешанных (диагностика, не критерий): "
                 f"{fmt(ssh['mean'])}.")
    lines.append(f"- **Вердикт R2:** {'пройден' if verdict else 'не пройден'}.\n")
    lines.append("## 4. Что это значит\n")
    if verdict:
        lines.append("MLP с окном 5 даёт Δ к neural bigram выше порога, устойчиво по фолдам "
                     "и seed'ам; на перемешанных данных Δ исчезает, 5-грамма не объясняет "
                     "выигрыш. Это разрешает R3, но не является доказательством языка.\n")
    else:
        lines.append("R2 не пройден: либо Δ к neural bigram нет, либо он объясняется "
                     "5-граммой/перемешиванием. R3/R4 не запускаются; это отрицательный "
                     "результат, а не повод менять порог. Если 5-грамма лучше MLP, "
                     "длинный контекст есть, но нейросеть для него не нужна.\n")
    lines.append("## 5. Как воспроизвести\n")
    lines.append("```bash\n./run -m scripts.analysis.lm.r2_mlp_window\n```\n")
    lines.append("Пре-регистрация: [`r2_prereg.md`](r2_prereg.md).\n")
    md = "\n".join(lines)
    p = R.write(R.LM, args.out, md)
    print(f"R2: Δ_main={sm['mean']:+.4f} 95%=±{1.96*sm['se']:.4f} "
          f"Δ_add1={sa['mean']:+.4f} Δ_5={s5['mean']:+.4f} "
          f"Δ_shuf={ssh['mean']:+.4f} verdict={'ok' if verdict else 'fail'}")
    print("запись:", p)


if __name__ == "__main__":
    main()
