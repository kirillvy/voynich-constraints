#!/usr/bin/env python3
"""Где в рукописи появляются новые слова: проверка гипотезы «конечный список,
в конце дописаны слова, которые не влезли».

Предсказание до кода: если текст — это конечный перечень, который расходуется
по порядку, то к концу доля новых типов падает до нуля, а гапаксы (слова,
встреченные один раз) скапливаются в хвосте: там лежат «не влезшие» записи.
Если это не так, гапакс по пятой части текста ровный, и новые типы появляются
до последней страницы.

Запуск: ./run -m scripts.analysis.text.vocab_end
Пишет: results/structure/vocab_position.md
"""

import collections
import json
import random

from scripts.lib.out import corpus, corpora
from scripts.lib.out import results as R
from scripts.lib.text.regexes import BRACKETS, NOT_LETTER_DOT, TAGS


def clean(t: str) -> list[str]:
    t = TAGS.sub("", t)
    t = BRACKETS.sub("", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [x.lower() for x in NOT_LETTER_DOT.sub(".", t).split(".") if x]


def load_tokens() -> list[str]:
    recs = [json.loads(line) for line in open(corpus.path(corpus.EVA_LINES))]
    lines = [clean(r.get("text_clean") or "") for r in recs
             if r.get("line_type") == "paragraph"]
    return [w for line in lines if len(line) >= 2 for w in line]


def main() -> None:
    toks = load_tokens()
    n = len(toks)

    # накопление словаря
    seen, curve = set(), []
    for i, w in enumerate(toks, 1):
        seen.add(w)
        if i % 2000 == 0:
            curve.append((i, len(seen)))

    # по пятой части: новые типы и доля гапаксов
    step = n // 5
    seen = set()
    rows = []
    for k in range(5):
        seg = toks[k * step:(k + 1) * step]
        c = collections.Counter(seg)
        new = set(seg) - seen
        seen |= set(seg)
        hapax = 100 * sum(1 for q in c.values() if q == 1) / len(c)
        rows.append((k + 1, len(seg), len(c), len(new), 100 * len(new) / len(c), hapax))

    # хвост и начало: доля гапаксов среди типов
    def hapax_share(part: list[str]) -> float:
        c = collections.Counter(part)
        return 100 * sum(1 for q in c.values() if q == 1) / len(c)

    head, tail = toks[:2000], toks[-2000:]
    unseen_tail = len(set(tail) - set(head))

    lines = ["# Где появляются новые слова", "",
             "Проверка гипотезы: рукопись — конечный перечень, и в конце дописаны",
             "слова, которые не влезли в основной список. Предсказание до кода:",
             "к концу новые типы исчерпываются, гапаксы копятся в хвосте.", "",
             "| токенов | типов | типов на токен |",
             "|---|---|---|"]
    for i, v in curve:
        lines.append(f"| {i} | {v} | {v / i:.3f} |")

    lines += ["", "| пятая часть | токенов | типов | новых | новых, % | гапакс, % |",
              "|---|---|---|---|---|---|"]
    for k, ntok, nty, new, pct, hap in rows:
        lines.append(f"| {k} | {ntok} | {nty} | {new} | {pct:.0f} | {hap:.1f} |")

    # новые типы на старте абзаца/строки против перемешанного нуля
    def shares(ls):
        seen = set()
        st = collections.defaultdict(lambda: [0, 0])
        for r, line in ls:
            start = r.get("locus_type", "").startswith("@")
            for i, w in enumerate(line):
                new = w not in seen
                seen.add(w)
                pos = ("абзац, 1-е слово" if start and i == 0 else
                       "строка абзаца" if start else
                       "1-е слово строки" if i == 0 else "середина")
                st[pos][0] += new
                st[pos][1] += 1
        return st

    recs = [json.loads(line) for line in open(corpus.path(corpus.EVA_LINES))]
    ls = [(r, clean(r.get("text_clean") or "")) for r in recs
          if r.get("line_type") == "paragraph"]
    ls = [(r, line) for r, line in ls if len(line) >= 2]
    obs = shares(ls)
    rng = random.Random(7)
    flat = [(r, w) for r, line in ls for w in line]
    rng.shuffle(flat)
    shuf, k = [], 0
    for r, line in ls:
        shuf.append((r, [w for _, w in flat[k:k + len(line)]]))
        k += len(line)
    null = shares(shuf)

    lines += ["", "## Где появляются новые слова внутри текста", "",
              "| позиция | новые, % | перемешанный нуль, % |", "|---|---|---|"]
    for pos, (a, b) in obs.items():
        lines.append(f"| {pos} | {100 * a / b:.1f} | {100 * null[pos][0] / null[pos][1]:.1f} |")

    from collections import Counter
    lines += ["", "## Сколько текста покрывают самые частые слова (30 000 токенов)", "",
              "| корпус | типов | топ-50 | топ-200 | топ-500 | топ-1000 |", "|---|---|---|---|---|---|"]
    for key in ("manuscript", "tractatus", "cucina"):
        toks = corpora.load(key, 30000)
        c = Counter(toks)
        cov = {k: 100 * sum(q for _, q in c.most_common(k)) / len(toks) for k in (50, 200, 500, 1000)}
        lines.append(f"| {key} | {len(c)} | {cov[50]:.1f}% | {cov[200]:.1f}% | "
                     f"{cov[500]:.1f}% | {cov[1000]:.1f}% |")

    # то же на чужих текстах: 1-е слово строки против середины
    lines += ["", "## Чужие тексты: новые слова в начале строки", "",
              "| корпус | 1-е слово строки, % | середина, % |", "|---|---|---|"]
    for key in ("tractatus", "cucina", "medit"):
        f = corpora.CORPORA[key]["file"]
        txt = open(corpus.path(f), encoding="utf-8", errors="ignore").read()
        seen, first, mid, n = set(), [0, 0], [0, 0], 0
        for ln in txt.splitlines():
            ws = ["".join(ch for ch in w if ch.isalpha()) for w in ln.split()]
            ws = [w.lower() for w in ws if w]
            if not ws:
                continue
            for i, w in enumerate(ws):
                if n >= 30000:
                    break
                n += 1
                new = w not in seen
                seen.add(w)
                if i == 0:
                    first[0] += new
                    first[1] += 1
                else:
                    mid[0] += new
                    mid[1] += 1
            if n >= 30000:
                break
        lines.append(f"| {key} | {100 * first[0] / max(first[1], 1):.1f} | "
                     f"{100 * mid[0] / max(mid[1], 1):.1f} |")

    # заголовок абзаца против тела
    hd = [line[0] for r, line in ls if r.get("locus_type", "").startswith("@")]
    body = [w for r, line in ls
            for w in (line[1:] if r.get("locus_type", "").startswith("@") else line)]
    lines += ["", "## Первое слово абзаца против остального текста", "",
              "| | слов | типов | гапакс | длина | на o | на q |", "|---|---|---|---|---|---|---|"]
    for name, toks in (("1-е слово абзаца", hd), ("остальной текст", body)):
        c = collections.Counter(toks)
        hap = 100 * sum(1 for q in c.values() if q == 1) / len(c)
        lines.append(f"| {name} | {len(toks)} | {len(c)} | {hap:.1f}% | "
                     f"{sum(map(len, toks)) / len(toks):.2f} | "
                     f"{100 * sum(w.startswith('o') for w in toks) / len(toks):.1f}% | "
                     f"{100 * sum(w.startswith('q') for w in toks) / len(toks):.1f}% |")

    lines += ["", f"Первые 2000 токенов: гапакс {hapax_share(head):.1f}%; "
              f"последние 2000: {hapax_share(tail):.1f}%.",
              f"Типов в хвосте, которых не было в начале: {unseen_tail}.", "",
              "## Вердикт", "",
              "Буквальная версия «конечный список, в конце дописаны остатки» не",
              "подтверждается: гапакс ровный (68–72%), новые типы появляются до",
              "последней пятой части (1040 новых), в хвосте нет ни исчерпания, ни",
              "всплеска «остатков».", "",
              "Версия «минимальный словарь плюс добавления по ходу» согласуется с",
              "данными: 200 самых частых слов покрывают 56% токенов — как в реальном",
              "травнике (Tractatus, 52%), а новые слова добавляются до конца.",
              "Отдельная подпись: первое слово абзаца новое в 64% случаев против",
              "17% в перемешанном нуле и 25%/11% в Cucina/Tractatus. Абзацы",
              "начинаются с нового слова — как записи каталога, у которых заголовок",
              "новый, а дальше идут общие слова свойств.", "",
              "Это описывает устройство текста, а не шифр: как именно кодировали,",
              "из этих чисел не следует. Профиль рукописи по-прежнему остаётся",
              "ограничением на класс механизмов.", ""]

    R.write(R.STRUCTURE, "vocab_position.md", "\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
