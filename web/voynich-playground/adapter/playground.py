"""Адаптер площадки: тот же Python, что в репозитории.

В браузере (Pyodide) вызывается `run(json_config)` и возвращает ready JSON.
Никаких формул здесь нет: метрики — `scripts.lib.core.metrics`, канон —
`canon.GLYPH`, коридор — `canon.CORE_BAND`.
"""
from __future__ import annotations

import json

from scripts.lib.core import canon as C
from scripts.mechanisms.generators import syllables as S


def run(text: str = "{}") -> str:
    """config JSON → {sample, metrics, target, band, delta, meta}."""
    raw = json.loads(text or "{}")
    raw.setdefault("count", 5000)
    cfg = S.Config(**raw)
    words = S.generate(cfg)
    m = S.glyph_profile(words)
    target = C.GLYPH
    rows = {}
    for k, (lo, hi) in C.CORE_BAND.items():
        rows[k] = {
            "value": round(float(m[k]), 3),
            "target": round(float(target[k]), 3),
            "delta": round(float(m[k]) / target[k] - 1.0, 4) if target[k] else 0.0,
            "low": round(float(lo), 3),
            "high": round(float(hi), 3),
            "inside": bool(lo <= m[k] <= hi),
        }
    st = S.stats(words)
    return json.dumps({
        "sample": S.sample_text(words, lines=12, per_line=10),
        "metrics": rows,
        "meta": st,
        "count": len(words),
        "seed": cfg.seed,
        "model": cfg.model,
    }, ensure_ascii=False)


def devices() -> str:
    """Список устройств площадки: id, имя, заметка, параметры."""
    return json.dumps([
        {
            "id": "syllables",
            "name": "Генератор на слогах",
            "note": "4 модели, 4 контроля; k/t — вставной буфер (ADR-0018)",
            "params": ["model", "order", "length", "buffer", "kt", "control", "weights", "seed"],
        },
    ], ensure_ascii=False)
