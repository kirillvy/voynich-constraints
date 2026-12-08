"""IVTFF-разбор строки транслитерации в слова.

Одна позиция — один токен: `[a:b]` — основное чтение, `{...}` — лигатура,
`?` — дырка, `<...>` — служебная разметка. В отличие от `text_clean`, здесь
не теряются неуверенные чтения и лигатуры (см. `results/device/ivtff_tokens.md`).
"""
import re

TAG = re.compile(r"<[^>]*>")
UNCERTAIN = re.compile(r"\[([a-z]+):([a-z]+)\]")
LIGATURE = re.compile(r"\{([^}]*)\}")


def tokens(raw: str) -> list[str]:
    """Слова строки `text_raw` с учётом IVTFF-разметки."""
    text = TAG.sub(" ", raw or "")
    text = UNCERTAIN.sub(lambda m: m.group(1), text)
    text = LIGATURE.sub(lambda m: LIGATURE.sub("", m.group(1)), text)
    return [w.lower() for w in re.split(r"[.,;\s/]+", text.replace("?", " ")) if w]


def counts(raw: str) -> dict[str, int]:
    """Сколько в строке неуверенных чтений, лигатур и дырок."""
    return {
        "uncertain": len(UNCERTAIN.findall(raw or "")),
        "ligature": len(LIGATURE.findall(raw or "")),
        "gap": (raw or "").count("?"),
    }
