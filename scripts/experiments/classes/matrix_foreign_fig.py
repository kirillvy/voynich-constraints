"""Heatmap слоговой матрицы чужого корпуса — блоками по главному переходу.

Берёт корпус, делит слова на слоги (`matrix_latin.syllabify`), строит
матрицу «слог → следующий слог» по топ-70 слогам и рисует так же, как
матрица рукописи: строки — блоками по главному переходу, столбцы — по частоте.

    ./run -m scripts.experiments.classes.matrix_foreign_fig --write
"""
import argparse
import pathlib

from scripts import REPO
from scripts.analysis.device.matrix_heatmap import corner_order, svg
from scripts.experiments.classes import matrix_latin as L
from scripts.lib.out import corpora

N = 9_992


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--keys", default="medlat", help="корпуса через запятую")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    for key in [k.strip() for k in args.keys.split(",") if k.strip()]:
        words = corpora.load(key, N)
        parts = [L.syllabify(w) for w in words]
        m, cov, units = L.matrix(parts, 70)
        rows, cols, labels, _k = corner_order(m)
        print(f"{key}: слогов в матрице {len(units)}, покрытие {cov:.0%}, заполнено {(m > 0).mean():.1%}")
        if args.write:
            fig = pathlib.Path(REPO) / "results" / "figures" / f"syllable_matrix_{key}.svg"
            svg(units, m, rows, cols, labels, fig)
            print("схема:", fig.relative_to(REPO))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
