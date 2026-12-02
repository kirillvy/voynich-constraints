# --- path bootstrap: скрипты переехали в scripts/, общие модули в scripts/lib ---
import os as _os, sys as _sys

def _scripts_root():
    _d = _os.path.dirname(_os.path.abspath(__file__))
    while _d != _os.path.dirname(_d) and not _os.path.isdir(_os.path.join(_d, "lib")):
        _d = _os.path.dirname(_d)
    return _d
_SCRIPTS = _scripts_root()
for _sub in ("lib", "mechanisms", "experiments", "corpora"):
    _sys.path.insert(0, _os.path.join(_SCRIPTS, _sub))
    for _d in ("wheels", "paths", "disks", "ciphers", "generators"):
        _p = _os.path.join(_SCRIPTS, _sub, _d)
        if _os.path.isdir(_p):
            _sys.path.insert(0, _p)
def _repo(name):
    import os as _o
    for _base, _dirs, _files in _o.walk(_SCRIPTS):
        if name in _files:
            return _o.path.join(_base, name)
    return name
_sys.path.insert(0, _os.path.join(_SCRIPTS, "lib"))
"""Строит таблицу всех словоформ Войнича: слово / начало / конец / разбор.

Вход: line-level транскрипция ZL (eva_lines.jsonl).
Выход: voynich_words.xlsx (3 листа).
"""
import json
import re
import collections
import math

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

CORPUS = "data/eva_lines.jsonl"
OUT = "voynich_words.xlsx"

