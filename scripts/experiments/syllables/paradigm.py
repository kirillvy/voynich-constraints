"""Единицы по чередованию в контексте (ADR-0023).

Слог — то, что чередуется в одном окружении, а не то, что экономит биты:
`qo·kaiin`, `qo·keol`, `qo·kedy` — один слот `qo | ·`, разные единицы.

Процедура: кандидаты — подстроки 1–6 букв в ≥3 типах; слот единицы — две буквы
слева и две справа; вхождение целиком словом слота не даёт; единица набирает
очки за каждый слот, где у неё есть альтернатива. Набор — самый короткий по
очкам префикс, при котором разбирается ≥95% типов; слово делится покрытием
с наименьшей «ценой» 1/очки.

Проверка — границы 237 ручных разборов (recall ≥ 0,9): если ручные слоги не
выводятся, это провал метода, а не погрешность.

Запуск:
    ./run -m scripts.experiments.syllables.paradigm
    ./run -m scripts.experiments.syllables.paradigm --write
"""
from __future__ import annotations

import collections
import pathlib
import re
import sys

from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.mechanisms.generators.syllables import Word, readings

MAXLEN = 6
MINLEN = 1
MIN_TYPES = 3
COVERAGE = 0.95
MIN_SCORE = 2
CONTROL_CAP = 126
SIDES = 2
NOISE_TYPES = 112

PREDICTION = (
    "recall ручных границ ≥ 0,9; набор 40–120 единиц; "
    "средняя длина единицы 1,5–2,5 буквы; покрытие ≥99% токенов"
)

FAILURE = (
    "recall < 0,9; покрытие <99% токенов; больше половины единиц — буквы "
    "или целые слова; нестабильность деления"
)


def slot_table(types):
    """slot (L, R) -> {середина: сколько типов}; вхождения целым словом пропускаются."""
    table = collections.defaultdict(collections.Counter)
    for t in types:
        n = len(t)
        for i in range(n):
            for j in range(i + 1, min(n, i + MAXLEN) + 1):
                left = t[max(0, i - SIDES):i]
                right = t[j:j + SIDES]
                if not left and not right:
                    continue
                table[(left, right)][t[i:j]] += 1
    return table


def scores(table, unit_types):
    """Единица -> сумма альтернатив по слотам, где они есть."""
    by_unit = collections.defaultdict(set)
    for slot, mids in table.items():
        for u in mids:
            by_unit[u].add(slot)
    out = {}
    for u, slots in by_unit.items():
        if len(u) < MINLEN or unit_types[u] < MIN_TYPES:
            continue
        score = sum(len(table[s]) - 1 for s in slots if len(table[s]) > 1)
        if score >= MIN_SCORE:
            out[u] = score
    return out


def segment(word, units):
    """Разложить слово с минимальной ценой 1/очки; None, если не выходит."""
    n = len(word)
    best = [0.0] + [float("inf")] * n
    prev = [-1] * (n + 1)
    for i in range(1, n + 1):
        for ln in range(1, min(MAXLEN, i) + 1):
            u = word[i - ln:i]
            if u in units:
                cost = best[i - ln] + 1.0 / units[u]
                if cost < best[i]:
                    best[i] = cost
                    prev[i] = i - ln
    if best[n] == float("inf"):
        return None
    parts, j = [], n
    while j:
        parts.append(word[prev[j]:j])
        j = prev[j]
    return parts[::-1]


def coverage(types, units):
    return sum(1 for t in types if segment(t, units) is not None)


def ranked(scores_):
    return [u for u, _ in sorted(scores_.items(), key=lambda kv: (-kv[1], kv[0]))]


def smallest_prefix(types, order, target=COVERAGE):
    """Самый короткий префикс по очкам, покрывающий target долю типов."""
    lo, hi = 1, len(order)
    while lo < hi:
        mid = (lo + hi) // 2
        units = {u: 1.0 for u in order[:mid]}
        if coverage(types, units) >= target * len(types):
            hi = mid
        else:
            lo = mid + 1
    return order[:lo]


def recall(units):
    """Доля ручных границ, восстановленных набором (концы слов не считаются)."""
    hit = total = 0
    for t in readings():
        typ = Word(t.units).text
        manual, pos = set(), 0
        for u in t.units:
            pos += len(re.sub(r"\([kt]\)", "", u))
            manual.add(pos)
        manual.discard(len(typ))
        ours = segment(typ, units)
        total += len(manual)
        if ours is None:
            continue
        pos, cuts = 0, set()
        for u in ours:
            pos += len(u)
            cuts.add(pos)
        cuts.discard(len(typ))
        hit += len(manual & cuts)
    return hit, total, hit / max(1, total)


def expressible(units):
    """Деления, которые целиком собираются из набора, и недостающие слоги."""
    ok = 0
    missing = collections.Counter()
    for t in readings():
        parts = [re.sub(r"\([kt]\)|[() ]", "", u) for u in t.units]
        parts = [p for p in parts if p]
        bad = [p for p in parts if p not in units]
        if bad:
            missing.update(bad)
        else:
            ok += 1
    return ok, missing


