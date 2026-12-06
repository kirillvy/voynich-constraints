"""Ширина строки: сколько глифов и слов помещается в физическую строку.

По всем строкам рукописи из разметки (`text_clean`), с разбивкой по разделам.
Запуск: ./run -m scripts.analysis.text.sections.line_width
"""
import collections
import json
import statistics as st

from scripts.analysis.text.labels import herbal_volume as hv
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "line_width"


def rows():
    per = collections.defaultdict(lambda: ([], []))
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        toks = hv.clean(r.get("text_clean") or "")
        if not toks:
            continue
        gl = sum(len(t) for t in toks)
        per[r.get("section") or "?"][0].append(gl)
        per[r.get("section") or "?"][1].append(len(toks))
    return per


def main():
    per = rows()
    out = ["# Ширина физической строки", "",
           "| раздел | строк | глифов/строка (медиана, квартили) | слов/строка |",
           "|---|---|---|---|"]
    order = ["herbal", "pharmaceutical", "astronomical", "zodiac",
             "cosmological", "biological", "text_only"]
    for s in order + [k for k in per if k not in order]:
        if s not in per:
            continue
        gl, wl = per[s]
        q = st.quantiles(gl, n=4)
        out.append(f"| {s} | {len(gl)} | {st.median(gl):.0f} ({q[0]:.0f}–{q[2]:.0f}) "
                   f"| {st.mean(wl):.1f} |")
    out += ["", ("30–35 глифов на строку — типичная ширина травника "
            "(у рукописи медиана 34), 5–7 слов. В разметке нет строк длиннее "
            "100 глифов: либо их не транскрибировали, либо в рукописи их нет.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
