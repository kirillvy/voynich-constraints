#!/usr/bin/env python3
"""Единый реестр корпусов проекта.

Зачем: один и тот же эксперимент должен всегда идти по одним и тем же текстам,
а списки в скриптах расходились (13 корпусов в compare.py, 10 в baseline.py,
6 в glyph_rebase.py). Теперь набор задаётся ключами реестра.

    import corpora
    toks  = corpora.load("cucina")            # все токены
    toks  = corpora.load("cucina", n=30000)   # ровно 30 000 (правило равных объёмов)
    rows  = corpora.table(["cucina", "pliny"]) # [(заголовок, метрики), ...]
    for title, key in corpora.pairs(): ...     # канонический порядок сравнения

Добавить корпус: строка в CORPORA (ключ, файл в data/) — и он появится во всех
таблицах, которые используют `pairs()`. Файл ищется через corpus.path().
"""
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
if _here not in sys.path:
    sys.path.insert(0, _here)
import corpus  # noqa: E402
import metrics as C  # noqa: E402

# ключ → заголовок в таблицах, файл, семья, примечание
CORPORA = {
    "manuscript": dict(title="Рукопись Войнича", file=None, family="рукопись",
                       note="34 960 токенов, 7 045 типов"),
    "martino":    dict(title="Martino (изд.)", file="martino_clean.txt", family="венетский",
                       note="издание Faccioli 1966"),
    "frati":      dict(title="Frati (венец.)", file="frati.txt", family="венетский",
                       note="издание 1899 г."),
    "cucina":     dict(title="Cucina", file="cucina.txt", family="венетский",
                       note="издание 1863 г."),
    "dante":      dict(title="Данте", file="dante.txt", family="итальянский",
                       note="Gutenberg #1000"),
    "occit":      dict(title="Окситан", file="occit.txt", family="окситанский",
                       note="livre des sorts"),
    "latin":      dict(title="Цезарь", file="latin.txt", family="латынь",
                       note="классическая проза"),
    "pliny":      dict(title="Плиний", file="pliny.txt", family="латынь",
                       note="естественная история"),
    "cato":       dict(title="Катон", file="cato.txt", family="латынь",
                       note="de agri cultura"),
    "tractatus":  dict(title="Tractatus", file="tractatus.txt", family="латынь",
                       note="травник, Egerton 747"),
    "summa":      dict(title="Сумма совершенства", file="summa_perfectionis.txt",
                       family="латынь", note="алхимия, издание Newman"),
    "emlap":      dict(title="EMLAP", file="emlap.txt", family="латынь",
                       note="алхимия 1515–1648"),
    "emlap_early": dict(title="EMLAP ранняя", file="emlap_early.txt", family="латынь",
                        note="только тексты ≤1540"),
    "medit":      dict(title="medit", file="medit.txt", family="итальянский",
                       note="ALTO, рукописи"),
    "medlat":     dict(title="medlat", file="medlat.txt", family="латынь",
                       note="ALTO, рукописи"),
    "surzhyk":    dict(title="Суржик", file="surzhyk.txt", family="смесь",
                       note="наш синтетический контроль"),
    "lorem":      dict(title="Lorem", file="lorem.txt", family="латынь",
                       note="заполнитель"),
}

# канонический порядок таблиц сравнения (как в results/numbers/compare.md)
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
            raise KeyError("у корпуса %r нет файла" % key)
        toks = corpus.file(f)
    return toks[:n] if n else toks


def sample(key, n=30000, seed=1):
    return corpus.sample(load(key), n)


def table(keys=None, n=30000):
    """[(заголовок, метрики, токенов), ...] — по одной линейке metrics()."""
    rows = []
    for title_, key in pairs(keys):
        if not exists(key):
            continue
        toks = load(key)
        rows.append((title_, C.metrics(corpus.sample(toks, n)), len(toks)))
    return rows


def names(keys=None):
    return ", ".join(title(k) for k in (keys or ORDER))


if __name__ == "__main__":
    print("корпуса:", len(CORPORA), "в сравнении:", len(ORDER))
    for title_, key in pairs():
        print("  %-22s %-12s %s" % (title_, key, "есть" if exists(key) else "нет файла"))
