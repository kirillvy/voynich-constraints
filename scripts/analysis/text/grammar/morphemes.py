"""Морфемы слова: чем начинаются и кончаются слова рукописи и латыни.

Сравниваем доли слов, попадающих в топ-10 начал (2 знака) и топ-10 концов
(2 знака), число различных начал/концов и покрытие словаря морфемами.
Равные объёмы — 30 000 токенов.

Запуск: ./run -m scripts.analysis.text.grammar.morphemes
"""
import collections

from scripts.lib.out import corpora
from scripts.lib.out import results as R

NAME = "morphemes"


def restrict(toks):
    out = []
    for t in toks:
        s = "".join(c for c in t.lower() if "a" <= c <= "z")
        if s:
            out.append(s)
    return out


def stats(toks):
    on = collections.Counter(t[:2] for t in toks)
    en = collections.Counter(t[-2:] for t in toks)
    def top(c):
        tot = sum(c.values())
        return sum(v for _, v in c.most_common(10)) / tot if tot else 0.0
    return {"n": len(toks), "types": len(set(toks)), "onsets": len(on), "ends": len(en),
                "top_on": top(on), "top_en": top(en),
                "top_on5": ", ".join(k for k, _ in on.most_common(5)),
                "top_en5": ", ".join(k for k, _ in en.most_common(5))}


def main():
    rows = []
    for title_, key in [("рукопись", "manuscript"), ("Cucina", "cucina"),
                        ("Tractatus", "tractatus"), ("Meditazioni", "medit")]:
        toks = restrict(corpora.sample(key, 30000))
        rows.append((title_, stats(toks)))
    md = ["# Морфемы: начало и конец слова", "",
          "| корпус | слов | типов | начал | топ-10 начал | концов | топ-10 концов |",
          "|---|---|---|---|---|---|---|"]
    for t, s in rows:
        md.append(f"| {t} | {s['n']} | {s['types']} | {s['onsets']} | "
                  f"{100*s['top_on']:.0f}% | {s['ends']} | {100*s['top_en']:.0f}% |")
    md += ["", "Частые начала: " + "; ".join(f"{t} — {s['top_on5']}" for t, s in rows) + ".",
           "Частые концы: " + "; ".join(f"{t} — {s['top_en5']}" for t, s in rows) + "."]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
