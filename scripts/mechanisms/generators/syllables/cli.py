"""Командная строка генератора: `./run -m scripts.mechanisms.generators.syllables`."""
from __future__ import annotations

import argparse

from scripts.lib.core import target as T
from scripts.lib.core.canon import FOR_CALIBRATION, HELD_OUT

from .config import CONTROLS, MODELS, WEIGHTS, Config
from .model import generate
from .report import glyph_profile, glyph_profile_texts, sample_text, stats

DESCRIPTION = "Генератор на слогах: слово = цепочка слогов, k/t — вставной буфер."


def _length(text):
    parts = text.split(",")
    if len(parts) != 2:
        raise argparse.ArgumentTypeError("нужно «lo,hi», например 2,4")
    try:
        lo, hi = int(parts[0]), int(parts[1])
    except ValueError:
        raise argparse.ArgumentTypeError("нужно «lo,hi», например 2,4") from None
    if not (1 <= lo <= hi):
        raise argparse.ArgumentTypeError("нужно 1 <= lo <= hi")
    return lo, hi


def main(argv=None):
    p = argparse.ArgumentParser(description=DESCRIPTION)
    p.add_argument("--model", choices=MODELS, default="decompositions")
    p.add_argument("--order", type=int, choices=(0, 1), default=1)
    p.add_argument("--length", type=_length, default=(2, 4),
                   help="диапазон слогов, например 2,4")
    p.add_argument("--buffer", type=float, default=0.75)
    p.add_argument("--kt", type=float, default=0.65)
    p.add_argument("--control", choices=CONTROLS, default="none")
    p.add_argument("--weights", choices=WEIGHTS, default="tokens")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--count", type=int, default=30_000)
    p.add_argument("--lines", type=int, default=8)
    p.add_argument("--per-line", type=int, default=10)
    p.add_argument("--no-profile", action="store_true")
    p.add_argument("--show-tests", action="store_true",
                   help="показать тестовые меры (только для записи результата)")
    p.add_argument("--paragraphs", type=int, default=0,
                   help="собрать N абзацев по реальной раскладке (две популяции)")
    a = p.parse_args(argv)
    cfg = Config(model=a.model, order=a.order, length=a.length, buffer=a.buffer,
                 kt=a.kt, control=a.control, weights=a.weights, seed=a.seed,
                 count=a.count)
    if a.paragraphs:
        from .paragraphs import generate_paragraphs
        from .paragraphs import text as ptext
        paras = generate_paragraphs(cfg, a.paragraphs)
        print(cfg)
        print(ptext(paras))
        flat = [w for p in paras for ln in p for w in ln]
        m = glyph_profile_texts(flat)
        print(f"\nабзацев {len(paras)}  строк {sum(map(len, paras))}  слов {len(flat)}")
        print(f"  длина строки {sum(len(ln) for p in paras for ln in p) / max(1, sum(map(len, paras))):.2f}")
        print(f"  типы {m['types']}  гапакс {m['hapax']:.1f}%  длина {m['length']:.2f}  "
              f"h2 {m['h2']:.2f}  продолж {m['succ']:.1f}  топ-10 {m['top10']:.1f}%  "
              f"внутри {m['within']:.2f}  стык {m['boundary']:.3f}")
        if not a.no_profile:
            from scripts.lib.core.target import report as trep
            print(trep(m, unit="glyph", core=True))
        return 0
    words = generate(cfg)
    print(cfg)
    print(sample_text(words, a.lines, a.per_line))
    s = stats(words)
    print(f"\nслов {s['words']}  уникальных {s['types']}  длина {s['length']:.2f}  "
          f"слогов {s['syllables']:.2f}  с буфером {s['buffered']:.1%}")
    print("топ слогов: " + ", ".join(f"{u} {n}" for u, n in s["top"]))
    if a.no_profile:
        return 0
    keys = None if a.show_tests else set(FOR_CALIBRATION)
    print("\nпрофиль на глифах (сравнение, не приёмка; см. ADR-0018):")
    for row in T.report(glyph_profile(words), unit="glyph", core=True):
        if keys is not None and row["key"] not in keys:
            continue
        mark = "✓" if row.get("ok") else "✗"
        print(f"  {row['key']:<10} {row['value']:>8.3f}  цель {row['target']:>7.3f}  "
              f"откл {row['dev']:+.1%}  {mark}")
    if a.show_tests:
        print("  (тестовые меры: " + ", ".join(HELD_OUT) + ")")
    return 0
