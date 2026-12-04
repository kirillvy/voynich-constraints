"""Хелперы ноутбуков `jupyter/` (ADR-0013).

Здесь только загрузка, сохранение решений и показ. Все числа считают
`scripts/lib/core/metrics.py` и `scripts/lib/core/target.py`; своего счёта
метрик в этом модуле нет — иначе ноутбук разойдётся с `./run`-прогоном.

    from jupyter import voynich as V
    V.status()
    V.section_table()
    V.top_words("herbal", 20)
    V.save_entry(word="daiin", prefix="d", core="", ending="aiin",
                 meaning="?", confidence="guess", source="")
    V.render_line("f1r:1")

Решения человека живут в `data/annotations/vocabulary.tsv` (TSV, один тип —
одна строка). Файл — единственное состояние ноутбука: git diff показывает,
что решено и когда.
"""
from __future__ import annotations

import collections
import csv
import html
import os
import tempfile
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from scripts import REPO
from scripts.lib.core import canon
from scripts.lib.core import metrics as C
from scripts.lib.core import target
from scripts.lib.out import corpora, corpus
from scripts.lib.text import inventory

# --- файлы и колонки -------------------------------------------------------
VOCAB = "vocabulary.tsv"
VOCAB_PATH = Path(REPO) / "data" / "annotations" / VOCAB
LABELS_PATH = Path(REPO) / "data" / "annotations" / "labels.tsv"

COLUMNS = ("type", "prefix", "core", "ending", "meaning",
           "confidence", "source", "pages", "updated")
# confidence: unknown — не назначено, guess — догадка, confirmed — внешний источник.
CONFIDENCE = ("unknown", "guess", "confirmed")
CONFIDENCE_RU = {"unknown": "не знаю", "guess": "догадка",
                 "confirmed": "внешний источник"}

# Ворота словаря — из ADR-0010 (критерии приёмки). Это не числа рукописи,
# а порог этапа; менять только вместе с ADR.
GATE = {"confirmed_types": 1000, "confirmed_token_share": 0.50}

SECTION_ORDER = ("herbal", "pharmaceutical", "astronomical", "zodiac",
                 "cosmological", "biological", "stars", "text_only")
SECTION_TITLES = {
    "herbal": "травник",
    "pharmaceutical": "фармацевтика",
    "astronomical": "астрономия",
    "zodiac": "зодиак",
    "cosmological": "космология",
    "biological": "биология",
    "stars": "звёзды",
    "text_only": "только текст",
}


# --- рукопись --------------------------------------------------------------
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


def words(section=None, line_type="paragraph"):
    """Счётчик типов: по умолчанию абзацный текст (ADR-0010 о словаре)."""
    cnt = collections.Counter()
    for r in records():
        if line_type and r["line_type"] != line_type:
            continue
        if section and r["section"] != section:
            continue
        cnt.update(r["tokens"])
    return cnt


def top_words(section=None, limit=50, include_labels=False, line_type="paragraph"):
    """Частые типы раздела с текущим решением из словаря.

    `line_type`: "paragraph" — только проза, "label" — подписи, None — все строки.
    `include_labels=True` — старый способ сказать «все строки».
    """
    cnt = words(section, line_type=None if include_labels else line_type)
    voc = vocabulary()
    total = sum(cnt.values()) or 1
    out = []
    for w, n in cnt.most_common(limit):
        e = voc.get(w)
        out.append({
            "слово": w,
            "частота": n,
            "доля, %": round(100 * n / total, 2),
            "значение": (e or {}).get("meaning", ""),
            "уверенность": (e or {}).get("confidence", "unknown"),
        })
    return out


def unassigned(section=None, limit=None, line_type="paragraph"):
    """Типы без значения, по убыванию частоты (по умолчанию — абзацы)."""
    cnt = words(section, line_type=line_type)
    voc = vocabulary()
    out = [(w, n) for w, n in cnt.most_common()
           if not (voc.get(w) or {}).get("meaning")]
    return out[:limit] if limit else out


