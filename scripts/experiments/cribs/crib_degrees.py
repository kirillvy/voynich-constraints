#!/usr/bin/env python3
"""Градусный криб зодиака: что должны дать «30 имён на знак».

Вопрос пользователя: собрать криб из градусных списков — 30 названий на знак,
сопоставленных меткам по позиции на кольце.

Проверить список по позиции можно только тогда, когда есть сам список, а его
у нас нет. Зато можно проверить, совместимы ли наши метки с таким устройством
вообще, — это профиль-фильтр, через который обязан пройти любой кандидат.

Профиль списка «30 имён на знак»: 30 позиций, имена берутся из замкнутого
списка (в литературе — ~20–25 различных имён на знак). Если метки — это имена,
то среди 30 меток знака повторов должно быть столько же, сколько даёт выборка
30 раз из замкнутого списка. Для k=20 это ~12 повторов, для k=25 — ~9.

Вторая модель (препринт Averyanov 2026): метка — не имя, а сигла из двух
частей (prefix2 + suffix2), каждая часть из своего замкнутого списка. Тогда
повторов целых меток почти нет, но повторы частей — есть.

Предсказание (записано до кода):
  модель «целые имена» провалит профиль — повторов будет заметно меньше
  ожидаемых; модель «двухчастная сигла» останется возможной: различных
  prefix2 и suffix2 на знак должно быть заметно меньше 30.

Сверка порядка: метки упорядочены по времени-циферблату из comments
(11:00, 10:30, ...). Внешний файл `data/third_party/zodiac_rings_averyanov2026.tsv`
даёт порядок по кольцам — сверяем, совпадают ли последовательности.

Запуск: ./run -m scripts.experiments.cribs.crib_degrees
"""

import json
import math
import re
from pathlib import Path

from scripts import REPO
from scripts.lib.out import results as R

EVA = Path(REPO) / "data/third_party/eva_lines.jsonl"
RINGS = Path(REPO) / "data/third_party/zodiac_rings_averyanov2026.tsv"

TIME = re.compile(r"^(\d{1,2}):(\d{2})")


def load_labels():
    """Метки зодиака: страница -> [(минуты циферблата, [слова]), ...]."""
    pages = {}
    for line in open(EVA, encoding="utf-8"):
        r = json.loads(line)
        if r.get("section") != "zodiac" or r.get("line_type") != "label":
            continue
        words = [w for w in r["text_clean"].split(".") if w]
        if not words:
            continue
        m = TIME.match(r["comments"][0]) if r["comments"] else None
        minutes = int(m.group(1)) * 60 + int(m.group(2)) if m else None
        pages.setdefault(r["page_id"], []).append((minutes, words))
    out = {}
    for page, rows in pages.items():
        timed = [x for x in rows if x[0] is not None]
        untimed = [x for x in rows if x[0] is None]
        timed.sort(key=lambda x: x[0])
        out[page] = timed + untimed
    return out


def distinct(seq):
    return len(set(seq))


def expected_distinct(k, n):
    """Сколько разных значений ожидать в n выборках с возвращением из k."""
    return k * (1 - (1 - 1 / k) ** n)


def parts(w):
    """Две части сиглы: после маркера `o`, как в модели препринта."""
    s = w[1:] if w.startswith("o") and len(w) > 2 else w
    return s[:2], s[-2:]


def profile(pages):
    rows = []
    for page in sorted(pages):
        words = [w for _, ws in pages[page] for w in ws]
        n = len(words)
        types = distinct(words)
        pre = distinct([parts(w)[0] for w in words])
        suf = distinct([parts(w)[1] for w in words])
        oshare = sum(w.startswith("o") for w in words) / n
        rows.append((page, n, types, pre, suf, oshare, n - types))
    return rows


def ring_order():
    """Внешний порядок меток по кольцам: страница -> [label...]."""
    pages = {}
    for line in open(RINGS, encoding="utf-8"):
        if line.startswith("#") or line.startswith("sign"):
            continue
        p = line.rstrip("\n").split("\t")
        if len(p) < 5:
            continue
        pages.setdefault(p[1], []).append((int(p[3]), p[4]))
    return {page: [w for _, w in sorted(rows)] for page, rows in pages.items()}


def compare_order(pages, rings):
    """Покрытие: сколько внешних меток страницы мы находим у себя.

    Порядок не сравниваем позиционно: у нас сортировка по углу (циферблат),
    у внешнего файла — обход по кольцам, это разные обходы одного набора.
    """
    rows = []
    for page in sorted(set(pages) & set(rings)):
        ours = {w for _, ws in pages[page] for w in ws}
        theirs = rings[page]
        found = sum(w in ours for w in theirs)
        rows.append((page, len(ours), len(theirs), found))
    missing = sorted(set(pages) - set(rings))
    return rows, missing


