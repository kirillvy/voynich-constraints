"""Тела стемов: стем без первого и последнего слога.

Если схема «префикс + корень + окончание» верна, то «тело» — кандидат в
корень. Здесь — все такие тела с частотой, числом стемов, наборами префиксов
и окончаний и примерами стемов.

    ./run -m scripts.experiments.classes.body_export

Пишет `results/device/allomorph/bodies.tsv`.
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
    for w in corpus.manuscript():
        p = parts(w, units)
        if p and len(p) >= 2:
            stems["".join(p[:-1])] += 1
    body: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    pre: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    end: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for st, n in stems.items():
        p = parts(st, units)
        if not p or len(p) < 3:
            continue
        b = "".join(p[1:-1])
        if not b:
            continue
        body[b][st] += n
        pre[b][p[0]] += n
        end[b][p[-1]] += n
    rows = ["body\ttokens\tstems\tprefixes\tendings\texamples"]
    for b, cnt in sorted(body.items(), key=lambda kv: -sum(kv[1].values())):
        tok = sum(cnt.values())
        pres = ",".join(f"{k}:{v}" for k, v in pre[b].most_common(5))
        ends = ",".join(f"{k}:{v}" for k, v in end[b].most_common(5))
        ex = ",".join(f"{k}×{v}" for k, v in cnt.most_common(5))
        rows.append(f"{b}\t{tok}\t{len(cnt)}\t{pres}\t{ends}\t{ex}")
    path = pathlib.Path(REPO).joinpath("results", "device", "allomorph", "bodies.tsv")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"тел {len(body)} → {path.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
