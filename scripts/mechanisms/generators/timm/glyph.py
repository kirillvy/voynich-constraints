"""Разбор слова на глифы и группа глифов (Glyph, GlyphGroup)."""
from .constants import (COMBINABLE, COMBINABLE_FINAL_SUBSTITUTIONS,
                            COMBINABLE_ORDER, DY_GLYPH, FINAL_LINE_REPLACEMENTS,
                            GALLOWS, GROUP_FINAL_GLYPH_REPLACEMENTS,
                            INGROUP_GLYPH_REPLACEMENTS, LIGATURES,
                            LINE_INITIAL_GLYPHS, OL_GLYPHS, SUBSTITUTIONS)

from .constants import *  # noqa: F401,F403


def _parse_tokens(glyph_group):
    """Разбор слова на глифы: самая длинная лигатура из порядка Java."""
    tokens = []
    pos = 0
    length = len(glyph_group)
    while pos < length:
        token = None
        if glyph_group.startswith("eee", pos):
            token = "eee"
        else:
            for ligature in LIGATURES:
                if glyph_group.startswith(ligature, pos):
                    token = ligature
                    break
        if token is None:
            token = glyph_group[pos]
        tokens.append(token)
        pos += len(token)
    return tokens


class GlyphGroup:
    """Слово-глиф с токенами; равенство — по строке, как в Java."""

    __slots__ = ("glyph_group", "tokens", "generate_type")

    def __init__(self, value, generate_type="INITIAL"):
        text = value if isinstance(value, str) else "".join(value)
        self.glyph_group = text
        self.tokens = _parse_tokens(text)
        self.generate_type = generate_type

    def __eq__(self, other):
        return (isinstance(other, GlyphGroup)
                and self.glyph_group == other.glyph_group)

    def __hash__(self):
        return hash(self.glyph_group)

    def __repr__(self):
        return "GlyphGroup(%r, %s)" % (self.glyph_group, self.generate_type)

    def __len__(self):
        return len(self.glyph_group)

    def token_count(self):
        return len(self.tokens)

    def get_token(self, pos):
        return self.tokens[pos]

    def starts_with_gallow(self):
        return self.glyph_group.startswith(GALLOWS)

    def starts_with_line_initial(self):
        return self.glyph_group.startswith(LINE_INITIAL_GLYPHS)

    def has_prefix(self, prefix):
        return bool(self.tokens) and self.tokens[0] == prefix

    def contains(self, search):
        return search in self.tokens

    def contains_gallow(self):
        return any(g in self.glyph_group for g in GALLOWS)

    def contains_combinable_ligature(self):
        return any(t in COMBINABLE for t in self.tokens)

    def first_combinable_ligature(self):
        for ligature in COMBINABLE_ORDER:
            if ligature in self.tokens:
                return ligature
        return None

    def is_type_i(self):
        return "i" in self.glyph_group

    def is_type_ol(self):
        return any(t in OL_GLYPHS for t in self.tokens)

    def is_type_dy(self):
        if DY_GLYPH in self.tokens:
            return True
        return self.glyph_group[-1] in ("y", "d")

    def ends_with_dy_token(self):
        return self.tokens[-1] == DY_GLYPH


def contains_gallow(text):
    """Содержит ли строка галлоуз (k/t/p/f) — Glyph.containsGallow."""
    return any(g in text for g in GALLOWS)


def is_gallow(token):
    return token in GALLOWS


def replace_line_final_glyph(token):
    return FINAL_LINE_REPLACEMENTS.get(token, token)


def replace_group_final_glyph(token):
    return GROUP_FINAL_GLYPH_REPLACEMENTS.get(token, token)


def replace_ingroup_glyph(token):
    return INGROUP_GLYPH_REPLACEMENTS.get(token, token)


def replace_first_line_gallow(glyph_group, new_gallow):
    """p/f -> new_gallow; проверка идёт по исходной строке, как в Java."""
    result = glyph_group
    for gallow in GALLOWS:
        if gallow in ("p", "f") and gallow in glyph_group:
            result = result.replace(gallow, new_gallow)
    return result


def replace_gallows(glyph_group, new_gallow):
    result = glyph_group
    for gallow in GALLOWS:
        if gallow in glyph_group:
            result = result.replace(gallow, new_gallow)
    return result


def contains_first_line_gallow(glyph_group):
    return "p" in glyph_group or "f" in glyph_group


def random_line_initial(rng):
    rand = rng.rand(100)
    if rand <= 45:
        return "o"
    if rand <= 75:
        return "y"
    if rand <= 90:
        return "d"
    if rand <= 99:
        return "s"
    return "o"


def random_gallow(first_line, rng):
    rand = rng.rand(100)
    if rand <= 34:
        return "k"
    if rand <= 49:
        return "t"
    if rand <= 89:
        return "p" if first_line else "k"
    if rand <= 99:
        return "f" if first_line else "t"
    return "k"


def similar_glyph(token, is_final_token):
    if is_final_token and token in COMBINABLE_FINAL_SUBSTITUTIONS:
        return COMBINABLE_FINAL_SUBSTITUTIONS[token]
    return SUBSTITUTIONS.get(token)


def search_shorter_glyph(token):
    """Самая короткая однотокенная замена; None, если её нет."""
    best = None
    best_length = len(token)
    if len(token) > 1:
        for tokens, _probability in SUBSTITUTIONS.get(token, ()):
            if len(tokens) == 1 and len(tokens[0]) < best_length:
                best_length = len(tokens[0])
                best = tokens
    return best
