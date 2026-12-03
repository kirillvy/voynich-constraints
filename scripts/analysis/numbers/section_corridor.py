#!/usr/bin/env python3
"""Коридор как диапазон разделов: проходит ли устройство «разброс режимов».

Вопрос: если приёмку вести не по коридору ядра (среднее по рукописи), а по
диапазону между разделами, проходит ли устройство? И проходит ли устройство
со своим разделом — свой раздел?

Предсказание до кода: коридор разделов шире ядра; обычное устройство лежит
между разделами и по топ-10 и стыку не попадает ни в один раздел; устройство
со своим разделом ближе к нему, но диапазон разделов настолько широк, что
приёмка по нему слабее.

Запуск: ./run -m scripts.analysis.numbers.section_corridor
"""
import collections
import multiprocessing as mp

from scripts.analysis.text.section_transitions import lines_by_section, table
from scripts.lib.core import canon
from scripts.lib.core import metrics as C
from scripts.lib.core.target import to_glyphs
from scripts.lib.out import device
from scripts.lib.out import results as R

KEYS = tuple(canon.CORE_BAND)
SEEDS = (1, 2, 3)
BEST = dict(c=200, eps=0.10, share=0.35)
MIN_TOK = 800


def run(task):
    sect, kind, tr, lex, n = task
    ms = []
    for seed in SEEDS:
        toks = [w for l in device.gen(seed, nlines=max(60, n // 8), tr=tr, lex=lex,
                                      **BEST) for w in l][:n]
        ms.append(C.metrics([to_glyphs(w) for w in toks]))
    return sect, kind, {k: sum(m[k] for m in ms) / len(ms) for k in KEYS}


def hits(m, lo, hi):
    return sum(1 for k in KEYS if lo[k] <= m[k] <= hi[k])


def main():
    by = lines_by_section()
    rows = {}
    for sect, lines in by.items():
        toks = [w for line in lines for w in line]
        if len(toks) >= MIN_TOK:
            rows[sect] = dict(n=len(toks), ref=C.metrics(toks), tr=table(lines),
                              lex=sorted(collections.Counter(toks).items(), key=lambda x: -x[1]))
    lo = {k: min(r["ref"][k] for r in rows.values()) for k in KEYS}
    hi = {k: max(r["ref"][k] for r in rows.values()) for k in KEYS}

    tasks = []
    for sect, r in rows.items():
        tasks.append((sect, "общая", None, None, r["n"]))
        tasks.append((sect, "раздел", r["tr"], r["lex"], r["n"]))
    got = {}
    with mp.Pool(min(8, len(tasks))) as pool:
        for sect, kind, m in pool.imap_unordered(run, tasks):
            got[(sect, kind)] = m

    md = ["# Коридор как диапазон разделов", "",
          "Разделы рукописи — разные режимы; числа считаны по абзацным строкам",
          "(глифы), коридор — min–max между разделами. Устройство гоняется на",
          "объёме каждого раздела (среднее по трём зёрнам).", "",
          "| раздел | токенов | типы | гапакс | длина | h2 | продолж | топ-10 | внутри | стык |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for sect, r in sorted(rows.items(), key=lambda x: -x[1]["n"]):
        m = r["ref"]
        md.append("| %s | %d | %d | %.1f%% | %.2f | %.2f | %.2f | %.1f%% | %.2f | %.3f |" % (
            sect, r["n"], m["types"], m["hapax"], m["length"], m["h2"], m["succ"],
            m["top10"], m["within"], m["boundary"]))
    md += ["", "| мерка | коридор разделов | CORE_BAND | шире в |", "|---|---|---|---|"]
    for k in KEYS:
        w = (hi[k] - lo[k]) / (canon.CORE_BAND[k][1] - canon.CORE_BAND[k][0])
        md.append("| %s | %.3f–%.3f | %.3f–%.3f | %.1f× |" % (
            k, lo[k], hi[k], canon.CORE_BAND[k][0], canon.CORE_BAND[k][1], w))

    md += ["", "## Устройство против коридора разделов", "",
           "«в коридоре разделов» — сколько из 7 мер попали в диапазон min–max",
           "между разделами; «в своём» — сколько в собственные числа раздела.", "",
           "| раздел | общий список | своя таблица и список |", "|---|---|---|"]
    for sect, r in sorted(rows.items(), key=lambda x: -x[1]["n"]):
        g = got[(sect, "общая")]
        s = got[(sect, "раздел")]
        md.append("| %s | %d/7 | %d/7 |" % (sect, hits(g, lo, hi), hits(s, lo, hi)))

    md += ["", "## Вывод", "",
           "Коридор разделов не «шире» ядра — он сдвинут: по продолжениям",
           "(5,7–7,5 против 8,3–10,3) он вообще не пересекается с ядром, по стыку",
           "пересекается краем (0,07–0,13 против 0,117–0,241), по топ-10 —",
           "почти нет (41–51% против 32–40%), а по остальным мерам лишь краем.",
           "То есть разделы — не разброс вокруг среднего, а другие режимы;",
           "среднее по рукописи их не описывает.",
           "",
           "Устройство с общим списком попадает в диапазон разделов 0–1 мерой из 7:",
           "его топ-10 34% ниже самого низкого раздела (41,5%), стык 0,16 выше",
           "самого высокого (0,13). Устройство со своим разделом ближе: 3–5 из 7.",
           "Это ожидаемо — список и таблица раздела и есть его режим.",
           "",
           "Риск и оговорка. Min–max по пяти разделам — не статистический коридор,",
           "а описание крайних режимов; принимать по нему механизм нельзя, иначе",
           "приёмка станет слабее ядра. Плюс объёмы: разделы считаны на 1,4–7 тыс.",
           "токенов, канон — на 35 тыс.; гапакс и топ-10 частично зависят от объёма,",
           "поэтому прежде чем делать коридор по разделам приёмочным, его нужно",
           "пересчитать на одном объёме (например, 1 380 токенов на раздел).",
           "",
           "Практический вывод: для каждого раздела нужен свой криб и свои числа",
           "приёмочные — это верно; но общий коридор ядра остаётся нормой для",
           "рукописи в среднем, а не для разделов."]
    text = "\n".join(md) + "\n"
    R.write(R.NUMBERS, "section_corridor.md", text)
    print(text)


if __name__ == "__main__":
    main()
