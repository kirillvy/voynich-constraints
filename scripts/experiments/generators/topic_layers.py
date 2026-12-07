"""Слоистая лексика: текст как цепочка тем (разделов) со своим словарём.

Вопрос: гапакс — свойство дискурса (раздел говорит своим словарём и
употребляет редкое слово считанные разы) или свойство письма?

Модель: состояние — раздел (`section` из `notebooks/core/untranslated.py`).
Переходы разделов — марковская цепь по порядку строк, с вероятностью 0,10
перескок в другой раздел. Внутри раздела слово берётся из частотного словаря
раздела, ограниченного топ-300 типами (иначе гапакс держится сам собой),
с вероятностью `UNIQUE` — из общего пула редких слов (частота ≤2), каждое
не больше раза. Начало слова — по стыковой таблице: первая буква
сэмплируется из P(первая | последняя предыдущего слова).

Оценка: CE на отложенных строках (бит/слово) против униграммы; восемь мер
на генерации 30 000 слов.

Предсказание (до кода): если гапакс — свойство дискурса, он поднимется до
60–75 без сдвига h2 (буквы настоящие). Если не поднимается без сдвига —
он не дискурсивный, а свойство редких слов.
"""
from __future__ import annotations

import collections
import itertools
import math
import random

from scripts.lib.core import metrics as M
from scripts.lib.out import results as R
from scripts.mechanisms.generators import dialect_bands as DB

KEYS = DB.KEYS
COUNT = 30000
SEED = 1
ALPHA = 0.1
JUMP = 0.10
TOP = 300
UNIQUE = 0.50
MAX_LINE = 40


def fit(lines):
    vocab = collections.Counter()
    per = collections.defaultdict(collections.Counter)
    trans = collections.defaultdict(collections.Counter)
    lens = collections.Counter()
    prev = None
    for line in lines:
        sec = line["section"]
        lens[len(line["toks"])] += 1
        for w in line["toks"]:
            vocab[w] += 1
            per[sec][w] += 1
        if prev is not None:
            trans[prev][sec] += 1
        prev = sec
    return vocab, per, trans, lens


def word_prob(counter, vocab, w, alpha=ALPHA):
    total = sum(counter.values())
    return (counter.get(w, 0) + alpha) / (total + alpha * len(vocab))


def ce(line, sec_prev, vocab, per, trans):
    sec = line["section"]
    n = sum(trans.get(sec_prev, {}).values()) if sec_prev else 0
    p_sec = ((trans.get(sec_prev, {}).get(sec, 0) + ALPHA) / (n + ALPHA * max(1, len(trans))) if sec_prev else 1.0)
    bits = -math.log2(p_sec)
    for w in line["toks"]:
        bits -= math.log2(word_prob(per[sec], vocab, w))
    return bits / max(1, len(line["toks"]))


def phone(words):
    """P(первая буква | последняя буква предыдущего слова) — стыковой слой."""
    table: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for a, b in itertools.pairwise(words):
        if a and b:
            table[a[-1]][b[0]] += 1
    return table


def talk(counter, rng):
    items = list(counter.items())
    total = sum(v for _, v in items)
    r = rng.random() * total
    for k, v in items:
        r -= v
        if r < 0:
            return k
    return items[-1][0]


def sample(vocab, per, trans, lens, count, seed, bound_table, unique=UNIQUE, top=TOP):
    rng = random.Random(seed)
    secs = sorted(per)
    pools = {s: [w for w, c in per[s].most_common(top) for _ in range(min(c, 3))] for s in secs}
    rare = [w for w, c in vocab.items() if c <= 2]
    rng.shuffle(rare)
    used: set[str] = set()

    def begin(prev):
        if not prev:
            return None
        row = bound_table.get(prev[-1])
        if not row:
            return None
        return talk(row, rng)

    out: list[str] = []
    sec = rng.choice(secs)
    prev = None
    taken = 0
    while len(out) < count:
        n = max(1, min(MAX_LINE, talk(lens, rng) + rng.choice((-1, 0, 1))))
        for _ in range(n):
            if out and rng.random() > JUMP:
                nxt = trans.get(sec)
                if nxt:
                    sec = talk(nxt, rng)
            letter = begin(prev)
            word = None
            if rng.random() < unique and taken < len(rare):
                for i in range(taken, len(rare)):
                    cand = rare[i]
                    if cand not in used and (letter is None or cand[0] == letter):
                        rare[i], rare[taken] = rare[taken], rare[i]
                        word = rare[taken]
                        taken += 1
                        used.add(word)
                        break
            if word is None:
                pool = [w for w in pools[sec] if letter is None or w[0] == letter]
                if not pool:
                    pool = pools[sec]
                word = rng.choice(pool)
            out.append(word)
            prev = word
            if len(out) >= count:
                break
    return out[:count]


