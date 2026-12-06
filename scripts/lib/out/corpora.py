"""Единый реестр корпусов проекта.

Зачем: один и тот же эксперимент должен всегда идти по одним и тем же текстам,
а списки в скриптах расходились (13 корпусов в compare.py, 10 в baseline.py,
6 в glyph_rebase.py). Теперь набор задаётся ключами реестра.

    from scripts.lib.out import corpora
    toks  = corpora.load("cucina")            # все токены
    toks  = corpora.load("cucina", n=30000)   # ровно 30 000 (правило равных объёмов)
    rows  = corpora.table(["cucina", "pliny"]) # [(заголовок, метрики), ...]
    for title, key in corpora.pairs(): ...     # канонический порядок сравнения

Добавить корпус: строка в CORPORA (ключ, файл в data/) — и он появится во всех
таблицах, которые используют `pairs()`. Файл ищется через corpus.path().
"""
import os

from scripts.lib.core import metrics as C
from scripts.lib.out import corpus

# ключ → заголовок в таблицах, файл, семья, примечание
CORPORA = {
    "manuscript": {"title": "Рукопись Войнича", "file": None, "family": "рукопись",
                       "note": "34 960 токенов, 7 045 типов"},
    "martino":    {"title": "Martino (изд.)", "file": "martino_clean.txt", "family": "венетский",
                       "note": "издание Faccioli 1966"},
    "frati":      {"title": "Frati (венец.)", "file": "frati.txt", "family": "венетский",
                       "note": "издание 1899 г."},
    "cucina":     {"title": "Cucina", "file": "cucina.txt", "family": "венетский",
                       "note": "издание 1863 г."},
    "dante":      {"title": "Данте", "file": "dante.txt", "family": "итальянский",
                       "note": "Gutenberg #1000"},
    "occit":      {"title": "Окситан", "file": "occit.txt", "family": "окситанский",
                       "note": "livre des sorts"},
    "latin":      {"title": "Цезарь", "file": "latin.txt", "family": "латынь",
                       "note": "классическая проза"},
    "pliny":      {"title": "Плиний", "file": "pliny.txt", "family": "латынь",
                       "note": "естественная история"},
    "cato":       {"title": "Катон", "file": "cato.txt", "family": "латынь",
                       "note": "de agri cultura"},
    "tractatus":  {"title": "Tractatus", "file": "tractatus.txt", "family": "латынь",
                       "note": "травник, Egerton 747"},
    "manilius":   {"title": "Манилий", "file": "manilius.txt", "family": "латынь",
                       "note": "астрологическая поэма, The Latin Library"},
    "almagesti":  {"title": "Альмагест малый", "file": "almagesti_minor.txt", "family": "латынь",
                       "note": "анонимное сокращение Альмагеста, ancientlibrary.net (Perseus, CC BY-SA)"},
    "summa":      {"title": "Сумма совершенства", "file": "summa_perfectionis.txt",
                       "family": "латынь", "note": "алхимия, издание Newman"},
    "emlap":      {"title": "EMLAP", "file": "emlap.txt", "family": "латынь",
                       "note": "алхимия 1515–1648"},
    "emlap_early": {"title": "EMLAP ранняя", "file": "emlap_early.txt", "family": "латынь",
                        "note": "только тексты ≤1540"},
    "medit":      {"title": "medit", "file": "medit.txt", "family": "итальянский",
                       "note": "ALTO, рукописи"},
    "medlat":     {"title": "medlat", "file": "medlat.txt", "family": "латынь",
                       "note": "ALTO, рукописи"},
    "surzhyk":    {"title": "Суржик", "file": "surzhyk.txt", "family": "смесь",
                       "note": "наш синтетический контроль"},
    "lorem":      {"title": "Lorem", "file": "lorem.txt", "family": "латынь",
                       "note": "заполнитель"},
}

# канонический порядок таблиц сравнения (как в results/numbers/baseline/compare.md)
ORDER = ("martino", "frati", "dante", "occit", "cucina", "summa", "latin",
         "tractatus", "medit", "medlat", "pliny", "emlap", "surzhyk")

# набор по умолчанию для «быстрых» прогонов
DEFAULT = ("cucina", "pliny", "medit", "martino")

def keys():
    return list(ORDER)

def pairs(keys=None):
    """[(заголовок, ключ), ...] в каноническом порядке."""
    return [(CORPORA[k]["title"], k) for k in (keys or ORDER)]

def title(key):
    return CORPORA[key]["title"]

def exists(key):
    f = CORPORA[key].get("file")
    return bool(f) and os.path.exists(corpus.path(f))

def load(key, n=None):
    """Токены корпуса; n — отрезать до n токенов (правило равных объёмов)."""
    if key == "manuscript":
        toks = corpus.manuscript()
    else:
        f = CORPORA[key].get("file")
        if not f:
            raise KeyError(f"у корпуса {key!r} нет файла")
        toks = corpus.file(f)
    return toks[:n] if n else toks

def load_lines(key, n=None, width=None):
    """Строки корпуса: список списков токенов (для анализа позиции в строке).

    width — нарезать каждую строку на куски по столько слов. Нужно для чужих
    корпусов: в исходниках строки типографские (60–70 знаков), а в EMLAP одна
    строка на весь текст; без нормализации «внутри строки» и «между строками»
    несравнимы между корпусами и с рукописью (медиана 9 слов). Рукопись
    берётся по настоящим строкам ZL, а не по страницам.
    """
    if key == "manuscript":
        lines = corpus.manuscript_lines()
    else:
        f = CORPORA[key].get("file")
        if not f:
            raise KeyError(f"у корпуса {key!r} нет файла")
        lines = corpus.file(f, lines=True)
    if width:
        wrapped = []
        for line in lines:
            wrapped.extend(line[i:i + width] for i in range(0, len(line), width))
        lines = wrapped
    out = []
    left = n
    for line in lines:
        if left is not None:
            if left <= 0:
                break
            line = line[:left]
            left -= len(line)
        if line:
            out.append(line)
    return out


def sample(key, n=30000, seed=1):
    return corpus.sample(load(key), n)

def table(keys=None, n=30000):
    """[(заголовок, метрики, токенов), ...] — по одной линейке metrics()."""
    rows = []
    for title_, key in pairs(keys):
        if not exists(key):
            continue
        toks = load(key)
        rows.append((title_, C.metrics(corpus.sample(toks, n)), min(len(toks), n)))
    return rows

def names(keys=None):
    return ", ".join(title(k) for k in (keys or ORDER))


if __name__ == "__main__":
    print("корпуса:", len(CORPORA), "в сравнении:", len(ORDER))
    for title_, key in pairs():
        print("  %-22s %-12s %s" % (title_, key, "есть" if exists(key) else "нет файла"))
