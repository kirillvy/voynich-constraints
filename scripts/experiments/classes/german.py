"""Средневерхненемецкий и тирольский диалект XV в. против восьми мер.

Вопрос: если рукопись — немецкий текст (тирольский диалект около 1420-х
или среднenверхненемецкий), его восемь чисел должны лечь в коридор ядра.

Регистр тот же, что у нас: те же восемь мер, тот же счёт (EVA — на
буквах; глифовая линейка к немецкому не применяется, потому что в
ней `ch` — одна единица, а в немецком это два знака).

Объёмы равные: 9 900 слов, первое окно текста.

Прогон:

    ./run -m scripts.experiments.classes.german
    ./run -m scripts.experiments.classes.german --write
"""

import csv
import functools
import random
import re
import statistics
import sys

from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpora as CO
from scripts.lib.out import corpus, results
from scripts.lib.out import tables as TB

N = 9900
TEXTS = {
    "oswald": ("Тироль, ~1420", "OSWALD_TYROL"),
    "parzival": ("MHG, ~1200", "MHG_PARZIVAL"),
}


def read_words(name, n):
    text = open(corpus.path(getattr(corpus, name)), encoding="utf-8").read().lower()
    return re.findall(r"[a-z]+", text)[:n]


def in_core(key, value):
    lo, hi = T.CORE_BAND[key]
    return lo <= value <= hi


def rows():
    out = [("рукопись", M.metrics(corpus.manuscript()[:N]))]
    for key, (_where, name) in TEXTS.items():
        out.append((key, M.metrics(read_words(name, N))))
    for key in ("cucina", "pliny"):
        out.append((key, M.metrics(CO.load(key, n=N))))
    return out


def units_share():
    """Сколько ручных единиц встречаются как подстрока в немецком тексте."""
    units = set()
    with open(corpus.path(corpus.DECOMPOSITIONS), encoding="utf-8") as f:
        import csv

        for row in csv.DictReader(f, delimiter="\t"):
            units.update(u for u in row["decomposition"].split("\u00b7") if u)
    out = {}
    for key, (_where, name) in TEXTS.items():
        words = set(read_words(name, 10**9))
        hit = {u for u in units if any(u in w for w in words)}
        out[key] = (len(hit), len(units))
    return out


