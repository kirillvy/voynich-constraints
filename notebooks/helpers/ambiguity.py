"""Спорные полные разложения: несколько равноправных «жадных» разборов.

Слово может собираться из слогов несколькими способами. Если один способ —
измельчение другого (`d·a·i·in` против `da·iin`), это не спор, а выбор
крупности. Спорными считаем только **несравнимые** разборы: среди всех
разложений оставляем те, которые нельзя укрупнить (ни один другой разбор не
является их измельчением). Тогда `chedy` даёт `ch·edy` и `che·dy`, а `daiin`
— только `da·iin`.

Решения пишутся отдельно от словаря: `decompositions.tsv`. Словарь хранит
три поля (`prefix/core/ending`) и не может выразить разбор из четырёх слогов;
поэтому выбранный полный разбор — отдельная запись, а не перезапись статьи.
"""
from __future__ import annotations

import csv
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from notebooks.helpers.config import DECISION_COLUMNS, DECOMPOSITIONS_PATH, VOCAB_PATH
from notebooks.helpers.records import type_meta, words
from notebooks.helpers.syllables import learned_units
from notebooks.helpers.storage import vocabulary


def _label(segments):
    return "·".join(segments)


def all_decompositions(word, units, limit=512):
    """Все полные разложения слова из `units`, самые длинные слоги первыми.

    Возвращает список кортежей слогов. `limit` защищает от слова, которое
    собирается сотнями способов; для рукописи максимум — десятки.
    """
    word = (word or "").strip().lower()
    units = sorted({u for u in units if u}, key=lambda u: (-len(u), u))
    out = []

    def walk(pos, acc):
        if len(out) >= limit:
            return
        if pos == len(word):
            out.append(tuple(acc))
            return
        for unit in units:
            if word.startswith(unit, pos):
                acc.append(unit)
                walk(pos + len(unit), acc)
                acc.pop()

    if word:
        walk(0, [])
    return out


def _boundaries(segments):
    """Множество позиций разрезов; пустое — слово целиком одним слогом."""
    pos, out = 0, set()
    for unit in segments[:-1]:
        pos += len(unit)
        out.add(pos)
    return frozenset(out)


def coarsest_decompositions(word, units, limit=512):
    """Несравнимые разборы: убрать всё, что является измельчением другого.

    `chedy`: `ch·edy` и `che·dy` остаются (разрезы 2 и 3 не вложены),
    `ch·e·dy` уходит — его разрезы {2,3} включают {2}.
    """
    variants = all_decompositions(word, units, limit=limit)
    if not variants:
        return []
    bounds = [_boundaries(v) for v in variants]
    keep = []
    for i, b in enumerate(bounds):
        if any(i != j and other < b for j, other in enumerate(bounds)):
            continue  # этот разбор — измельчение другого
        keep.append(variants[i])
    # один и тот же набор границ не должен давать дубли; порядок — от крупных
    # слогов к мелким, затем лексикографически, чтобы дашборд не «прыгал».
    return sorted(dict.fromkeys(keep),
                  key=lambda seg: (len(seg), -min(len(u) for u in seg), seg))


def decisions(path=DECOMPOSITIONS_PATH):
    """`тип → {decomposition, note, updated}`. Нет файла — пусто."""
    path = Path(path)
    if not path.exists():
        return {}
    out = {}
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            t = (row.get("type") or "").strip().lower()
            if t:
                out[t] = {k: (row.get(k) or "") for k in DECISION_COLUMNS}
    return out


def _write_decisions(items, path=DECOMPOSITIONS_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".decompositions-", suffix=".tsv")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=DECISION_COLUMNS, delimiter="\t",
                               lineterminator="\n", extrasaction="ignore")
            w.writeheader()
            for t in sorted(items):
                w.writerow(items[t])
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def save_decision(word, segments, note="", path=DECOMPOSITIONS_PATH):
    """Записать выбранный разбор. `segments` — кортеж слогов, не строка."""
    word = (word or "").strip().lower()
    if not word or not all("a" <= c <= "z" for c in word):
        raise ValueError(f"слово должно быть из строчных латинских букв: {word!r}")
    segments = tuple((s or "").strip().lower() for s in segments)
    if not segments or any(not s for s in segments):
        raise ValueError("разбор не должен содержать пустых слогов")
    if "".join(segments) != word:
        raise ValueError(f"разбор {'·'.join(segments)!r} не складывается в {word!r}")
    items = decisions(path)
    items[word] = {
        "type": word,
        "decomposition": _label(segments),
        "note": (note or "").strip(),
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    _write_decisions(items, path)
    return items[word]


def remove_decision(word, path=DECOMPOSITIONS_PATH):
    items = decisions(path)
    if word in items:
        del items[word]
        _write_decisions(items, path)
        return True
    return False


def ambiguity_rows(section=None, line_type="paragraph", min_frequency=1,
                   max_variants=None, include_decided=False, limit=None,
                   path=VOCAB_PATH, decisions_path=DECOMPOSITIONS_PATH):
    """Спорные слова, частые первыми.

    `frequency` — частота в выбранном слое/разделе, `sections`/`pages` — по
    всему слою (сколько разделов и страниц рукописи знают это слово).
    """
    voc = vocabulary(path)
    units = learned_units(voc)
    counts = words(section, line_type)
    chosen = decisions(decisions_path)
    meta = type_meta(line_type)
    rows = []
    for word, freq in counts.items():
        if freq < min_frequency:
            continue
        variants = coarsest_decompositions(word, units)
        if len(variants) < 2:
            continue
        if max_variants is not None and len(variants) > max_variants:
            continue
        decision = chosen.get(word, {})
        if decision and not include_decided:
            continue
        m = meta.get(word, {})
        rows.append({
            "word": word,
            "frequency": freq,
            "sections": len(m.get("sections", ())),
            "pages": sorted(m.get("pages", ())),
            "variants": variants,
            "decided": decision.get("decomposition", ""),
            "note": decision.get("note", ""),
        })
    rows.sort(key=lambda r: (-r["frequency"], -r["sections"], r["word"]))
    if limit is not None:
        rows = rows[:limit]
    return rows


def ambiguity_stats(section=None, line_type="paragraph", path=VOCAB_PATH,
                    decisions_path=DECOMPOSITIONS_PATH):
    """Сводка для дашборда: сколько спорных и сколько уже решено."""
    all_rows = ambiguity_rows(section, line_type, min_frequency=1,
                              include_decided=True, path=path,
                              decisions_path=decisions_path)
    decided = sum(1 for row in all_rows if row["decided"])
    return {
        "types": len(all_rows),
        "decided": decided,
        "undecided": len(all_rows) - decided,
        "variants": sum(len(row["variants"]) for row in all_rows),
    }