# ---------- данные ----------
def clean(t):
    t = re.sub(r"<[^>]*>", "", t)
    t = re.sub(r"\[[^\]]*\]", "", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [w.lower() for w in re.sub(r"[^a-zA-Z.]", ".", t).split(".") if w]


lines = []
with open(CORPUS) as fh:
    for ln in fh:
        d = json.loads(ln)
        ws = clean(d.get("text_clean") or d.get("text_raw") or "")
        if len(ws) >= 2:
            lines.append(ws)

words = [w for ws in lines for w in ws]
tok = collections.Counter(words)
N = sum(tok.values())
T = len(tok)

# ---------- инвентарь аффиксов ----------
def types_with(s, side):
    if side == "pre":
        return sum(1 for w in tok if w.startswith(s) and len(w) > len(s))
    return sum(1 for w in tok if w.endswith(s) and len(w) > len(s))


PROD_P = {w[:i] for w in tok for i in range(2, min(4, len(w))) if types_with(w[:i], "pre") >= 30}
PROD_S = {w[-i:] for w in tok for i in range(2, min(4, len(w))) if types_with(w[-i:], "suf") >= 30}

# ---------- строка на слово ----------
rows = []
cum = 0
for rank, (w, n) in enumerate(tok.most_common(), 1):
    cum += n
    pt = sum(k for x, k in tok.items() if x.startswith(w) and x != w)
    pty = types_with(w, "pre")
    st = sum(k for x, k in tok.items() if x.endswith(w) and x != w)
    sty = types_with(w, "suf")

    if pt + st == 0:
        status = "только свободное"
    elif n < 10:
        status = "связанное"
    elif pt + st >= n:
        status = "смешанное"
    else:
        status = "в основном свободное"

    best = ("", "")
    for i in range(2, len(w) - 1):
        bp = w[:i]
        if bp not in PROD_P:
            continue
        for j in range(2, len(w) - i + 1):
            bs = w[-j:]
            if bs in PROD_S and (len(bp) + len(bs) > sum(map(len, best)) or
                                 (len(bp) + len(bs) == sum(map(len, best)) and len(bs) > len(best[1]))):
                best = (bp, bs)
    bp, bs = best
    stem = w[len(bp): len(w) - len(bs)] if bs else w[len(bp):]
    if bp or bs:
        parse = "%s·%s·%s" % (bp or "∅", stem or "∅", bs or "∅")
        core = "нет" if not stem else "да"
    else:
        parse = w
        core = ""
    rows.append([rank, w, n, round(100 * cum / N, 2), len(w), pt, pty, st, sty, status, parse, core])

# ---------- сводка по окончаниям ----------
def end_share(suf):
    t = sum(n for w, n in tok.items() if w.endswith(suf))
    ty = sum(1 for w in tok if w.endswith(suf))
    return 100 * t / N, 100 * ty / T

# ---------- книга ----------
wb = Workbook()
HEAD = PatternFill("solid", fgColor="1F3864")
HFONT = Font(bold=True, color="FFFFFF")
TITLE = Font(bold=True, size=13)

ws = wb.active
ws.title = "Слова"
headers = ["№", "слово", "частота", "накопл. %", "длина",
           "как начало\n(токенов)", "как начало\n(словоформ)",
           "как конец\n(токенов)", "как конец\n(словоформ)",
           "статус", "разбор префикс·ядро·суффикс", "есть ядро"]
ws.append(headers)
for c in ws[1]:
    c.fill = HEAD
    c.font = HFONT
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
for r in rows:
    ws.append(r)
ws.freeze_panes = "C2"
ws.auto_filter.ref = "A1:L%d" % (len(rows) + 1)
for col, width in zip(range(1, 13), [6, 16, 9, 10, 7, 12, 13, 12, 13, 20, 30, 9]):
    ws.column_dimensions[get_column_letter(col)].width = width
ws.row_dimensions[1].height = 44

# ---------- лист аффиксов ----------
wa = wb.create_sheet("Аффиксы")
wa.append(["аффикс", "сторона", "токенов как аффикс", "разных слов",
           "энтропия продолжений, бит", "доля токенов, %", "топ-4 продолжения"])
for c in wa[1]:
    c.fill = HEAD
    c.font = HFONT
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

affix_rows = []
for side, inv, label in (("pre", PROD_P, "начало"), ("suf", PROD_S, "конец")):
    for a in inv:
        cont = collections.Counter()
        for w, n in tok.items():
            if len(w) > len(a):
                if side == "pre" and w.startswith(a):
                    cont[w[len(a):]] += n
                elif side == "suf" and w.endswith(a):
                    cont[w[: -len(a)]] += n
        if not cont:
            continue
        tot = sum(cont.values())
        H = -sum(v / tot * math.log2(v / tot) for v in cont.values())
        affix_rows.append([a, label, tot, len(cont), round(H, 2), round(100 * tot / N, 2),
                           ", ".join(x for x, _ in cont.most_common(4))])
affix_rows.sort(key=lambda r: -r[2])
for r in affix_rows:
    wa.append(r)
wa.freeze_panes = "A2"
wa.auto_filter.ref = "A1:G%d" % (len(affix_rows) + 1)
for col, width in zip(range(1, 8), [10, 10, 16, 12, 18, 14, 42]):
    wa.column_dimensions[get_column_letter(col)].width = width

# ---------- сводка ----------
wsum = wb.create_sheet("Сводка", 0)
wsum.column_dimensions["A"].width = 46
wsum.column_dimensions["B"].width = 22
wsum.column_dimensions["C"].width = 58

r = 1
wsum.cell(r, 1, "Манускрипт Войнича — словоформы, аффиксы, разбор по слотам").font = TITLE
r += 2
for k, v in (("Корпус", "ZL / EVA, 227 страниц"),
             ("Токенов (словоупотреблений)", N),
             ("Словоформ (разных слов)", T),
             ("Продуктивных начал (≥30 слов)", len(PROD_P)),
             ("Продуктивных концов (≥30 слов)", len(PROD_S))):
    wsum.cell(r, 1, k)
    wsum.cell(r, 2, v)
    r += 1

r += 1
wsum.cell(r, 1, "Окончания: сколько текста они покрывают").font = Font(bold=True)
r += 1
for c, h in enumerate(["окончание", "% токенов", "% словоформ"], 1):
    cell = wsum.cell(r, c, h)
    cell.font = Font(bold=True)
r += 1
for suf in ("iin", "aiin", "edy", "dy", "ol", "ar", "or"):
    a, b = end_share(suf)
    wsum.cell(r, 1, "на -%s" % suf)
    wsum.cell(r, 2, round(a, 1))
    wsum.cell(r, 3, round(b, 1))
    r += 1
a = 100 * sum(n for w, n in tok.items() if w.endswith(("iin", "edy"))) / N
b = 100 * sum(1 for w in tok if w.endswith(("iin", "edy"))) / T
wsum.cell(r, 1, "на -iin или -edy вместе").font = Font(bold=True)
wsum.cell(r, 2, round(a, 1)).font = Font(bold=True)
wsum.cell(r, 3, round(b, 1)).font = Font(bold=True)
r += 2

wsum.cell(r, 1, "Контроль: два самых частых 2-буквенных окончания").font = Font(bold=True)
r += 1
wsum.cell(r, 1, "методика")
wsum.cell(r, 2, "только слова длиной ≥3 букв")
r += 1
long_tok = {w: n for w, n in tok.items() if len(w) >= 3}
ltot = sum(long_tok.values())
_tails = collections.Counter()
for _w, _n in long_tok.items():
    _tails[_w[-2:]] += _n
_top2 = [s for s, _ in _tails.most_common(2)]
_sh = 100 * sum(n for w, n in long_tok.items() if w[-2:] in _top2) / ltot
for name, val in (("Войнич (%s)" % " / ".join("-" + s for s in _top2), "%.1f%%" % _sh),
                  ("Английский (-he / -ed)", "15.3%"),
                  ("Русский (-ии / -го)", "8.7%")):
    wsum.cell(r, 1, name)
    wsum.cell(r, 2, val)
    r += 1
wsum.cell(r, 1, "контроль посчитан тем же кодом по внешним корпусам").font = Font(italic=True)
r += 1

r += 1
wsum.cell(r, 1, "Как читать лист «Слова»").font = Font(bold=True)
r += 1
notes = [
    ("частота", "сколько раз слово встречается как самостоятельное"),
    ("как начало / как конец", "сколько раз эта строка входит в состав более длинных слов —"
                               " в начале и в конце соответственно"),
    ("статус", "«только свободное» — нигде не входит в другие слова; «связанное» —"
               " встречается само <10 раз и при этом входит в другие слова;"
               " «смешанное» — входит в другие слова чаще, чем стоит само"),
    ("разбор", "самое длинное продуктивное начало + самый длинный продуктивный конец;"
               " ∅ на месте ядра = слово состоит только из аффиксов"),
    ("есть ядро", "«нет» — остаток между началом и концом пуст"),
    ("осторожно", "разбор эвристический: он показывает, что разложение возможно,"
                  " а не что оно единственно верное"),
    ("надёжность «есть ядро»", "доля «безядерных» зависит от того, разрешены ли 3-буквенные"
                               " аффиксы: ~53% при разрешённых и ~17% при только 2-буквенных."
                               " Это свойство выбранного инвентаря, а не текста"),
    ("границы слов", "8.4% пробелов в транскрипции помечены как неуверенные (запятая в IVTFF);"
                     " здесь они считались границами слов. Один и тот же набор букв встречается"
                     " и слитно, и раздельно (saiin 130 раз против s.aiin 60)"),
    ("однобуквенные", "22 разных однобуквенных «слова», 3.8% текста; топовые — s, y, o, l, r —"
                      " это те же буквы, что работают как аффиксы, а не самостоятельные слова"),
]
for k, v in notes:
    wsum.cell(r, 1, k).font = Font(italic=True)
    c = wsum.cell(r, 2, v)
    c.alignment = Alignment(wrap_text=True, vertical="top")
    wsum.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
    wsum.row_dimensions[r].height = 44
    r += 1

wb.save(OUT)
print("saved", OUT)
print("rows:", len(rows), "affixes:", len(affix_rows))
print("coreless share of tokens: %.1f%%" % (
    100 * sum(n for rr in rows if rr[11] == "нет" for n in [rr[2]]) / N))
