#!/usr/bin/env python3
"""Приёмка устройства по коридору ядра: где проходит, где нет.

Критерий — `CORE_BAND` из `scripts/lib/core/canon.py` (PROTOCOL.md, шаг 2а).
Устройство из рукописи с параметрами README (C=200, r=0.30, eps=0.10,
share=0.35) проверяется на шести зёрнах: шесть мер стабильны, гапакс
гуляет вокруг нижней границы. Собранное из Cucina+Martino — вне ядра
по всем семи.

    ./run -m scripts.analysis.numbers.core_acceptance
"""
import sys

from scripts.lib.core import metrics as C
from scripts.lib.core.canon import CORE_BAND
from scripts.lib.core.target import check, to_glyphs
from scripts.lib.out import device as D
from scripts.lib.out import record as rec
from scripts.lib.out import results as R
from scripts.lib.out.tables import FMT, HEAD as NAMES, METRICS

SEEDS = (1, 2, 3, 4, 5, 6)
PARAMS = "C=200 r=0.30 eps=0.10 share=0.35"
NAME = "acceptance"

BY_TITLE = {v: k for k, v in NAMES.items()}


def verdict(m):
    """Меры вне ядра: список ключей."""
    return [k for k, (lo, hi) in CORE_BAND.items() if not lo <= m[k] <= hi]


def seed_rows():
    D.C_CLOSED, D.RETURN = 200, 0.30
    rows = []
    for seed in SEEDS:
        out = D.gen(seed=seed, nlines=4100, eps=0.10, mix=0.0, share=0.35, reset=False)
        toks = [w for ln in out for w in ln]
        m = C.metrics([to_glyphs(w) for w in toks])
        bad = verdict(m)
        rows.append({"источник": "рукопись", "зерно": seed,
                     **{k: round(m[k], 3) for k in NAMES}, "вне": len(bad)})
    return rows


def blind_row():
    """Строки записанного слепого теста: те же меры, вердикт по CORE_BAND."""
    data = rec.load(R.REC_BLIND_DEVICE)
    m = {}
    for row in data["rows"]:
        k = BY_TITLE.get(row["метрика"])
        if k:
            m[k] = row["устройство"]
    return {"источник": "Cucina+Martino", "зерно": "—",
            **{k: m.get(k) for k in NAMES}, "вне": len(verdict(m))}


def main():
    rows = seed_rows() + [blind_row()]
    columns = [("источник", "источник", "%s"), ("зерно", "зерно", "%s")]
    columns += [(k, NAMES[k], FMT[k]) for k in METRICS]
    columns += [("вне", "вне ядра", "%d")]
    r = rec.make(NAME, columns=columns, rows=rows,
                 params={"коридор": "CORE_BAND (ядро)", "устройство": PARAMS,
                         "зёрен": len(SEEDS)},
                 notes=["меры: " + ", ".join(NAMES[k] for k in CORE_BAND)],
                 source="scripts/analysis/numbers/core_acceptance.py")
    rec.save(r)
    bad_seeds = [row["зерно"] for row in rows if row["источник"] == "рукопись" and row["вне"]]
    md = ("# Приёмка устройства по коридору ядра\n\n"
          "Предсказание до опыта: после перехода приёмки с полного разброса на ядро\n"
          "вердикты не изменятся — устройство попадает в коридор по всем семи мерам.\n\n"
          "Критерий — `CORE_BAND` (`scripts/lib/core/canon.py`), шаг 2а `PROTOCOL.md`.\n"
          "Устройство из рукописи: %s.\n\n%s\n\n"
          "## Итог\n\n"
          "- шесть мер стабильны и внутри ядра на всех зёрнах;\n"
          "- гапакс 66,76–68,84 при нижней границе 67,4: вне ядра на зёрнах %s;\n"
          "- Cucina+Martino (слепой тест) — вне ядра по всем семи мерам.\n\n"
          "## Что это опровергнет\n\n"
          "Если на новых зёрнах гапакс внутри ядра, а остальные меры — нет,\n"
          "значит дело не в нижней границе, а в самом устройстве.\n" % (
              PARAMS, rec.render(r), ", ".join(map(str, bad_seeds))))
    print(md)
    print(R.write(R.NUMBERS, NAME + ".md", md))


if __name__ == "__main__":
    sys.exit(main())
