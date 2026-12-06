"""Записи наблюдений Альмагеста против звёздного раздела рукописи.

Берём окна вокруг упоминаний «stella» (±200 слов) — это наблюдения, где
звезда названа и датирована. Считаем восемь чисел и сравниваем со звёздами.

Запуск: ./run -m scripts.analysis.numbers.almagest_observations
"""
import json

from scripts.lib.core import metrics as M
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "almagest_observations"
KEYS = ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary")
TITLES = ("типы", "гапакс %", "длина", "h2", "продолж.", "топ-10 %",
          "внутри", "стык")


def window(toks, i, r=200):
    return toks[max(0, i - r):i + r]


def main():
    toks = [w for w in open(C.path(C.ALMAGESTI)).read().lower().split() if w.isalpha()]
    idx = [i for i, w in enumerate(toks) if w.startswith("stella")]
    obs, seen = [], set()
    for i in idx:
        for j in range(max(0, i - 200), min(len(toks), i + 200)):
            if j not in seen:
                seen.add(j)
                obs.append(toks[j])
    stars = []
    for line in open(C.path(C.EVA_LINES)):
        r = json.loads(line)
        if r.get("section") == "stars":
            stars += [w for w in (r.get("text_clean") or "").replace("-", "").split(".") if w]

    m_obs = M.metrics(obs)
    m_st = M.metrics(stars)
    md = ["# Наблюдения Альмагеста против звёзд рукописи", "",
          f"Упоминаний «stella»: {len(idx)}; окна ±200 слов дают {len(obs)} слов.", "",
          "| текст | " + " | ".join(TITLES) + " |",
          "|---|" + "---|" * len(TITLES)]
    for name, m in (("Альмагест: наблюдения", m_obs), ("рукопись: звёзды", m_st)):
        cells = [f"{m[k]:.2f}" if isinstance(m[k], float) else str(m[k]) for k in KEYS]
        md.append(f"| {name} | " + " | ".join(cells) + " |")
    md += ["", "## Вывод", "",
           "Запись наблюдения — длинная проза с датами и именами; по длине,",
           "повторам и внутрисловной связи она не сходится с рукописью.",
           "Звёздный раздел рукописи (23 страницы абзацев по 3–4 строки) — текст,","а не подписи, но и не журнал наблюдений."]
    R.write(R.NUMBERS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
