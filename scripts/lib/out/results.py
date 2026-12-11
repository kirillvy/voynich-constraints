"""Куда пишутся результаты: одно место, где перечислены все разделы и записи.

Правило: скрипт не пишет файл по строке `results/...`, а зовёт `results.write()`
(или `results.raw()` для сырых выгрузок). Тогда видно, в какой раздел попадает
запись, и нет «пути на память».

    from scripts.lib.out import results
    results.write(results.NUMBERS, results.SUBSETS, md)   # results/numbers/baseline/subsets.md
    results.raw("tune.json", payload)                     # results/raw/tune.json

Разделы: numbers, device, structure, lm, mechanisms, archive, raw.
"""
import json
import os

from scripts import REPO as ROOT  # корень репозитория

DIR = os.path.join(ROOT, "results")

# --- разделы ---------------------------------------------------------------
NUMBERS = "numbers"        # числа: baseline, compare, glyph_rebase, subsets, claims
DEVICE = "device"          # устройство: tune, tune_foreign, reset, decay, blind
STRUCTURE = "structure"    # структура текста: margins, within_profile, sections
LM = "lm"                  # языковые модели: R0–R4, учебные и научные прогоны
MECHANISMS = "mechanisms"  # механизмы записи: shorthand, wheels, ciphers
ARCHIVE = "archive"        # старое, не ссылаться без пометки
RAW = "raw"                # сырые выгрузки json/txt/tsv
DATA = "data"              # типизированные записи результатов (json), из них строятся таблицы

SECTIONS = (NUMBERS, DEVICE, STRUCTURE, LM, MECHANISMS, ARCHIVE, RAW, DATA)

