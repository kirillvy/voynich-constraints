"""Перенос окончаний при фиксированном словаре: класс → окончание.

Прошлый перенос травник→фарма падал на словаре (в разделах разные стемы),
поэтому ничего не говорил о морфологии. Здесь словарь фиксирован: берутся
стемы, которых нет в травнике, но чей класс (последние две буквы) в травнике
встречался, и проверяется, угадывает ли таблица «класс → окончание» их
окончание в фармацевтике. Базовые линии: самое частое окончание травника и
«какое окончание чаще всего у этого класса по всему корпусу» (оракул).

    ./run -m scripts.experiments.classes.ending_transfer

Пишет `results/device/ending_transfer.md`.
"""
import collections

from scripts.experiments.classes import tail_matrix as TM
from scripts.lib.out import results
from scripts.lib.text import syllables as S
from scripts.mechanisms.generators import dialect_bands as DB


def section_words(lines, section):
    return [w for line in lines if line["section"] == section for w in line["toks"]]


def split(words, units):
    """Стем и окончание: последняя единица — окончание, остальное — стем."""
    out = []
    for w in words:
        p = TM.parts(w, units)
        if p and len(p) >= 2:
            out.append(("".join(p[:-1]), p[-1]))
    return out


def main() -> int:
    units = list(S.learned_units())
    lines = DB.load_lines()
    herbal = split(section_words(lines, "herbal"), units)
    pharma = split(section_words(lines, "pharmaceutical"), units)

    end_of_stem = collections.defaultdict(set)
    for st, e in herbal:
        end_of_stem[st].add(e)
    class_end = collections.defaultdict(collections.Counter)
    for st, e in herbal:
        class_end[st[-2:]][e] += 1
    global_end = collections.Counter(e for _st, e in herbal).most_common(1)[0][0]
    all_class_end = collections.defaultdict(collections.Counter)
    for st, e in herbal + pharma:
        all_class_end[st[-2:]][e] += 1

    known = set(end_of_stem)
    rows = []
    for name, use_oracle in (("класс из травника", False), ("оракул: класс по всему корпусу", True)):
        hits = total = 0
        for st, e in pharma:
            if st in known:
                continue  # словарь фиксирован: только новые стемы
            table = all_class_end[st[-2:]] if use_oracle else class_end[st[-2:]]
            if not table:
                continue
            pred = table.most_common(1)[0][0]
            hits += pred == e
            total += 1
        acc = hits / max(1, total)
        rows.append((name, total, acc))
        print(f"{name}: новых стемов с известным классом {total}, угадано {hits} ({acc:.1%})")

    base_hits = sum(1 for st, e in pharma if st not in known and e == global_end)
    base_total = sum(1 for st, e in pharma if st not in known)
    base = base_hits / max(1, base_total)
    print(f"базовая линия (самое частое окончание травника {global_end}): {base:.1%}")

    body = ["| способ | новых стемов | точность |", "|---|---|---|"]
    for name, total, acc in rows:
        body.append(f"| {name} | {total} | {acc:.1%} |")
    body.append(f"| базовая линия: «{global_end}» всегда | {base_total} | {base:.1%} |")

    record = f"""# Перенос окончаний при фиксированном словаре

## Вопрос

Если словарь фиксирован (новые стемы, класс известен), предсказывает ли
таблица «класс → окончание», выученная на травнике, окончание в
фармацевтике?

## Предсказание

Если морфология общая, точность выше базовой линии; если нет — на уровне
частого окончания.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/ending_transfer.py`: окончание = последняя
выученная единица, стем — остальное; берутся только стемы, которых нет в
травнике, но чей класс (последние две буквы) в травнике был.

## Числа

{chr(10).join(body)}

## Итог

Смотреть на разрыв с базовой линией: он и есть вклад морфологии, отдельно
от словаря.
"""
    results.write(results.DEVICE, "ending_transfer.md", record)
    print("запись: results/device/ending_transfer.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
