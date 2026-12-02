#!/usr/bin/env python3
# --- path bootstrap ---
import os as _os, sys as _sys
_SCRIPTS = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
_sys.path.insert(0, _os.path.join(_SCRIPTS, "lib"))
import corpus
"""Разметка «подпись → объект» для страниц с банками (фармацевтический раздел).

Правило: подписи идут блоками; первый блок страницы — верхний ряд, каждый
блок = один ряд объектов. В каждом ряду первая подпись — банка (красный
сосуд слева), остальные — растения/корни справа от неё.

Проверено глазами на f99r (4 ряда: 14/9/9/2 подписи) и f100r (2 ряда: 11/6).
Остальные страницы размечены по тому же правилу и помечены confidence=rule.

Выход: data/annotations/labels.tsv
"""
import json, re, collections

PHARMA = ["f88r", "f88v", "f89r1", "f89r2", "f89v1", "f89v2",
          "f99r", "f99v", "f100r", "f100v", "f101r", "f101v",
          "f102r1", "f102r2", "f102v1", "f102v2"]
VISUAL = {"f99r": [14, 9, 9, 2], "f100r": [11, 6]}

def main():
    recs = collections.defaultdict(list)
    for line in open(corpus.path("eva_lines.jsonl"), encoding="utf-8"):
        r = json.loads(line)
        if r["page_id"] in PHARMA:
            t = re.sub(r"<[^>]*>", " ", r.get("text_clean") or "").strip()
            recs[r["page_id"]].append((r["line_index"], r["line_type"], t))

    out = ["page\trow\torder\tline_id\tlabel\tkind\tconf"]
    blocks = {}
    for page in PHARMA:
        rows = sorted(recs.get(page, []))
        # блоки подряд идущих подписей
        groups, cur = [], []
        for idx, typ, txt in rows:
            if typ == "label":
                cur.append((idx, txt))
            elif cur:
                groups.append(cur); cur = []
        if cur: groups.append(cur)
        blocks[page] = groups
        if page in VISUAL:
            assert [len(g) for g in groups] == VISUAL[page], (page, [len(g) for g in groups])
            conf = "visual"
        else:
            conf = "rule"
        for gi, g in enumerate(groups, 1):
            for oi, (idx, txt) in enumerate(g):
                kind = "jar" if oi == 0 else "object"
                clean = re.sub(r"\s+", "", txt).replace(".", "/").replace(",", "/")
                out.append(f"{page}\t{gi}\t{oi+1}\t{page}:{idx}\t{clean}\t{kind}\t{conf}")
    open(corpus.path("labels.tsv"), "w", encoding="utf-8").write("\n".join(out) + "\n")

    # сводка
    jar = [l.split("\t")[4] for l in out[1:] if l.split("\t")[5] == "jar"]
    obj = [l.split("\t")[4] for l in out[1:] if l.split("\t")[5] == "object"]
    print(f"страниц {len(PHARMA)}, подписей {len(jar)+len(obj)}: банок {len(jar)}, объектов {len(obj)}")
    print("рядов по страницам:", {p: len(g) for p, g in blocks.items() if g})
    print("примеры банок:", jar[:12])
    print("примеры объектов:", obj[:12])

if __name__ == "__main__":
    main()
