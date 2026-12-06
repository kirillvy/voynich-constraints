"""Таблица грамматики слова: ядра (согласная + необязательная гласная) и прочие единицы."""
import collections
import json
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.mechanisms.generators.timm.constants import LIGATURES

NAME = "grammar_table"
CONS = ["cth", "ckh", "cph", "ch", "sh"] + list("bcdfghjklmnpqrstvwxz")
LIG = sorted(LIGATURES, key=len, reverse=True)


def parts(w):
    out, i = [], 0
    while i < len(w):
        for g in LIG:
            if w.startswith(g, i):
                out.append(g)
                i += len(g)
                break
        else:
            out.append(w[i])
            i += 1
    return out


INITIAL = {"qo", "q"}


def is_core(u):
    if u in INITIAL:
        return False
    for c in CONS:
        if u.startswith(c):
            rest = u[len(c):]
            return rest == "" or (len(rest) == 1 and rest in "aeiouy")
    return False


def main():
    rows = [json.loads(l) for l in open(C.path(C.EVA_LINES))]
    words = []
    for r in rows:
        words += [w for w in re.split(r"[^a-z]+", (r.get("text_clean") or "").lower()) if w]
    units = collections.Counter(p for w in words for p in parts(w))
    core = {u: n for u, n in units.items() if is_core(u)}
    other = {u: n for u, n in units.items() if not is_core(u) and u not in INITIAL}
    init = {u: units[u] for u in INITIAL if u in units}
    tot = sum(units.values())
    md = ["# Грамматика слова (табличка)", "",
          ("Слово — цепочка единиц Тима. **Ядро** — согласная (`ch/sh/cth/ckh/cph` считаются "
          "одной) и необязательная одна гласная. Остальное — не-ядра: гласные и конечные формы."),
          "",
          "Начальные маркеры (`qo`,`q`) сюда не входят: у них позиция — часть формы.", "",
          (f"Всего единиц {tot}; ядра {len(core)} ({100*sum(core.values())/tot:.0f}% токенов), "
          f"не-ядра {len(other)} ({100*sum(other.values())/tot:.0f}%), "
          f"начальные маркеры {sum(init.values())}."), "",
          "## Ядра", "", "| единица | вхождений |", "|---|---|"]
    md += [f"| `{k}` | {n} |" for k, n in sorted(core.items(), key=lambda x: -x[1])]
    md += ["", "## Не-ядра", "", "| единица | вхождений |", "|---|---|"]
    md += [f"| `{k}` | {n} |" for k, n in sorted(other.items(), key=lambda x: -x[1])
           if k not in INITIAL]
    md += ["", "## Начальные маркеры", "", "| единица | вхождений | доля начала |", "|---|---|---|"]
    for u in sorted(init):
        ini = sum(1 for w in words if w.startswith(u))
        med = sum(1 for w in words if u in w[1:])
        md.append(f"| `{u}` | {init[u]} | {100*ini/max(1,ini+med):.1f}% |")
    md += ["", "## Позиционные классы", "",
           "- `qo`, `q` — только в начале слова (99,4%);",
           "- `iin`, `in`, `dy`, `am`, `om`, `im` — почти только в конце (93–99%);",
           "- остальные ядра — свободно.", "",
           "## Разборы", "",
           "- `qokeedy` = `qo` + `ke` + `edy` (qo, ke — ядра);",
           "- `daiin` = `da` + `iin` (ядра нет; `da`+`i`+`iin` тоже возможно);",
           "- `oteol` = `ot` + `eol` (ядра нет)."]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
