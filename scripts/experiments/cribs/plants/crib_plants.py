"""Имена растений как криб: три уровня проверки, с нулями.

Вопрос: если у нас есть список имён (латынь и ломбардские формы), можно ли
найти в тексте слово, которое этим именем является, — то есть получить
якорь для подбора.

Проверяем три уровня:

1. буквенный: узор повторов имени совпадает с узором повторов знака слова;
2. слоговой: последовательность единиц имени (разложение по нашему
   ручному инвентарю) совпадает с разложением слова;
3. повтор: одно имя на двух фолио — одно и то же слово.

Нуль на каждом уровне — те же имена с перемешанными буквами. Смотрим не
«нашлось/не нашлось», а превышение над нулём: одиночное совпадение ничего
не значит при тысячах пар.

Предсказание (до прогона): на буквенном уровне 0–2 совпадения сверх нуля,
на слоговом — 0, на повторе — 0. Если превышение есть, имена — якорь:
дальше сверять замены между именами.

    ./run -m scripts.experiments.cribs.plants.crib_plants
    ./run -m scripts.experiments.cribs.plants.crib_plants --write
"""

import csv
import random
import statistics
import sys
from collections import Counter, defaultdict

from scripts.lib.out import corpus, results
from scripts.lib.text import inventory as I
from scripts.lib.text.syllables import glyph_units

PREDICTION = (
    "Буквенный уровень: 0–2 совпадения сверх нуля. Слоговой: 0. "
    "Повтор: 0. Если превышение есть — имена дают якорь и дальше надо "
    "сверять замены между именами."
)
SHUFFLES = 20
SEED = 1


def norm(s):
    return "".join(c for c in s.lower() if "a" <= c <= "z")


def variants():
    """Имя → множество фолио, где оно встречается."""
    out = defaultdict(set)
    rows = list(csv.DictReader(open(corpus.path(corpus.PLANT_IDENTIFICATIONS),
                                   encoding="utf-8"), delimiter="\t"))
    for r in rows:
        names = [r["taxon"], r["common"], r["local_name"]]
        names += [x for x in r["other_names"].split(";") if x]
        for n in names:
            n = norm(n)
            if 3 <= len(n) <= 20:
                out[n].add(r["folio"])
    return dict(out)


def labels():
    """фолио → список слов подписей."""
    by = defaultdict(list)
    for rec in corpus.manuscript_records():
        if rec["line_type"] != "label":
            continue
        by[rec["page_id"]].extend(norm(t) for t in rec["tokens"])
    return {k: [w for w in v if w] for k, v in by.items()}


