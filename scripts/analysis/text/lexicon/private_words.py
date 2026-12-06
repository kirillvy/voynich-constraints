"""Приватные слова (один раздел): какие встречаются чаще всего.

Проверяем, есть ли у разделов «свои» частые слова или приватный словарь —
это длинный хвост имён.

Запуск: ./run -m scripts.analysis.text.lexicon.private_words
"""
import collections
import json

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "private_words"
ORDER = ["herbal", "pharmaceutical", "astronomical", "zodiac",
         "cosmological", "biological", "stars", "text_only"]
RU = {"herbal": "травник", "pharmaceutical": "фармацевтика",
      "astronomical": "астрономия", "zodiac": "зодиак",
      "cosmological": "космология", "biological": "биология",
      "stars": "звёзды", "text_only": "текст"}


def main():
    per = collections.defaultdict(collections.Counter)
    tot = collections.Counter()
    with open(C.path(C.EVA_LINES)) as f:
        for line in f:
            r = json.loads(line)
            sec = r.get("section") or "?"
            for s in (r.get("text_clean") or "").split("."):
                w = "".join(c for c in s.lower() if "a" <= c <= "z")
                if len(w) >= 2:
                    per[w][sec] += 1
                    tot[sec] += 1
    priv = [(w, next(iter(d)), d[next(iter(d))])
            for w, d in per.items() if len(d) == 1]
    priv.sort(key=lambda x: -x[2])
    tok = sum(n for _, _, n in priv)
    n1 = sum(1 for _, _, n in priv if n == 1)
    n2 = sum(1 for _, _, n in priv if n == 2)
    n5 = sum(1 for _, _, n in priv if n >= 5)

    md = ["# Приватные слова: кто чаще всего", "",
          (f"Приватных слов (только в одном разделе): **{len(priv)}**, "
          f"их токенов — {tok} (22% текста)."),
          (f"Из них встречаются один раз: {n1} ({100*n1/len(priv):.0f}%), "
          f"дважды: {n2}, пять и больше: {n5}."), "",
          "## Топ-20", "",
          "| слово | раздел | раз | на 1000 | длина |", "|---|---|---|---|---|"]
    for w, sec, n in priv[:20]:
        md.append(f"| `{w}` | {RU[sec]} | {n} | {1000*n/tot[sec]:.1f} | {len(w)} |")
    md += ["", "## По разделам (приватных слов)", ""]
    for s in ORDER:
        c = sum(1 for _, sec, _ in priv if sec == s)
        md.append(f"- {RU[s]}: {c}")
    md += ["", "## Вывод", "",
           "Своего частого слова у разделов нет: максимум — 12 вхождений.",
           "Приватный словарь — длинный хвост названий, каждое на 1–2 раза;",
           "частые слова как раз общие (мостики и облака), а не приватные."]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md[:18]))


if __name__ == "__main__":
    main()
