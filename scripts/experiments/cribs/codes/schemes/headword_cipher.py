"""Может ли шифратор дать один зачин на статью при ~5% повторов?

Берём имена статей Tractatus (441) и кодируем тремя способами:
- детерминированная подстановка (одна и та же буква → один код);
- ротор по позиции (состояние зависит от предыдущего слова).
Смотрим долю повторных зачинов и длину. В рукописи: 120 зачинов,
115 имён (4% повторов), 6,1 знака на зачин.

Запуск: ./run -m scripts.experiments.cribs.codes.schemes.headword_cipher
"""
import collections
import json
import re
import statistics

from scripts.analysis.text.labels import herbal_volume as hv
from scripts.lib.cipher import decode as D
from scripts.lib.out import corpora
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.mechanisms.ciphers import rot_cipher as RC

NAME = "headword_cipher"


def main():
    text = open(C.path(corpora.CORPORA["tractatus"]["file"]),
                encoding="utf-8", errors="ignore").read()
    names = [m.group(1).split()[0] for line in text.splitlines()
             if (m := re.match(r"De\s+([a-z][a-z ]{2,40})", line))]
    H = D.build_table(2)
    subst = [D.encode(n, H, mode="letter", seed=3, word_len=(1, 2)) for n in names]
    rotor, _, _ = RC.encode(names, mode="rotor")
    rotor = ["".join(x) for x in rotor]

    heads = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if r.get("section") == "herbal" and r.get("locus_type") == "@P0":
            raw = r.get("text_clean") or ""
            t = hv.clean(raw)
            if t and not (t[0] == "c" and raw.startswith("c@")):
                heads.append(t[0])

    def row(label, items):
        c = collections.Counter(items)
        return (label, len(items), len(c), len([k for k, v in c.items() if v > 1]),
                round(100 * len([k for k, v in c.items() if v > 1]) / max(1, len(c)), 1),
                round(statistics.mean(len(x) for x in items), 2))

    rows = [row("Трактат, имена", names), row("подстановка", subst),
            row("ротор", rotor), row("рукопись, зачины", heads)]
    md = ["# Зачин статьи: может ли шифратор дать ~5% повторов?", "",
          "| | записей | разных | с повтором | % | знаков |", "|---|---|---|---|---|---|"]
    md += [f"| {a} | {b} | {c} | {d} | {e} | {f} |" for a, b, c, d, e, f in rows]
    md += ["", ("Детерминированная подстановка сохраняет повторы источника (~5%), "
               "ротор их теряет (1,4%). Но оба наших шифратора расширяют слово "
               "вдвое (23–28 знаков против 6 у рукописи): двухзнаковые коды не "
               "годятся для зачина, нужна замена один к одному.")]
    R.write(R.NUMBERS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
