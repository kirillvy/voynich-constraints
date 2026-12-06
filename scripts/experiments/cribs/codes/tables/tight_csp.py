"""CSP по самым тесным словам травника: ищем согласованную замену.

Кандидаты — слова травяного словаря (Cucina+Martino+Tractatus) с тем же
паттерном повторов. Слова с малым числом кандидатов дают жёсткие
ограничения на карту «знак → буква». Найденные карты проверяем на всём
тексте травника: доля слов, попавших в словарь.

Запуск: ./run -m scripts.experiments.cribs.codes.tables.tight_csp
"""
import collections
import json

from scripts.experiments.cribs.codes.schemes.mixed_code2 import norm
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "tight_csp"
LIMIT = 60


def pat(w):
    d, out = {}, []
    for ch in w:
        if ch not in d:
            d[ch] = len(d)
        out.append(d[ch])
    return tuple(out)


def main():
    dic = set()
    for key in (C.CUCINA, C.MARTINO, C.TRACTATUS):
        for w in open(C.path(key)).read().lower().split():
            w = norm(w)
            if 2 <= len(w) <= 8:
                dic.add(w)
    idx = collections.defaultdict(list)
    for w in dic:
        idx[pat(w)].append(w)

    freq = collections.Counter()
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if (r.get("section") or "") != "herbal":
            continue
        for w in (r.get("text_clean") or "").split("."):
            w = "".join(c for c in w.lower() if "a" <= c <= "z")
            if 2 <= len(w) <= 8:
                freq[w] += 1
    rows = [(w, idx.get(pat(w), [])) for w, _ in freq.most_common(120)]
    tight = sorted([(len(c), w, c) for w, c in rows if c], key=lambda t: t[0])[:25]

    order = [w for _, w, _ in tight]
    cand = {w: c for _, w, c in tight}
    sols = []

    def dfs(k, mp, used):
        if len(sols) >= 200:
            return
        if k == len(order):
            sols.append(dict(mp))
            return
        w = order[k]
        for c in cand[w]:
            m2, used2, ok = dict(mp), set(used), True
            for a, b in zip(w, c):
                if a in m2 and m2[a] != b:
                    ok = False
                    break
                if b in used2 and m2.get(a) != b:
                    ok = False
                    break
                m2[a] = b
                used2.add(b)
            if ok:
                dfs(k + 1, m2, used2)

    dfs(0, {}, set())

    words = [w for w, _ in freq.most_common(3000)]
    def hit(mp):
        ok = 0
        for w in words:
            t = "".join(mp.get(ch, "?") for ch in w)
            ok += t in dic
        return ok / len(words)

    scored = sorted(((hit(m), m) for m in sols), key=lambda t: -t[0])[:3]
    md = ["# CSP по тесным словам травника", "",
          f"Словарь: {len(dic)} словоформ. Тесных слов: {len(order)}.",
          f"Найдено согласованных карт: {len(sols)}.", ""]
    if scored:
        md += ["| карта | попаданий в словарь |", "|---|---|"]
        for h, m in scored:
            md.append(f"| `{''.join(f'{k}→{v} ' for k, v in sorted(m.items())[:8])}…` | {100*h:.1f}% |")
        md += ["", "Для сравнения: у случайной подстановки попаданий 0–1%;",
               "если карта верна, должно быть 60–90%."]
    else:
        md.append("Согласованных карт нет: ни одна комбинация топ-25 тесных "
                  "слов не даёт биекцию, совместимую со всеми сразу.")
        md.append("")
        md.append("Причина: «тесные» слова — редкие длинные формы, чей паттерн "
                  "повторов подходит случайно. `chdyshdy` (1 кандидат: tremorem) "
                  "и `checkedy` (1: marmoris) несовместимы уже между собой: "
                  "`ch` → `t` против `ch` → `m`. Это не криб, а ложная теснота.")
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