# --- темы: имя записи -> подкаталог (третий уровень) ----------------
THEMES = {
    # structure
    "article_cut": "sections", "boundary_sections": "sections",
    "botanical_pages": "titles", "catalog_density": "sections",
    "catalog_model": "sections", "currier_split": "sections",
    "currier_within_section": "sections", "ending_predicts_section": "sections",
    "onset_ending_predicts_section": "sections",
    "stem_ending_sections": "sections", "stems_sections": "sections",
    "frame_words": "titles", "genre_match": "genres",
    "genre_universal": "genres", "genre_words": "genres",
    "headword_dupes": "titles", "headwords": "titles",
    "herbal_titles": "titles", "herbal_volume": "titles",
    "herbal_vs_tractatus": "titles", "pharma_qualifiers": "titles",
    "section_inventory": "sections", "section_morphemes": "sections",
    "section_transitions": "sections", "section_vocab_overlap": "sections",
    "stars_vs_herbal_pages": "genres", "zodiac_prefix_sets": "zodiac",
    "zodiac_structure": "zodiac",
    "crib_jars": "labels", "crib_pool": "labels",
    "crib_search_space": "labels", "crib_three_pools": "labels",
    "jar_base_all": "labels", "jar_forms_near": "labels",
    "jar_marker_variants": "labels", "jar_units": "labels",
    "label_matches": "labels", "label_shapes": "labels",
    "label_skeleton": "labels", "labelese_model": "labels",
    "zodiac_labels": "labels",
    "alpha_test": "lexicon", "carrier_test": "lexicon", "common_names": "lexicon",
    "core_vs_private": "lexicon", "core_vs_tail": "lexicon",
    "ending_positions": "grammar", "grammar_table": "grammar",
    "hapax_origin": "lexicon", "internal_pairs": "lexicon",
    "kondrak_hebrew": "hypotheses", "latin_pools": "hypotheses", "morphemes": "grammar",
    "neighbor_profiles": "lexicon", "null_cleanup": "hypotheses",
    "nulled_ps": "hypotheses", "pairs": "lexicon", "position_mi": "grammar",
    "position_profiles": "grammar", "positional_grammar": "grammar",
    "private_words": "lexicon", "ps_clean": "hypotheses",
    "repeat_periodicity": "grammar", "shared_words_home": "lexicon",
    "syllables": "grammar", "telegraph_style": "lexicon", "timm_parts": "grammar",
    "universal_words": "lexicon", "variant_rate": "lexicon",
    "vocab_position": "lexicon", "vocab_sharing": "lexicon",
    "word_classes": "grammar", "word_direction": "grammar",
    "word_parts": "grammar",
    "fragments": "layout", "line_width": "layout", "reading_order": "layout",
    "soft_space": "layout", "geometry_key": "layout",
    "word_map.html": "figures",
    "word_map.json": "figures",
    # lm
    "r1_markov_bigram": "edu",
    "r2_mlp_window": "edu",
    # numbers
    "unified_baseline": "baseline", "compare": "baseline",
    "benchmark": "baseline", "subsets": "baseline",
    "toolkit_checks": "baseline", "within_profile": "baseline",
    "conversions": "baseline",
    "glyph_rebase": "rebase", "rebase": "rebase",
    "translit_compare": "rebase", "translit_readings": "rebase",
    "one_glyph": "rebase", "v101_map": "rebase",
    "acceptance": "acceptance", "section_acceptance": "acceptance",
    "section_corridor": "acceptance", "section_corridor_volume": "acceptance",
    "class_bounds": "acceptance", "class_bounds_compute": "acceptance",
    "boundary_metric": "acceptance",
    "kt_null": "nulls", "qok_null": "nulls", "null_sections": "nulls",
    "okot_reparse": "nulls", "liaison": "nulls",
    "gallows_collapse": "nulls",
    "herbal_ciphers": "ciphers", "herbal_rotator": "ciphers",
    "herbal_target": "ciphers", "herbal_wide": "ciphers",
    "headword_cipher": "ciphers", "schema_cipher": "ciphers",
    "syllable_cipher": "ciphers", "syllable_generator": "ciphers",
    "mapping_search": "ciphers",
    "reddy_knight_claims": "claims", "montemurro_section_mi": "claims",
    "regimes_mixture": "claims", "cheshire_abjad": "claims",
    "almagest_cut": "claims", "almagest_observations": "claims",
    "crib_holdout": "claims", "crib_pilot": "claims",
    # mechanisms
    "boundary_spare": "boundary", "boundary_structure": "boundary",
    "boundary_transfer": "boundary",
    "CIPHER": "ciphers", "ending_rotor": "ciphers", "key_size": "ciphers",
    "position_key": "ciphers", "reset_period": "ciphers",
    "rot_cipher": "ciphers", "rot_density": "ciphers",
    "rot_hybrid": "ciphers", "rot_index_test": "ciphers",
    "rot_lines": "ciphers", "rotation_scan": "ciphers",
    "stateful_cipher": "ciphers", "three_wheels": "ciphers",
    "type_ceiling": "ciphers", "vowel_core": "ciphers",
    "wheelcipher": "ciphers",
    "catalog_code": "codes/families", "code_family": "codes/families", "deck_code": "codes/families",
    "map_search_text": "codes/tables", "mixed_code": "codes/families",
    "mixed_code2": "codes/families", "mixed_code3": "codes/families", "mixed_code4": "codes/families",
    "pair_code": "codes/word_cipher", "pcs_code": "codes/word_cipher", "seed_code": "codes/families",
    "shorthand": "codes/word_cipher", "singletons": "codes/word_cipher", "table14": "codes/tables",
    "table29": "codes/tables", "table_full": "codes/tables", "tight_csp": "codes/tables",
    "word_cipher": "codes/word_cipher", "word_cipher_chain": "codes/word_cipher",
    "word_cipher_rank": "codes/word_cipher", "wordcipher": "codes/word_cipher",
    "writing_schemes": "codes/families", "suffix_shift": "codes/word_cipher", "hybrid": "codes/families",
    "constructor_null": "generators/constructors", "constructor_pcs": "generators/constructors",
    "constructor_rate": "generators/constructors", "constructor_rebase": "generators/constructors",
    "mdl_split": "generators/devices", "morpheme": "generators/devices",
    "rugg_generator": "generators/devices", "stem_suffix": "generators/devices",
    "suffix_index": "generators/devices", "syllable_null": "generators/syllables",
    "syllable_paradigm": "generators/syllables",
    "syllable_units": "generators/syllables", "timm_ablation": "generators/timm",
    "timm_code": "generators/timm", "timm_seeds": "generators/timm",
    "timm_selfcitation": "generators/timm", "timm_stitch": "generators/timm",
    "twocol": "generators/devices", "twolevel": "generators/devices",
    "twowheel": "generators/devices", "within_nulls": "generators/syllables",
    "within_transfer": "generators/syllables",
    "crib_control": "cribs", "crib_degrees": "cribs",
    "crib_labels": "cribs", "crib_unknown": "cribs", "decode31": "cribs",
    "decode_attempt": "cribs", "decode_check": "cribs",
    "dictionary_attack": "cribs", "encode_summa": "cribs",
    "parse_back": "cribs",
    "connectives": "foreign", "herbal_fit": "foreign",
    "herbal_source": "foreign", "long_lines": "foreign",
    "medit_full_battery": "foreign",
}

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

def themed(name):
    """Подставить подкаталог темы, если передано только имя записи."""
    if "/" in name:
        return name
    key = name.rsplit(".", 1)[0] if "." in name else name
    theme = THEMES.get(key) or THEMES.get(name)
    return f"{theme}/{name}" if theme else name

def path(section, name):
    """Путь к записи; каталог создаётся. Падает, если раздел не из списка."""
    if section not in SECTIONS:
        raise ValueError("неизвестный раздел results/{} (есть: {})".format(section, ", ".join(SECTIONS)))
    name = themed(name)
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
