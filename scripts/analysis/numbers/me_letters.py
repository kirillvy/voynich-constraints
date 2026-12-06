"""Буквенные меры среднеанглийского текста против глифов рукописи.

ME-корпус: «The Book of Quinte Essence» (Gutenberg 17179), настоящий
среднеанглийский трактат XV века; язык издания `lang="enm"`.

Проверка версии Vatne (шифр → среднеанглийский): если шифр — замена букв,
все буквенные меры текста сохраняются (биекция не меняет энтропии и MI).
Значит, сравнение мер рукописи и ME отвечает на вопрос без восстановления
ключа: совпадают ли они вообще.

Запуск: ./run -m scripts.analysis.numbers.me_letters
"""
import re

from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus

# Маркеры Gutenberg-издания «Selections from Early Middle English 1130-1250»:
# буквы вынесены в квадратные скобки, чтобы пережить любую кодировку.
UNPACK = (("[Gh]", "g"), ("[gh]", "g"), ("[&]", "and"), ("[�/]", "th"),
          ("[e,]", "e"), ("{;}", ";"))


def me_words(path: str) -> list[str]:
    """Слова среднеанглийского текста, буквы a–z (þ→th, ȝ→g, æ→ae)."""
    t = open(path, encoding="utf-8", errors="replace").read()
    i = t.find("*** START")
    t = t[i:t.find("*** END")] if i >= 0 else t
    for a, b in UNPACK:
        t = t.replace(a, b)
    t = re.sub(r"\[[^\]\n]{1,4}\]", "", t)
    t = (t.replace("þ", "th").replace("Þ", "th")
          .replace("ȝ", "g").replace("Ȝ", "g")
          .replace("æ", "ae").replace("œ", "oe"))
    return re.findall(r"[a-z]+", t.lower())


def manuscript_glyphs(n: int | None = None) -> list[str]:
    """Глифы рукописи (ch/sh/cth/… = один знак)."""
    toks = [T.to_glyphs(w) for line in corpus.manuscript_lines() for w in line]
    return toks[:n] if n else toks


def main() -> int:
    me = me_words(corpus.path(corpus.MED_ENG))
    man = manuscript_glyphs()
    rows = [("среднеанглийский", M.metrics(me[:30_000])),
            ("рукопись (глифы)", M.metrics(man[:30_000]))]
    print(f"слов: ME {len(me)}, рукопись {len(man)}")
    keys = ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary")
    print("мера     " + " ".join(f"{k:>9s}" for k in keys))
    for name, m in rows:
        print(f"{name:16s} " + " ".join(f"{m[k]:9.3f}" for k in keys))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
