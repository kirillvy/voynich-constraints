#!/usr/bin/env python3
"""Куда пишутся результаты: одно место, где перечислены все разделы и записи.

Правило: скрипт не пишет файл по строке `results/...`, а зовёт `results.write()`
(или `results.raw()` для сырых выгрузок). Тогда видно, в какой раздел попадает
запись, и нет «пути на память».

    from scripts.lib.out import results
    results.write(results.NUMBERS, results.SUBSETS, md)   # results/numbers/subsets.md
    results.raw("tune.json", payload)                     # results/raw/tune.json

Разделы: numbers, device, structure, mechanisms, archive, raw.
"""
import json
import os

from scripts import REPO as ROOT  # корень репозитория

DIR = os.path.join(ROOT, "results")

# --- разделы ---------------------------------------------------------------
NUMBERS = "numbers"        # числа: baseline, compare, glyph_rebase, subsets, claims
DEVICE = "device"          # устройство: tune, tune_foreign, reset, decay, blind
STRUCTURE = "structure"    # структура текста: margins, within_profile, sections
MECHANISMS = "mechanisms"  # механизмы записи: shorthand, wheels, ciphers
ARCHIVE = "archive"        # старое, не ссылаться без пометки
RAW = "raw"                # сырые выгрузки json/txt/tsv
DATA = "data"              # типизированные записи результатов (json), из них строятся таблицы

SECTIONS = (NUMBERS, DEVICE, STRUCTURE, MECHANISMS, ARCHIVE, RAW, DATA)

# --- известные записи: понятное имя -> файл --------------------------------
BASELINE = "unified_baseline.md"
COMPARE = "compare.md"
GLYPH = "glyph_rebase.md"
SUBSETS = "subsets.md"
CLAIMS = "claims.txt"
TUNE = "tune.md"
TUNE_FOREIGN = "tune_foreign.md"
TUNE_CUCINA = "tune_cucina.md"
TUNE_NOUNS = "tune_nouns.md"
TUNE_EMLAP = "tune_emlap.md"
RESET = "reset.md"
DECAY = "decay.md"
HOLDOUT = "holdout.md"
BLIND_MORPHEME = "blind_morpheme.md"
BLIND_DEVICE = "blind_device.md"
WITHIN_PROFILE = "within_profile.md"
SECTIONS_MI = "sections_mi.md"
SHORTHAND = "shorthand.md"

# --- известные сырые выгрузки (results/raw/) --------------------------------
RAW_SUBSETS = "subsets.json"
RAW_TUNE = "tune.json"
RAW_TUNE_SOURCES = "tune_sources.json"
RAW_TUNE_CUCINA = "tune_cucina.json"
RAW_HOLDOUT = "holdout.json"
RAW_DECISIVE = "decisive_test.txt"
RAW_ANNEAL = "anneal.txt"
RAW_EMLAP_LEMMAS = "emlap_lemmas.tsv"


# --- типизированные записи (results/data/<имя>.json) ------------------------
REC_BASELINE = "baseline"                  # все корпуса на одной линейке (EVA)
REC_COMPARE = "compare_corpora"            # равные объёмы, 30 000 токенов
REC_BLIND_DEVICE = "blind_device"          # слепой тест устройства (чужие корпуса)
REC_BLIND_DEVICE_SELF = "blind_device_self"  # тест устройства из рукописи (не перезаписывает слепой)
REC_LABELS_CLASSES = "labels_classes"      # банки против объектов
REC_ACCEPTANCE = "acceptance"              # устройство против коридора ядра
REC_SCHEMA_CIPHER = "schema_cipher"         # телеграфная схема статьи через шифраторы
REC_SYLLABLE_CIPHER = "syllable_cipher"     # слог->знак и буква->знак
REC_SYLLABLE_GENERATOR = "syllable_generator"  # генератор слов из слоговых классов
REC_HERBAL_CIPHERS = "herbal_ciphers"       # травник через шифраторы
REC_HERBAL_ROTATOR = "herbal_rotator"       # слоги + таблица стыка

# все известные записи; record.save() не пускает незарегистрированное имя
RECORDS = {
    REC_BASELINE: "все корпуса на одной линейке, EVA (baseline.py)",
    REC_COMPARE: "сравнение при равном объёме 30 000 токенов (compare.py)",
    REC_BLIND_DEVICE: "слепой тест устройства (blind_device.py)",
    REC_BLIND_DEVICE_SELF: "устройство из рукописи: ошибки по конфигурациям, режим self (blind_device.py)",
    REC_LABELS_CLASSES: "разметка: банки против объектов (class_test.py)",
    REC_ACCEPTANCE: "приёмка устройства по коридору ядра (core_acceptance.py)",
    REC_SCHEMA_CIPHER: "телеграфная схема статьи через шифраторы (schema_cipher.py)",
    REC_SYLLABLE_CIPHER: "слоговой шифр с односимвольными кодами (syllable_cipher.py)",
    REC_SYLLABLE_GENERATOR: "слоговой генератор слов (syllable_generator.py)",
    REC_HERBAL_CIPHERS: "травник через шифраторы (herbal_ciphers.py)",
    REC_HERBAL_ROTATOR: "ротатор на односимвольных кодах (herbal_rotator.py)",
}

def records():
    """Что за типизированные записи мы пишем."""
    return dict(RECORDS)

def path(section, name):
    """Путь к записи; каталог создаётся. Падает, если раздел не из списка."""
    if section not in SECTIONS:
        raise ValueError("неизвестный раздел results/{} (есть: {})".format(section, ", ".join(SECTIONS)))
    p = os.path.join(DIR, section, name)
    os.makedirs(os.path.dirname(p) or DIR, exist_ok=True)
    return p

def write(section, name, text, note=True, provenance=None):
    """Записать текстовую запись. Возвращает путь (для печати).

    В конец `.md` дописывается след: команда запуска и HEAD (см. `provenance`).
    `provenance=(command, head)` передаёт след из типизированной записи, чтобы
    md и json говорили об одном запуске; иначе берутся текущие значения.
    """
    p = path(section, name)
    if note and not text.lstrip().startswith("#"):
        text = "# {}\n\n".format(name.replace(".md", "")) + text
    from scripts.lib.out import repro
    text = repro.insert(text, name)
    if name.endswith(".md"):
        from scripts.lib.out import provenance as _P
        cmd, sha = provenance or (None, None)
        text = _P.stamp(text, cmd, sha)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text if text.endswith("\n") else text + "\n")
    return p

def raw(name, payload):
    """Записать сырую выгрузку: dict/list — json, строка — как есть."""
    p = path(RAW, name)
    if isinstance(payload, (dict, list)):
        with open(p, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=1)
    else:
        text = str(payload)
        if name.endswith(".md"):
            from scripts.lib.out import provenance as _P
            text = _P.stamp(text)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text if text.endswith("\n") else text + "\n")
    return p

def raw_path(name):
    return path(RAW, name)


if __name__ == "__main__":
    print("results/:", DIR)
    for s in SECTIONS:
        print("  %-12s %d файлов" % (s, len(os.listdir(os.path.join(DIR, s)))
                                    if os.path.isdir(os.path.join(DIR, s)) else 0))
