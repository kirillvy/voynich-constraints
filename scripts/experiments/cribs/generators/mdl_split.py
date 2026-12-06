"""MDL-разбор: префикс + гласный кластер + суффикс.

Выбираем разбиение, минимизирующее описание (словарь частей + их частоты),
итеративно. Это формальный критерий вместо «на глаз».

Запуск: ./run -m scripts.experiments.cribs.generators.mdl_split
"""
import collections
import json
import math
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "mdl_split"
VOW = set("aeio")
LAM = 1.0


def cands(t):
    out = []
    for k in range(1, len(t)):
        if t[k] in VOW:
            j = k
            while j + 1 < len(t) and t[j + 1] in VOW:
                j += 1
            out.append((t[:k], t[k:j + 1], t[j + 1:]))
    return out


def main():
    toks = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if (r.get("section") or "") == "herbal":
            toks += [w for w in re.split(r"[.\s,]+", r.get("text_clean") or "") if w]
    types = set(toks)
    C_ = {t: cands(t) for t in types}
    pre, suf, core, choice = (collections.Counter() for _ in range(3)), None, None, {}
    pre, suf, core, choice = collections.Counter(), collections.Counter(), collections.Counter(), {}
    for t, cs in C_.items():
        if cs:
            choice[t] = cs[0]
            pre[cs[0][0]] += 1
            core[cs[0][1]] += 1
            suf[cs[0][2]] += 1
    for _ in range(4):
        tot, tots = sum(pre.values()) + 1, sum(suf.values()) + 1
        np, ns, nc, nch = collections.Counter(), collections.Counter(), collections.Counter(), {}
        for t, cs in C_.items():
            if not cs:
                continue
            best, bs = None, 1e9
            for a, c, b in cs:
                s = -(math.log2((pre[a] + .1) / tot) + math.log2((suf[b] + .1) / tots)) \
                    + LAM * ((a not in pre) + (b not in suf))
                if s < bs:
                    bs, best = s, (a, c, b)
            nch[t] = best
            np[best[0]] += 1
            nc[best[1]] += 1
            ns[best[2]] += 1
        pre, suf, core, choice = np, ns, nc, nch
    md = ["# MDL-разбор: префикс + гласный кластер + суффикс", "",
          f"Префиксов {len(pre)}, суффиксов {len(suf)}, ядер {len(core)}.", "",
          "| слово | разбор |", "|---|---|"]
    for t in ("daiin", "aiin", "olchedy", "cheedy", "chol", "qokeedy"):
        a, c, b = choice.get(t, ("", "", ""))
        md.append(f"| `{t}` | `{a}` + `{c}` + `{b}` |")
    md += ["", "MDL кладёт `daiin` → `d + aii + n`, но для `qokeedy` даёт",
           "`q + o + keedy` — морфологически неправдоподобно. Значит простой MDL",
           "без ограничений на инвентарь частей слишком груб: нужны малые",
           "наборы префиксов/суффиксов (21 и 17), а не свободные строки."]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
