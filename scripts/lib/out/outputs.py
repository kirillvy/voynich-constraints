"""Инвентарь всего, что проект ПИШЕТ: results/ и data/.

Входные чужие тексты — не здесь (это `corpus.py`), файлы устройства читает
`device.py`. Здесь — только то, что создаёт сам проект, чтобы было видно,
куда какая запись идёт и кто её производит.

    from scripts.lib.out.outputs import DIRS, KNOWN
    ./run -m scripts.lib.outputs        # что где лежит и что не зарегистрировано
"""
import fnmatch
import os

from scripts import REPO as ROOT  # корень репозитория
from scripts.lib.out import results as R

# каталог -> (что это, кто пишет, строгий ли учёт)
# строгий: имя файла должно быть в KNOWN; свободный: имена задаются по ходу опыта,
# регистрировать каждое — лишняя работа (results.write принимает любое имя).
DIRS = {
    os.path.join("results", R.NUMBERS): ("числа и методика", "results.write(NUMBERS, …)", False),
    os.path.join("results", R.DEVICE): ("устройство", "results.write(DEVICE, …)", False),
    os.path.join("results", R.STRUCTURE): ("структура текста", "results.write(STRUCTURE, …)", False),
    os.path.join("results", R.MECHANISMS): ("механизмы записи", "results.write(MECHANISMS, …)", False),
    os.path.join("results", R.ARCHIVE): ("архив", "руками, только чтение", False),
    os.path.join("results", R.RAW): ("сырые выгрузки", "results.raw()", False),
    os.path.join("results", R.DATA): ("типизированные записи", "record.save()", True),
    "device": ("файлы устройства", "scripts/corpora/build_device.py", True),
    os.path.join("data", "annotations"): ("разметка проекта", "scripts/analysis/annotations/build_labels.py", True),
    os.path.join("data", "corpora"): ("наши корпуса", "scripts/corpora/*", True),
    os.path.join("data", "notes"): ("заметки", "руками", True),
}

# файлы, которые проект пишет сознательно (остальные в этих каталогах — сюрприз)
KNOWN = {
    os.path.join("results", R.DATA): {"labels_classes.json", "labels_classes.md",
                                      "baseline.json", "baseline.md",
                                      "compare_corpora.json", "compare_corpora.md",
                                      "blind_device.json", "blind_device.md",
                                      "blind_device_self.json", "blind_device_self.md",
                                      "acceptance.json", "schema_cipher.json", "syllable_cipher.json", "syllable_generator.json", "herbal_ciphers.json", "herbal_rotator.json", "acceptance.md", "schema_cipher.md"},
    "device": {"lexicon.tsv", "transitions.tsv", "lengths.tsv", "widths.tsv",
               "wheel.tsv", "paragraph_lines.tsv", "README.md"},
    os.path.join("data", "annotations"): {"labels.tsv", "botanical_list.json",
                                       "jar_pairs.tsv", "jar_interpretations.tsv", "word_parts.tsv",
                                          "simon_names.tsv", "simon_items.txt", "simon_items.tsv", "simon_plants.txt",
                                          "tractatus_titles.tsv", "README.md",
                                          "vocabulary.tsv", "deferred.tsv", "decompositions.tsv", "v101_alphabet.tsv",
                                          "image_pages.tsv", "image_order.tsv", "jar_boxes.tsv", "root_matches.tsv", "word_boxes.tsv", "foldout_panels.tsv",
                                          "object_labels.tsv", "object_matches.tsv"},
    os.path.join("data", "corpora"): {"surzhyk.txt"},
    os.path.join("data", "notes"): {"summa_perfectionis.md"},
}

# свободные имена, которые всё же считаются известными (например, копии словаря)
KNOWN_PATTERNS = {
    os.path.join("data", "annotations"): ("vocabulary-*.tsv",),
}

def path(name, section):
    """Путь записи в results/<section>/<name> (для data — results/data)."""
    return R.path(section, name)

def audit():
    """Что лежит в каталогах и чего нет в KNOWN. Возвращает список «сюрпризов»."""
    unknown = []
    for d, (_, _, strict) in DIRS.items():
        if not strict:
            continue
        full = os.path.join(ROOT, d)
        if not os.path.isdir(full):
            continue
        for f in sorted(os.listdir(full)):
            if f.startswith(".") or f == "README.md":
                continue
            if f in KNOWN.get(d, ()):
                continue
            if any(fnmatch.fnmatch(f, pat) for pat in KNOWN_PATTERNS.get(d, ())):
                continue
            unknown.append(os.path.join(d, f))
    return unknown

def show():
    print("каталог                                        что                кто пишет")
    for d, (what, who, strict) in DIRS.items():
        full = os.path.join(ROOT, d)
        n = len([f for f in os.listdir(full) if not f.startswith(".")]) if os.path.isdir(full) else 0
        mark = "строгий" if strict else "свободный"
        print("%-34s %-20s %-10s %s (%d)" % (d, what, who, mark, n))
    un = audit()
    print("\nвне инвентаря: %d" % len(un))
    for p in un[:20]:
        print("  " + p)


if __name__ == "__main__":
    show()
