"""Коридоры для диалектов A и B той же процедурой, что CORE_BAND.

CORE_BAND — «группы не дальше 2,5 MAD от медианы»: части рукописи, выпавшие
дальше, не задают границу. Здесь та же процедура, но группы внутри одного
слоя (A или B), поэтому получается коридор, против которого диалектный
генератор проверять осмысленно.

Запуск:
    ./run -m scripts.mechanisms.generators.dialect_bands
"""

import statistics as st

from scripts.lib.core import metrics as M
from scripts.lib.core.canon import CORE_BAND
from scripts.lib.out import corpus

HANDS = ("A", "B", "A+B")
KEYS = ("hapax", "length", "h2", "succ", "top10", "within", "boundary")


def load_lines() -> list[dict]:
    """Строки абзацев с глифами и рукой."""
    import json
    import re

    from scripts.lib.core.target import to_glyphs
    from scripts.lib.text import ivtff
    from scripts.lib.text.regexes import PUNCT

    out = []
    with open(corpus.path(corpus.EVA_LINES), encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            if d.get("line_type") != "paragraph":
                continue
            raw = " ".join(ivtff.tokens(d.get("text_raw") or ""))
            toks = [to_glyphs(w.strip().lower()) for w in re.split(PUNCT, raw)]
            toks = [w for w in toks if w]
            if toks:
                out.append(
                    {
                        "hand": str(d.get("hand") or "?"),
                        "currier": str(d.get("currier_language") or "?"),
                        "section": d.get("section") or "?",
                        "toks": toks,
                    }
                )
    return out


def corridor(groups: dict[str, list[str]], min_tokens: int = 500) -> dict:
    """Коридор: медиана групп ± 2,5 MAD; границы — по удержанным группам."""
    vals = {}
    for name, toks in groups.items():
        if len(toks) < min_tokens:
            continue
        m = M.metrics(toks)
        if any(m[k] != m[k] for k in KEYS):  # NaN
            continue
        vals[name] = m
    if len(vals) < 3:
        return {}
    out = {}
    for k in KEYS:
        xs = [m[k] for m in vals.values()]
        med = st.median(xs)
        mad = st.median([abs(x - med) for x in xs])
        if mad == 0:
            keep = xs
        else:
            keep = [x for x in xs if abs(x - med) <= 2.5 * mad]
        out[k] = {
            "median": med,
            "mad": mad,
            "lo": min(keep),
            "hi": max(keep),
            "n": len(keep),
        }
    return out


def main(argv=None) -> int:
    lines = load_lines()
    print("| слой | мерка | медиана | коридор | в полосе ядра |")
    print("|---|---|---|---|---|")
    for hand in HANDS:
        if hand == "A+B":
            part = lines
        else:
            part = [line for line in lines if line["currier"] == hand]
        by_section: dict[str, list[str]] = {}
        for line in part:
            by_section.setdefault(line["section"], []).extend(line["toks"])
        band = corridor(by_section)
        for k in KEYS:
            if k not in band:
                continue
            b = band[k]
            core = CORE_BAND[k]
            inside = "да" if core[0] <= b["median"] <= core[1] else "нет"
            print(
                f"| {hand} | {k} | {b['median']:.3f} | {b['lo']:.3f}–{b['hi']:.3f} | {inside} |"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