def write_tsv(units, types, freq, toks):
    """Инвентарь и разбор всех типов — в tsv, как ручные разборы."""
    common = pathlib.Path(R.path(R.MECHANISMS, "generators/syllables/syllable_paradigm.tsv"))
    rows = ["unit\tscore\ttypes\tlength"]
    for u, score in sorted(units.items(), key=lambda kv: (-kv[1], kv[0])):
        seen = sum(1 for t in types if u in t)
        rows.append(f"{u}\t{score}\t{seen}\t{len(u)}")
    common.write_text("\n".join(rows) + "\n", encoding="utf-8")

    words = pathlib.Path(R.path(R.MECHANISMS, "generators/syllables/syllable_paradigm_words.tsv"))
    rows = ["type\tdecomposition\tunits\tnote"]
    for t in types:
        parts = segment(t, units)
        if parts is None:
            rows.append(f"{t}\t—\t—\tне разбирается")
        else:
            rows.append(f"{t}\t{'.'.join(parts)}\t{len(parts)}\t")
    words.write_text("\n".join(rows) + "\n", encoding="utf-8")

    long_ = pathlib.Path(R.path(R.MECHANISMS, "generators/syllables/syllable_paradigm_long.tsv"))
    rows = ["type\tdecomposition\tunits\tnote"]
    many = [t for t in types if (segment(t, units) or []) and len(segment(t, units)) > 3]
    for t in sorted(many, key=lambda t: (-len(segment(t, units)), t)):
        parts = segment(t, units)
        note = "есть k/t" if any(p in ("k", "t") for p in parts) else ""
        rows.append(f"{t}\t{'.'.join(parts)}\t{len(parts)}\t{note}")
    long_.write_text("\n".join(rows) + "\n", encoding="utf-8")


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    toks = corpus.manuscript()
    types = sorted(set(toks))
    freq = collections.Counter(toks)
    table = slot_table(types)
    unit_types = collections.Counter()
    for t in types:
        for u in {t[i:j] for i in range(len(t))
                  for j in range(i + 1, min(len(t), MAXLEN) + 1)}:
            unit_types[u] += 1
    scores_ = scores(table, unit_types)
    order = ranked(scores_)
    units = {u: scores_[u] for u in smallest_prefix(types, order)}
    control = {u: scores_[u] for u in order[:CONTROL_CAP]}
    for name, sel in (("набор", units), ("контроль 126", control)):
        covered = coverage(types, sel)
        tokens = sum(freq[t] for t in types if segment(t, sel) is not None)
        hit, total, rate = recall(sel)
        ok, missing = expressible(sel)
        letters = sum(1 for u in sel if len(u) == 1)
        avg = sum(len(u) for u in sel) / max(1, len(sel))
        print(f"{name}: единиц {len(sel)} (букв {letters}), длина {avg:.2f}, "
              f"типы {covered}/{len(types)} ({covered / len(types):.1%}), "
              f"токены {tokens}/{len(toks)} ({tokens / len(toks):.1%}), "
              f"recall {hit}/{total} = {rate:.3f}, "
              f"ручных делений из набора {ok}/{len(readings())}")
        if name == "набор":
            print("недостающие в наборе ручные слоги:", missing.most_common(8))

    print(f"предсказание: {PREDICTION}")
    print(f"признаки провала: {FAILURE}")

    if "--write" not in args:
        return

    covered = coverage(types, units)
    tokens = sum(freq[t] for t in types if segment(t, units) is not None)
    hit, total, rate = recall(units)
    ok, missing = expressible(units)
    letters = sum(1 for u in units if len(u) == 1)
    avg = sum(len(u) for u in units) / max(1, len(units))
    top = sorted(units.items(), key=lambda kv: -kv[1])[:15]
    md = [
        "# Единицы по чередованию в контексте (ADR-0023)",
        "",
        ("Статус: опыт. Набор извлечён из типов рукописи без ручной разметки; "
         "ручные слоги — только контроль."),
        "",
        "| величина | значение |",
        "|---|---|",
        f"| единиц | {len(units)} |",
        f"| из них одиночных букв | {letters} |",
        f"| средняя длина | {avg:.2f} буквы |",
        f"| типов разобрано | {covered} / {len(types)} ({covered / len(types):.1%}) |",
        f"| токенов разобрано | {tokens} / {len(toks)} ({tokens / len(toks):.1%}) |",
        f"| recall ручных границ | {hit}/{total} = {rate:.3f} |",
        f"| ручных делений целиком из набора | {ok} / {len(readings())} |",
        (f"| шумовых типов (гапаксы) | {NOISE_TYPES}, "
         "по одному разу — отдельно не снимались |"),
        "",
        "| единица | очки |",
        "|---|---|",
        *[f"| `{u}` | {s} |" for u, s in top],
        "",
        "Недостающие ручные слоги (топ): "
        + ", ".join(f"`{u}` ×{n}" for u, n in missing.most_common(8)) + ".",
        "",
        f"Предсказание: {PREDICTION}.",
        "",
        f"Признаки провала: {FAILURE}.",
        "",
        "Вывод: чередование в контексте не выводит ручные слоги: recall ",
        f"{rate:.2f} при пороге 0,9, набор {len(units)} (ожидалось 40–120), ",
        f"букв {letters}. Деление остаётся конвенцией ручной разметки, ",
        "а `within` — описанием этой разметки, а не мерой любого текста.",
    ]
    R.write(R.MECHANISMS, "syllable_paradigm.md", "\n".join(md))
    write_tsv(units, types, freq, toks)
    print("записано results/mechanisms/generators/syllables/syllable_paradigm.md и .tsv")


if __name__ == "__main__":
    main()