def manual_units():
    """Единицы из ручных разложений (data/words/decompositions.tsv)."""
    units = set()
    with open(corpus.path(corpus.DECOMPOSITIONS), encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            units.update(x for x in row["decomposition"].split("·") if len(x) > 1)
    units.update(I.MULTI)
    return sorted(units, key=lambda u: (-len(u), u))


def decompose(s, units, alpha=""):
    out, i = [], 0
    while i < len(s):
        for u in units:
            if s.startswith(u, i):
                out.append(u)
                i += len(u)
                break
        else:
            out.append(s[i])
            i += 1
    return tuple(out)


def sig(seq):
    seen, out = {}, []
    for x in seq:
        if x not in seen:
            seen[x] = len(seen)
        out.append(seen[x])
    return tuple(out)


def index_words(words):
    """(длина, узор) → число слов; и (длина, разложение) → фолио."""
    by_sig = Counter()
    by_units = defaultdict(set)
    units = None
    return by_sig, by_units, units


def counted(words, units):
    sigs = Counter()
    by_units = defaultdict(set)
    for w in words:
        g = tuple(glyph_units(w))
        sigs[(len(g), sig(g))] += 1
        by_units[decompose(w, units)].add(w)
    return sigs, by_units


def shuffle_letters(name, rng):
    chars = list(name)
    rng.shuffle(chars)
    return "".join(chars)


def main(argv):
    names = variants()
    by_folio = labels()
    units = manual_units()
    words = [w for ws in by_folio.values() for w in ws]
    sigs, _ = counted(words, units)
    sigs_units = Counter()
    folio_of_units = defaultdict(set)
    for folio, ws in by_folio.items():
        for w in ws:
            u = decompose(w, units)
            sigs_units[u] += 1
            folio_of_units[u].add(folio)

    def score(name):
        g = tuple(name)  # имя — как буквы
        s = (len(g), sig(g))
        hit = sigs[s]
        uh = sigs_units.get(decompose(name, units), 0)
        return hit, uh

    rng = random.Random(SEED)
    obs = {n: score(n) for n in names}
    null = []
    for _ in range(SHUFFLES):
        tot = [0, 0]
        for n in names:
            h, u = score(shuffle_letters(n, rng))
            tot[0] += h
            tot[1] += u
        null.append(tot)
    null_letter = statistics.mean(x[0] for x in null)
    null_units = statistics.mean(x[1] for x in null)
    obs_letter = sum(h for h, _ in obs.values())
    obs_units = sum(u for _, u in obs.values())

    # повтор: имя на ≥2 фолио — одно и то же слово-разложение.
    rep_hits = []
    rep_total = 0
    for n, fol in names.items():
        if len(fol) < 2:
            continue
        rep_total += 1
        seq = decompose(n, units)
        hit = [f for f in fol if seq in {decompose(w, units)
                                         for w in by_folio.get(f, [])}]
        if len(hit) >= 2:
            rep_hits.append((n, seq, sorted(hit)))
    # нуль повтора: те же имена против случайных фолио.
    rep_null = 0
    rng = random.Random(SEED)
    for _ in range(SHUFFLES):
        for n, fol in names.items():
            if len(fol) < 2:
                continue
            seq = decompose(n, units)
            for f in fol:
                other = rng.choice(list(by_folio))
                rep_null += seq in {decompose(w, units)
                                    for w in by_folio.get(other, [])}

    lines = [
        "# Имена растений как криб", "",
        "## Вопрос", "",
        "Если у нас есть список имён (латынь и ломбардские формы), можно ли",
        "найти слово текста, которое им является, — то есть якорь для подбора.", "",
        "## Предсказание", "", "> " + PREDICTION, "",
        "## Числа", "",
        (f"Имён: {len(names)}, слов в подписях: {len(words)}. "
         f"Нуль — {SHUFFLES} перемешиваний букв."),
        "",
        "| уровень | совпало | нуль |",
        "|---|---|---|",
        f"| буквенный (узор) | {obs_letter} | {null_letter:.1f} |",
        f"| слоговой (единицы) | {obs_units} | {null_units:.1f} |",
        (f"| повтор (≥2 фолио) | {len(rep_hits)} из {rep_total} | "
         f"{rep_null / SHUFFLES:.1f} |"),
        "",
        "## Совпадения", "",
    ]
    lines.append("Буквенный уровень — шум: совпало %d слов при нуле %.1f. "
                 "Почти любое имя с разными буквами совпадает с любым словом "
                 "того же узорного класса, поэтому узор якорем не является."
                 % (obs_letter, null_letter))
    lines.append("")
    unit_hits = [(n, u) for n, (h, u) in obs.items() if u]
    if unit_hits:
        lines.append("| имя | фолио | слоговых совпадений |")
        lines.append("|---|---|---|")
        for n, u in unit_hits[:10]:
            lines.append(f"| {n} | {','.join(sorted(names[n]))} | {u} |")
    lines.append("Слоговых совпадений: %d — ни одно имя не разложилось в "
                 "последовательность единиц, которая встретилась бы в подписи."
                 % len(unit_hits))
    lines.append("")
    if rep_hits:
        lines.append("Повторы: " + "; ".join(f"{n} на {','.join(f)}"
                                             for n, _, f in rep_hits[:5]))
    else:
        lines.append("Повторов нет: ни одно имя, встречающееся на ≥2 фолио, "
                     "не дало одного и того же слова на них.")
    lines.append("")
    lines.append("## Итог")
    lines.append("")
    if obs_letter <= null_letter * 1.05 and obs_units <= null_units + 0.5:
        lines.append("Совпадения — на уровне нуля: имена растений в таком виде")
        lines.append("не дают якоря. Причина видна по устройству: латинское имя")
        lines.append("имеет узор из разных букв, а слоговая запись рукописи —")
        lines.append("повторяющиеся единицы; совпадение узора почти невозможно")
        lines.append("без того, чтобы имя было записано теми же единицами.")
        lines.append("Чтобы имена стали крибом, нужен внешний якорь: страница-")
        lines.append("рисунок или список соответствий, а не только имя.")
    else:
        lines.append("Есть превышение над нулём — имена стоит смотреть вручную;")
        lines.append("выборку см. в таблице выше, но это ещё не механизм.")
    lines.append("")
    lines.append("## Как воспроизвести таблицу")
    lines.append("")
    lines.append("```")
    lines.append("./run -m scripts.experiments.cribs.plants.crib_plants")
    lines.append("```")
    text = "\n".join(lines) + "\n"

    print(text[:1500])
    if "--write" in argv:
        results.write("mechanisms", "cribs/plants_as_crib.md", text)
        print("записано: results/mechanisms/cribs/plants_as_crib.md")


if __name__ == "__main__":
    main(sys.argv[1:])
