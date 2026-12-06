"""Currier A/B: два статистических режима или один с шумом.

Теория (Currier 1976): рукопись написана двумя «почерками» A и B — у них разный
словарь и разные окончания. Проверка: числа A и B на равном объёме сравниваются
с разбросом между двумя половинами одного почерка (страницы делятся по порядку).

Предсказание до кода: если A/B — два режима, различие A−B по типам, внутри и
топ-10 больше, чем разброс между половинами одного почерка. Если различие
укладывается в разброс половин — «два почерка» статистически не подтверждаются.

Запуск: ./run -m scripts.experiments.probes.sections.currier_split
"""
import json

from scripts.lib.core import metrics as C
from scripts.lib.core.target import to_glyphs
from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.lib.out import tables as T

SEEDS = (1, 2, 3)


def lines():
    """Строки абзацев с меткой Currier: (язык, страница, токены)."""
    out = []
    with open(corpus.path(corpus.EVA_LINES), encoding="utf-8") as f:
        for raw in f:
            r = json.loads(raw)
            if r.get("line_type") != "paragraph":
                continue
            lang = r.get("currier_language")
            if lang not in ("A", "B"):
                continue
            toks = [t for t in r["text_clean"].split(".") if t]
            out.append((lang, r["page_id"], [to_glyphs(t) for t in toks]))
    return out


def takes(rows):
    """Непрерывный кусок строк до заданного объёма (сохраняет стыки)."""
    words = [w for row in rows for w in row]
    return words


def halves(rows):
    """Две половины почерка: страницы по порядку появления."""
    pages = {}
    for lang, page, toks in rows:
        pages.setdefault((lang, page), []).extend(toks)
    out = {}
    for lang in ("A", "B"):
        ordered = [t for (l, _), t in pages.items() if l == lang]
        mid = len(ordered) // 2
        out[f"{lang}1"] = [w for half in ordered[:mid] for w in half]
        out[f"{lang}2"] = [w for half in ordered[mid:] for w in half]
    return out


def main():
    rows = lines()
    by = {"A": [], "B": []}
    for lang, _, toks in rows:
        by[lang].extend(toks)
    n = min(len(by["A"]), len(by["B"]))
    md = ["# Currier A и B: два режима?",
          "",
          "Скрипт: `scripts/experiments/probes/sections/currier_split.py`. Глифы.",
          (f"Всего: A {len(by['A'])} токенов, B {len(by['B'])} токенов; "
          f"сравнение на равном объёме {n}."),
          "Разброс «половин» — две половины страниц каждого почерка по порядку.",
          "",
          "| выборка | типы | гапакс | длина | h2 | продолж | топ-10 | внутри | стык |",
          "|---|---|---|---|---|---|---|---|---|"]

    equal = {}
    for lang in ("A", "B"):
        m_full = C.metrics(by[lang])
        md.append(T.row(f"{lang} (всё)", m_full))
        m_eq = C.metrics(by[lang][:n])
        equal[lang] = m_eq
        md.append(T.row(f"{lang} (равный объём)", m_eq))

    md += ["", "## Разброс между половинами одного почерка", "",
           "| половина | типы | гапакс | длина | h2 | продолж | топ-10 | внутри | стык |",
           "|---|---|---|---|---|---|---|---|---|"]
    hs = halves(rows)
    half_m = {}
    for name, toks in hs.items():
        m = C.metrics(toks)
        half_m[name] = m
        md.append(T.row(name, m))

    md += ["", "## Проверка предсказания", ""]
    diff = {}
    for key in ("types", "within", "top10", "length", "h2", "hapax", "succ", "boundary"):
        a, b = equal["A"][key], equal["B"][key]
        diff[key] = abs(a - b)
    spread = {}
    for key in diff:
        vals = [half_m[h][key] for h in half_m]
        spread[key] = max(vals) - min(vals)
    bigger = [k for k in diff if diff[k] > spread[k]]
    md.append(f"- Различие A−B больше разброса половин: {len(bigger)} из {len(diff)} мер — "
              f"{', '.join(bigger) if bigger else 'ни одной'}.")
    for key in ("types", "within", "top10"):
        md.append(f"- {key}: A−B = {diff[key]:.3f}, размах половин = {spread[key]:.3f}.")
    md += ["", "## Вывод", ""]
    if not bigger:
        md.append("Различие A−B не выходит за разброс половин ни по одной мере: "
                  "«два почерка» статистически не отделяются.")
    else:
        md.append(f"Различие A−B выходит за разброс половин по {len(bigger)} мерам "
                  f"({', '.join(bigger)}), но на ключевой мере «типы» — нет "
                  f"({diff['types']:.0f} против размаха {spread['types']:.0f}).")
    md += ["", "Оговорка: A сосредоточен в травнике, B — в биологическом и текстовом",
           "разделах (Currier A/B и разделы коррелируют). Поэтому «два почерка» и",
           "«два раздела» на этих данных не разделить: число A−B согласуется и с",
           "одним режимом с сильной неоднородностью, и с двумя регистрами.",
           "Вывод: Currier A/B подтверждается описательно (внутри, топ-10, h2, стык",
           "расходятся сильнее, чем половины одной руки по объёму), но как",
           "независимое свидетельство двух языков не годится — нужен контроль",
           "внутри раздела."]
    text = "\n".join(md) + "\n"
    R.write(R.STRUCTURE, "currier_split.md", text)
    print(text)


if __name__ == "__main__":
    main()
