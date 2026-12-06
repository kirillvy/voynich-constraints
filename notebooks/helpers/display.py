"""Показ: карточка слова, срез строки, разбор и прогресс.

HTML собирается здесь, чтобы ноутбук не обрастал разметкой. Числа берутся
из `records`/`progress`; своих формул в этом модуле нет.
"""
from __future__ import annotations

import html

from notebooks.helpers.config import CONFIDENCE_RU
from notebooks.helpers.records import (
    containing,
    line_record,
    section_title,
    type_meta,
    word_stats,
)
from notebooks.helpers.storage import vocabulary
from notebooks.helpers.styles import STYLE as _STYLE
from notebooks.helpers.syllables import (
    decompose,
    glyphs,
    learned_units,
    split_check,
    split_text,
)


def split_html(entry):
    """Разбор слова для показа: префикс·ядро·окончание."""
    if not entry:
        return ""
    parts = [(entry.get("prefix") or "", "pre"),
             (entry.get("core") or "", "core"),
             (entry.get("ending") or "", "suf")]
    return "·".join(f'<span class="{c}">{html.escape(p)}</span>'
                    for p, c in parts if p)


def split_check_html(word, prefix="", core="", ending="", voc=None):
    """Строка «глифы / разрез» для карточки: видно, где режется слово.

    Если жадный разбор по размеченным слогам отличается, он показан отдельно —
    это подсказка, а не запрет: человек может резать иначе.
    """
    if not (word or "").strip():
        return ""
    res = split_check(word, prefix, core, ending, voc=voc)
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
    extra = ""
    if res["hint"] and res["hint"] != split_text((prefix, core, ending)):
        extra = (f' · <span class="warn">жадный разбор: '
                 f'<code>{html.escape(res["hint"])}</code></span>')
    if res["segments"]:
        extra += (f' · <span class="dim">слоги: '
                  f'<code>{html.escape("·".join(res["segments"]))}</code></span>')
    return (_STYLE + '<div class="v-card v-split">'
            f'<p>глифы: {"·".join(spans)} '
            f'· разрез: <code>{html.escape(res["marked"])}</code> · {verdict}{extra}</p></div>')


def _similar_html(word, syllables, line_type: str | None, limit=8):
    """Таблицы «кто ещё содержит это слово / его слог»."""
    meta = type_meta(line_type or "")
    fragments = [("слово", word)]
    fragments += [(f"слог {p}", p) for p in syllables if p and p != word]
    blocks = []
    for label, frag in fragments:
        rows = containing(frag, line_type=line_type, exclude={word})
        if not rows:
            continue
        total = len(rows)
        block = [
            (f'<p>содержат {label} <code>{html.escape(frag)}</code> '
            f'<span class="dim">— типов: {total}; показаны {min(limit, total)}</span></p>'),
            ("<table><tr><th>слово</th><th>частота</th><th>разделы</th>"
            "<th>страницы</th></tr>"),
        ]
        for w, n in rows[:limit]:
            m = meta.get(w, {})
            secs = ", ".join(section_title(s) for s in sorted(m.get("sections", ())))
            pages = sorted(m.get("pages", ()))
            page_txt = ", ".join(pages[:4]) + (" …" if len(pages) > 4 else "")
            block.append(
                f'<tr><td><code>{html.escape(w)}</code></td><td>{n}</td>'
                f'<td>{html.escape(secs)}</td><td>{html.escape(page_txt)}</td></tr>')
        block.append("</table>")
        blocks.append("".join(block))
    return "".join(blocks)


def word_card_html(word, line_type: str | None = "paragraph", voc=None, syllables=None):
    """Карточка слова: разбор, похожие формы, частоты и примеры строк."""
    lt = line_type or None
    st = word_stats(word, line_type=lt)
    note = ""
    if not st["total"] and lt:
        st = word_stats(word, line_type=None)
        note = ('<p class="dim">В выбранных строках слова нет; '
                'счёт по всем строкам, включая подписи.</p>')
    if not st["total"]:
        return _STYLE + f'<div class="v-card">Слова <code>{html.escape(word)}</code> в тексте нет.</div>'
    voc = voc if voc is not None else vocabulary()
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
    seg = decompose(word, learned_units(voc))
    if seg:
        parts.append(f'<p class="ok">собирается из слогов: '
                     f'<code>{html.escape("·".join(seg))}</code></p>')
    else:
        parts.append('<p class="dim">целиком из размеченных слогов пока не собирается</p>')
    if syllables is None:
        syllables = ((e or {}).get("prefix"), (e or {}).get("core"),
                     (e or {}).get("ending"))
    syllables = [s for s in syllables if s]
    similar = _similar_html(word, syllables, lt)
    if similar:
        parts.append("<h4>Похожие слова</h4>"
                     '<p class="dim">Не контекст: другие формы с этим словом '
                     "или его слогом. Частота — в выбранном слое строк.</p>")
        parts.append(similar)
    secs = ", ".join(f"{section_title(s)} {n}" for s, n in st["by_section"].most_common())
    pos = ", ".join(f"{k} {v}" for k, v in st["positions"].most_common())
    where = {"paragraph": "абзацы", "label": "подписи", None: "все строки"}
    parts.append(f'<p>всего <b>{st["total"]}</b>; на {len(st["pages"])} страницах; '
                 f'в {len(st["by_section"])} разделах; по разделам: {html.escape(secs)}; '
                 f'позиции: {html.escape(pos)}'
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


def gloss_line(line_id, voc=None):
    """Строка, где каждое слово заменено значением (или ?слово)."""
    r = line_record(line_id)
    if not r:
        return ""
    voc = voc if voc is not None else vocabulary()
    out = []
    for w in r["tokens"]:
        e = voc.get(w)
        if e and e.get("meaning"):
            out.append(e["meaning"])
        else:
            out.append("?" + w)
    return " ".join(out)


def render_line(line_id, voc=None):
    """Оригинал, глифы, разбор и значение — рядом."""
    if not line_id:
        return _STYLE + '<div class="v-card">Строка не выбрана.</div>'
    r = line_record(line_id)
    if not r:
        return _STYLE + f'<div class="v-card">Строки {html.escape(line_id)} нет.</div>'
    voc = voc if voc is not None else vocabulary()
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
    gloss = f'<p>чтение: {html.escape(gloss_line(line_id, voc=voc))}</p></div>'
    return _STYLE + head + table + gloss
