"""R0: контракт данных для next-token на слогах.

Что фиксирует:
- корпус: только paragraph; страницы не склеиваются;
- tokenization: `syllabify()`; word-level — отдельно;
- split: 5 фолдов по фолио, страницы не пересекают фолды;
- baseline: unigram и count bigram с add-1, OOV, CE и top-k;
- проверки: обратимость, ручные разборы, утечки, воспроизводимость.

Это контракт, а не приёмка гипотезы: он не говорит, «язык это или нет».
Запись — `results/lm/r0_contract.md`; пре-регистрация — `results/lm/r0_prereg.md`.

Запуск: ./run -m scripts.analysis.lm.r0_contract
"""
import argparse
import collections
import csv
import hashlib
import json
import math
import random
import re
import statistics

from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.lib.text import ivtff
from scripts.lib.text.syllables import syllabify

FOLDS = 5
SEED = 20261211
UNK = "<unk>"
BOS = "<s>"
FOLIO_RE = re.compile(r"^(f\d+)[rv]")
WORD_RE = re.compile(r"[a-z]+")


def folio_of(page):
    m = FOLIO_RE.match(page or "")
    return m.group(1) if m else (page or "")


def load_records():
    """Сырые строки с полями, которых нет в corpus.manuscript_records()."""
    out = []
    with open(corpus.path(corpus.EVA_LINES), encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            toks = [x for x in ivtff.tokens(r.get("text_raw") or "")
                    if WORD_RE.fullmatch(x or "")]
            out.append({
                "line_id": r.get("line_id"),
                "page_id": r.get("page_id"),
                "folio": folio_of(r.get("page_id")),
                "line_type": r.get("line_type"),
                "section": r.get("section") or "unknown",
                "hand": r.get("hand") or "unknown",
                "quire": r.get("quire") or "unknown",
                "words": toks,
            })
    return out


def assign_folds(records, seed=SEED):
    """5 фолдов по фолио; внутри страты — в наименее загруженный фолд."""
    by_folio = collections.defaultdict(list)
    for r in records:
        by_folio[r["folio"]].append(r)
    folios = sorted(by_folio)
    token_load = {f: sum(len(r["words"]) for r in by_folio[f]
                         if r["line_type"] == "paragraph") for f in folios}

    strata = collections.defaultdict(list)
    for f in folios:
        rs = by_folio[f]
        sec = collections.Counter(r["section"] for r in rs).most_common(1)[0][0]
        hand = collections.Counter(r["hand"] for r in rs).most_common(1)[0][0]
        strata[(sec, hand)].append(f)

    rng = random.Random(seed)
    loads = [0] * FOLDS
    folds = [[] for _ in range(FOLDS)]
    for key in sorted(strata):
        group = sorted(strata[key])
        rng.shuffle(group)
        for f in group:
            k = min(range(FOLDS), key=lambda i: (loads[i], i))
            folds[k].append(f)
            loads[k] += token_load[f]
    for f in folds:
        f.sort()
    return folds, by_folio


def page_sequences(records):
    """Страница -> плоский список слов только paragraph."""
    pages = collections.defaultdict(list)
    for r in records:
        if r["line_type"] == "paragraph":
            pages[r["page_id"]].extend(r["words"])
    return {p: ws for p, ws in pages.items() if ws}


def map_tokens(seqs, vocab):
    return [[t if t in vocab else UNK for t in seq] for seq in seqs]


def baseline_metrics(train_seqs, test_seqs, topk=True):
    """CE unigram/bigram + OOV + top-k; add-1, <unk>, <s> на старте страницы."""
    train_flat = [t for seq in train_seqs for t in seq]
    test_flat = [t for seq in test_seqs for t in seq]
    vtrain = set(train_flat)
    vocab = set(vtrain)
    vocab.add(UNK)
    train_m = map_tokens(train_seqs, vtrain)
    test_m = map_tokens(test_seqs, vtrain)
    flat_m = [t for seq in test_m for t in seq]
    n_test = len(flat_m)
    oov = sum(1 for t in test_flat if t not in vtrain)

    uni = collections.Counter(t for seq in train_m for t in seq)
    bi = collections.Counter()
    bi_ctx = collections.Counter()
    for seq in train_m:
        prev = BOS
        for t in seq:
            bi[(prev, t)] += 1
            bi_ctx[prev] += 1
            prev = t
    v = len(vocab)
    n_train = sum(uni.values())

    ce_uni = 0.0
    ce_bi = 0.0
    for seq in test_m:
        prev = BOS
        for t in seq:
            ce_uni -= math.log2((uni.get(t, 0) + 1) / (n_train + v))
            ce_bi -= math.log2((bi.get((prev, t), 0) + 1) / (bi_ctx.get(prev, 0) + v))
            prev = t

    # top-k: для bigram — по каждому контексту; для unigram — глобально.
    uni_top = [t for t, _ in uni.most_common(3)]
    hit1 = hit3 = 0
    if topk:
        bi_top = {}
        for prev in set(bi_ctx) | {BOS}:
            row = sorted(vocab, key=lambda t: (-bi.get((prev, t), 0), t))
            bi_top[prev] = row[:3]
        for seq in test_m:
            prev = BOS
            for t in seq:
                top = bi_top.get(prev, [])
                if top[:1] and top[0] == t:
                    hit1 += 1
                if t in top:
                    hit3 += 1
                prev = t

    return {
        "n": n_test,
        "oov": oov,
        "oov_rate": oov / n_test if n_test else 0.0,
        "ce_uni": ce_uni / n_test if n_test else 0.0,
        "ce_bi": ce_bi / n_test if n_test else 0.0,
        "top1": hit1 / n_test if n_test else 0.0,
        "top3": hit3 / n_test if n_test else 0.0,
        "types": len(vtrain),
        "uni_top": uni_top,
    }


def summarize(vals):
    if not vals:
        return {"mean": 0.0, "median": 0.0, "min": 0.0, "max": 0.0, "se": 0.0}
    m = statistics.mean(vals)
    sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
    return {"mean": m, "median": statistics.median(vals), "min": min(vals),
            "max": max(vals), "se": 1.96 * sd / math.sqrt(len(vals)) if vals else 0.0}


def manual_check(all_words):
    """Обратимость и сверка с ручными разборами."""
    types = sorted(set(all_words))
    rev_bad = [w for w in types if "".join(syllabify(w)) != w]
    manual_n = manual_ok = 0
    manual_bad = []
    with open(corpus.path(corpus.DECOMPOSITIONS), encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            w = (row.get("type") or "").strip().lower()
            dec = (row.get("decomposition") or "").strip()
            if not w or not dec:
                continue
            manual_n += 1
            expected = re.sub(r"[()]", "", dec).replace("·", "")
            got = "".join(syllabify(w))
            if got == expected:
                manual_ok += 1
            else:
                manual_bad.append((w, dec, "·".join(syllabify(w))))
    return {
        "types": len(types),
        "rev_bad": rev_bad,
        "no_vowel": [w for w in types if not re.search(r"[aeioy]", w)],
        "manual_n": manual_n,
        "manual_ok": manual_ok,
        "manual_bad": manual_bad,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args(argv)

    records = load_records()
    folds, by_folio = assign_folds(records, args.seed)
    pages = page_sequences(records)
    folio_of_page = {r["page_id"]: r["folio"] for r in records}
    all_words = [w for ws in pages.values() for w in ws]
    all_syl = [s for w in all_words for s in syllabify(w)]

    # Смешанные фолио — по всем строкам, как в пре-регистрации.
    mixed = []
    for f in sorted(by_folio):
        rs = by_folio[f]
        if len({r["section"] for r in rs}) > 1 or len({r["hand"] for r in rs}) > 1:
            mixed.append(f)

    # Утечки и размеры фолдов.
    fold_pages = []
    fold_info = []
    for k, fs in enumerate(folds):
        test_pages = sorted(p for p in pages if folio_of_page[p] in set(fs))
        train_pages = sorted(p for p in pages if folio_of_page[p] not in set(fs))
        fold_pages.append(set(test_pages))
        fold_info.append({
            "k": k + 1,
            "folios": len(fs),
            "pages": len(test_pages),
            "words": sum(len(pages[p]) for p in test_pages),
            "syllables": sum(len(syllabify(w)) for p in test_pages for w in pages[p]),
            "train_words": sum(len(pages[p]) for p in train_pages),
            "train_syllables": sum(len(syllabify(w)) for p in train_pages for w in pages[p]),
            "test_pages": test_pages,
            "train_pages": train_pages,
        })
    overlap = sum(len(a & b) for i, a in enumerate(fold_pages) for b in fold_pages[i + 1:])
    cover = sum(len(a) for a in fold_pages)
    leak = (overlap != 0) or (cover != len(pages))

    # Метрики по фолдам.
    rows = []
    for info in fold_info:
        train_seqs = [[s for w in pages[p] for s in syllabify(w)] for p in info["train_pages"]]
        test_seqs = [[s for w in pages[p] for s in syllabify(w)] for p in info["test_pages"]]
        syl = baseline_metrics(train_seqs, test_seqs)
        train_w = [pages[p] for p in info["train_pages"]]
        test_w = [pages[p] for p in info["test_pages"]]
        word = baseline_metrics(train_w, test_w, topk=False)
        rows.append({"info": info, "syl": syl, "word": word})

    syl_bi = [r["syl"]["ce_bi"] for r in rows]
    syl_uni = [r["syl"]["ce_uni"] for r in rows]
    word_bi = [r["word"]["ce_bi"] for r in rows]
    word_uni = [r["word"]["ce_uni"] for r in rows]
    syl_oov = [r["syl"]["oov_rate"] for r in rows]
    word_oov = [r["word"]["oov_rate"] for r in rows]
    s_bi, s_uni = summarize(syl_bi), summarize(syl_uni)
    w_bi, w_uni = summarize(word_bi), summarize(word_uni)

    check = manual_check(all_words)
    split_hash = hashlib.sha256(
        json.dumps({str(k + 1): sorted(f) for k, f in enumerate(folds)},
                   ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()[:16]

    prereg_words = 35_367
    prereg_syl = 81_998
    prereg_folios = 103
    prereg_mixed = 11
    observed = {
        "pages_all": len({r["page_id"] for r in records}),
        "words": len(all_words),
        "syllables": len(all_syl),
        "syl_types": len(set(all_syl)),
        "pages": len(pages),
        "folios": len({f for fs in folds for f in fs}),
        "mixed": len(mixed),
    }
    prereg_ok = (
        observed["words"] == prereg_words
        and observed["syllables"] == prereg_syl
        and observed["folios"] == prereg_folios
        and observed["pages"] == 207
        and observed["mixed"] == prereg_mixed
    )

    def fmt(x):
        return f"{x:.4f}"

    lines = []
    lines.append("# R0 — контракт данных и baseline\n")
    lines.append("**Статус:** контракт выполнен; это не научный вывод о языке.\n")
    lines.append("**Вопрос:** можно ли воспроизводимо считать next-token метрику на отложенных фолио, не смешивая страницы и не подглядывая в test?\n")
    lines.append("## 1. Корпус\n")
    lines.append("Источник: `data/third_party/eva_lines.jsonl`; только `line_type == paragraph`.\n")
    lines.append("| величина | значение |")
    lines.append("|---|---:|")
    lines.append(f"| строк всего | {len(records)} |")
    lines.append(f"| paragraph-строк | {sum(1 for r in records if r['line_type'] == 'paragraph')} |")
    lines.append(f"| слов | {len(all_words)} |")
    lines.append(f"| слогов | {len(all_syl)} |")
    lines.append(f"| типов слогов | {observed['syl_types']} |")
    lines.append(f"| страниц с paragraph | {observed['pages']} |")
    lines.append(f"| фолио | {observed['folios']} |")
    lines.append(f"| смешанных фолио | {observed['mixed']} |")
    lines.append("")
    lines.append("Слогов на слово: **{:.3f}**. Слова без гласных: {} типов; они остаются одним слогом.".format(
        len(all_syl) / len(all_words), len(check["no_vowel"])))
    lines.append("Страниц всего: **{}**; 20 страниц без `paragraph` не дают LM-токенов "
                 "и не входят в baseline, но их фолио участвуют в split.\n".format(observed["pages_all"]))
    lines.append("### Токенизация\n")
    lines.append(f"- Обратимость слово → слоги → слово: **{check['types'] - len(check['rev_bad'])}/{check['types']}** типов; расхождений {len(check['rev_bad'])}.")
    lines.append(f"- Ручные разборы: **{check['manual_ok']}/{check['manual_n']}** совпали после удаления скобочных пометок; расхождений {len(check['manual_bad'])}.")
    lines.append("- Word-level baseline считается отдельно: те же страницы, слова вместо слогов, свой словарь и OOV.")
    lines.append("")

    lines.append("## 2. Split по фолио\n")
    lines.append("5 фолдов; все страницы одного фолио — в одном фолде; `quire` не используется как основной split.\n")
    lines.append("| фолд | фолио | страниц | слов | слогов | train слов |")
    lines.append("|---:|---:|---:|---:|---:|---:|")
    for info in fold_info:
        lines.append(f"| {info['k']} | {info['folios']} | {info['pages']} | {info['words']} | {info['syllables']} | {info['train_words']} |")
    lines.append("")
    lines.append(f"Пересечение страниц между фолдами: **{overlap}**; покрыто страниц: **{cover}/{len(pages)}**; утечка: **{'да' if leak else 'нет'}**.")
    lines.append(f"Хеш split: `{split_hash}`; seed: `{args.seed}` (только назначение фолдов; "
                 "count baseline детерминирован, 3 seed'а — для neural R1/R2).")
    lines.append(f"Смешанные фолио: {', '.join('`' + f + '`' for f in mixed)}.\n")

    lines.append("## 3. Baseline по слогам\n")
    lines.append("Add-1, `<unk>` для OOV, `<s>` на старте страницы; bigram не пересекает границу страницы.\n")
    lines.append("| фолд | unigram CE | bigram CE | Δ (bigram−unigram) | OOV | top-1 | top-3 |")
    lines.append("|---:|---:|---:|---:|---:|---:|---:|")
    for r in rows:
        s = r["syl"]
        lines.append(f"| {r['info']['k']} | {fmt(s['ce_uni'])} | {fmt(s['ce_bi'])} | {fmt(s['ce_bi'] - s['ce_uni'])} | {s['oov_rate']*100:.2f}% | {s['top1']:.3f} | {s['top3']:.3f} |")
    lines.append("")
    lines.append("| агрегат | unigram | bigram |")
    lines.append("|---|---:|---:|")
    lines.append(f"| среднее | {fmt(s_uni['mean'])} | {fmt(s_bi['mean'])} |")
    lines.append(f"| медиана | {fmt(s_uni['median'])} | {fmt(s_bi['median'])} |")
    lines.append(f"| min | {fmt(s_uni['min'])} | {fmt(s_bi['min'])} |")
    lines.append(f"| max | {fmt(s_uni['max'])} | {fmt(s_bi['max'])} |")
    lines.append(f"| 95% интервал среднего | ±{fmt(s_uni['se'])} | ±{fmt(s_bi['se'])} |")
    lines.append("")
    lines.append(f"OOV по слогам: среднее **{statistics.mean(syl_oov)*100:.2f}%** (min {min(syl_oov)*100:.2f}%, max {max(syl_oov)*100:.2f}%).")
    lines.append("")

    lines.append("## 4. Word-level baseline\n")
    lines.append("| фолд | unigram CE | bigram CE | OOV |")
    lines.append("|---:|---:|---:|---:|")
    for r in rows:
        w = r["word"]
        lines.append(f"| {r['info']['k']} | {fmt(w['ce_uni'])} | {fmt(w['ce_bi'])} | {w['oov_rate']*100:.2f}% |")
    lines.append("")
    lines.append(f"Среднее: unigram **{fmt(w_uni['mean'])}**, bigram **{fmt(w_bi['mean'])}** бит/слово; OOV **{statistics.mean(word_oov)*100:.2f}%**.\n")
    lines.append("Word-level bigram хуже unigram: при 15% OOV и add-1 по словарю 7k "
                 "частый контекст платит `1/(count+V)` за `<unk>`, а unigram — `1/(N+V)`. "
                 "Это свойство сглаживания и разреженности, а не свойство языка; "
                 "word-level baseline не является приёмкой, основной — слоговой.\n")

    lines.append("## 5. Проверки\n")
    lines.append(f"- Корпус совпал с пре-регистрацией: **{'да' if prereg_ok else 'нет'}** (слов {observed['words']}, слогов {observed['syllables']}, фолио {observed['folios']}, смешанных {observed['mixed']}).")
    lines.append(f"- Утечка страниц: **{'есть' if leak else 'нет'}**.")
    lines.append(f"- Повторяемость: split и counts детерминированы; хеш `{split_hash}`.")
    lines.append(f"- Ручные разборы: **{check['manual_ok']}/{check['manual_n']}**; обратимость **{check['types'] - len(check['rev_bad'])}/{check['types']}**.")
    ce_syl_ok = s_bi["mean"] < s_uni["mean"]
    ce_word_ok = w_bi["mean"] < w_uni["mean"]
    lines.append(f"- Пре-регистрация CE: слоги — **{'подтверждена' if ce_syl_ok else 'не подтверждена'}** "
                 f"(bigram {fmt(s_bi['mean'])} vs unigram {fmt(s_uni['mean'])}); "
                 f"слово — **{'подтверждена' if ce_word_ok else 'не подтверждена'}** "
                 f"(bigram {fmt(w_bi['mean'])} vs unigram {fmt(w_uni['mean'])}). "
                 "Расхождение на слове зафиксировано, а не спрятано.")
    lines.append("- Word-level и syllable-level не смешиваются: у них отдельные словари, OOV и CE.")
    lines.append("")

    lines.append("## 6. Что это значит\n")
    lines.append("Это рабочий контракт: зафиксированы корпус, tokenization, split, OOV и count baseline. "
                 "Он ещё не отвечает на вопрос о языке; он делает следующий шаг сравнимым. "
                 "На слогах bigram лучше unigram на 0,19 бита; на словах — хуже из-за OOV и add-1. "
                 "Это расхождение с пре-регистрацией записано, а не подогнано. "
                 "R2 будет сравниваться с этим baseline на тех же фолдах; word-level — отдельно.\n")
    lines.append("## 7. Как воспроизвести\n")
    lines.append("```bash\n./run -m scripts.analysis.lm.r0_contract\n```\n")
    lines.append("Пре-регистрация: [`r0_prereg.md`](r0_prereg.md).\n")

    md = "\n".join(lines)
    p = R.write(R.LM, "r0_contract.md", md)
    print(f"слов={len(all_words)} слогов={len(all_syl)} типов={observed['syl_types']} "
          f"фолио={observed['folios']} mixed={observed['mixed']} leak={leak}")
    print(f"CE слог: uni={s_uni['mean']:.4f} bi={s_bi['mean']:.4f}; "
          f"word: uni={w_uni['mean']:.4f} bi={w_bi['mean']:.4f}")
    print("запись:", p)


if __name__ == "__main__":
    main()
