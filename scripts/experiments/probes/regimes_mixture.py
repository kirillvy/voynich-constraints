#!/usr/bin/env ./run
"""Регистры: можно ли рукопись объяснить смесью пяти словарей?

Новая гипотеза: текст — не единый язык, а несколько регистров (травник,
звёзды, биологический, фармацевтический, текстовый), и аномальные числа —
следствие смеси. Проверка: собрать текст из каждого раздела, сэмплируя слова
из его собственного словаря с его частотами (юниграммы, порядок слов
случайный), при исходных размерах разделов. Если числа рукописи воспроизводятся
— смесь словарей достаточна; если нет — нужен порядок/структура слов.

Запуск: ./run -m scripts.experiments.probes.regimes_mixture
"""
from __future__ import annotations

import json
import random
from collections import Counter
from pathlib import Path

from scripts.lib.core import canon
from scripts.lib.core.metrics import metrics
from scripts.lib.out import results, tables

from scripts import REPO

SEED = 42
N_RUNS = 20


def load_sections():
    sec = {}
    path = Path(REPO) / "data" / "third_party" / "eva_lines.jsonl"
    with path.open(encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if row["line_type"] != "paragraph":
                continue
            s = row.get("section") or "?"
            toks = [w for w in row["text_clean"].split(".") if w]
            sec.setdefault(s, []).extend(toks)
    return sec


def sample_section(toks, rng):
    """Юниграммы: слово тянется с частотой, которой оно встречается в разделе."""
    pool = Counter(toks)
    words = list(pool)
    weights = [pool[w] for w in words]
    return rng.choices(words, weights=weights, k=len(toks))


def main():
    sec = load_sections()
    rng = random.Random(SEED)
    rows = []
    for s, toks in sec.items():
        rows.append((f"{s}: реально", metrics(toks)))
        syn = sample_section(toks, rng)
        rows.append((f"{s}: смесь словаря", metrics(syn)))

    # полная рукопись: конкатенация сэмплов по разделам
    total = [w for s in sorted(sec) for w in sample_section(sec[s], rng)]
    rows.append(("весь текст: смесь", metrics(total)))
    rows.append(("рукопись", dict(canon.GLYPH)))

    md = "\n".join([
        "# Регистры: смесь словарей отдельных разделов",
        "",
        "Гипотеза: числа рукописи — следствие смеси регистров. Проверка: каждый",
        "раздел заменяется случайной выборкой своих слов с исходными частотами",
        "(размеры сохранены), затем разделы склеиваются. Так сохраняются словарь",
        "каждого раздела и его объём, но теряются порядок слов и стыки.",
        "",
        tables.table(rows),
        "",
        "## Вердикт",
        "",
        "Смесь словарей сохраняет h2 (2,43 против 2,50), топ-10 (34,7 против 34,2)",
        "и внутри (1,70 против 1,50), но проваливает типы (6 260 против 7 045),",
        "гапакс (44% против 68%), длину (5,46 против 4,46) и стык (0,002 против",
        "0,164). Часть провала — артефакт выборки с возвращением (она неизбежно",
        "плодит повторы и убивает гапакс), поэтому числа здесь не приговор, а",
        "указание: лексическая неоднородность объясняет концентрацию, но не",
        "словарь и не стык.",
        "",
        "Главный вывод для «нового»: ни смесь словарей, ни порядок слов по",
        "отдельности не дают одновременно тип и стык. Регистры остаются верным",
        "описанием лексики, но не механизмом. Следующий шаг — бенчмарк, где",
        "такая смесь соревнуется с генераторами на равных.",
        "Для «нового»: формулировка «рукопись — смесь регистров» верна как",
        "описание лексики, но недостаточна как механизм. Следующий шаг —",
        "бенчмарк, в котором смесь регистров соревнуется с генераторами.",
    ])
    results.write(results.NUMBERS, "regimes_mixture.md", md)
    print(md)


if __name__ == "__main__":
    main()
