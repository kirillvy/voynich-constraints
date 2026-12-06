"""Чтение рукописи: строки, частоты, приоритет слов, статистика.

Все токены приходят из `corpus.manuscript_records()` — той же разборки ZL,
что у `corpus.manuscript()`. Своего токенизатора здесь нет.
"""
from __future__ import annotations

import collections
from functools import lru_cache

from notebooks.helpers.config import (
    DEFERRED_PATH,
    SECTION_ORDER,
    SECTION_TITLES,
    VOCAB_PATH,
)
from notebooks.helpers.storage import deferred_words, vocabulary
from scripts.lib.out import corpus


@lru_cache(maxsize=1)
def records():
    """Строки рукописи (line_id, page_id, section, line_type, tokens)."""
    return tuple(corpus.manuscript_records())


def section_title(section):
    return SECTION_TITLES.get(section, section or "?")


def section_table():
    """Строки и токены по разделам — чтобы выбрать, где работать."""
    rows = []
    for sec in SECTION_ORDER:
        recs = [r for r in records() if r["section"] == sec]
        par = [r for r in recs if r["line_type"] == "paragraph"]
        lab = [r for r in recs if r["line_type"] != "paragraph"]
        toks = [w for r in par for w in r["tokens"]]
        rows.append({
            "section": sec,
            "раздел": section_title(sec),
            "абзацных строк": len(par),
            "токенов": len(toks),
            "типов": len(set(toks)),
            "подписей": sum(len(r["tokens"]) for r in lab),
        })
    total = [w for r in records() if r["line_type"] == "paragraph" for w in r["tokens"]]
    rows.append({"section": "", "раздел": "вся рукопись",
                 "абзацных строк": sum(r["line_type"] == "paragraph" for r in records()),
                 "токенов": len(total), "типов": len(set(total)),
                 "подписей": sum(len(r["tokens"]) for r in records() if r["line_type"] != "paragraph")})
    return rows


def sections_with_text(line_type: str | None = "paragraph"):
    """Разделы, где вообще есть строки этого слоя (зодиак — только подписи)."""
    return [s for s in SECTION_ORDER if words(s, line_type=line_type)]


def words(section: str | None = None, line_type: str | None = "paragraph"):
    """Счётчик типов: по умолчанию абзацный текст (ADR-0010 о словаре)."""
    cnt = collections.Counter()
    for r in records():
        if line_type and r["line_type"] != line_type:
            continue
        if section and r["section"] != section:
            continue
        cnt.update(r["tokens"])
    return cnt


@lru_cache(maxsize=8)
def type_meta(line_type: str | None = "paragraph"):
    """По каждому типу: частота, разделы, страницы.

    Считается один раз на слой строк; в ноутбуке вызывается многократно.
    """
    meta = {}
    for r in records():
        if line_type and r["line_type"] != line_type:
            continue
        for t in r["tokens"]:
            m = meta.get(t)
            if m is None:
                m = meta[t] = {"freq": 0, "sections": set(), "pages": set()}
            m["freq"] += 1
            m["sections"].add(r["section"])
            m["pages"].add(r["page_id"])
    return meta


@lru_cache(maxsize=1)
def _pages_all():
    out = {}
    for r in records():
        for t in set(r["tokens"]):
            if not r["page_id"]:
                continue
            lst = out.setdefault(t, [])
            if r["page_id"] not in lst:
                lst.append(r["page_id"])
    return out


def pages_of(word):
    """Страницы в порядке рукописи — для внешней сверки (колонка `pages`)."""
    return list(_pages_all().get(word, ()))


def _has_split(entry):
    return bool(entry and (entry.get("prefix") or entry.get("core") or entry.get("ending")))


def _split_text(entry):
    if not _has_split(entry):
        return ""
    return "·".join(p for p in (entry.get("prefix"), entry.get("core"),
                               entry.get("ending")) if p)


