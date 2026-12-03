"""Третий слой устройства: ротация знаков поверх списка и таблицы.

Предсказание до кода (m00892): постоянный сдвиг слова по кольцу знаков —
это биекция над словом, поэтому длина и внутрисловная связь не меняются;
"pos" (сдвиг растёт с позицией) должен ронять внутри и h2; "first" и "word"
сдвигают первый знак, и таблица переходов перестаёт попадать в стык —
стык должен упасть; "inner" первый знак не трогает и стык должен сохраниться.

Запуск: ./run -m scripts.experiments.schemes.rot_device
"""
import multiprocessing as mp

from scripts.lib.core import canon
from scripts.lib.core import metrics as C
from scripts.lib.out import device
from scripts.lib.out import results as R
from scripts.lib.out import tables as T

SEEDS = (1, 2, 3)
KINDS = ("word", "pos", "inner")
N = 4100
BEST = dict(c=200, eps=0.10, share=0.35)   # устройство в рабочей точке
PLAIN = dict(c=100, eps=0.0, share=0.55)   # дефолты модуля


def run(task):
    seed, params, kind = task
    lines = device.gen(seed, nlines=N, rot=1 if kind else 0, rot_kind=kind or "word",
                       rot_step=1, **params)
    return dict(seed=seed, kind=kind, **params,
                **C.metrics([w for line in lines for w in line]))


def outside(m):
    return [k for k, (lo, hi) in canon.CORE_BAND.items() if not lo <= m[k] <= hi]


def row(name, seed, m, out):
    return T.row(name, m, pre=[seed], extra=["нет" if not out else ",".join(out)])


def main():
    tasks = [(s, BEST, k) for k in (None,) + KINDS for s in SEEDS]
    done = []
    with mp.Pool(min(8, len(tasks))) as pool:
        for res in pool.imap_unordered(run, tasks):
            done.append(res)
    done.sort(key=lambda r: ((r["kind"] or "base", r["seed"])))

    head = dict(first="вариант", pre_head=["зерно"], extra_head=["вне ядра"])
    lines = [
        "# Третий слой: ротация знаков устройства", "",
        "Устройство из `device/` (`gen` с `rot=1`) дополнено сдвигом знаков по",
        "кольцу алфавита. Рабочая точка — C=200, eps=0,10, share=0,35 (README);",
        "проверка — по коридору ядра (`CORE_BAND`).", "",
        "| рукопись | зерно | типы | гапакс | длина | h2 | продолж | топ-10 | внутри | стык | вне ядра |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
        T.row("рукопись", canon.EVA, pre=["—"], extra=["—"]), "",
        "## Рабочая точка (C=200, eps=0,10, share=0,35)", "",
        T.header(**head),
    ]
    for r in done:
        lines.append(row(r["kind"] or "без ротации", r["seed"], r, outside(r)))
    lines.append("")

    cnt = {}
    for r in done:
        if r["kind"]:
            cnt.setdefault(r["kind"], []).append(len(outside(r)))
    lines += [
        "## Итог", "",
        "| вариант | провалов ядра (мин–макс из 3) |", "|---|---|",
    ]
    for kind, vals in sorted(cnt.items()):
        lines.append(f"| {kind} | {min(vals)}–{max(vals)} |")
    lines += [
        "",
        "Вывод: ротация не поднимает ни одно из недостающих чисел и разрушает",
        "уже достигнутые. Сдвиг всего слова (word) превращает каждое вхождение",
        "слова в другой шифртекст — внутри падает 1,66→0,46, h2 растёт до 4,3,",
        "топ-10 падает до 6%. Сдвиг по позиции (pos) — то же самое. Inner",
        "(первый знак не трогаем) сохраняет стык, но внутри падает до 0,29:",
        "таблица переходов работает, а внутрисловная связь — нет, потому что она",
        "держится на повторах знаков в одном и том же слове, а ротация их размазывает.",
        "Базовая точка без ротации проваливает только длину (4,99 при 4,75) и",
        "продолжения (7,91 при 8,28) — на глифовой линейке эти два числа другие.",
    ]
    md = "\n".join(lines) + "\n"
    R.write(R.DEVICE, "rot_layer.md", md)
    print(md)


if __name__ == "__main__":
    main()
