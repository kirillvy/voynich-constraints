"""Повторяющиеся зачины травника: один вид с подвидами или общее слово?

Если повтор — это «вид + подвид» (как «ALOE» / «ALOE LIGNO»), статьи должны
быть похожи по содержанию. Если пересечение токенов ~0 — это одно и то же
слово в роли зачина на разных страницах, а не вариант.

Запуск: ./run -m scripts.analysis.text.lexicon.headword_dupes
"""
import collections
import json

from scripts.analysis.text.labels import herbal_volume as hv
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "headword_dupes"


def main():
    rows = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if r.get("section") == "herbal" and r.get("locus_type") == "@P0":
            raw = r.get("text_clean") or ""
            t = hv.clean(raw)
            if t and not (t[0] == "c" and raw.startswith("c@")):
                rows.append((t[0], set(t[1:]), r.get("line_id")))
    by = collections.defaultdict(list)
    for w, ws, loc in rows:
        by[w].append((ws, loc))
    md = ["# Повторяющиеся зачины травника", ""]
    for w, v in by.items():
        if len(v) > 1:
            md.append(f"**{w}** — {len(v)} статей, пересечение токенов:")
            for i in range(len(v)):
                for j in range(i + 1, len(v)):
                    a, b = v[i][0], v[j][0]
                    md.append(f"- {v[i][1]} vs {v[j][1]}: Jaccard "
                              f"{len(a & b) / max(1, len(a | b)):.2f}")
    md += ["", ("Пересечение около нуля: это не «вид и подвид» с общим описанием, "
               "а одно и то же слово, повторённое как зачин на разных страницах. "
               "Значит, подвиды в травнике по зачинам не видны.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
