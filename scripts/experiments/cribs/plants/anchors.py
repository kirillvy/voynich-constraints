"""Связи «подпись → страница» → таблица якорей для криба.

Связи ставятся вручную в `03_roots.ipynb` / `02b_jars_roots`:
`root_matches.tsv` (объекты) и `jar_matches.tsv` (банки). Здесь они
сводятся в одну таблицу `data/words/crib_anchors.tsv`: подпись, основа,
страница и — главное — внешние имена этой страницы из
`plant_identifications.tsv`, с пометкой, независим ли источник.

Независимые источники (Tucker, HerbalGram, botanical_list) можно
использовать как криб. Vatne — производное его же расшифровки: как криб
это круг.

    ./run -m scripts.experiments.cribs.plants.anchors
"""

import csv
import os
import sys

from scripts import REPO
from scripts.lib.out import corpus, results

INDEPENDENT = ("Tucker", "HerbalGram", "botanical_list")
ANCHORS = corpus.CRIB_ANCHORS
WORDS = os.path.join(REPO, "data", "words")
ROOT = "root_matches.tsv"
JAR = "jar_matches.tsv"


def _read(path):
    with open(corpus.path(path), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def _clean(name):
    name = name.replace("?", " ").replace("|", " ").strip()
    if name.lower().startswith("some kind"):
        return ""
    return " ".join(name.split())


def identifications():
    """фолио → (независимые имена, производные имена)."""
    indep, deriv = {}, {}
    for r in _read(corpus.PLANT_IDENTIFICATIONS):
        names = [_clean(r["taxon"])]
        names += [_clean(x) for x in (r["common"], r["local_name"])]
        names += [_clean(x) for x in r["other_names"].split(";")]
        names = [n for n in names if n]
        bucket = indep if r["source"].startswith(INDEPENDENT) else deriv
        bucket.setdefault(r["folio"], [])
        bucket[r["folio"]] += names
    return indep, deriv


def links():
    out = []
    for r in _read(ROOT):
        if r.get("verdict") != "похоже":
            continue
        out.append({"label": r["label"], "base": r["base"],
                    "page": r["right_page"], "kind": "object",
                    "note": r.get("note", "")})
    for r in _read(JAR):
        if r.get("verdict") != "похоже":
            continue
        out.append({"label": r["label"], "base": r["base"],
                    "page": r["page"], "kind": "jar",
                    "note": r.get("note", "")})
    return out


def rows():
    indep, deriv = identifications()
    out = []
    for ln in links():
        names = indep.get(ln["page"], [])
        other = deriv.get(ln["page"], [])
        out.append({
            "label": ln["label"], "base": ln["base"], "page": ln["page"],
            "kind": ln["kind"],
            "names": "; ".join(dict.fromkeys(names)),
            "other": "; ".join(dict.fromkeys(other)),
            "independent": "да" if names else "нет",
            "note": ln["note"],
        })
    return out


def main(argv):
    data = rows()
    print("| подпись | основа | страница | вид | имя | независимо |")
    print("|---|---|---|---|---|---|")
    for r in data:
        print(f"| {r['label']} | {r['base']} | {r['page']} | {r['kind']} | "
              f"{r['names'] or '—'} | {r['independent']} |")
    if "--write" in argv:
        import csv as _csv
        path = os.path.join(WORDS, ANCHORS)
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = _csv.writer(f, delimiter="\t")
            w.writerow(("label", "base", "page", "kind", "names", "other",
                        "independent", "note"))
            for r in data:
                w.writerow((r["label"], r["base"], r["page"], r["kind"],
                            r["names"], r["other"], r["independent"], r["note"]))
        print(f"записано: data/words/{ANCHORS} ({len(data)} связей)")
        text = "\n".join([
            "# Якоря: подпись → страница → имя", "",
            "## Вопрос", "",
            "Превращаются ли ручные связи «подпись → страница с рисунком»",
            "в пары «подпись ↔ имя», пригодные для криба.", "",
            "## Решение", "",
            "Связи из `root_matches.tsv` и `jar_matches.tsv` сводятся в",
            f"`data/words/{ANCHORS}`; имена подтягиваются из",
            "`plant_identifications.tsv` по странице и делятся на независимые",
            "(Tucker, HerbalGram, botanical_list) и производные (Vatne).", "",
            "## Числа", "",
            (f"Связей: {len(data)}; с независимым именем: "
             f"{sum(1 for r in data if r['independent'] == 'да')}."),
            "",
            "| подпись | основа | страница | имя | независимо |",
            "|---|---|---|---|---|",
        ] + [f"| {r['label']} | {r['base']} | {r['page']} | "
             f"{r['names'] or '—'} | {r['independent']} |" for r in data] + [
            "",
            "## Как воспроизвести таблицу", "",
            "```",
            "./run -m scripts.experiments.cribs.plants.anchors",
            "```",
        ]) + "\n"
        results.write("mechanisms", "cribs/crib_anchors.md", text)


if __name__ == "__main__":
    main(sys.argv[1:])
