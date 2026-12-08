"""Таблицы для JS-демо: всё, что нужно странице генератора.

Собирает из репозитория и пишет `web/demos/tables.json`:

- `units`, `inner`, `bound`, `first`, `last`, `lens`, `by_start` — слоговые
  таблицы (70 слогов, `data/device/syllables/`);
- `stems_by_unit` — стемы (слово без последнего слога) по первому слогу;
- `end_by_key` — окончания по последним двум буквам стема;
- `tails` — 15 хвостов из `results/device/allomorph_rule.md`.

Запуск:

    ./run -m scripts.tools.demo_tables
"""
import collections
import json
import pathlib

from scripts import REPO
from scripts.lib.core import canon
from scripts.lib.out import corpus
from scripts.lib.text import syllables as S
from scripts.mechanisms.generators import syllable_table as ST

TAILS = {"s": 42, "o": 37, "a": 34, "i": 30, "d": 29, "y": 25,
         "l": 19, "e": 16, "r": 16, "t": 12, "p": 12, "k": 12}


def main(argv=None) -> int:
    words = corpus.manuscript()
    tb = ST.Tables(words)
    units = list(S.learned_units())
    by_unit = collections.defaultdict(collections.Counter)
    end_by_key = collections.defaultdict(collections.Counter)
    for w in words:
        p = S.decompose(w, units)
        if not p or len(p) < 2:
            continue
        stem = "".join(p[:-1])
        by_unit[p[0]][stem] += 1
        end_by_key[stem[-2:]][p[-1]] += 1
    keys = ("hapax", "length", "h2", "succ", "top10", "within", "boundary")
    data = {
        "canon": {k: canon.GLYPH[k] for k in keys},
        "band": {k: list(canon.CORE_BAND[k]) for k in keys},
        "units": units,
        "inner": {f"{a}|{b}": n for (a, b), n in tb.inner.items()},
        "bound": {f"{a}|{b}": n for (a, b), n in tb.bound.items()},
        "first": dict(tb.first),
        "last": dict(tb.last),
        "lens": {str(k): v for k, v in tb.lens.items()},
        "by_start": {u: dict(v) for u, v in tb.by_start.items()},
        "stems_by_unit": {u: dict(c) for u, c in by_unit.items()},
        "end_by_key": {k: dict(c) for k, c in end_by_key.items()},
        "tails": TAILS,
    }
    path = pathlib.Path(REPO) / "web/demos/tables.json"
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(f"таблицы: {path} ({path.stat().st_size // 1024} КБ)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
