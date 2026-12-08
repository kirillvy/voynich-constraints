"""Раскладка абзацев: две популяции (широкие с грамматикой, узкие списки).

Генератор слов не знает про строки. Этот модуль берёт реальную раскладку
(ширина абзаца, число строк, шум длины, правило последней строки) из двух
популяций и режет готовый поток слов на абзацы.
"""
from __future__ import annotations

import collections
import json
import random
import statistics as st

from scripts.lib.out import corpus
from scripts.lib.text import ivtff

NARROW_MAX = 6
WIDE_MIN = 8


def paragraphs() -> list[list[list[str]]]:
    """Реальные абзацы: списки строк, каждая строка — слова."""
    pages: dict[str, list[dict]] = collections.defaultdict(list)
    for line in open(corpus.path(corpus.EVA_LINES), encoding="utf-8"):
        row = json.loads(line)
        if row.get("line_type") == "paragraph":
            pages[row["page_id"]].append(row)
    out: list[list[list[str]]] = []
    for rows in pages.values():
        cur: list[list[str]] = []
        for row in rows:
            raw = row.get("text_raw") or ""
            if "<%" in raw and cur:
                out.append(cur)
                cur = []
            toks = ivtff.tokens(raw)
            if toks:
                cur.append(toks)
            if "<$>" in raw and cur:
                out.append(cur)
                cur = []
        if cur:
            out.append(cur)
    return [p for p in out if len(p) >= 2]


def _kind(width: int) -> str:
    return "узкий" if width <= NARROW_MAX else "широкий" if width >= WIDE_MIN else "средний"


def _pools(paras: list[list[list[str]]]) -> dict[str, dict]:
    pools: dict[str, dict] = {}
    for p in paras:
        width = round(st.mean(len(x) for x in p))
        k = _kind(width)
        if k == "средний":
            continue
        d = pools.setdefault(k, {"w": [], "n": [], "off": [], "ratio": []})
        d["w"].append(width)
        d["n"].append(len(p))
        d["off"].extend(len(x) - width for x in p[:-1])
        d["ratio"].append(len(p[-1]) / max(1, width))
    return pools


def layout(n: int, seed: int = 1) -> list[list[int]]:
    """`n` абзацев: длины строк, по реальным распределениям двух популяций."""
    rng = random.Random(seed)
    paras = paragraphs()
    pools = _pools(paras)
    total = sum(len(v["n"]) for v in pools.values())
    share = {k: len(v["n"]) / total for k, v in pools.items()}
    out: list[list[int]] = []
    for _ in range(n):
        k = "узкий" if rng.random() < share["узкий"] else "широкий"
        d = pools[k]
        w = rng.choice(d["w"])
        m = rng.choice(d["n"])
        lens = [max(1, w + rng.choice(d["off"])) for _ in range(m)]
        lens[-1] = max(1, round(w * rng.choice(d["ratio"])))
        out.append(lens)
    return out


def generate_paragraphs(cfg, n: int | None = None, seed: int | None = None):
    """Абзацы из слов генератора: `(cfg, n, seed) -> list[list[str]]`."""
    from dataclasses import replace

    from .model import generate

    seed = cfg.seed if seed is None else seed
    widths = layout(n or 200, seed)
    total = sum(map(sum, widths))
    words = generate(replace(cfg, count=total, seed=seed))
    it = iter(w.text for w in words)
    return [[[next(it) for _ in range(n)] for n in para] for para in widths]


def text(paras: list[list[str]]) -> str:
    """Абзацы как текст: строки, пустая строка между абзацами."""
    return "\n\n".join("\n".join(" ".join(line) for line in p) for p in paras)
