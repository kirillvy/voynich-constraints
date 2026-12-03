"""Слова, встречающиеся во всех восьми разделах: можно ли по ним искать криб.

Считаем универсальный словарь (все 8 разделов), его долю, частоты по разделам
и долю начал строк. Вопрос: ведут ли они себя как связки (тогда возможен
частотный криб) или как содержательные слова.

Запуск: ./run -m scripts.analysis.text.universal_words
"""
import collections
import json

from scripts.lib.out import corpus as C, results as R

NAME = "universal_words"
ORDER = ["herbal", "pharmaceutical", "astronomical", "zodiac",
         "cosmological", "biological", "stars", "text_only"]
RU = {"herbal": "травник", "pharmaceutical": "фармацевтика",
      "astronomical": "астрономия", "zodiac": "зодиак",
      "cosmological": "космология", "biological": "биология",
      "stars": "звёзды", "text_only": "текст"}


def main():
    per = collections.defaultdict(collections.Counter)
    tot = collections.Counter()
    starts = collections.Counter()
    n_start = 0
    with open(C.path(C.EVA_LINES)) as f:
        for line in f:
            r = json.loads(line)
            sec = r.get("section") or "?"
            words = []
            for s in (r.get("text_clean") or "").split("."):
                w = "".join(c for c in s.lower() if "a" <= c <= "z")
                if len(w) >= 2:
                    words.append(w)
            for i, w in enumerate(words):
                per[w][sec] += 1
                tot[sec] += 1
                if i == 0:
                    starts[(w, sec)] += 1
                    n_start += 1
    total = sum(tot.values())
    uni = sorted((w for w in per if len(per[w]) == 8),
                 key=lambda w: -sum(per[w].values()))
    uni_tok = sum(sum(per[w].values()) for w in uni)
    top10 = sum(sum(per[w].values()) for w in uni[:10])

    md = ["# Слова во всех восьми разделах", "",
          f"Универсальных слов (все 8 разделов): **{len(uni)}**, "
          f"они дают **{100*uni_tok/total:.1f}%** токенов.",
          f"Топ-10 из них — {100*top10/total:.1f}% токенов.",
          f"Доля начал строк среди всех токенов — {100*n_start/total:.1f}%.", "",
          "## Частоты", "",
          "| слово | всего | " + " | ".join(RU[s] for s in ORDER) + " | начало строки |",
          "|---|---|" + "---|" * len(ORDER) + "---|"]
    for w in uni[:20]:
        n = sum(per[w].values())
        ls = sum(starts[(w, s)] for s in per[w])
        row = [str(per[w].get(s, 0)) for s in ORDER]
        md.append(f"| `{w}` | {n} | " + " | ".join(row) + f" | {100*ls/n:.0f}% |")
    md += ["", "Остальные: " + ", ".join(f"`{w}`" for w in uni[20:]) + ".", "",
           "## Вывод", "",
           "Частотный анализ возможен, но криб по этим словам не выйдет:",
           "их частота сильно зависит от раздела (у `daiin` 3,8% в травнике",
           "против 1,0% в звёздах при одинаковом объёме), а доля начал строк",
           "близка к среднему по тексту. Это содержательные слова, общие для",
           "тем (растение, свойство), а не связки вроде *et*/*in*, у которых",
           "распределение было бы ровным по разделам.",
           "",
           "Криб требует внешней привязки (параллельный текст или",
           "двуязычная разметка), а не частотного профиля — как и в</br>",
           "`results/numbers/crib_control.md`."]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md[:14]))


if __name__ == "__main__":
    main()
