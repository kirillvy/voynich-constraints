"""CLI: `python -m voynich_syllables --count 1000`."""

from __future__ import annotations

import argparse
import pathlib

from .generate import generate
from .tables import Tables


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Слоговый генератор «как в рукописи Войнича».")
    ap.add_argument("--count", type=int, default=1000, help="слов")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--chains", type=float, default=0.0, help="доля слов из слогов (0 — репертуар)")
    ap.add_argument("--leak", type=float, default=0.0, help="доля начал в обход таблицы стыка")
    ap.add_argument("--shorten", type=float, default=0.0, help="доля укороченных слов")
    ap.add_argument("--lines", type=int, default=10)
    ap.add_argument("--per-line", type=int, default=10)
    ap.add_argument("--out", type=str, default=None, help="куда записать (иначе stdout)")
    args = ap.parse_args(argv)

    words = generate(Tables(), args.count, args.seed, args.leak, args.chains, args.shorten)
    lines = [
        " ".join(words[i : i + args.per_line])
        for i in range(0, min(len(words), args.lines * args.per_line), args.per_line)
    ]
    text = "\n".join(lines)
    if args.out:
        pathlib.Path(args.out).write_text("\n".join(words) + "\n", encoding="utf-8")
        print(f"{len(words)} слов → {args.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
