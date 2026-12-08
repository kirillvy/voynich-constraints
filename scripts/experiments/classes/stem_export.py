"""Выгрузка стемов в TSV — для ручного разбора и для проверок.

Стем = слово без последнего слога (по разложению из `syllables.decompose`).
В таблице: частота, число окончаний, класс (последние две буквы), длина в
слогах, алломорфная база (`base` — стем, от которого образован вариант) и
`tail` (разница), а также распределение по разделам рукописи.

    ./run -m scripts.experiments.classes.stem_export

Пишет `results/device/allomorph/stems.tsv`.
"""
import collections
import pathlib

from scripts import REPO
from scripts.lib.out import corpus
from scripts.lib.text import syllables as S


def parts(w: str, units: list[str]) -> list[str] | None:
    p = S.decompose(w, units)
    return p if p and "".join(p) == w else None


def main() -> int:
    units = list(S.learned_units())
    stems = collections.Counter()
    ends = collections.defaultdict(collections.Counter)
    sections = collections.defaultdict(collections.Counter)
    for r in corpus.manuscript_records():
        if r["line_type"] != "paragraph":
            continue
        for w in r["tokens"]:
            p = parts(w, units)
            if not p or len(p) < 2:
                continue
            st = "".join(p[:-1])
            stems[st] += 1
            ends[st][p[-1]] += 1
            sections[st][r["section"]] += 1

    def base_of(st: str) -> tuple[str, str]:
        for cut in (2, 1):
            b = st[:-cut]
            if b and b in stems:
                return b, st[len(b):]
        return "", ""

    rows = ["stem\tfreq\tendings\tclass\tsyllables\tbase\ttail\tsections"]
    for st, n in stems.most_common():
        b, t = base_of(st)
        top = ",".join(f"{k}:{v}" for k, v in sections[st].most_common(3))
        syl = len(parts(st, units) or [])
        rows.append(f"{st}\t{n}\t{len(ends[st])}\t{st[-2:]}\t{syl}\t{b}\t{t}\t{top}")
    path = pathlib.Path(REPO).joinpath("results", "device", "allomorph", "stems.tsv")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"стемов {len(stems)} → {path.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
