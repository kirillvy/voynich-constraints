"""Основа + окончание и тематические словари разделов.

1. Сколько типов покрывают десять частых окончаний, сколько остаётся основ
   и сколько окончаний принимает одна основа (парадигма).
2. Пересечение словарей разделов: общие слова против «своих» для раздела.

Запуск: ./run -m scripts.analysis.text.stems_sections
"""
import collections
import json

from scripts.lib.out import corpora
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "stems_sections"


def main():
    toks = ["".join(c for c in t.lower() if "a" <= c <= "z")
            for t in corpora.load("manuscript")]
    toks = [t for t in toks if t]
    types = collections.Counter(toks)
    ends = collections.Counter(t[-2:] for t in toks)
    top = [e for e, _ in ends.most_common(10)]
    covered = [t for t in types if t[-2:] in top]
    cov_tok = sum(types[t] for t in covered) / len(toks)
    stems = collections.defaultdict(set)
    for t in types:
        if t[-2:] in top and len(t) > 3:
            stems[t[:-2]].add(t[-2:])
    per = collections.Counter(len(v) for v in stems.values())

    rows = []
    by_sec = collections.defaultdict(collections.Counter)
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        sec = r.get("section") or "?"
        for t in (r.get("text_clean") or "").split("."):
            s = "".join(c for c in t.lower() if "a" <= c <= "z")
            if s:
                by_sec[sec][s] += 1
    secs = sorted(by_sec)
    jac = {}
    for i, a in enumerate(secs):
        for b in secs[i + 1:]:
            A, B = set(by_sec[a]), set(by_sec[b])
            jac[(a, b)] = len(A & B) / len(A | B)

    md = ["# Основа + окончание; словари разделов", "",
          f"Типов {len(types)}; десять частых окончаний покрывают "
          f"{100*len(covered)/len(types):.0f}% типов и {100*cov_tok:.0f}% токенов; "
          f"основ после снятия окончания — {len(stems)};", "",
          "| окончаний у основы | основ |", "|---|---|"]
    for k in sorted(per):
        md.append(f"| {k} | {per[k]} |")
    md += ["", "| раздел | слов | типов |", "|---|---|---|"]
    for s in secs:
        md.append(f"| {s} | {sum(by_sec[s].values())} | {len(by_sec[s])} |")
    allt = set().union(*[set(v) for v in by_sec.values()])
    obs = [len(set(by_sec[a]) & set(by_sec[b]))
           / len(set(by_sec[a]) | set(by_sec[b]))
           for a, b in jac]
    exp = [len(set(by_sec[a])) * len(set(by_sec[b])) / len(allt)
           / (len(set(by_sec[a])) + len(set(by_sec[b]))
              - len(set(by_sec[a])) * len(set(by_sec[b])) / len(allt))
           for a, b in jac]
    md += ["", "| пара разделов | Jaccard |", "|---|---|"]
    for (a, b), v in sorted(jac.items(), key=lambda kv: -kv[1])[:8]:
        md.append(f"| {a} / {b} | {v:.2f} |")
    md += ["", f"Средний Jaccard между разделами {sum(obs)/len(obs):.3f} "
               f"против {sum(exp)/len(exp):.3f} при независимом выборе того же объёма."]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
