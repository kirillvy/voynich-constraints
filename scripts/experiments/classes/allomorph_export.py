"""Выгрузка таблиц алломорфов в TSV — посмотреть глазами.

Что считает:

- `tails.tsv` — односложные хвосты: сколько стемов имеют надстройку в конце;
- `variants.tsv` — пары «базовый стем → вариант» (всё, не только топ);
- `class_x_tail.tsv` — класс стема (последние две буквы базы) × хвост;
- `tails2.tsv`/`variants2.tsv` — то же для надстроек в две буквы;
- `endings_by_class.tsv` — класс стема × окончание (последний слог слова).

Стем — слово без последнего слога; вариант — стем, который получается из
другого стема надстройкой в конце (1–2 буквы).

Запуск:

    ./run -m scripts.experiments.classes.allomorph_export
"""
import collections
import pathlib

from scripts.lib.out import corpus
from scripts.lib.text import syllables as S

OUT = pathlib.Path("results/device/allomorph")


def decompose(w, units):
    us = sorted(units, key=lambda u: (-len(u), u))
    s, parts = w, []
    while s:
        hit = next((u for u in us if s.startswith(u)), None)
        if not hit:
            return None
        parts.append(hit)
        s = s[len(hit):]
    return parts


def main(argv=None) -> int:
    words = corpus.manuscript()
    units = list(S.learned_units())
    stems = collections.Counter()
    endings = collections.defaultdict(collections.Counter)
    for w in words:
        parts = decompose(w, units)
        if not parts or len(parts) < 2:
            continue
        stem = "".join(parts[:-1])
        stems[stem] += 1
        endings[stem][parts[-1]] += 1

    def pairs_of(cut):
        out = []
        for stem, n in stems.items():
            base = stem[:-cut]
            if base and base in stems:
                out.append((base, stem, stem[-cut:], n))
        out.sort(key=lambda p: (-p[3], p[0]))
        return out

    pairs2 = pairs_of(2)
    pairs = pairs_of(1)
    tails = collections.Counter()
    for base, stem, tail, n in pairs:
        tails[tail] += 1

    out = OUT
    out.mkdir(parents=True, exist_ok=True)
    (out / "tails.tsv").write_text("хвост\tстемов\tдоля\n" + "".join(
        f"{t}\t{c}\t{c / sum(tails.values()):.3f}\n" for t, c in tails.most_common()))

    (out / "variants.tsv").write_text("база\tвариант\tхвост\tслов\n" + "".join(
        f"{b}\t{v}\t{t}\t{n}\n" for b, v, t, n in pairs))
    tails2 = collections.Counter(t for _b, _v, t, _n in pairs2)
    (out / "tails2.tsv").write_text("хвост\tстемов\n" + "".join(
        f"{t}\t{c}\n" for t, c in tails2.most_common()))
    (out / "variants2.tsv").write_text("база\tвариант\tхвост\tслов\n" + "".join(
        f"{b}\t{v}\t{t}\t{n}\n" for b, v, t, n in pairs2))

    by_class = collections.Counter()
    for base, stem, tail, n in pairs:
        by_class[(base[-2:], tail)] += n
    (out / "class_x_tail.tsv").write_text("класс\tхвост\tслов\n" + "".join(
        f"{c}\t{t}\t{n}\n" for (c, t), n in sorted(by_class.items(), key=lambda x: -x[1])))

    order = [t for t, _c in tails.most_common()]
    by_class_all = collections.Counter()
    for base, stem, tail, n in pairs:
        by_class_all[base[-2:]] += n
    top = [c for c, _n in by_class_all.most_common(40)]
    wide = ["класс"] + order + ["всего"]
    rows = [wide]
    for c in top:
        vals = [str(by_class[(c, t)]) if by_class[(c, t)] else "" for t in order]
        rows.append([c] + vals + [str(by_class_all[c])])
    (out / "class_x_tail_wide.tsv").write_text("\n".join("\t".join(r) for r in rows) + "\n")

    class_end = collections.Counter()
    for stem, ends in endings.items():
        for end, n in ends.items():
            class_end[(stem[-2:], end)] += n
    (out / "endings_by_class.tsv").write_text("класс\tокончание\tслов\n" + "".join(
        f"{c}\t{e}\t{n}\n" for (c, e), n in sorted(class_end.items(), key=lambda x: -x[1])))

    print(f"стемов {len(stems)}; пары 1 буква: {len(pairs)} ({len(tails)} хвостов); 2 буквы: {len(pairs2)}")
    print("хвосты 1 буква:", ", ".join(f"{t} {c}" for t, c in tails.most_common()))
    print("хвосты 2 буквы (топ):", ", ".join(f"{t} {c}" for t, c in tails2.most_common(8)))
    print("файлы:", ", ".join(sorted(p.name for p in out.iterdir())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
