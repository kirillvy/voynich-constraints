"""Согласие внешних определений растений: сколько фолио совпадают по genus.

Источники — `data/external/plant_identifications.tsv` (Vatne 2022, Tucker &
Talbert 2013 / HerbalGram 100, botanical_list.json). Число одинаковых genus
на общих фолио — мера, насколько определение растения вообще устойчиво.

Запуск: ./run -m scripts.experiments.cribs.plants.agreement
"""
import collections
import itertools

from scripts.lib.out import corpus

TSV = corpus.PLANT_IDENTIFICATIONS
SOURCES = ("Vatne 2022", "Tucker & Talbert 2013 (HerbalGram 100)",
           "botanical_list.json (Sherwood/Scott/D.)")


def load() -> dict[str, dict[str, str]]:
    """folio → {источник: taxon}."""
    import csv
    out: dict[str, dict[str, str]] = collections.defaultdict(dict)
    with open(corpus.path(TSV), encoding="utf-8") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            out[r["folio"]][r["source"]] = r["taxon"]
    return out


def genus(taxon: str) -> str:
    """Род: первое слово, без знака неуверенности."""
    return taxon.split()[0].replace("?", "").strip().lower()


def table(by: dict[str, dict[str, str]]) -> list[tuple[str, str, int, int, str]]:
    """По парам источников: общих фолио, совпавших genus, доля."""
    out = []
    pairs: dict[tuple[str, str], list[bool]] = collections.defaultdict(list)
    for d in by.values():
        for a, b in itertools.combinations(sorted(d), 2):
            pairs[(a, b)].append(genus(d[a]) == genus(d[b]))
    for (a, b), hits in pairs.items():
        out.append((a, b, len(hits), sum(hits), f"{sum(hits) / len(hits):.2f}"))
    return out


def main() -> int:
    by = load()
    print(f"строк: {sum(len(d) for d in by.values())}, фолио: {len(by)}")
    print(f"{'источник':34s}{'источник':34s}{'общ.':>5s}{'genus':>6s}{'доля':>6s}")
    for a, b, n, same, share in table(by):
        print(f"{a[:33]:34s}{b[:33]:34s}{n:5d}{same:6d}{share:>6s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