def top_words(section: str | None = None, limit=50, include_labels=False, line_type: str | None = "paragraph",
              order="freq", path=VOCAB_PATH, deferred_path=DEFERRED_PATH):
    """Частые типы раздела с текущим решением из словаря.

    `line_type`: "paragraph" — только проза, "label" — подписи, None — все строки.
    `order="priority"` — сначала слова, встречающиеся в большем числе разделов,
    затем по частоте (теория: общие слова дают слоги для остальных).
    """
    cnt = words(section, line_type=None if include_labels else line_type)
    voc = vocabulary(path)
    deferred = deferred_words(deferred_path)
    meta = type_meta("" if include_labels else (line_type or ""))
    total = sum(cnt.values()) or 1
    out = []
    for w, n in cnt.most_common():
        e = voc.get(w)
        m = meta.get(w, {"sections": set(), "pages": set()})
        out.append({
            "слово": w,
            "частота": n,
            "доля, %": round(100 * n / total, 2),
            "разделов": len(m["sections"]),
            "страниц": len(m["pages"]),
            "разбор": _split_text(e),
            "значение": (e or {}).get("meaning", ""),
            "уверенность": (e or {}).get("confidence", "unknown"),
            "отложено": "да" if w in deferred else "",
        })
    if order == "priority":
        out.sort(key=lambda r: (-r["разделов"], -r["частота"], r["слово"]))
    return out[:limit]


def priority_words(section: str | None = None, line_type: str | None = "paragraph", min_sections=0,
                   limit=None, include_deferred=False, path=VOCAB_PATH,
                   deferred_path=DEFERRED_PATH):
    """Поток слов по приоритету: разделы → частота.

    `min_sections=8` — только слова, встречающиеся во всех разделах.
    Частота показана и общая, и в выбранном разделе.
    """
    voc = vocabulary(path)
    deferred = deferred_words(deferred_path)
    cnt_all = words(line_type=line_type)
    cnt_sec = words(section, line_type=line_type) if section else cnt_all
    meta = type_meta(line_type or "")
    rows = []
    for w, n in cnt_sec.items():
        m = meta.get(w, {"sections": set(), "pages": set()})
        if len(m["sections"]) < min_sections:
            continue
        if not include_deferred and w in deferred:
            continue
        e = voc.get(w)
        rows.append({
            "слово": w,
            "частота": cnt_all.get(w, 0),
            "в разделе": n,
            "разделов": len(m["sections"]),
            "страниц": len(m["pages"]),
            "разбор": _split_text(e),
            "значение": (e or {}).get("meaning", ""),
            "отложено": "да" if w in deferred else "",
        })
    rows.sort(key=lambda r: (-r["разделов"], -r["частота"], r["слово"]))
    return rows[:limit] if limit else rows


def unassigned(section: str | None = None, limit=None, line_type: str | None = "paragraph",
               include_deferred=False, path=VOCAB_PATH,
               deferred_path=DEFERRED_PATH):
    """Типы без значения, по убыванию частоты (по умолчанию — абзацы)."""
    cnt = words(section, line_type=line_type)
    voc = vocabulary(path)
    deferred = deferred_words(deferred_path)
    out = [(w, n) for w, n in cnt.most_common()
           if not (voc.get(w) or {}).get("meaning")
           and (include_deferred or w not in deferred)]
    return out[:limit] if limit else out


def unsplit(section: str | None = None, limit=None, line_type: str | None = "paragraph",
            include_deferred=False, path=VOCAB_PATH,
            deferred_path=DEFERRED_PATH):
    """Типы без разбора (ни префикса, ни ядра, ни окончания)."""
    cnt = words(section, line_type=line_type)
    voc = vocabulary(path)
    deferred = deferred_words(deferred_path)
    out = [(w, n) for w, n in cnt.most_common()
           if not _has_split(voc.get(w))
           and (include_deferred or w not in deferred)]
    return out[:limit] if limit else out


