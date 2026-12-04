"""Блоки «Как воспроизвести таблицу» для записей механизмов.

Скрипты перезаписывают `.md` целиком, поэтому блок хранится здесь и
дописывается в `results.write`, а не только в самом файле.
"""

HEAD = "**Как воспроизвести таблицу.**"

CMDS = {
    "word_cipher.md": [
        ("./run -m scripts.experiments.cribs.word_cipher",
         "столбец «шифртекст» (все строки-меры)"),
        ("./run -m scripts.analysis.numbers.herbal_target",
         "столбцы «травник» и «рукопись» (рукопись = canon.EVA)"),
    ],
    "word_cipher_chain.md": [
        ("./run -m scripts.experiments.cribs.word_cipher chain",
         "столбец «шифртекст» (все строки-меры)"),
        ("./run -m scripts.analysis.numbers.herbal_target",
         "столбцы «травник» и «рукопись» (рукопись = canon.EVA)"),
    ],
    "constructor_null.md": [
        ("./run -m scripts.mechanisms.generators.constructor_null",
         "столбец «конструктор» (все строки-меры)"),
        ("./run -m scripts.analysis.numbers.herbal_target",
         "столбцы «травник» и «рукопись» (рукопись = canon.EVA)"),
    ],
    "herbal_fit.md": [
        ("./run -m scripts.experiments.cribs.herbal_fit",
         "все строки-варианты (p, pf, q)"),
        ("./run -m scripts.analysis.numbers.herbal_target", "цель «травник»"),
    ],
    "herbal_source.md": [
        ("./run -m scripts.experiments.cribs.herbal_source",
         "все строки-варианты"),
        ("./run -m scripts.analysis.numbers.herbal_target", "цель «травник»"),
    ],
    "deck_code.md": [
        ("./run -m scripts.experiments.cribs.deck_code", "все строки-варианты"),
        ("./run -m scripts.analysis.numbers.herbal_target", "цель «травник»"),
    ],
    "reset_period.md": [
        ("./run -m scripts.experiments.cribs.reset_period", "все строки-варианты"),
        ("./run -m scripts.analysis.numbers.herbal_target", "цель «травник»"),
    ],
    "pcs_code.md": [
        ("./run -m scripts.experiments.cribs.pcs_code", "все строки-варианты"),
        ("./run -m scripts.analysis.numbers.herbal_target", "цель «травник»"),
    ],
    "catalog_code.md": [
        ("./run -m scripts.experiments.cribs.catalog_code", "все строки-варианты"),
        ("./run -m scripts.analysis.numbers.herbal_target", "цель «травник»"),
    ],
    "parse_back.md": [
        ("./run -m scripts.experiments.cribs.parse_back",
         "все строки таблицы (порождённые, травник, корпус)"),
    ],
    "table29.md": [
        ("./run -m scripts.experiments.cribs.table29", "все строки-варианты (q)"),
        ("./run -m scripts.analysis.numbers.herbal_target", "цель «травник»"),
    ],
}


def insert(text, name):
    """Вставить блок сразу после первой таблицы, иначе в конец."""
    tail = block(name)
    if not tail:
        return text
    if "Как воспроизвести" in text:
        return text
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("|"):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            lines[j:j] = [""] + tail.strip("\n").split("\n") + [""]
            return "\n".join(lines)
    return text.rstrip("\n") + tail


def block(name):
    cmds = CMDS.get(name)
    if not cmds:
        return ""
    body = "\n".join(f"{cmd}  # {what}" for cmd, what in cmds)
    return f"\n\n{HEAD}\n\n```bash\n{body}\n```\n"
