#!/usr/bin/env python3
"""Сравнение рукописи с корпусами при равном объёме (30 000 токенов).

Единственная точка, где строится таблица сравнения: загрузка через lib/corpus.py,
нормализация и метрики через lib/metrics.py. Раньше такие таблицы собирались
вручную и расходились по типам на 29%.

Запуск: python3 scripts/analysis/numbers/compare.py [N]
"""
import os, sys
import corpus
from repo import SCRIPTS as _SCRIPTS
_SCRIPTS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(_SCRIPTS, "lib"))
import metrics as C, corpus

import corpora  # единый реестр: какие корпуса и в каком порядке
import tables  # единое оформление таблиц
import record as rec  # типизированная запись

def run(n=30000):
    """Запись «рукопись и корпуса при равном объёме»."""
    m_ms = C.metrics(corpus.sample(corpus.manuscript(), n))
    base = m_ms["within"]
    out = [dict({"корпус": "Рукопись Войнича", "токенов": n,
                 "внутри/рук.": 1.0}, **m_ms)]
    for name, m, ntok in corpora.table(n=n):
        out.append(dict({"корпус": name, "токенов": ntok,
                         "внутри/рук.": round(m["within"] / base, 2)}, **m))
    return rec.make(
        "compare_corpora",
        columns=[("корпус", "корпус", "%s"), ("токенов", "токенов", "%d")]
        + rec.METRIC_COLUMNS + [("внутри/рук.", "внутри/рук.", "%.2f")],
        rows=out,
        params={"объём": n, "линейка": "EVA"},
        notes=["все корпуса обрезаны до одного объёма; стык на таком объёме шумит"],
        source="scripts/analysis/numbers/compare.py")


if __name__ == "__main__":
    r = run(int(sys.argv[1]) if len(sys.argv) > 1 else 30000)
    rec.save(r); rec.write_md(r)
    print(rec.render(r, md=False))
