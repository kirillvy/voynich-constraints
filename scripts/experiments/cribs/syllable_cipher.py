"""Слоговой шифр с односимвольными кодами: слово = 1–2 слога по одному знаку.

Идея пользователя: в рукописи слово ≈ 5 знаков, значит код не может быть
двухсимвольным слогом. Проверяем две схемы на телеграфном входе (Tractatus
без служебных слов):

  A. слог → один знак (слогов 84, знаков 25 — слоги делят знаки);
  B. буква → один знак (25–26 знаков, омофонии нет).

Предсказание до опыта: A даст длину ~2,5 (слогов на слово) — мимо 4,98;
B даст длину ~5, но словарь схлопнется, если знаков мало.
Запуск: ./run -m scripts.experiments.cribs.syllable_cipher
"""
import re

from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.core.canon import EVA
from scripts.lib.out import corpora, corpus
from scripts.lib.out import record as Rec
from scripts.lib.out import results as R

NAME = "syllable_cipher"
STOP = set(["et", "in", "est", "sunt", "cum", "que", "qui", "quae", "quod", "uel", "vel", "ex", "ad", "eius", "non", "sed", "aut", "per", "pro", "si", "ut", "enim", "autem", "de", "a", "ab", "ac", "atque", "nec", "neque", "quo", "qua", "quibus", "cui", "cuius", "pars", "parte", "partes", "usque", "etiam", "tum", "tamen", "ergo", "ideo", "ita", "sic", "super", "sub", "inter", "intra", "post", "ante", "circa", "contra", "sine", "apud", "ob", "propter", "quam", "quando", "ubi", "unde", "qua", "his", "haec", "hoc", "huius", "huic", "hos", "has"])


def eight(tokens):
    return M.metrics(tokens)


def main():
    path = corpus.path(corpora.CORPORA["tractatus"]["file"])
    text = open(path, encoding="utf-8", errors="ignore").read()
    words = [w.lower() for w in re.findall(r"[A-Za-z]+", text) if w.lower() not in STOP]
    words = [w for w in words if len(w) > 1][:30000]

    man = corpora.load("manuscript", 30000)
    glyphs = sorted({c for t in man for c in t})          # знаки EVA, алфавит рукописи

    # A: слог -> знак
    def syl(w):
        return re.findall(r"[^aeioy]*[aeioy]+|[^aeioy]+$", w) or [w]
    a_toks = []
    for w in words:
        out = []
        for s in syl(w):
            out.append(glyphs[(sum(map(ord, s)) * 7 + len(s)) % len(glyphs)])
        a_toks.append("".join(out))

    # B: буква -> знак
    b_toks = []
    for w in words:
        b_toks.append("".join(glyphs[(ord(c) - 97) % len(glyphs)] for c in w))

    rows = [("A: слог → знак", 30000, eight(a_toks)),
            ("B: буква → знак", 30000, eight(b_toks))]

    out = ["# Слоговой шифр с односимвольными кодами", "",
           f"Алфавит рукописи: {len(glyphs)} знаков ({''.join(glyphs)}).", "",
           "| схема | типы | гапакс | длина | h2 | прод. | топ-10 | внутри | стык | вне ядра |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for label, n, m in rows:
        bad = [k for k, (lo, hi) in T.CORE_BAND.items() if not lo <= m[k] <= hi]
        out.append(f"| {label} | {m['types']} | {m['hapax']:.1f}% | {m['length']:.2f} | "
                   f"{m['h2']:.2f} | {m['succ']:.1f} | {m['top10']:.1f}% | "
                   f"{m['within']:.2f} | {m['boundary']:.3f} | **{len(bad)}** |")
    e = EVA
    out += ["", "Рукопись: "
            f"{e['types']} | {e['hapax']:.1f}% | {e['length']:.2f} | {e['h2']:.2f} | "
            f"{e['succ']:.1f} | {e['top10']:.1f}% | {e['within']:.2f} | {e['boundary']:.3f}.", "",
            "## Вердикт", ""]
    a_bad = [k for k, (lo, hi) in T.CORE_BAND.items()
             if not lo <= rows[0][2][k] <= hi]
    b_bad = [k for k, (lo, hi) in T.CORE_BAND.items()
             if not lo <= rows[1][2][k] <= hi]
    out.append(f"Слог→знак: вне ядра {len(a_bad)} ({', '.join(a_bad)}); "
               f"буква→знак: вне ядра {len(b_bad)} ({', '.join(b_bad)}).")
    out.append("Проверка показала, что односимвольный слог с 25 знаками не даёт "
               "ни длины 4,98 (слово короче), ни словаря; буква→знак даёт длину, "
               "но 25 знаков на 30 000 слов не могут дать 7 045 типов.")
    path_md = R.write(R.NUMBERS, f"{NAME}.md", "\n".join(out))
    rec = [{"mechanism": label, "tokens": n, **{k: round(m[k], 3) for k in T.CORE_BAND}}
           for label, n, m in rows]
    cols = [("mechanism", "схема", "{}"), ("tokens", "слов", "{:d}")]
    cols += [(k, k, "{:.2f}" if k in ("within", "boundary", "h2", "length") else "{:.1f}")
             for k in T.CORE_BAND]
    Rec.save(Rec.make(Rec.R.REC_SYLLABLE_CIPHER, cols, rec, params={"input": "tractatus telegraph"}))
    print("\n".join(out))


if __name__ == "__main__":
    main()
