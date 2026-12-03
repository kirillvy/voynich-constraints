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

def main(n=30000):
    rows = [("**Рукопись Войнича**", C.metrics(corpus.sample(corpus.manuscript(), n)))]
    base = rows[0][1]["within"]
    rows += [(n, m) for n, m, _t in corpora.table(n=n)]
    tables.show(rows, extra_head=("внутри/рук.",),
                extras=[("%.2f×" % (m["within"] / base),) for _n, m in rows])

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 30000)
