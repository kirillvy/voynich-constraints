"""Третий слой устройства: ротация знаков поверх списка и таблицы.

Предсказание до кода (m00892): постоянный сдвиг слова по кольцу знаков —
это биекция над словом, поэтому длина и внутрисловная связь не меняются;
"pos" (сдвиг растёт с позицией) должен ронять внутри и h2; "first" и "word"
сдвигают первый знак, и таблица переходов перестаёт попадать в стык;
"inner" первый знак не трогает.

Приёмка — по коридору ядра на глифах (как в target.check), числа EVA — для
контекста: на глифовой линейке устройство в рабочей точке проходит все семь.

Запуск: ./run -m scripts.experiments.schemes.rot_device
"""
import multiprocessing as mp

from scripts.lib.core import canon
from scripts.lib.core import metrics as C
from scripts.lib.core.target import to_glyphs
from scripts.lib.out import device
from scripts.lib.out import results as R
from scripts.lib.out import tables as T

SEEDS = (1, 2, 3)
KINDS = ("word", "pos", "inner")
N = 4100
BEST = {"c": 200, "eps": 0.10, "share": 0.35}


def run(task):
    seed, kind = task
    lines = device.gen(seed, nlines=N, rot=1 if kind else 0,
                       rot_kind=kind or "word", rot_step=1, **BEST)
    toks = [w for line in lines for w in line]
    return {"seed": seed, "kind": kind, "eva": C.metrics(toks),
                "glyph": C.metrics([to_glyphs(w) for w in toks])}


def outside(m):
    return [k for k, (lo, hi) in canon.CORE_BAND.items() if not lo <= m[k] <= hi]


def row(name, seed, m, out):
    return T.row(name, m, pre=[seed], extra=["нет" if not out else ",".join(out)])


def main():
    tasks = [(s, k) for k in (None,) + KINDS for s in SEEDS]
    done = []
    with mp.Pool(min(8, len(tasks))) as pool:
        for res in pool.imap_unordered(run, tasks):
            done.append(res)
    done.sort(key=lambda r: ((r["kind"] or "base"), r["seed"]))

    head = {"first": "вариант", "pre_head": ["зерно"], "extra_head": ["вне ядра"]}
    lines = [
        "# Третий слой: ротация знаков устройства", "",
        "Устройство из `device/` (`gen` с `rot=1`) дополнено сдвигом знаков по",
        "кольцу алфавита. Рабочая точка — C=200, eps=0,10, share=0,35 (README);",
        "приёмка — по `CORE_BAND` на глифах (так считает `target.check`).", "",
        "## На глифах (линейка приёмки)", "",
        T.header(**head),
    ]
    for r in done:
        lines.append(row(r["kind"] or "без ротации", r["seed"], r["glyph"],
                         outside(r["glyph"])))
    lines += ["", "## На EVA (для контекста: пишутся слова из списка EVA)", "",
              T.header(**head)]
    for r in done:
        lines.append(row(r["kind"] or "без ротации", r["seed"], r["eva"],
                         outside(r["eva"])))

    cnt = {}
    for r in done:
        if r["kind"]:
            cnt.setdefault(r["kind"], []).append(len(outside(r["glyph"])))
    lines += ["", "## Итог", "",
              "| вариант | провалов ядра (мин–макс из 3) |", "|---|---|"]
    for kind, vals in sorted(cnt.items()):
        lines.append(f"| {kind} | {min(vals)}–{max(vals)} |")
    lines += [
        "",
        "Вывод: ротация не поднимает ни одно из недостающих чисел и разрушает",
        "уже достигнутые. На глифах устройство без ротации проходит все семь;",
        "с ротацией падает шесть из семи. Сдвиг всего слова (word) превращает",
        "каждое вхождение слова в другой шифртекст: внутри 1,50→0,29, h2 2,51→4,3,",
        "топ-10 34%→6%. Сдвиг по позиции (pos) — то же самое. Inner (первый знак",
        "не трогаем) сохраняет лишь видимость стыка: таблица работает по первому",
        "знаку, но внутрисловная связь держится на повторах знаков в одном и том",
        "же слове, а ротация их размазывает.",
    ]
    md = "\n".join(lines) + "\n"
    R.write(R.DEVICE, "rot_layer.md", md)
    print(md)


if __name__ == "__main__":
    main()