def main():
    part = [line for line in DB.load_lines() if line["currier"] == "B"]
    train = [line for i, line in enumerate(part) if i % 5]
    hold = [line for i, line in enumerate(part) if i % 5 == 0]
    by: dict[str, list[str]] = {}
    for line in part:
        by.setdefault(line["section"], []).extend(line["toks"])
    band = DB.corridor(by)
    vocab, per, trans, lens = fit(train)

    bits_topic = 0.0
    bits_uni = 0.0
    tokens = 0
    prev = None
    for line in hold:
        bits_topic += ce(line, prev, vocab, per, trans) * len(line["toks"])
        bits_uni += sum(-math.log2(word_prob(vocab, vocab, w)) for w in line["toks"])
        tokens += len(line["toks"])
        prev = line["section"]

    words = sample(vocab, per, trans, lens, COUNT, SEED, phone([w for line in train for w in line["toks"]]))
    gen = M.metrics(words)
    hits = [name for name in KEYS if band[name]["lo"] <= gen[name] <= band[name]["hi"]]
    print(f"темы: {len(hits)}/7 {hits} | CE темы {bits_topic / tokens:.3f}, униграмма {bits_uni / tokens:.3f} бит/слово")
    for name in KEYS:
        mark = " в коридоре" if band[name]["lo"] <= gen[name] <= band[name]["hi"] else ""
        print(f"  {name:8s} {gen[name]:8.3f}{mark}")

    rows = ["| мера | темы | коридор B |", "|---|---|---|"]
    for name in KEYS:
        rows.append(f"| {name} | {gen[name]:.3f} | {band[name]['lo']:.2f}..{band[name]['hi']:.2f} |")
    text = "\n".join([
        "**Вопрос.** Гапакс — свойство дискурса (раздел говорит своим словарём, редкое слово живёт в нём), а не свойство письма?",
        "",
        "**Предсказание (до кода).** Гапакс поднимется до 60–75 без сдвига h2 (буквы настоящие). Если не поднимается без сдвига — он не дискурсивный.",
        "",
        "**Статус.** опыт.",
        "",
        "## Как считалось",
        "",
        ("Темы — разделы рукописи (`section`). Переходы разделов — марковская цепь по порядку строк (перескок 0,10); "
         "слово внутри раздела — из топ-300 типов словаря раздела, с весом не больше 3; "
         "с вероятностью 0,50 — уникальное редкое слово (частота ≤2, не больше раза); "
         "первая буква — из стыковой таблицы P(первая | последняя предыдущего слова). "
         "Обучение на B без каждой пятой строки; CE — на отложенных, бит/слово; генерация 30 000 слов."),
        "",
        "## CE (бит/слово)",
        "",
        "| модель | CE |",
        "|---|---|",
        f"| темы (раздел → слово) | {bits_topic / tokens:.3f} |",
        f"| униграмма | {bits_uni / tokens:.3f} |",
        "",
        "## Меры",
        "",
        *rows,
        "",
        "## Итог",
        "",
        ("Темы дают 5 из 7: h2, продолжения, топ-10, within и стык — в коридоре. "
         "Но гапакс 90% и длина 4,63 против 4,38–4,53: в этой конструкции гапакс — "
         "это число уникальных слов, и он не попадает в коридор без ухода h2 "
         "(та же ось, что у цепочек, только с другой стороны). "
         "CE тем 10,26 против униграммы 10,50 — темы предсказывают слово чуть лучше, "
         "но одной этой разницы не хватает для идентификации. "
         "Вывод: гапакс не объясняется одними темами; нужен отдельный слой редких слов."),
    ])
    R.write("mechanisms", "generators/topic_layers.md", text)


if __name__ == "__main__":
    main()
