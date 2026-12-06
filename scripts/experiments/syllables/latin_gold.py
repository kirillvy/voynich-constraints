"""Сверка единиц с настоящим латинским слогоделением (ADR-0024, внешняя проверка).

Эталон — `HANDBOOK_OF_LATIN_PHONETICS_LAS.txt`: словарь, где слоги даны в
 квадратных скобках (`[áb-di-co]`). Разбираются 5 758 слов; слоги сравниваются
с делением, которое дают:
- грубое правило (V|CV, мута+плавная вместе);
- наши единицы, выученные на латинских корпусах (pliny, medlat, cato);
- подстрочный слоговой инвентарь рукописи (ADR-0023) и attested-вариант.

Запуск:
    ./run -m scripts.experiments.syllables.latin_gold --write
"""
from __future__ import annotations

import collections
import re
import sys
import unicodedata

from scripts.experiments.syllables import corpus_units as U
from scripts.experiments.syllables import projection as J
from scripts.lib.out import corpus
from scripts.lib.text.syllables import decompose, learned_units

NAME = "HANDBOOK_OF_LATIN_PHONETICS_LAS.txt"
PAT = re.compile(r"^\s*([^:\[\]]+?)\s*:\s*\[([^\]]+)\]")
VOW = set("aeiouy")
MUTA = {"bl", "br", "cl", "cr", "dr", "fl", "fr", "gl", "gr", "pl", "pr", "tr"}
PREDICTION = """Наши единицы, выученные без знания латинской фонологии, делят
латинские слова не хуже грубого правила слогоделения; ручные слоги рукописи
совпадают с латинскими слогами лишь частично (у рукописи не латинский склад)."""


def clean(w: str) -> str:
    w = unicodedata.normalize("NFD", w)
    w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^a-z]", "", w.lower())


def gold() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    with open(corpus.path(NAME), encoding="utf-8", errors="ignore") as f:
        for ln in f:
            m = PAT.match(ln)
            if not m:
                continue
            word = clean(m.group(1).split(",")[0])
            syll = [clean(x) for x in re.split(r"[-\s]+", m.group(2))]
            syll = [x for x in syll if x]
            if not word or len(syll) < 2 or "".join(syll) != word:
                continue
            out.setdefault(word, syll)
    return out


def rule_bounds(w: str) -> set[int]:
    out: set[int] = set()
    i = 0
    while i < len(w):
        if w[i] in VOW:
            k = i + 1
            cons = ""
            while k < len(w) and w[k] not in VOW:
                cons += w[k]
                k += 1
            if k < len(w) and cons:
                if len(cons) == 1:
                    out.add(k)
                elif cons[:2] in MUTA:
                    out.add(i + 1)
                else:
                    out.add(k - len(cons) + 1)
            i = k
        else:
            i += 1
    return out


def split_at(w: str, bounds: set[int]) -> list[str]:
    out = []
    prev = 0
    for b in sorted(bounds):
        out.append(w[prev:b])
        prev = b
    out.append(w[prev:])
    return out


def evaluate(gold_syl: dict[str, list[str]], parts_fn) -> tuple[float, float]:
    p = r = t = 0
    for w, syll in gold_syl.items():
        parts = parts_fn(w)
        if not parts or "".join(parts) != w:
            continue
        man: set[int] = set()
        pos = 0
        for s in syll[:-1]:
            pos += len(s)
            man.add(pos)
        ours: set[int] = set()
        pos = 0
        for u in parts[:-1]:
            pos += len(u)
            ours.add(pos)
        p += len(ours & man)
        r += len(ours)
        t += len(man)
    return p / max(1, r), p / max(1, t)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    gold_syl = gold()
    syl_types: collections.Counter[str] = collections.Counter()
    for s in gold_syl.values():
        syl_types.update(s)
    rows = []
    rows.append(("правило V|CV", *evaluate(gold_syl, lambda w: split_at(w, rule_bounds(w)) if rule_bounds(w) else None)))
    for key in ("pliny", "medlat", "cato"):
        probs, _ = U.learn(key)
        units = set(probs)
        rows.append((f"наши единицы ({key})", *evaluate(gold_syl, lambda w, u=units: decompose(w, u))))
    man = learned_units()
    att = set(J.learn_units(collections.Counter(corpus.manuscript()), attested=True))
    rows.append(("единицы рукописи", *evaluate(gold_syl, lambda w: decompose(w, man))))
    rows.append(("attested", *evaluate(gold_syl, lambda w: decompose(w, att))))
    for name, prec, rec in rows:
        print(f"{name:24s} precision {prec:.3f} recall {rec:.3f}")
    man_in = sum(1 for u in man if u in syl_types)
    att_in = sum(1 for u in att if u in syl_types)
    print(f"слов в эталоне {len(gold_syl)}, типов слогов {len(syl_types)}")
    print(f"ручных единиц в эталоне {man_in}/{len(man)}, attested {att_in}/{len(att)}")
    if "--write" in argv:
        from scripts.lib.out import results as R

        body = "\n".join(f"| {n} | {p:.3f} | {r:.3f} |" for n, p, r in rows)
        R.write("mechanisms", "generators/syllable_gold.md", f"""# Сверка с настоящим латинским слогоделением

**Статус:** наблюдение. **ADR:** 0022, 0024.
**Источник:** `data/third_party/{NAME}` (словарь, слоги в `[...]`).
**Скрипт:** `scripts/experiments/syllables/latin_gold.py`.

## Вопрос

Похожи ли наши единицы на настоящие латинские слоги? И совпадают ли
рукописные слоги с латинскими?

## Предсказание (до прогона)

{PREDICTION}

## Числа

| деление | precision | recall |
|---|---:|---:|
{body}

- слов с эталонным делением: {len(gold_syl)};
- типов слогов в эталоне: {len(syl_types)};
- ручных единиц рукописи, встречающихся в эталоне как слог: {man_in}/{len(man)}
  ({man_in / len(man):.1%});
- attested-единиц в эталоне: {att_in}/{len(att)} ({att_in / len(att):.1%}).

## Вывод

(заполняется после прогона)

## Что это опровергнет

То, что единицы рукописи вообще сопоставимы с латинским слогом.
""")
        print("запись: results/mechanisms/generators/syllable_gold.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
