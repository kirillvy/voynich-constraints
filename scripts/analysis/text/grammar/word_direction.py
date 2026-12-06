"""Кто кого питает словами: матрица доминирования частот.

Для каждой пары разделов (A, B) считаем слова, встречающиеся в обоих:
если в A слово чаще, чем в B, оно «пришло» из A в B. Строка — источник.

Запуск: ./run -m scripts.analysis.text.grammar.word_direction
"""
import collections
import json

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "word_direction"
ORDER = ["herbal", "pharmaceutical", "astronomical", "zodiac",
         "cosmological", "biological", "stars", "text_only"]
RU = {"herbal": "травник", "pharmaceutical": "фармацевтика",
      "astronomical": "астрономия", "zodiac": "зодиак",
      "cosmological": "космология", "biological": "биология",
      "stars": "звёзды", "text_only": "текст"}


def main():
    freq = collections.Counter()
    with open(C.path(C.EVA_LINES)) as f:
        for line in f:
            r = json.loads(line)
            sec = r.get("section") or "?"
            for s in (r.get("text_clean") or "").split("."):
                w = "".join(c for c in s.lower() if "a" <= c <= "z")
                if len(w) >= 2:
                    freq[(w, sec)] += 1
    words = collections.defaultdict(dict)
    for (w, sec), n in freq.items():
        words[w][sec] = n

    flow = collections.Counter()
    for w, d in words.items():
        if len(d) < 2:
            continue
        for a in d:
            for b in d:
                if a != b and d[a] > d[b]:
                    flow[(a, b)] += 1

    md = ["# Кто кого питает словами", "",
          "Для пары разделов слово считается пришедшим из A в B, если в A",
          "оно встречается чаще. Ячейка (A, B) — сколько общих слов A чаще B.",
          "", "| источник \\ получатель | " + " | ".join(RU[b] for b in ORDER) + " |",
          "|---|" + "---|" * len(ORDER)]
    for a in ORDER:
        md.append(f"| {RU[a]} | " + " | ".join(str(flow[(a, b)]) for b in ORDER) + " |")
    net = {s: sum(flow[(s, b)] for b in ORDER) - sum(flow[(b, s)] for b in ORDER)
           for s in ORDER}
    md += ["", "## Итог вдоль строки (отдал минус принял)", ""]
    for s in ORDER:
        md.append(f"- {RU[s]}: {net[s]:+d}")
    md += ["", "Положительное — раздел в основном источник; отрицательное — получатель."]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
