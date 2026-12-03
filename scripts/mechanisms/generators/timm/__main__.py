"""CLI порта Timm: восемь чисел рядом с джаром и каноном.

    ./run -m scripts.mechanisms.generators.timm
    ./run -m scripts.mechanisms.generators.timm --lines 4300 --seed 19
"""
import os
import sys

from scripts.lib.core import canon
from scripts.lib.core import metrics as C
from scripts.lib.core.target import to_glyphs
from scripts.lib.out import corpus
from scripts.lib.out import report as rep
from scripts.lib.out import tables as T

from .constants import INITIAL_LINES, LINES_TO_CREATE, RANDOM_SEED
from .generator import generate_words


def _reference_words(limit):
    """Первые `limit` слов эталонного вывода джара из data/third_party/."""
    try:
        path = corpus.path(corpus.TIMM)
    except Exception:
        return []
    if not os.path.exists(path):
        return []
    words = []
    with open(path, encoding="utf-8") as handle:
        for raw in handle:
            if raw.startswith("#"):
                continue
            words.extend(raw.split())
            if len(words) >= limit:
                break
    return words[:limit]


def _percent(value, base):
    return (value - base) / base * 100 if base else 0.0


def _parse_args(argv):
    lines = LINES_TO_CREATE
    seed = RANDOM_SEED
    limit = 34960
    stitch = 0.0
    i = 0
    while i < len(argv):
        key = argv[i]
        if key in ("-h", "--help"):
            print(__doc__)
            raise SystemExit(0)
        if key in ("--lines", "-n"):
            lines = int(argv[i + 1])
            i += 2
        elif key in ("--seed", "-s"):
            seed = int(argv[i + 1])
            i += 2
        elif key in ("--words", "-w"):
            limit = int(argv[i + 1])
            i += 2
        elif key == "--stitch":
            stitch = float(argv[i + 1])
            i += 2
        else:
            raise SystemExit("неизвестный аргумент %r (см. --help)" % key)
    return lines, seed, limit, stitch


def main(argv=None):
    """Сгенерировать текст и напечатать восемь чисел рядом с джаром и каноном."""
    lines, seed, limit, stitch = _parse_args(sys.argv[1:] if argv is None else argv)
    words = generate_words(lines=lines, seed=seed, stitch=stitch)
    glyphs = [to_glyphs(word) for word in words]
    taken = min(limit, len(glyphs))

    rep.title("Timm & Schinner: самоцитирование (порт Java v1.0.1)")
    rep.note(rep.params(lines=lines, seed=seed, words=len(words)))
    rep.note("глифовая линейка: ch/sh/cth/ckh/cfh/cph — один знак")

    rows = []
    reference = _reference_words(taken) if (seed == RANDOM_SEED and stitch == 0) else []
    if seed != RANDOM_SEED:
        rep.note("эталон джара снят с seed=%d; при другом seed сравнение не печатается"
                 % RANDOM_SEED)
    if reference:
        rows.append(("джар, %d слов" % taken,
                     C.metrics([to_glyphs(word) for word in reference])))
    rows.append(("порт, %d слов" % taken, C.metrics(glyphs[:taken])))
    rows.append(("порт, все слова", C.metrics(glyphs)))
    rows.append(("рукопись", canon.GLYPH))
    rep.table(rows)

    if reference:
        port = rows[1][1]
        jar = rows[0][1]
        deltas = ["%s %+.1f%%" % (T.HEAD[key], _percent(port[key], jar[key]))
                  for key in T.METRICS]
        rep.note("порт vs джар:", ", ".join(deltas))

    eva = C.metrics(words[:taken])
    rep.note("EVA-линейка порта:", " ".join(
        "%s=%.3f" % (T.HEAD[key], eva[key]) for key in T.METRICS))
    rep.note("EVA-линейка рукописи:", " ".join(
        "%s=%.3f" % (T.HEAD[key], canon.EVA[key]) for key in T.METRICS))
    return rows


if __name__ == "__main__":
    main()
