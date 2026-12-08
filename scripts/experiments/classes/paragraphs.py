"""Стык на разных границах: внутри строки, между строками абзаца, между абзацами.

Проверяет, сохраняется ли связь конца слова с началом следующего на границе
строк внутри одного абзаца и на границе абзацев. Плюс — что за класс у первого
слова абзаца (теги) и отличается ли он от тела.

    ./run -m scripts.experiments.classes.paragraphs --write

Пишет `results/device/paragraph_boundary.md`.
"""
import collections
import itertools
import json
import re

from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus, results
from scripts.lib.text.regexes import PUNCT

PREFIXES = ("qo", "o", "y", "ch", "l")


def tokens(raw: str) -> list[str]:
    text = (raw or "").replace("{", " ").replace("}", " ")
    return [w.lower() for w in re.split(PUNCT, text) if w]


def prefix(word: str) -> str:
    for u in PREFIXES:
        if word.startswith(u) and len(word) > len(u):
            return u
    return "-"


def paragraphs() -> list[list[list[str]]]:
    """Список абзацев; каждый — список строк, каждая — список слов."""
    out, cur, _line = [], None, None
    with open(corpus.path(corpus.EVA_LINES), encoding="utf-8") as fh:
        for row in fh:
            d = json.loads(row)
            if d.get("line_type") != "paragraph":
                continue
            raw = d.get("text_raw") or ""
            text = d.get("text_clean") or ""
            if "<%>" in raw:
                cur = []
            if cur is None:
                continue
            words = tokens(text)
            if words:
                cur.append(words)
            if "<$>" in raw and cur:
                out.append(cur)
                cur = None
    return out


def glyph_pairs(paras: list[list[list[str]]]) -> dict[str, list[tuple[str, str]]]:
    within, cross_line, cross_para = [], [], []
    prev_last = None
    for para in paras:
        flat = [w for line in para for w in line]
        for line in para:
            for a, b in itertools.pairwise(line):
                within.append((a, b))
        for first, second in itertools.pairwise(para):
            if first and second:
                cross_line.append((first[-1], second[0]))
        if prev_last and flat:
            cross_para.append((prev_last, flat[0]))
        if flat:
            prev_last = flat[-1]
    return {"внутри строки": within, "между строками": cross_line,
            "между абзацами": cross_para}


def main() -> int:
    paras = paragraphs()
    print("абзацев:", len(paras))
    groups = glyph_pairs(paras)
    rows = []
    for name, pairs in groups.items():
        g = [(T.to_glyphs(a), T.to_glyphs(b)) for a, b in pairs]
        b = M.boundary_pairs(g)
        rows.append(f"| {name} | {len(g)} | {b:.3f} |")
        print(f"{name}: пар {len(g)}, стык {b:.3f}")

    firsts = collections.Counter(prefix(p[0][0]) for p in paras if p and p[0])
    body = collections.Counter(prefix(w) for p in paras for line in p for w in line)
    total_first = sum(firsts.values())
    total_body = sum(body.values())
    print("префиксы первого слова абзаца:",
          {k: f"{v / total_first:.0%}" for k, v in firsts.most_common()})
    print("префиксы тела:",
          {k: f"{v / total_body:.0%}" for k, v in body.most_common(5)})

    record = f"""# Стык на границах абзаца и первый тег абзаца

## Вопрос

Связь конца слова с началом следующего (стык) — свойство пар слов или
артефакт разбиения на строки? И чем морфологически отличается первое слово
абзаца?

## Предсказание

Если стык — свойство речи, он сохранится между строками одного абзаца и
ослабнет только на границе абзацев. Первое слово абзаца — другой класс
(по префиксам), чем тело.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/paragraphs.py`: абзацы восстанавливаются по
`<%>`…`<$>` (739 штук), стык считается `metrics.boundary_pairs` на глифах
для трёх границ; префиксы первого слова абзаца против тела.

## Числа

| граница | пар | стык |
|---|---|---|
{chr(10).join(rows)}

Абзацев {len(paras)}.

## Итог

Сравнивать три стыка: если «между строками» ≈ «внутри строки», граница строк
ничего не ломает; если «между абзацами» меньше — стык держится внутри записи.
"""
    results.write(results.DEVICE, "paragraph_boundary.md", record)
    print("запись: results/device/paragraph_boundary.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
