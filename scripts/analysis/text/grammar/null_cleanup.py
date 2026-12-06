"""Чистка нулевых знаков в травнике: e/i/y удаляются, если слово без них существует.

Запуск: ./run -m scripts.analysis.text.grammar.null_cleanup
"""
import json
import re

from scripts.lib.core import metrics as M
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

KEYS = ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary")
NAME = "null_cleanup"


def words():
    out = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if r.get("section") != "herbal":
            continue
        out += [w for w in re.split(r"[^a-z]+", (r.get("text_clean") or "").lower()) if w]
    return out


def clean(ws, vocab, glyphs):
    out, removed = [], 0
    for w in ws:
        w2, changed = w, True
        while changed:
            changed = False
            for g in glyphs:
                if g in w2 and w2.replace(g, "", 1) in vocab:
                    w2 = w2.replace(g, "", 1)
                    changed = True
                    removed += 1
        out.append(w2)
    return out, removed


def row(tag, m, removed):
    vals = " | ".join(f"{m[k]:.3f}" if k != "types" else str(m[k]) for k in KEYS)
    return f"| {tag} | {vals} | {removed} |"


def main():
    ws = words()
    vocab = set(ws)
    md = ["# Чистка нулевых знаков в травнике", "",
          "Знак считается нулевым, если слово без него тоже есть в словаре травника.",
          "", "| вариант | " + " | ".join(KEYS) + " | удалено |",
          "|---|" + "---|" * (len(KEYS) + 1)]
    md.append(row("исходно", M.metrics(ws), 0))
    for g in ("e", "i", "y"):
        out, rem = clean(ws, vocab, (g,))
        md.append(row(f"без {g}", M.metrics(out), rem))
    out, rem = clean(ws, vocab, ("e", "i", "y"))
    md.append(row("без e+i+y", M.metrics(out), rem))
    out, rem = clean(ws, vocab, ("ke", "ky", "e", "y"))
    md.append(row("без ke+ky+e+y", M.metrics(out), rem))
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
