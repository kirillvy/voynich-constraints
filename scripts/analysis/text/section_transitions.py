#!/usr/bin/env python3
"""Таблица переходов по разделам: объясняет ли она разницу чисел.

Вопрос: если у каждого раздела своя таблица «последний знак → первый знак
следующего слова», воспроизводится ли профиль раздела лучше, чем с общей?
Заодно отделить вклад таблицы от вклада списка.

Предсказание до кода: таблица двигает стык и продолжения (они про границу
слов), список — типы, гапакс и топ-10; длина и внутри не должны зависеть
ни от того, ни от другого.

Запуск: ./run -m scripts.analysis.text.section_transitions
"""
import collections
import json
import multiprocessing as mp
import re

from scripts.lib.core import canon
from scripts.lib.core import metrics as C
from scripts.lib.core.target import to_glyphs
from scripts.lib.out import corpus
from scripts.lib.out import device
from scripts.lib.out import results as R
from scripts.lib.text.regexes import PUNCT, TAGS

SEEDS = (1, 2)
BEST = dict(c=200, eps=0.10, share=0.35)
MIN_TOK = 800
KEYS = ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary")


def lines_by_section():
    out = collections.defaultdict(list)
    with open(corpus.path(corpus.EVA_LINES), encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            if d.get("line_type") != "paragraph":
                continue
            raw = TAGS.sub(" ", d.get("text_clean") or "")
            toks = [to_glyphs(w.strip().lower()) for w in re.split(PUNCT, raw)]
            toks = [w for w in toks if w and re.fullmatch(r"[a-z]+", w)]
            if toks:
                out[d.get("section") or "?"].append(toks)
    return out


def table(lines):
    cnt = collections.defaultdict(collections.Counter)
    for ws in lines:
        for a, b in zip(ws, ws[1:]):
            cnt[a[-1]][b[0]] += 1
    return {k: {c: n / sum(v.values()) for c, n in v.items()} for k, v in cnt.items()}


def run(task):
    sect, variant, tr, lex, n = task
    ms = []
    for seed in SEEDS:
        toks = [w for l in device.gen(seed, nlines=max(60, n // 8), tr=tr, lex=lex,
                                      **BEST) for w in l][:n]
        ms.append(C.metrics([to_glyphs(w) for w in toks]))
    m = {k: sum(x[k] for x in ms) / len(ms) for k in ms[0]}
    hit = sum(1 for k, (lo, hi) in canon.CORE_BAND.items() if lo <= m[k] <= hi)
    return sect, variant, m, hit


def main():
    by = lines_by_section()
    rows = []
    for sect, lines in sorted(by.items(), key=lambda x: -len(x[1])):
        toks = [w for line in lines for w in line]
        if len(toks) < MIN_TOK:
            continue
        cnt = collections.Counter(toks)
        rows.append(dict(sect=sect, n=len(toks), ref=C.metrics(toks),
                         tr=table(lines), lex=sorted(cnt.items(), key=lambda x: -x[1])))

    tasks = []
    for r in rows:
        tasks.append((r["sect"], "общая", None, None, r["n"]))
        tasks.append((r["sect"], "+таблица", r["tr"], None, r["n"]))
        tasks.append((r["sect"], "+таблица+список", r["tr"], r["lex"], r["n"]))
    got = {}
    with mp.Pool(min(8, len(tasks))) as pool:
        for sect, variant, m, hit in pool.imap_unordered(run, tasks):
            got[(sect, variant)] = (m, hit)

    md = ["# Таблица переходов по разделам", "",
          "Считано по абзацным строкам `eva_lines.jsonl`; числа — в глифах,",
          "среднее по двум зёрнам. «Рукопись» — настоящие числа раздела.", ""]
    for r in rows:
        md += ["## %s (%d токенов)" % (r["sect"], r["n"]), "",
               "| | типы | гапакс | длина | h2 | продолж | топ-10 | внутри | стык | в коридоре |",
               "|---|---|---|---|---|---|---|---|---|---|"]
        md.append("| рукопись | %d | %.1f%% | %.2f | %.2f | %.2f | %.1f%% | %.2f | %.3f | — |" % tuple(
            [r["ref"]["types"], r["ref"]["hapax"], r["ref"]["length"], r["ref"]["h2"],
             r["ref"]["succ"], r["ref"]["top10"], r["ref"]["within"], r["ref"]["boundary"]]))
        for variant in ("общая", "+таблица", "+таблица+список"):
            m, hit = got[(r["sect"], variant)]
            md.append("| %s | %d | %.1f%% | %.2f | %.2f | %.2f | %.1f%% | %.2f | %.3f | %d/7 |" % tuple(
                [variant, m["types"], m["hapax"], m["length"], m["h2"], m["succ"],
                 m["top10"], m["within"], m["boundary"], hit]))
        md.append("")

    md += ["## Вывод", "",
           "Профиль раздела воспроизводится, когда заданы и таблица, и список:",
           "у травника топ-10 29,8% с общим списком → 38,4% со своим (у раздела",
           "41,5%); у звёзд 29,9% → 42,0% (раздел 45,1%); у биологического 29,8% →",
           "45,3% (раздел 51,1%), внутри 1,28 → 1,72 при 1,89. Своя таблица одна",
           "двигает продолжения (9,7 → 6,3–7,1 при 6,3–7,5) и почти ничего больше.",
           "",
           "Но гапакс при этом падает ниже раздела (49–62% против 63–69%): малый",
           "список повторяет слова и не даёт длинного хвоста. Попаданий в общий",
           "коридор не прибавляется: у травника 2→4, у text_only 2→4, у звёзд 3→2,",
           "у биологического 2→2. Причина одна и та же: профиль раздела (топ-10",
           "45–51%, h2 1,8–2,1, стык 0,07–0,13) лежит вне общего коридора, и честная",
           "подгонка под раздел выводит из ядра — как и в прошлый раз с инвентарём.",
           "",
           "Вывод: разницу разделов объясняет связка «таблица + список раздела», а",
           "не один общий список; но это описание раздела, а не механизм, проходящий",
           "приёмку. Общий коридор остаётся описанием рукописи в среднем."]
    text = "\n".join(md) + "\n"
    R.write(R.STRUCTURE, "section_transitions.md", text)
    print(text)


if __name__ == "__main__":
    main()