def next_unassigned(word=None, section=None, line_type="paragraph"):
    """Следующий неразобранный тип после `word` (по частоте)."""
    items = unassigned(section, line_type=line_type)
    if not items:
        return None
    if not word:
        return items[0][0]
    order = [w for w, _ in items]
    if word in order:
        return order[(order.index(word) + 1) % len(order)]
    return items[0][0]


def word_stats(word, section=None, line_type="paragraph"):
    """Где и как стоит слово: частота, страницы, позиции, соседи.

    `line_type="paragraph"` — только проза (словарь строится по ней),
    "label" — подписи, None — все строки.
    """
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
            "lines": lines}


# --- словарь ---------------------------------------------------------------
def vocabulary(path=VOCAB_PATH):
    """Словарь `тип → статья` из TSV. Пустой файл — пустой словарь."""
    path = Path(path)
    if not path.exists():
        return {}
    out = {}
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            t = (row.get("type") or "").strip().lower()
            if not t:
                continue
            if t in out:
                raise ValueError(f"тип {t!r} встречается в {path} дважды")
            out[t] = {k: (row.get(k) or "") for k in COLUMNS}
            out[t]["type"] = t
    return out


def _pages_of(word):
    pages = [r["page_id"] for r in records() if word in r["tokens"]]
    seen, out = set(), []
    for p in pages:
        if p and p not in seen:
            seen.add(p)
            out.append(p)
    return out


