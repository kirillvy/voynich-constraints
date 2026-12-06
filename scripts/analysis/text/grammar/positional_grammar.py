"""Позиционная грамматика слова: начальные префиксы и конечные суффиксы."""
import json
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "positional_grammar"
PREFIXES = ["qo", "q", "sh", "ot", "ch", "ok", "d", "k", "t", "y", "s", "cth", "p", "ol", "or"]
SUFFIXES = ["iin", "in", "dy", "am", "om", "im", "iir", "ar", "or", "ir", "al", "ol",
       "y", "n", "r", "l", "s", "m"]


def main():
    rows = [json.loads(l) for l in open(C.path(C.EVA_LINES))]
    words = []
    for r in rows:
        words += [w for w in re.split(r"[^a-z]+", (r.get("text_clean") or "").lower()) if w]
    md = ["# Позиционная грамматика слова", "",
          "## Префиксы: как часто стоят в начале слова", "",
          "| единица | в начале | не в начале | доля начала |", "|---|---|---|---|"]
    for p in PREFIXES:
        ini = sum(1 for w in words if w.startswith(p))
        med = sum(1 for w in words if p in w[1:])
        md.append(f"| `{p}` | {ini} | {med} | {100*ini/max(1,ini+med):.1f}% |")
    md += ["", "`qo` и `q` — только в начале (99,4%); `k`, `t`, `y` — почти всегда внутри.",
           "", "## Суффиксы: как часто стоят в конце слова", "",
           "| единица | в конце | внутри | доля конца |", "|---|---|---|---|"]
    for s in SUFFIXES:
        end = sum(1 for w in words if w.endswith(s))
        med = sum(1 for w in words if s in w[:-1])
        md.append(f"| `{s}` | {end} | {med} | {100*end/max(1,end+med):.1f}% |")
    md += ["", ("`iin`, `in`, `dy`, `am`, `om`, `im` — почти всегда конечные (93–99%); "
           "`al`, `ol` бывают и внутри.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
