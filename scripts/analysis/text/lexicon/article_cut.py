"""Где в статье Tractatus начинается лечебный хвост — и сколько слов до него.

Гипотеза пользователя: в рукописи «обсуждение целебных свойств» урезано,
остаётся описание растения. Проверяем: первое упоминание лекарственной
формы (порошок, питьё, сок, пластырь…) в статьях Tractatus и объём текста
до него — против медианной статьи рукописи (83 слова).

Запуск: ./run -m scripts.analysis.text.lexicon.article_cut
"""
import re
import statistics

from scripts.lib.out import corpora, corpus
from scripts.lib.out import results as R

NAME = "article_cut"
KEY = re.compile(r"\b(puluis|puluer|pulver|potio|potus|bibenda|sucus|emplastr|"
                 r"unguent|decoct|dosis|cataplasm|oximel|syrup)\w*", re.IGNORECASE)


def main():
    text = open(corpus.path(corpora.CORPORA["tractatus"]["file"]),
                encoding="utf-8", errors="ignore").read()
    parts = re.split(r"\bDE\s+[A-Z]{3,}", text)[1:]
    before, total, with_key = [], 0, 0
    for part in parts:
        words = re.findall(r"[A-Za-z]+", part)
        if len(words) < 50:
            continue
        total += 1
        m = KEY.search(part)
        if not m:
            continue
        with_key += 1
        before.append(len(re.findall(r"[A-Za-z]+", part[:m.start()])))
    q = statistics.quantiles(before, n=4)
    out = ["# Где кончается описание и начинается лечебный хвост", "",
           f"Статей Tractatus длиннее 50 слов: {total}; из них с лекарственной",
           f"формой: {with_key} ({100 * with_key / total:.0f}%).", "",
           "| до первого «порошок/питьё/сок/пластырь» | слов |", "|---|---|",
           f"| медиана | {statistics.median(before):.0f} |",
           f"| среднее | {statistics.mean(before):.0f} |",
           f"| квартили | {q[0]:.0f} / {q[1]:.0f} / {q[2]:.0f} |", "",
           "В рукописи статья травника: медиана 83 слова, в среднем 78,7.",
           "Среднее до лекарственного хвоста в Tractatus — 79 слов. Значит,",
           "запись в рукописи по объёму совпадает с описательной частью статьи",
           "настоящего травника, а рецептурный хвост в неё не попал (или урезан).", "",
           "Оговорка: детектор — регулярка по формам; часть статей не имеет",
           "явной рецептуры и в счёт не вошла."]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
