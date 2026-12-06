"""Подписи объектов и банок: повторяются ли они в тексте страницы.

Прежнее утверждение «подписи не отражаются в тексте» опиралось на зачины
травника (4 из 223) и на подписи банок. Корешки внутри банок (kind=object)
отдельно не проверялись. Здесь проверка по всем реальным подписям из
`data/images/labels.tsv` (фармацевтические страницы f88–f99):

  * kind=object — корешки внутри банок (192 подписи);
  * kind=jar    — сами банки (42 подписи).

Для каждой подписи — встречается ли слово в абзацах той же страницы.

Запуск: ./run -m scripts.experiments.cribs.herbal.object_labels --write
"""
from __future__ import annotations

import collections
import csv
import json
import sys

from scripts.analysis.text.labels import herbal_volume as hv
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

PREDICTION = """Если корешки — уже готовый криб, их подписи должны встречаться
в тексте своей страницы заметно чаще, чем подписи банок, и заметно чаще 1,8%
(как у реальной подписи-заголовка). Иначе криба по подписям нет и для корешков."""


def _rows(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def main(argv: list[str] | None = None):
    argv = sys.argv[1:] if argv is None else argv
    recs = list(C.manuscript_records())
    para: dict[str, list[str]] = collections.defaultdict(list)
    for r in recs:
        if r["line_type"] == "paragraph":
            para[r["page_id"]].extend(r["tokens"])

    lab = _rows("data/images/labels.tsv")
    by_kind = collections.defaultdict(list)
    for r in lab:
        by_kind[r["kind"]].append(r)

    def check(rows):
        hits, pairs = 0, []
        for r in rows:
            w, p = r["label"].strip(), r["page"].strip()
            if not w:
                continue
            if w in para.get(p, []):
                hits += 1
                pairs.append((p, w))
        return hits, len(rows), pairs

    out = {}
    for kind, rows in sorted(by_kind.items()):
        out[kind] = check(rows)
        h, n, pairs = out[kind]
        print(f"{kind}: {h}/{n} = {h / max(1, n):.3f}  {pairs[:6]}")

    # для сравнения — зачины травника (текущая разметка)
    heads, hh = [], []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        raw = r.get("text_clean") or ""
        t = hv.clean(raw)
        ws = t.split() if isinstance(t, str) else list(t)
        if r.get("section") == "herbal" and r.get("locus_type") == "@P0" and ws:
            heads.append((r["page_id"], ws[0]))
    para_all: dict[str, list[str]] = collections.defaultdict(list)
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        t = hv.clean(r.get("text_clean") or "")
        ws = t.split() if isinstance(t, str) else list(t)
        if r.get("section") == "herbal" and r.get("line_type") == "paragraph" \
                and r.get("locus_type") != "@P0":
            para_all[r["page_id"]].extend(ws)
    for p, w in heads:
        if w in para_all.get(p, []):
            hh.append((p, w))
    print(f"herbal @P0: {len(hh)}/{len(heads)}")

    if "--write" in argv:
        o, j = out.get("object", (0, 0, [])), out.get("jar", (0, 0, []))
        pairs = "\n".join(f"| {p} | `{w}` |" for p, w in o[2])
        R.write("mechanisms", "cribs/object_labels.md", f"""# Подписи корешков и банок: есть ли повтор в тексте

**Статус:** наблюдение. **ADR:** 0009, 0026.
**Команда:** `./run -m scripts.experiments.cribs.herbal.object_labels --write`.
**Скрипт:** `scripts/experiments/cribs/herbal/object_labels.py`.
**Данные:** `data/images/labels.tsv` (234 подписи, страницы f88–f99), `data/eva_lines.jsonl`.

## Вопрос

Прежнее «подписи не отражаются в тексте» опиралось на зачины травника и
банки. Корешки внутри банок (`kind=object`) отдельно не проверялись.

## Предсказание (до прогона)

{PREDICTION}

## Числа

| подписи | встречается в абзацах страницы |
|---|---:|
| корешки (`object`, {o[1]}) | **{o[0]} ({o[0]/max(1,o[1]):.1%})** |
| банки (`jar`, {j[1]}) | {j[0]} ({j[0]/max(1,j[1]):.0%}) |
| зачины травника (`@P0`, {len(heads)}) | {len(hh)} ({len(hh)/max(1,len(heads)):.1%}) |

Слова-подписи корешков, встретившиеся в абзацах своей страницы:

| страница | подпись |
|---|---|
{pairs}

## Вывод

Корешки и правда лучше банок (0% у банок), но 6,8% — это не 85% у латинского
травника, где имя растения повторяется в описании. Криба по подписям нет,
но {o[0]} пар «подпись ↔ текст» — единственный реальный кандидат на ручную
проверку; скорее всего это общие слова (okol, sheol), а не названия.
""")
        print("запись: results/mechanisms/cribs/object_labels.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