def _write_vocabulary(voc, path=VOCAB_PATH):
    """Атомарная запись: сортировка по типу, чтобы diff был по одной строке."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".vocabulary-", suffix=".tsv")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS, delimiter="\t",
                               lineterminator="\n", extrasaction="ignore")
            w.writeheader()
            for t in sorted(voc):
                row = dict(voc[t])
                row["type"] = t
                w.writerow(row)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def save_entry(word, prefix="", core="", ending="", meaning="",
               confidence="unknown", source="", path=VOCAB_PATH):
    """Сохранить (или обновить) статью. Возвращает записанную строку."""
    word = (word or "").strip().lower()
    if not word or not all("a" <= c <= "z" for c in word):
        raise ValueError(f"слово должно быть из строчных латинских букв: {word!r}")
    if confidence not in CONFIDENCE:
        raise ValueError(f"уверенность должна быть из {CONFIDENCE}: {confidence!r}")
    if not (meaning or "").strip():
        confidence = "unknown"
    voc = vocabulary(path)
    voc[word] = {
        "type": word,
        "prefix": (prefix or "").strip().lower(),
        "core": (core or "").strip().lower(),
        "ending": (ending or "").strip().lower(),
        "meaning": (meaning or "").strip(),
        "confidence": confidence,
        "source": (source or "").strip(),
        "pages": ",".join(_pages_of(word)),
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    _write_vocabulary(voc, path)
    return voc[word]


def remove_entry(word, path=VOCAB_PATH):
    voc = vocabulary(path)
    if word in voc:
        del voc[word]
        _write_vocabulary(voc, path)
        return True
    return False


def split_suggestion(word):
    """(префикс, ядро, окончание) по инвентарю колеса — как заготовка, не решение."""
    pre = sorted((p for p in inventory.PRE_WHEEL if p), key=len, reverse=True)
    suf = sorted((s for s in inventory.SUF_WHEEL if s), key=len, reverse=True)
    for p in pre:
        if not word.startswith(p) or len(word) <= len(p):
            continue
        rest = word[len(p):]
        for s in suf:
            if s and rest.endswith(s) and len(rest) >= len(s):
                return p, rest[:-len(s)], s
        return p, rest, ""
    for s in suf:
        if s and word.endswith(s) and len(word) >= len(s):
            return "", word[:-len(s)], s
    return "", word, ""


def split_html(entry):
    """Разбор слова для показа: префикс·ядро·окончание."""
    if not entry:
        return ""
    parts = [(entry.get("prefix") or "", "pre"),
             (entry.get("core") or "", "core"),
             (entry.get("ending") or "", "suf")]
    return "·".join(f'<span class="{c}">{html.escape(p)}</span>'
                    for p, c in parts if p)


def glyphs(word):
    """EVA → глифы (через target.to_glyphs, единственную проекцию)."""
    return target.to_glyphs(word)


_MULTI = tuple(sorted(inventory.MULTI, key=len, reverse=True))


def glyph_units(word):
    """Слово как последовательность глифов: ``chol`` → ``["ch", "o", "l"]``.

    ``ch/sh/cth/ckh/cfh/cph`` — один глиф, а не два знака: резать слово между
    ``c`` и ``h`` нельзя, иначе разбор уезжает в другую единицу.
    """
    word = (word or "").lower()
    units, i = [], 0
    while i < len(word):
        for g in _MULTI:
            if word.startswith(g, i):
                units.append(g)
                i += len(g)
                break
        else:
            units.append(word[i])
            i += 1
    return units


def split_check(word, prefix="", core="", ending=""):
    """Проверить разбор: части складываются в слово и резы идут по глифам."""
    word = (word or "").lower()
    prefix = (prefix or "").strip().lower()
    core = (core or "").strip().lower()
    ending = (ending or "").strip().lower()
    units = glyph_units(word)
    bounds, pos = {0}, 0
    for g in units:
        pos += len(g)
        bounds.add(pos)
    cut1, cut2 = len(prefix), len(word) - len(ending)
    issues = []
    if prefix and not word.startswith(prefix):
        issues.append("префикс не с начала слова")
    if ending and not word.endswith(ending):
        issues.append("окончание не с конца слова")
    if prefix + core + ending != word:
        issues.append("части не складываются в слово")
    if cut1 > cut2:
        issues.append("префикс и окончание перекрываются")
    for cut in {cut1, cut2}:
        if 0 < cut < len(word) and cut not in bounds:
            start = 0
            for g in units:
                if start < cut < start + len(g):
                    issues.append(f"разрез внутри глифа «{g}»")
                    break
                start += len(g)
    marked = word
    for cut in sorted({c for c in (cut1, cut2) if 0 < c < len(word)}, reverse=True):
        marked = marked[:cut] + "|" + marked[cut:]
    return {"ok": not issues, "issues": issues, "units": units,
            "cut1": cut1, "cut2": cut2, "marked": marked}


def split_check_html(word, prefix="", core="", ending=""):
    """Строка «глифы / разрез» для карточки: видно, где режется слово."""
    if not (word or "").strip():
        return ""
    res = split_check(word, prefix, core, ending)
    spans = []
    start = 0
    for g in res["units"]:
        cls = "pre" if start < res["cut1"] else ("suf" if start >= res["cut2"] else "core")
        spans.append(f'<span class="{cls}">{html.escape(g)}</span>')
        start += len(g)
    if res["ok"]:
        verdict = '<span class="ok">резы по границам глифов</span>'
    else:
        verdict = '<span class="bad">' + "; ".join(
            html.escape(i) for i in res["issues"]) + "</span>"
    return (_STYLE + '<div class="v-card v-split">'
            f'<p>глифы: {"·".join(spans)} '
            f'· разрез: <code>{html.escape(res["marked"])}</code> · {verdict}</p></div>')


# --- показ слова -----------------------------------------------------------
_STYLE = """
<style>
.v-card{font:14px/1.45 Georgia,serif;max-width:900px}
.v-card table{border-collapse:collapse;margin:6px 0}
.v-card td,.v-card th{border-bottom:1px solid #ddd;padding:2px 8px;text-align:left}
.v-card .pre{color:#8a4b00}.v-card .core{color:#1d5c2e}.v-card .suf{color:#2b4b8a}
.v-card .unknown{color:#a33}
.v-card .dim{color:#777}
.v-card .ok{color:#1d5c2e}
.v-card .bad{color:#a33;font-weight:bold}
.v-card.v-split p{margin:4px 0}
.v-card code{background:#f4efe2;padding:0 3px}
</style>
"""


def word_card_html(word, line_type="paragraph"):
    """Карточка слова: частоты, позиции, соседи, примеры строк."""
    lt = line_type or None
    st = word_stats(word, line_type=lt)
    note = ""
    if not st["total"] and lt:
        st = word_stats(word, line_type=None)
        note = ('<p class="dim">В выбранных строках слова нет; '
                'счёт по всем строкам, включая подписи.</p>')
    if not st["total"]:
        return _STYLE + f'<div class="v-card">Слова <code>{html.escape(word)}</code> в тексте нет.</div>'
    voc = vocabulary()
    e = voc.get(word)
    parts = []
    parts.append(f'<div class="v-card"><h4>{html.escape(word)} '
                 f'<span class="dim">({glyphs(word)})</span></h4>')
    if e and e.get("meaning"):
        parts.append(f'<p>значение: <b>{html.escape(e["meaning"])}</b> '
                     f'<span class="dim">({CONFIDENCE_RU.get(e["confidence"], e["confidence"])}; '
                     f'{html.escape(e.get("source") or "без источника")})</span></p>')
    else:
        parts.append('<p class="dim">значение не назначено</p>')
    if e and (e.get("prefix") or e.get("core") or e.get("ending")):
        parts.append(f'<p>разбор: {split_html(e)}</p>')
    secs = ", ".join(f"{section_title(s)} {n}" for s, n in st["by_section"].most_common())
    pos = ", ".join(f"{k} {v}" for k, v in st["positions"].most_common())
    where = {"paragraph": "абзацы", "label": "подписи", None: "все строки"}
    parts.append(f'<p>всего <b>{st["total"]}</b>; на {len(st["pages"])} страницах; '
                 f'по разделам: {html.escape(secs)}; позиции: {html.escape(pos)}'
                 f' <span class="dim">({where.get(lt, lt)})</span></p>')
    if note:
        parts.append(note)
    if st["prev"]:
        parts.append("<p>перед словом: " + ", ".join(
            f"<code>{html.escape(w)}</code> {n}" for w, n in st["prev"].most_common(8)) + "</p>")
    if st["next"]:
        parts.append("<p>после слова: " + ", ".join(
            f"<code>{html.escape(w)}</code> {n}" for w, n in st["next"].most_common(8)) + "</p>")
    if st["lines"]:
        parts.append("<p>примеры:</p><table>")
        for r, i in st["lines"]:
            toks = r["tokens"]
            lo, hi = max(0, i - 3), min(len(toks), i + 4)
            frag = " ".join(
                f'<b>{html.escape(t)}</b>' if k == i else f'<span class="dim">{html.escape(t)}</span>'
                for k, t in enumerate(toks[lo:hi], start=lo))
            parts.append(f'<tr><td class="dim">{html.escape(r["line_id"] or "")}</td>'
                         f'<td>{frag}</td></tr>')
        parts.append("</table>")
    parts.append("</div>")
    return _STYLE + "".join(parts)


# --- показ строки ----------------------------------------------------------
def page_ids(section=None, line_type="paragraph"):
    out = []
    for r in records():
        if section and r["section"] != section:
            continue
        if line_type and r["line_type"] != line_type:
            continue
        if r["page_id"] not in out:
            out.append(r["page_id"])
    return out


def line_ids(section=None, page=None, line_type="paragraph"):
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


def gloss_line(line_id):
    """Строка, где каждое слово заменено значением (или ?слово)."""
    r = line_record(line_id)
    if not r:
        return ""
    voc = vocabulary()
    out = []
    for w in r["tokens"]:
        e = voc.get(w)
        if e and e.get("meaning"):
            out.append(e["meaning"])
        else:
            out.append("?" + w)
    return " ".join(out)


def render_line(line_id):
    """Оригинал, глифы, разбор и значение — рядом."""
    if not line_id:
        return _STYLE + '<div class="v-card">Строка не выбрана.</div>'
    r = line_record(line_id)
    if not r:
        return _STYLE + f'<div class="v-card">Строки {html.escape(line_id)} нет.</div>'
    voc = vocabulary()
    rows = []
    for w in r["tokens"]:
        e = voc.get(w)
        if e and e.get("meaning"):
            meaning = f'<b>{html.escape(e["meaning"])}</b>'
        else:
            meaning = '<span class="unknown">?</span>'
        split = split_html(e) or '<span class="dim">—</span>'
        rows.append(
            f'<tr><td><code>{html.escape(w)}</code></td>'
            f'<td><code>{html.escape(glyphs(w))}</code></td>'
            f'<td>{split}</td>'
            f'<td>{meaning}</td></tr>')
    head = (f'<div class="v-card"><h4>{html.escape(line_id)} '
            f'<span class="dim">({html.escape(r["page_id"] or "")}, '
            f'{html.escape(section_title(r["section"]))}, {r["line_type"]})</span></h4>')
    table = ("<table><tr><th>EVA</th><th>глифы</th><th>разбор</th>"
             "<th>значение</th></tr>" + "".join(rows) + "</table>")
    gloss = f'<p>чтение: {html.escape(gloss_line(line_id))}</p></div>'
    return _STYLE + head + table + gloss


# --- сравнение -------------------------------------------------------------
def available_corpora():
    return [(corpora.title(k), k) for k in corpora.keys() if corpora.exists(k)]


def label_tokens():
    if not LABELS_PATH.exists():
        return []
    with open(LABELS_PATH, encoding="utf-8", newline="") as f:
        return [(row.get("label") or "").strip().lower()
                for row in csv.DictReader(f, delimiter="\t")
                if (row.get("label") or "").strip()]


def comparison_rows(keys, include_labels=True, n=30000):
    """Таблица сравнения: рукопись, выбранные корпуса, подписи.

    Объёмы равные (30 000), кроме подписей: их всего несколько сотен слов,
    поэтому строка подписей — контекст, а не сравнение по объёму.
    """
    rows = []
    man = corpus.manuscript()
    rows.append(("Рукопись Войнича", C.metrics(corpus.sample(man, n)),
                 min(len(man), n)))
    # corpora.table возвращает (заголовок, метрики, токенов) и пропускает
    # корпуса, которых нет на диске.
    rows += [(t, m, k) for (t, m, k) in corpora.table(keys, n=n)]
    if include_labels:
        lab = label_tokens()
        if lab:
            rows.append(("Подписи (контекст)", C.metrics(lab), len(lab)))
    out = []
    for title, m, k in rows:
        row = {"корпус": title, "токенов": k}
        row.update({key: round(m[key], 3) for key in
                    ("types", "hapax", "length", "h2", "succ", "top10",
                     "within", "boundary")})
        out.append(row)
    return out


# --- ворота ----------------------------------------------------------------
def coverage(voc=None):
    """Покрытие словаря: типы и токены, назначенные и подтверждённые."""
    voc = voc if voc is not None else vocabulary()
    cnt = words()
    total_tokens = sum(cnt.values())
    total_types = len(cnt)
    assigned = {t for t, e in voc.items() if (e.get("meaning") or "").strip()}
    confirmed = {t for t in assigned
                 if (voc[t].get("confidence") or "") == "confirmed"}
    covered = sum(cnt[t] for t in assigned if t in cnt)
    covered_conf = sum(cnt[t] for t in confirmed if t in cnt)
    by_sec = []
    for sec in SECTION_ORDER:
        c = words(sec)
        tot = sum(c.values())
        cov = sum(c[t] for t in assigned if t in c)
        by_sec.append({"section": sec, "раздел": section_title(sec),
                       "токенов": tot, "покрыто": cov,
                       "покрытие, %": round(100 * cov / tot, 1) if tot else 0.0})
    return {
        "types_total": total_types,
        "types_assigned": len(assigned),
        "types_confirmed": len(confirmed),
        "tokens_total": total_tokens,
        "tokens_covered": covered,
        "tokens_confirmed": covered_conf,
        "type_share": len(assigned) / total_types if total_types else 0.0,
        "token_share": covered / total_tokens if total_tokens else 0.0,
        "confirmed_token_share": covered_conf / total_tokens if total_tokens else 0.0,
        "by_section": by_sec,
        "unassigned_tokens": total_tokens - covered,
    }


def gate(voc=None):
    """Финальный прогон: коридор ядра + покрытие словаря. Числа не правятся руками."""
    voc = voc if voc is not None else vocabulary()
    core = target.check(corpus.manuscript())  # 7 мер, глифы, CORE_BAND
    cov = coverage(voc)
    checks = [
        {"что": "все семь мер рукописи в CORE_BAND",
         "факт": "да" if core["ok"] else "нет: " + ", ".join(core["failed"]),
         "надо": "все семь", "ок": core["ok"]},
        {"что": "внешне подтверждённых типов (ADR-0010)",
         "факт": str(cov["types_confirmed"]),
         "надо": f"≥ {GATE['confirmed_types']}",
         "ок": cov["types_confirmed"] >= GATE["confirmed_types"]},
        {"что": "подтверждённые типы покрывают токены (ADR-0010)",
         "факт": f"{100 * cov['confirmed_token_share']:.1f}%",
         "надо": f"≥ {100 * GATE['confirmed_token_share']:.0f}%",
         "ок": cov["confirmed_token_share"] >= GATE["confirmed_token_share"]},
    ]
    return {"ok": all(c["ок"] for c in checks), "checks": checks,
            "core": core, "coverage": cov}


def gate_html(result=None):
    """Таблица ворот: что проверено, что вышло, порог, вердикт."""
    r = result or gate()
    cov = r["coverage"]
    colour = "#1d5c2e" if r["ok"] else "#a33"
    parts = [_STYLE, '<div class="v-card">',
             f'<h3 style="color:{colour}">Ворота словаря: '
             f'{"ПРОЙДЕНЫ" if r["ok"] else "НЕ ПРОЙДЕНЫ"}</h3>',
             "<table><tr><th>проверка</th><th>факт</th><th>порог</th><th></th></tr>"]
    for c in r["checks"]:
        parts.append(f'<tr><td>{html.escape(c["что"])}</td>'
                     f'<td>{html.escape(c["факт"])}</td>'
                     f'<td>{html.escape(c["надо"])}</td>'
                     f'<td>{"ок" if c["ок"] else "НЕТ"}</td></tr>')
    parts.append("</table>")
    parts.append(
        f'<p>Назначено: <b>{cov["types_assigned"]}</b> из {cov["types_total"]} типов '
        f'({100 * cov["type_share"]:.1f}%), покрывают <b>{cov["tokens_covered"]}</b> '
        f'из {cov["tokens_total"]} токенов ({100 * cov["token_share"]:.1f}%). '
        f'Не назначено токенов: {cov["unassigned_tokens"]}.</p>')
    parts.append("<p>Коридор ядра на рукописи (не меняется от правок словаря):</p><table>"
                 "<tr><th>мера</th><th>значение</th><th>коридор</th><th></th></tr>")
    for row in r["core"]["rows"]:
        parts.append(f'<tr><td>{row["key"]}</td><td>{row["value"]:.3f}</td>'
                     f'<td>{row["lo"]:.2f}–{row["hi"]:.2f}</td>'
                     f'<td>{"ок" if row["ok"] else "НЕТ"}</td></tr>')
    parts.append("</table>")
    parts.append("<p>Покрытие по разделам:</p><table>"
                 "<tr><th>раздел</th><th>токенов</th><th>покрыто</th><th>%</th></tr>")
    for row in cov["by_section"]:
        parts.append(f'<tr><td>{html.escape(row["раздел"])}</td><td>{row["токенов"]}</td>'
                     f'<td>{row["покрыто"]}</td><td>{row["покрытие, %"]:.1f}</td></tr>')
    parts.append("</table></div>")
    return "".join(parts)


# --- запуск ----------------------------------------------------------------
def status():
    """Строка состояния: где мы, что открыто, сколько решений."""
    voc = vocabulary()
    man = corpus.manuscript()
    assigned = sum(1 for e in voc.values() if (e.get("meaning") or "").strip())
    in_docker = os.path.exists("/.dockerenv")
    mode = "docker" if in_docker else "локальный .venv"
    return (f"режим: {mode}; репозиторий: {REPO}\n"
            f"рукопись: {len(man)} токенов, {len(set(man))} типов; "
            f"словарь: {len(voc)} статей, из них со значением {assigned}\n"
            f"решения: {VOCAB_PATH}")
