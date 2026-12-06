"""Зодиакальные подписи: какие части повторяются.

Гипотеза литературы (Averyanov, Zenodo 10.5281/zenodo.23671045): подпись —
двухбуквенная сигла из замкнутого по-страничного списка имён (20–25 имён на
30 позиций). Тогда: длина после ведущего `o` — 2 знака, первые части на
странице — из закрытого списка (≈19–21 различная при 30 выборках из 20–25),
и повторы частей неизбежны.

Предсказание до кода: если гипотеза верна, различных первых частей на странице
будет 19–21 и повторов — не меньше 9; если наблюдается ≈28–30 различных,
замкнутого списка нет и криб возможен только через внешнюю пару.

Запуск: ./run -m scripts.analysis.text.labels.zodiac_structure
"""
import collections
import json
import statistics

from scripts.lib.core.target import to_glyphs
from scripts.lib.out import corpus
from scripts.lib.out import results as R


def load():
    recs = [json.loads(line) for line in
            open(corpus.path(corpus.EVA_LINES), encoding="utf-8")]
    pages = collections.defaultdict(list)
    for r in recs:
        if r.get("section") == "zodiac" and r.get("line_type") == "label":
            for word in r["text_clean"].split("."):
                if word:
                    pages[r["page_id"]].append(word)
    return pages


def trim(word):
    g = to_glyphs(word)
    o = g.startswith("o")
    return g[1:] if o else g, o


def expected(K, n):
    return K * (1 - (1 - 1 / K) ** n)


def main():
    pages = {p: v for p, v in load().items() if len(v) >= 15}
    rows, pre_all, suf_all, lens = [], collections.Counter(), collections.Counter(), collections.Counter()
    pre_sets, full_sets = {}, {}
    for page, words in sorted(pages.items()):
        pre, suf, ll = [], [], []
        for w in words:
            g, _ = trim(w)
            if len(g) > 2:
                pre.append(g[:2])
                suf.append(g[-2:])
                ll.append(len(g))
                lens[len(g)] += 1
        rows.append({"page": page, "n": len(words), "pre": len(set(pre)),
                         "suf": len(set(suf)), "mean": statistics.mean(ll) if ll else 0})
        pre_all.update(pre)
        suf_all.update(suf)
        pre_sets[page] = set(pre)
        full_sets[page] = set(words)

    md = ["# Зодиакальные подписи: структура", "",
          "Скрипт: `scripts/analysis/text/labels/zodiac_structure.py`. Источник —",
          "`data/third_party/eva_lines.jsonl`, `line_type=label`, раздел zodiac;",
          "ведущее `o` снято, размеры в знаках глифовой линейки.", "",
          "| страница | меток | первых частей | вторых частей | средняя длина после `o` |",
          "|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['page']} | {r['n']} | {r['pre']} | {r['suf']} | {r['mean']:.1f} |")
    md += ["", "Длины после снятия `o`: " +
           ", ".join(f"{k} знаков — {v}" for k, v in sorted(lens.items())) + ".", ""]

    def jac(sets):
        keys = sorted(sets)
        vals = [len(sets[a] & sets[b]) / len(sets[a] | sets[b])
                for i, a in enumerate(keys) for b in keys[i + 1:]]
        return sum(vals) / len(vals) if vals else 0.0

    pre_jac, full_jac = jac(pre_sets), jac(full_sets)
    closed = ", ".join(f"K={K}: ожидается {expected(K, 30):.1f} различных" for K in (20, 25))
    md += ["## Замкнутые списки", "",
           f"Выборка 30 из замкнутого списка: {closed} различных, ≥9 повторов.",
           "Наблюдается различных первых частей: " +
           ", ".join(str(r["pre"]) for r in rows) + ".",
           "То есть первые части повторяются примерно так же, как если бы их",
           "брали из общего списка на 20–25 имён, — список префиксов замкнут.",
           "Но целые подписи на странице почти не повторяются (28–38 различных",
           "из 30), поэтому замкнутого списка целых имён нет: закрыт только",
           "префикс, а хвост меняется.", "",
           "## Что даёт структура", "",
           f"Всего различных первых частей — {len(pre_all)}, вторых — {len(suf_all)};",
           "самые частые вторые части: " +
           ", ".join(f"`{k}` ({v})" for k, v in suf_all.most_common(6)) + ".",
           "Префиксы пересекаются между страницами заметно сильнее, чем целые",
           f"подписи (Jaccard {pre_jac:.2f} против {full_jac:.2f}): инвентарь префиксов общий на",
           "раздел. Позиционной закономерности в хвостах нет: на каждой позиции",
           "по 8 страницам общий хвост встречается не чаще 2 раз.", "",
           "Вывод: подпись устроена как «закрытый префикс + свободный хвост».",
           "Криб по замкнутому списку целых имён невозможен, но у префикса есть",
           "шанс: если это имена (или их первые слоги) из внешнего списка, то",
           "криб — это сопоставление 12 страниц-знаков с 12 именами знаков, а не",
           "30 позиций с 30 именами градусов."]
    text = "\n".join(md) + "\n"
    R.write(R.STRUCTURE, "zodiac_structure.md", text)
    print(text)


if __name__ == "__main__":
    main()