def syllable_coverage():
    """Доля токенов, целиком разложимых на 63 ручные единицы (и контроль)."""
    units = set()
    with open(corpus.path(corpus.DECOMPOSITIONS), encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            units.update(u for u in row["decomposition"].split("\u00b7") if u)

    @functools.cache
    def ok(w):
        if not w:
            return True
        return any(
            w.startswith(u) and ok(w[len(u) :]) for u in units if w.startswith(u)
        )

    def share(words):
        return 100.0 * sum(1 for w in words if ok(w)) / len(words)

    out = {}
    for key, (_where, name) in TEXTS.items():
        out[key] = share(read_words(name, 10**9))
    rng = random.Random(1)
    shuffled = [
        "".join(rng.sample(list(w), len(w))) for w in read_words("OSWALD_TYROL", 10**9)
    ]
    out["oswald-перемешанные буквы"] = share(shuffled)
    return out


def render():
    table = rows()
    add = [
        "# Немецкий и тирольский диалект против восьми мер рукописи",
        "",
        "## Вопрос",
        "",
        "Если рукопись — немецкий текст (тирольский диалект XV в. или",
        "средневерхненемецкий), его числа на буквах должны лечь в коридор ядра.",
        "",
        "## Предсказание",
        "",
        "Гипотеза «немецкий» проверяется так же, как остальные: 7 мер",
        "из 7 в коридоре; иначе класс исключён.",
        "",
        "## Числа",
        "",
        f"Равные объёмы: {N:,} слов, первое окно. Линейка — EVA (буквы),",
        "глифовая не применяется к немецкому: в ней `ch` — один знак.",
        "",
    ]
    add.append(TB.table(table))
    add.append("")
    add.append("Попадания в коридор ядра (7 мер, без типов):")
    add.append("")
    for name, m in table[1:]:
        hits = [k for k in T.CORE_BAND if in_core(k, m[k])]
        add.append(f"- `{name}`: {len(hits)}/7 — {', '.join(hits) or 'нет'}")
    add.append("")
    units = units_share()
    add.append("Слоговой инвентарь рукописи (63 единицы) как подстроки в немецком:")
    for key, (hit, total) in units.items():
        add.append(f"- `{key}`: {hit} из {total} (но единицы короткие: 174 вхождения")
        add.append("  односимвольных, 316 двусимвольных — на подстроках это шум)")
    add.append("")
    cov = syllable_coverage()
    add.append("Разложимость токенов на 63 рукописные единицы (жадно, с возвратом):")
    for name, share in cov.items():
        add.append(f"- `{name}`: {share:.1f}%")
    add.append("")
    add.append("## Стык по окнам 2 000 токенов")
    add.append("")
    add.append("Одно число на книгу размывает различия; ниже — стык на")
    add.append("непересекающихся окнах (EVA, до 30 000 слов): медиана, 10–90%.")
    add.append("")
    add.append("| корпус | окон | медиана | 10–90% |")
    add.append("|---|---|---|---|")
    for name, toks in (
        ("рукопись", corpus.manuscript()),
        ("oswald", read_words("OSWALD_TYROL", 30000)),
        ("parzival", read_words("MHG_PARZIVAL", 30000)),
        ("cucina", CO.load("cucina")),
        ("pliny", CO.load("pliny")),
    ):
        v = sorted(M.boundary_windows(toks, size=2000))
        q10 = v[max(0, int(0.1 * (len(v) - 1)))]
        q90 = v[min(len(v) - 1, int(0.9 * (len(v) - 1)))]
        add.append(
            f"| {name} | {len(v)} | {statistics.median(v):.3f} | {q10:.3f}–{q90:.3f} |"
        )
    add.append("")
    add.append("## Итог")
    add.append("")
    add.append("Немецкий закрыт: тирольский текст даёт 1 из 7 (только длина 4,45;")
    add.append("гапакс 67,2% — на нижней границе 67,4–72,4, но всё равно ниже),")
    add.append("остальное мимо — внутри 0,99 против 1,40–1,72,")
    add.append("продолжения 17,7 против 8,28–10,28, топ-10 21,8% против 32–40%.")
    add.append("MHG (Парцифаль) — 1 из 7 (только длина). Ключевая мера — внутри:")
    add.append("немецкая проза даёт 1,0, рукопись 1,6; ни один немецкий регистр")
    add.append("не поднимает её к 1,4.")
    add.append("")
    add.append("Оговорки: транскрипции нормализованы (Bibliotheca Augustana),")
    add.append("умлауты разложены (ä→a, ö→o, ü→u, ß→ss), объём 9 900 слов;")
    add.append("13-й век (Парцифаль) — не «того времени», но как MHG-контроль.")
    add.append("")
    add.append("## Источники")
    add.append("")
    add.append("- Тироль: Oswald von Wolkenstein, Handschrift B")
    add.append(
        "  (https://www.tha.de/~harsch/germanica/Chronologie/15Jh/Wolkenstein/wol_b001.html)"
    )
    add.append("- MHG: Wolfram von Eschenbach, Parzival")
    add.append(
        "  (https://www.tha.de/~harsch/germanica/Chronologie/13Jh/Wolfram/wol_pa01.html)"
    )
    add.append("")
    add.append("## Как воспроизвести таблицу")
    add.append("")
    add.append("```")
    add.append(
        "./run -m scripts.corpora.german            # скачать тексты в data/third_party/"
    )
    add.append("./run -m scripts.experiments.classes.german")
    add.append("```")
    return "\n".join(add) + "\n"


def main(argv):
    for name, m in rows():
        print(
            f"{name:10s} "
            + " ".join(
                f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}"
                for k, v in m.items()
            )
        )
    if "--write" in argv:
        results.write("mechanisms", "classes/german.md", render())
        print("записано: results/mechanisms/classes/german.md")


if __name__ == "__main__":
    main(sys.argv[1:])
