"""Адаптер площадки: тот же Python, что в репозитории.

В браузере (Pyodide) вызываются `run`, `encode_text`, `decode_text`, `presets`.
Никаких формул здесь нет: метрики — `scripts.lib.core.metrics`, канон —
`canon.GLYPH`, коридор — `canon.CORE_BAND`, кодировщик — `encoder.py`.
"""
from __future__ import annotations

import json

from scripts.lib.core import canon as C
from scripts.mechanisms.generators import syllables as S

PRESETS = [
    {
        "id": "baseline",
        "name_ru": "По умолчанию: 237 ручных чтений",
        "name_en": "Default: 237 manual readings",
        "note_ru": "честный старт: одно ядро из семи",
        "note_en": "honest start: one core number out of seven",
        "config": {"model": "decompositions", "count": 30000, "seed": 1},
    },
    {
        "id": "close",
        "name_ru": "Ближе к ядру: 6 из 7",
        "name_en": "Closest to the core: 6 of 7",
        "note_ru": "learned, 1 000 слов: все мерки, кроме стыка",
        "note_en": "learned, 1,000 words: all numbers but the boundary",
        "config": {"model": "learned", "count": 1000, "seed": 1, "buffer": 0.75},
    },
    {
        "id": "volume",
        "name_ru": "То же на 30 000 слов: 4 из 7",
        "name_en": "Same code at 30,000 words: 4 of 7",
        "note_ru": "показывает, что при полном объёме гапакс и продолжения проседают",
        "note_en": "shows hapax and continuation drop at full volume",
        "config": {"model": "learned", "count": 30000, "seed": 1, "buffer": 0.75},
    },
]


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


def presets() -> str:
    """Пресеты «подогнать ближе к ядру» — с их записанными числами."""
    out = []
    for p in PRESETS:
        cfg = S.Config(**p["config"])
        m = S.glyph_profile(S.generate(cfg))
        hits = [k for k, (lo, hi) in C.CORE_BAND.items() if lo <= m[k] <= hi]
        out.append({**p, "hits": len(hits), "of": len(C.CORE_BAND),
                    "inside": hits})
    return json.dumps(out, ensure_ascii=False)


def encode_text(text: str = "", threshold: str = "0.5") -> str:
    """Текст → войничеподобный поток; рядом проверка обратимости.

    `threshold` — сколько вероятности отдаёт слово: 0.9 → ~0.15 бита на слово
    (поток длинный), 0.4 → ~1.3 бита (короткий).
    """
    from scripts.mechanisms.generators import encoder as E

    model = E.load()
    th = float(threshold)
    stream = E.encode(text, model, threshold=th)
    rendered = E.render(stream)
    back = E.decode(stream, model, threshold=th).decode("utf-8", "replace")
    words = len(rendered.split())
    return json.dumps({
        "stream": rendered,
        "raw": stream,
        "roundtrip": back == text,
        "chars": len(text),
        "words": words,
        "bits": len(stream),
        "bits_per_word": round(len(stream) / max(1, words), 2),
        "threshold": th,
    }, ensure_ascii=False)


def compact_encode(text: str = "") -> str:
    """Текст → слова компактного кодировщика (10 бит на слово)."""
    from scripts.mechanisms.generators import compact as K

    model = K.E.load()
    stream = K.encode(text, model)
    back = K.decode(stream, model).decode("utf-8", "replace")
    return json.dumps({
        "stream": stream,
        "raw": stream,
        "roundtrip": back == text,
        "chars": len(text),
        "normalized": W.normalize(text),
        "words": len(stream.split()),
        "bits": 10 * len(stream.split()),
        "bits_per_word": 10.0,
        "threshold": 0.0,
    }, ensure_ascii=False)


def two_encode(text: str) -> str:
    """Фраза → 1–3 слова рукописи (только a–z и пробел)."""
    from scripts.mechanisms.generators import twowords as W

    words = W.encode(text)
    return json.dumps({
        "stream": " ".join(words),
        "raw": " ".join(words),
        "chars": len(text),
        "normalized": W.normalize(text),
        "words": len(words),
        "normalized": W.normalize(text),
        "bits_per_word": round(len(text) * 5.0 / len(words), 1),
        "roundtrip": W.roundtrip(text),
        "threshold": 0.0,
    })


def two_decode(stream: str) -> str:
    """Слова → фраза."""
    from scripts.mechanisms.generators import twowords as W

    try:
        return json.dumps({"text": W.decode(stream.split())})
    except ValueError as exc:
        return json.dumps({"error": str(exc)})


def compact_decode(stream: str = "") -> str:
    """Поток компактного кодировщика обратно в текст."""
    from scripts.mechanisms.generators import compact as K

    try:
        text = K.decode(stream, K.E.load()).decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001
        return json.dumps({"text": "", "error": str(exc)}, ensure_ascii=False)
    return json.dumps({"text": text}, ensure_ascii=False)


def decode_text(stream: str = "", threshold: str = "0.5") -> str:
    """Поток, порождённый `encode_text`, обратно в текст."""
    from scripts.mechanisms.generators import encoder as E

    model = E.load()
    try:
        return json.dumps({"text": E.decode(stream, model, threshold=float(threshold)).decode("utf-8", "replace")},
                          ensure_ascii=False)
    except Exception as exc:  # noqa: BLE001 — в браузере нужен текст ошибки
        return json.dumps({"text": "", "error": str(exc)}, ensure_ascii=False)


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
