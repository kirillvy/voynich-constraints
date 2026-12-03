"""Единственный загрузчик текстов для всех скриптов проекта.

Правило проекта (AGENTS.md, правило 1-2): рукопись и корпуса читаются только отсюда,
одной нормализацией и с одинаковой отсечкой издательской обвязки. Раньше два скрипта
резали маркеры по-разному, и таблицы сравнения расходились на 29% по типам.

    man  = corpus.manuscript()          # рукопись, список токенов
    toks = corpus.file("../data/dante.txt")
"""
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in os.sys.path:
    os.sys.path.insert(0, _HERE)
import report as rep  # вывод

START = ("*** START OF", "INCOMINCIASI IL LIBRO DE LA COCINA")
END = ("*** END OF", "End of Project Gutenberg")

def _root():
    d = _HERE
    while d != os.path.dirname(d) and not os.path.isdir(os.path.join(d, "data")):
        d = os.path.dirname(d)
    return d

ROOT = _root()

_DIRS = ("third_party", "corpora", "annotations", "notes")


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
LABELS = "labels.tsv"
MEDLAT = "medlat.txt"
ANTIDOT = "antidot.txt"
SIMON_NAMES = "simon_names.tsv"
SUMMA = "summa_perfectionis.txt"
EMLAP = "emlap.txt"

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

def file(name, cut=True):
    """Токены файла: нижний регистр, u/v и i/j сведены, только буквы EVA-алфавита."""
    _p = path(name)
    if not os.path.exists(_p):
        raise FileNotFoundError(
            "%s нет на диске. Тексты корпусов не лежат в репозитории (см. data/SOURCES.md); "
            "соберите их: python3 scripts/corpora/fetch_all.py" % name)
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
    from metrics import norm  # ленивый импорт: metrics тянет syllables → layout
    return [w for w in (norm(x) for x in t.split()) if w]

def manuscript(lines=False):
    """Рукопись: абзацные строки из data/eva_lines.jsonl.

    lines=True — список строк (как в ZL); иначе плоский список токенов.
    Части слов, попавшие в line_type != paragraph (подписи и т.п.), сюда не входят.
    """
    import syllables as S
    pages = S.load_manuscript()
    if lines:
        return [p for p in pages.values()]
    return [w for p in pages.values() for w in p]

def sample(toks, n):
    """Первые n токенов (правило равных объёмов)."""
    return toks[:n]


if __name__ == "__main__":
    man = manuscript()
    rep.note("рукопись:", len(man), "токенов,", len(set(man)), "типов,", len(manuscript(True)), "строк")
    for f in ("data/pliny.txt", "data/dante.txt"):
        t = file(f)
        print(f, len(t), "токенов,", len(set(t)), "типов")
