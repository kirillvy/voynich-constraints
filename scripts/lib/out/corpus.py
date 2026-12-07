"""Единственный загрузчик текстов для всех скриптов проекта.

Правило проекта (AGENTS.md, правило 1-2): рукопись и корпуса читаются только отсюда,
одной нормализацией и с одинаковой отсечкой издательской обвязки. Раньше два скрипта
резали маркеры по-разному, и таблицы сравнения расходились на 29% по типам.

    man  = corpus.manuscript()          # рукопись, список токенов
    toks = corpus.file("../data/dante.txt")
"""
import os

from scripts.lib.out import report as rep  # вывод

START = ("*** START OF", "INCOMINCIASI IL LIBRO DE LA COCINA")
END = ("*** END OF", "End of Project Gutenberg")

from scripts import REPO as ROOT  # корень репозитория

_DIRS = ("third_party", "corpora", "images", "words", "external", "notes")


# Имена файлов данных. Скрипты передают эти константы, а не строки.
EVA_LINES = "eva_lines.jsonl"
CUCINA = "cucina.txt"
PLINY = "pliny.txt"
MARTINO = "martino_clean.txt"
LATIN = "latin.txt"
CATO = "cato.txt"
MARTINO_EPUB = "martino_epub.txt"
MEDIT = "medit.txt"
DANTE = "dante.txt"
TRACTATUS = "tractatus.txt"
MANILIUS = "manilius.txt"
PLANT_IDENTIFICATIONS = "plant_identifications.tsv"
VATNE_NAMES = "vatne_names.tsv"
CRIB_ANCHORS = "crib_anchors.tsv"
MED_ENG = "quinte_essence.txt"
ALMAGESTI = "almagesti_minor.txt"
DECOMPOSITIONS = "decompositions.tsv"
TWO_COOKERY_BOOKS = "two_cookery_books.txt"
OSWALD_TYROL = "oswald_tyrol.txt"
LANGE_LATIN = "lange_epistolae.txt"
BONVESIN = "bonvesin.txt"
MIDDLE_ENGLISH = "middle_english.txt"
MHG_PARZIVAL = "mhg_parzival.txt"

LABELS = "labels.tsv"
MEDLAT = "medlat.txt"
ANTIDOT = "antidot.txt"
SIMON_NAMES = "simon_names.tsv"
SUMMA = "summa_perfectionis.txt"
EMLAP = "emlap.txt"
HEBREW = "tanach_hebrew.txt"
TIMM = "timm_selfcitation.txt"

def path(name):
    """Путь к файлу данных.

    Понимает и старые имена ("data/pliny.txt"), и короткие ("pliny"): файл ищется
    в data/<каталог>/ по базовому имени. Это позволяет раскладывать data/ по папкам,
    не переписывая скрипты.
    """
    if os.path.isabs(name) and os.path.exists(name):
        return name
    if os.path.exists(name):
        return name
    base = os.path.basename(name)
    for d in _DIRS:
        cand = os.path.join(ROOT, "data", d, base)
        if os.path.exists(cand):
            return cand
    return os.path.join(ROOT, name)

def file(name, cut=True, lines=False):
    """Токены файла: нижний регистр, u/v и i/j сведены, только буквы EVA-алфавита.

    lines=True — вернуть не плоский список, а список строк (как `manuscript(lines=True)`):
    нужно, чтобы анализ мог отделить пары «внутри строки» от пар «между строками».
    """
    _p = path(name)
    if not os.path.exists(_p):
        raise FileNotFoundError(
            f"{name} нет на диске. Тексты корпусов не лежат в репозитории (см. data/SOURCES.md); "
            "соберите их: ./run -m scripts.corpora.fetch_all")
    t = open(_p, encoding="utf-8", errors="ignore").read()
    if cut:
        for m in START:
            i = t.find(m)
            if i >= 0:
                t = t[t.find("\n", i) + 1:]
        for m in END:
            i = t.find(m)
            if i >= 0:
                t = t[:i]
                break
    from scripts.lib.core.metrics import (
        norm,  # ленивый импорт: metrics тянет syllables → layout
    )
    if lines:
        return [[w for w in (norm(x) for x in line.split()) if w]
                for line in t.splitlines()]
    return [w for w in (norm(x) for x in t.split()) if w]

def manuscript_records():
    """Строки рукописи как записи: line_id, page_id, section, line_type, tokens.

    Единственная разборка ZL на строки. Ею пользуются `manuscript()`,
    `syllables.load_manuscript()` и IDE (ADR-0013), чтобы ноутбук показывал
    ровно те же токены, что считает канон.
    """
    import json as _json
    import re as _re

    from scripts.lib.text.regexes import PUNCT, TAGS

    out = []
    with open(path(EVA_LINES), encoding="utf-8") as f:
        for line in f:
            r = _json.loads(line)
            t = TAGS.sub(" ", r.get("text_clean") or "")
            toks = [x.strip().lower() for x in PUNCT.split(t)]
            out.append({
                "line_id": r.get("line_id"),
                "page_id": r.get("page_id"),
                "section": r.get("section"),
                "line_type": r.get("line_type"),
                "tokens": [x for x in toks if x and _re.fullmatch(r"[a-z]+", x)],
            })
    return out

def manuscript(lines=False):
    """Рукопись: абзацные строки из data/eva_lines.jsonl.

    lines=True — список строк (как в ZL); иначе плоский список токенов.
    Части слов, попавшие в line_type != paragraph (подписи и т.п.), сюда не входят.
    """
    pages = {}
    for r in manuscript_records():
        if r["line_type"] != "paragraph":
            continue
        pages.setdefault(r["page_id"], []).extend(r["tokens"])
    if lines:
        return list(pages.values())
    return [w for p in pages.values() for w in p]

def manuscript_lines():
    """Настоящие строки рукописи (line_id), а не страницы.

    `manuscript(lines=True)` отдаёт страницы: так исторически собирались
    доказательства (ADR-0010), и менять это молча нельзя — числа в отчётах
    привязаны к страницам. Для анализа позиции в строке нужны строки ZL:
    4 129 абзацных строк, медиана 9 слов.
    """
    from collections import OrderedDict

    lines: OrderedDict[str, list[str]] = OrderedDict()
    for r in manuscript_records():
        if r["line_type"] != "paragraph":
            continue
        lines.setdefault(r["line_id"], []).extend(r["tokens"])
    return [line for line in lines.values() if line]


def sample(toks, n):
    """Первые n токенов (правило равных объёмов)."""
    return toks[:n]


def vocabulary(name="vocabulary.tsv"):
    """Статьи словаря рукописи: тип → строка TSV (поля как строки).

    Одно чтение на весь проект: ноутбуки и скрипты берут словарь отсюда,
    а не разбирают TSV по-своему. Дубли типа — ошибка данных, а не «побеждает
    последний»: иначе разбор молча меняется от порядка строк.
    """
    import csv

    f = name if os.path.isabs(str(name)) else path(name)
    out = {}
    with open(f, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            t = (row.get("type") or "").strip().lower()
            if not t:
                continue
            if t in out:
                raise ValueError(f"тип {t!r} встречается в {f} дважды")
            out[t] = {k: (v or "") for k, v in row.items() if k}
            out[t]["type"] = t
    return out


if __name__ == "__main__":
    man = manuscript()
    rep.note("рукопись:", len(man), "токенов,", len(set(man)), "типов,", len(manuscript(True)), "строк")
    for f in ("data/pliny.txt", "data/dante.txt"):
        t = file(f)
        print(f, len(t), "токенов,", len(set(t)), "типов")