def next_unassigned(word=None, section: str | None = None, line_type: str | None = "paragraph",
                    include_deferred=False, path=VOCAB_PATH,
                    deferred_path=DEFERRED_PATH):
    """Следующий неразобранный по значению тип после `word` (приоритет)."""
    return _cycle(unassigned(section, line_type=line_type,
                             include_deferred=include_deferred, path=path,
                             deferred_path=deferred_path),
                  word, line_type)


def next_unsplit(word=None, section: str | None = None, line_type: str | None = "paragraph",
                 include_deferred=False, path=VOCAB_PATH,
                 deferred_path=DEFERRED_PATH):
    """Следующий тип без разбора — основной поток словаря."""
    return _cycle(unsplit(section, line_type=line_type,
                          include_deferred=include_deferred, path=path,
                          deferred_path=deferred_path),
                  word, line_type)


def _cycle(items, word=None, line_type: str | None = "paragraph"):
    """Следующее слово в порядке приоритета: разделы, затем частота."""
    if not items:
        return None
    meta = type_meta(line_type or "")
    items = sorted(items, key=lambda x: (-len(meta.get(x[0], {}).get("sections", ())),
                                         -x[1], x[0]))
    if not word:
        return items[0][0]
    order = [w for w, _ in items]
    if word in order:
        return order[(order.index(word) + 1) % len(order)]
    return items[0][0]


def containing(fragment, limit=None, line_type: str | None = "paragraph", exclude=()):
    """Типы, содержащие фрагмент (слово или слог), по убыванию частоты.

    Это не контекст, а морфологические соседи: видно, какие ещё формы
    используют тот же слог/кусок. Именно они дают следующий шаг разбора.
    """
    fragment = (fragment or "").strip()
    if not fragment:
        return []
    cnt = words(line_type=line_type)
    out = [(w, n) for w, n in cnt.items()
           if fragment in w and w not in exclude]
    out.sort(key=lambda x: (-x[1], x[0]))
    return out[:limit] if limit else out


def word_stats(word, section: str | None = None, line_type: str | None = "paragraph"):
    """Где и как стоит слово: частота, страницы, позиции, соседи."""
    total = 0
    by_section = collections.Counter()
    pages = set()
    pos = collections.Counter()
    prev = collections.Counter()
    nxt = collections.Counter()
    lines = []
    for r in records():
        if line_type and r["line_type"] != line_type:
            continue
        if section and r["section"] != section:
            continue
        toks = r["tokens"]
        for i, t in enumerate(toks):
            if t != word:
                continue
            total += 1
            by_section[r["section"]] += 1
            pages.add(r["page_id"])
            if i == 0:
                pos["первое в строке"] += 1
            elif i == len(toks) - 1:
                pos["последнее в строке"] += 1
            else:
                pos["середина"] += 1
            if i:
                prev[toks[i - 1]] += 1
            if i + 1 < len(toks):
                nxt[toks[i + 1]] += 1
            if len(lines) < 8:
                lines.append((r, i))
    return {"word": word, "total": total, "by_section": by_section,
            "pages": pages, "positions": pos, "prev": prev, "next": nxt,
            "sections": len(by_section), "lines": lines}


# --- строки ----------------------------------------------------------------
def page_ids(section: str | None = None, line_type: str | None = "paragraph"):
    out = []
    for r in records():
        if section and r["section"] != section:
            continue
        if line_type and r["line_type"] != line_type:
            continue
        if r["page_id"] not in out:
            out.append(r["page_id"])
    return out


def line_ids(section: str | None = None, page=None, line_type: str | None = "paragraph"):
    out = []
    for r in records():
        if section and r["section"] != section:
            continue
        if page and r["page_id"] != page:
            continue
        if line_type and r["line_type"] != line_type:
            continue
        out.append(r["line_id"])
    return out


def line_record(line_id):
    for r in records():
        if r["line_id"] == line_id:
            return r
    return None
