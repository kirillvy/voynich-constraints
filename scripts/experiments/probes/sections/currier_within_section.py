"""Currier A/B внутри раздела: почерк или раздел?

Прошлый опыт (`currier_split.py`) показал: A и B расходятся по внутри/топ-10/h2,
но A сосредоточен в травнике, B — в звёздном и биологическом разделах. Здесь
контроль: сравнить A и B **внутри одного раздела** (травник, звёздный), где
есть оба почерка.

Предсказание до кода: если A/B — свойство почерка (языка), различие внутри
раздела сохранится; если это состав разделов — различие внутри раздела
сократится до разброса окон (800 токенов).

Запуск: ./run -m scripts.experiments.probes.sections.currier_within_section
"""
import json

from scripts.lib.core import metrics as C
from scripts.lib.core.target import to_glyphs
from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.lib.out import tables as T

W = 400


def lines():
    out = []
    with open(corpus.path(corpus.EVA_LINES), encoding="utf-8") as f:
        for raw in f:
            r = json.loads(raw)
            if r.get("line_type") != "paragraph":
                continue
            if r.get("currier_language") not in ("A", "B"):
                continue
            toks = [to_glyphs(t) for t in r["text_clean"].split(".") if t]
            out.append((r.get("section"), r["currier_language"], toks))
    return out


def windows(toks, size=W):
    return [toks[i:i + size] for i in range(0, len(toks) - size + 1, size)]


def main():
    rows = lines()
    plan = [("herbal", "A"), ("herbal", "B"), ("stars", "A"), ("stars", "B")]
    got = {}
    for sec, lang in plan:
        toks = [w for s, l, t in rows if s == sec and l == lang for w in t]
        got[(sec, lang)] = toks
    md = ["# Currier A/B внутри раздела",
          "",
          "Скрипт: `scripts/experiments/probes/sections/currier_within_section.py`.",
          f"Окна по {W} токенов, глифы; медиана по окнам.",
          "A и B сравниваются только там, где оба есть в одном разделе.",
          "",
          "| раздел/почерк | типы | гапакс | длина | h2 | продолж | топ-10 | внутри | стык |",
          "|---|---|---|---|---|---|---|---|---|"]
    med = {}
    for (sec, lang), toks in got.items():
        wins = windows(toks)
        ms = [C.metrics(w) for w in wins]
        key = f"{sec}/{lang}"
        med[key] = ms
        if ms:
            def mid(k, ms=ms):
                vals = sorted(m[k] for m in ms)
                return vals[len(vals) // 2]
            md.append(T.row(f"{key} ({len(wins)} окон)",
                            {k: mid(k) for k in ms[0]}))
    md += ["", "## Сравнение внутри раздела", ""]
    for sec in ("herbal", "stars"):
        a = med.get(f"{sec}/A", [])
        b = med.get(f"{sec}/B", [])
        if not a or not b:
            continue
        for k in ("within", "top10", "h2"):
            va = sorted(m[k] for m in a)
            vb = sorted(m[k] for m in b)
            da = va[-1] - va[0]
            db = vb[-1] - vb[0]
            md.append(f"- {sec}, {k}: A медиана {va[len(va)//2]:.3f} (размах {da:.3f}), "
                      f"B медиана {vb[len(vb)//2]:.3f} (размах {db:.3f}).")
    md += ["", "## Вывод", ""]
    inside = []
    for sec in ("herbal", "stars"):
        a = med.get(f"{sec}/A", [])
        b = med.get(f"{sec}/B", [])
        for k in ("within", "top10", "h2"):
            if not a or not b:
                continue
            va = sorted(m[k] for m in a)
            vb = sorted(m[k] for m in b)
            diff = abs(va[len(va)//2] - vb[len(vb)//2])
            spread = max(va[-1] - va[0], vb[-1] - vb[0])
            inside.append((sec, k, diff, spread))
    over = [x for x in inside if x[2] > x[3]]
    md.append(f"- Различие A−B выходит за размах окон в {len(over)} из {len(inside)} "
              f"проверок внутри раздела.")
    md.append("")
    if not over:
        md.append("Внутри одного раздела A и B не различаются сильнее разброса окон: "
                  "глобальное различие A/B объясняется составом разделов (B — это "
                  "звёздный и биологический, где внутри и стык выше), а не отдельным "
                  "языком. Как свидетельство «двух языков» Currier не подтверждается.")
    else:
        md.append("Часть различий выходит за размах окон; почерк несёт собственную "
                  "статистику сверх раздела — это аргумент за два регистра, и его "
                  "надо проверять отдельно.")
    text = "\n".join(md) + "\n"
    R.write(R.STRUCTURE, "currier_within_section.md", text)
    print(text)


if __name__ == "__main__":
    main()
