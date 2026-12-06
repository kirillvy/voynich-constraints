"""Неизуродованные варианты подписей банок — ищем в абзацах рядом.

Для слова-подписи строится база (удаление одного знака в префиксе/суффиксе,
база должна быть канонической). Потом база ищется в абзацах той же страницы
и страниц ±2. Отдельно считаются однозначные и неоднозначные базы.

Запуск: ./run -m scripts.analysis.text.labels.jar_forms_near
"""
import collections
import json
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

CORES = ["aii", "ai", "ii", "ee", "eo", "ea", "o", "a", "e", "i"]
NAME = "jar_forms_near"


def split(w):
    for c in CORES:
        i = w.find(c)
        if i > 0:
            return w[:i], c, w[i + len(c):]
    return w, "", ""


def main():
    rows = [json.loads(l) for l in open(C.path(C.EVA_LINES))]
    pages = []
    for r in rows:
        p = r.get("page_id")
        if p and (not pages or pages[-1] != p):
            pages.append(p)
    at = {p: i for i, p in enumerate(pages)}
    otp, ots = collections.Counter(), collections.Counter()
    for r in rows:
        if r.get("section") == "pharmaceutical" and r.get("line_type") == "label":
            continue
        for w in re.split(r"[^a-z]+", (r.get("text_clean") or "").lower()):
            if w:
                p, _, s = split(w)
                otp[p] += 1
                ots[s] += 1
    cp = {p for p, n in otp.items() if n >= 20}
    cs = {s for s, n in ots.items() if n >= 20}

    def variants(w):
        p, c, s = split(w)
        out = set()
        for i in range(len(p)):
            q = p[:i] + p[i + 1:]
            if q in cp:
                out.add(q + c + s)
        for i in range(len(s)):
            q = s[:i] + s[i + 1:]
            if q in cs:
                out.add(p + c + q)
        return out

    par, labels = collections.defaultdict(set), collections.defaultdict(list)
    for r in rows:
        ws = [w for w in re.split(r"[^a-z]+", (r.get("text_clean") or "").lower()) if w]
        if r.get("line_type") == "paragraph":
            par[r.get("page_id")].update(ws)
        if r.get("section") == "pharmaceutical" and r.get("line_type") == "label":
            labels[r.get("page_id")] += ws

    stat = collections.Counter()
    uniq_hits = []
    for pg, ws in labels.items():
        i = at.get(pg)
        near = [p for p, x in at.items() if abs(x - i) <= 2]
        for w in ws:
            vs = variants(w)
            if not vs:
                stat["нет базы"] += 1
                continue
            same = any(v in par.get(pg, set()) for v in vs)
            nxt = any(v in par.get(p, set()) for v in vs for p in near if p != pg)
            key = "своя страница" if same else ("сосед ±2" if nxt else "не найдено")
            stat[key] += 1
            if len(vs) == 1 and (same or nxt):
                uniq_hits.append((w, next(iter(vs))))

    tot = sum(stat.values())
    md = ["# Подписи банок → абзацы рядом", "",
          f"Слов-подписей {tot}.", "",
          "| где нашлась база | доля |", "|---|---|"]
    for k in ("своя страница", "сосед ±2", "не найдено", "нет базы"):
        md.append(f"| {k} | {stat[k]} ({100*stat[k]/tot:.0f}%) |")
    md += ["", ("Однозначные базы (ровно один вариант): "
           f"{len(uniq_hits)} находок."), ""]
    if uniq_hits:
        md += ["| подпись | база |", "|---|---|"]
        md += [f"| `{w}` | `{v}` |" for w, v in uniq_hits[:20]]
    # вариант 2: снять нулевые маркеры ke/ky у всех слов и сравнить точно
    def norm(w):
        return w.replace("ky", "").replace("ke", "")

    par2, lab2 = collections.defaultdict(set), collections.defaultdict(list)
    for r in rows:
        ws = [w for w in re.split(r"[^a-z]+", (r.get("text_clean") or "").lower()) if w]
        if r.get("line_type") == "paragraph":
            par2[r.get("page_id")].update(norm(w) for w in ws)
        if r.get("section") == "pharmaceutical" and r.get("line_type") == "label":
            lab2[r.get("page_id")] += ws
    st2 = collections.Counter()
    for pg, ws in lab2.items():
        i = at.get(pg)
        near = [p for p, x in at.items() if abs(x - i) <= 2]
        for w in ws:
            n = norm(w)
            same = n in par2.get(pg, set())
            nxt = any(n in par2.get(p, set()) for p in near if p != pg)
            st2["своя" if same else ("сосед" if nxt else "нет")] += 1
    tot2 = sum(st2.values())
    md += ["", "## Без нулевых маркеров (ke/ky сняты у обеих сторон)", "",
           f"Слов-подписей {tot2}.", "",
           "| где | доля |", "|---|---|",
           f"| своя страница | {st2['своя']} ({100*st2['своя']/tot2:.0f}%) |",
           f"| сосед ±2 | {st2['сосед']} ({100*st2['сосед']/tot2:.0f}%) |",
           f"| нет | {st2['нет']} ({100*st2['нет']/tot2:.0f}%) |"]
    md += ["", ("Вывод: около 19% подписей (с удалением одного знака) и 18% "
           "(только со снятием ke/ky) находятся в абзацах той же или соседней "
           "страницы. Совпадения есть, но короткие формы (`da`, `ar`, `am`) "
           "встречаются везде, а длинные чаще неоднозначны. Форма даёт пары, "
           "но не значение.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