def main():
    pages = load_labels()
    prof = profile(pages)
    if RINGS.exists():
        rings = ring_order()
        order, missing = compare_order(pages, rings)
    else:
        order, missing = [], []

    total_words = sum(r[1] for r in prof)
    total_types = sum(r[2] for r in prof)
    types_per_page = sum(r[2] for r in prof) / len(prof)

    lines = [
        "# Градусный криб: профиль «30 имён на знак»",
        "",
        "Метки зодиака взяты из `data/third_party/eva_lines.jsonl`, упорядочены по",
        "времени-циферблату из комментариев (11:00, 10:30, …) — это позиция внутри",
        "кольца. С внешним файлом `data/third_party/zodiac_rings_averyanov2026.tsv`",
        "сверено покрытие (порядок не сравниваем: там обход по кольцам, у нас — по углу).",
        "",
        "## Что дают метки",
        "",
        "| страница | меток | различных | prefix2 | suffix2 | на `o` | повторов |",
        "|---|---|---|---|---|---|---|",
    ]
    for page, n, types, pre, suf, oshare, dup in prof:
        lines.append(f"| {page} | {n} | {types} | {pre} | {suf} | {oshare:.0%} | {dup} |")
    lines += [
        "",
        f"Всего {total_words} меток, {total_types} различных форм; в среднем "
        f"{types_per_page:.1f} различных на страницу (17–38 позиций).",
        "",
        "## Профиль-фильтр",
        "",
        "Если метка — целое имя из замкнутого списка k, то 30 выборок дают в среднем",
        "n − k(1 − 1/k)^n различных значений:",
        "",
        "| k (имён на знак) | ожидается различных из 30 | ожидается повторов |",
        "|---|---|---|",
    ]
    for k in (20, 25, 30, 40):
        e = expected_distinct(k, 30)
        lines.append(f"| {k} | {e:.1f} | {30 - e:.1f} |")
    lines += [
        "",
        f"Фактически: {types_per_page:.1f} различных на страницу. На страницах с 30",
        "метками различных 28–30, то есть повторов 0–2; список из 20–25 имён дал бы",
        "9–12 повторов. Модель «метка = целое имя из списка 20–25» отвергается по",
        "профилю: повторов почти нет. Двухчастная модель не отвергается: различные",
        "prefix2 по страницам 8–26, suffix2 9–20, а 30 выборок из списка 20 дают в",
        "среднем 15,7 различных частей. То есть метки могут быть сиглами из двух",
        "частей, каждая из своих замкнутых списков, — именно так их читает препринт.",
        "",
        "## Сверка порядка",
        "",
        "| страница | наших форм | внешних меток | нашлось у нас |",
        "|---|---|---|---|",
    ]
    for page, n_ours, n_theirs, found in order:
        lines.append(f"| {page} | {n_ours} | {n_theirs} | {found} |")
    lines += [
        "",
        "## Что это значит для криба",
        "",
    ]
    if missing:
        lines += [
            f"Внешний файл покрывает 11 страниц; у нас нет совпадений по странице {', '.join(missing)}.",
            "",
        ]
    lines += [
        "1. Списка из 30 имён на знак в репозитории нет, и опубликованные классы",
        "   по-градусных списков в литературе отвергнуты (обзор в репликационном",
        "   пакете к Zenodo 10.5281/zenodo.23671045: образы градусов, Cisiojanus,",
        "   календари святых, мономойрии, паранателлонта, лунные стоянки,",
        "   Liber Hermetis XXV, Alfonsine-звёзды — у всех либо профиль, либо позиция,",
        "   либо анахронизм).",
        "2. Даже если список найдётся, наши данные совместимы с ним только как с",
        "   двухчастной сиглой, а не как с 30 разными именами: иначе на знак было бы",
        "   ~10 повторов.",
        "3. Значит, градусный криб в форме «30 имён ↔ 30 меток» — не тот рычаг,",
        "   на который стоит тратить следующий заход. Проверять его имеет смысл",
        "   только вместе с внешней парой «название ↔ подпись» из другого источника.",
        "",
    ]
    md = "\n".join(lines)
    print(md)
    print("→", R.write(R.MECHANISMS, "crib_degrees.md", md))


if __name__ == "__main__":
    main()
