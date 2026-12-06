"""Проверка «A list of the Names…» Vatne: имена — реальные слова на своих фолио.

`data/external/vatne_names.tsv` хранит разобранную таблицу: фолио, шифровая
строка, транслитерация, EVA-конверсия (v101) и два флага. Скрипт
пересчитывает флаги по каноническому корпусу: found — слово есть на этой
странице (с ведущей «высокой» буквой или без), start — это первый токен
строки.

Запуск: ./run -m scripts.experiments.cribs.plants.vatne_names [--write]
"""
import collections
import csv
import pathlib

from scripts.lib.out import corpus

TSV = corpus.path(corpus.VATNE_NAMES)
FOLIO_TALL = "ktpf"


def load() -> list[dict[str, str]]:
    """Строки таблицы как словари."""
    with open(TSV, encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def manuscript_index() -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """page → все токены; page → первые токены строк."""
    toks: dict[str, set[str]] = collections.defaultdict(set)
    starts: dict[str, set[str]] = collections.defaultdict(set)
    for rec in corpus.manuscript_records():
        if rec["line_type"] != "paragraph" or not rec["tokens"]:
            continue
        toks[rec["page_id"]].update(rec["tokens"])
        starts[rec["page_id"]].add(rec["tokens"][0])
    return toks, starts


def hit(word: str, group: set[str]) -> bool:
    """Слово или слово с высокой буквой-функцией."""
    return word in group or any(t + word in group for t in FOLIO_TALL)


def update(rows: list[dict[str, str]]) -> tuple[int, int]:
    """Пересчитать in_page / at_line_start; вернуть (найдено, в начале)."""
    toks, starts = manuscript_index()
    found = start = 0
    for r in rows:
        folio, eva = r["folio"], r["eva"]
        page = toks.get(folio, set())
        r["in_page"] = "да" if hit(eva, page) else ""
        r["at_line_start"] = "да" if hit(eva, starts.get(folio, set())) else ""
        found += r["in_page"] == "да"
        start += r["at_line_start"] == "да"
    return found, start


def main(argv: list[str] | None = None) -> int:
    import sys

    argv = sys.argv[1:] if argv is None else argv
    rows = load()
    found, start = update(rows)
    n = len(rows)
    print(f"строк {n}; слово на странице {found} ({found / n:.1%}); "
          f"в начале строки {start} ({start / n:.1%})")
    for r in rows:
        if r["in_page"] == "да" and r["at_line_start"] == "да":
            print(f"  {r['folio']:6s} {r['cipher']:14s} → {r['eva']:12s} {r['translit']}")
            break
    if "--write" in argv:
        with open(TSV, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter="\t")
            w.writeheader()
            w.writerows(rows)
        print(f"записано: {pathlib.Path(TSV).relative_to(pathlib.Path(TSV).parents[0])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
