"""CurveLineCanFollow: какие глифы могут стоять до и после."""
from .constants import (AFTER_GALLOW, ALL_COMBINABLE, AOY, BEFORE_GALLOW,
                            CC_TOKENS, CL_TOKENS, C_FINAL_TOKENS, FINAL_GLYPHS,
                            GALLOWS, LC_TOKENS, LL_TOKENS, L_FINAL_TOKENS, RMNG,
                            START_GLYPHS, USE_WORD_FINAL_SUBSTITUTIONS)

from .constants import *  # noqa: F401,F403
from .glyph import (GlyphGroup, contains_gallow, contains_first_line_gallow,
                    replace_group_final_glyph)


class CurveLineCanFollow:
    """Правила «что за чем может стоять» (CurveLineCanFollow)."""

    @staticmethod
    def _ends_with_combinable(token):
        return any(token.endswith(s) for s in ALL_COMBINABLE)

    @staticmethod
    def _starts_with_combinable(token):
        return any(token.startswith(s) for s in ALL_COMBINABLE)

    @staticmethod
    def determine_end_type(token):
        if token == "":
            return "EMPTY"
        if any(token.endswith(s) for s in CL_TOKENS):
            return "LINE"
        if any(token.endswith(s) for s in LL_TOKENS):
            return "LINE"
        if any(token.endswith(s) for s in CC_TOKENS):
            return "CURVE"
        if any(token.endswith(s) for s in LC_TOKENS):
            return "CURVE"
        if any(token.endswith(s) for s in FINAL_GLYPHS):
            return "FINAL"
        if any(token.endswith(s) for s in GALLOWS):
            return "GALLOW"
        return "NONE"

    @staticmethod
    def determine_start_type(token):
        if token == "":
            return "EMPTY"
        if any(token.startswith(s) for s in LL_TOKENS):
            return "LINE"
        if any(token.startswith(s) for s in LC_TOKENS):
            return "LINE"
        if any(token.startswith(s) for s in L_FINAL_TOKENS):
            return "LINE"
        if any(token.startswith(s) for s in CC_TOKENS):
            return "CURVE"
        if any(token.startswith(s) for s in CL_TOKENS):
            return "CURVE"
        if any(token.startswith(s) for s in C_FINAL_TOKENS):
            return "CURVE"
        if any(token.startswith(s) for s in GALLOWS):
            return "GALLOW"
        return "NONE"

    def can_follow_before(self, glyph_to_add, group2, resulting=None):
        """Можно ли поставить `glyph_to_add` перед `group2`."""
        if glyph_to_add in ALL_COMBINABLE:
            if group2.startswith(AOY):
                return True
        if self._starts_with_combinable(group2):
            if glyph_to_add.endswith(RMNG):
                return True
        if glyph_to_add and group2.startswith(glyph_to_add):
            return False

        if (USE_WORD_FINAL_SUBSTITUTIONS
                and self.determine_end_type(group2) == "EMPTY"):
            return glyph_to_add in L_FINAL_TOKENS or glyph_to_add in C_FINAL_TOKENS

        kind = self.determine_end_type(glyph_to_add)
        if kind == "EMPTY":
            return group2.startswith(START_GLYPHS)
        if kind == "LINE":
            return (group2.startswith(LC_TOKENS)
                    or group2.startswith(L_FINAL_TOKENS)
                    or group2.startswith(LL_TOKENS))
        if kind == "CURVE":
            return (group2.startswith(CC_TOKENS)
                    or group2.startswith(CL_TOKENS)
                    or group2.startswith(C_FINAL_TOKENS)
                    or group2.startswith(GALLOWS))
        if kind == "GALLOW":
            return group2.startswith(AFTER_GALLOW)
        if kind == "FINAL":
            return group2 == ""
        return False

    def can_follow_after(self, group1, glyph_to_add, resulting=None):
        """Можно ли поставить `glyph_to_add` после `group1`."""
        if glyph_to_add in ALL_COMBINABLE:
            if group1.endswith(RMNG):
                return True
        if self._ends_with_combinable(group1):
            if glyph_to_add.startswith(AOY):
                return True
        if glyph_to_add and group1.endswith(glyph_to_add):
            return False

        if (USE_WORD_FINAL_SUBSTITUTIONS
                and self.determine_end_type(group1) == "EMPTY"):
            return glyph_to_add in START_GLYPHS

        kind = self.determine_start_type(glyph_to_add)
        if kind == "EMPTY":
            return group1.endswith(FINAL_GLYPHS)
        if kind == "LINE":
            return group1.endswith(LL_TOKENS) or group1.endswith(CL_TOKENS)
        if kind == "CURVE":
            return (group1.endswith(CC_TOKENS)
                    or group1.endswith(LC_TOKENS)
                    or group1.endswith(GALLOWS))
        if kind == "GALLOW":
            return any((s == "" and group1 == s)
                       or (s != "" and group1.endswith(s))
                       for s in BEFORE_GALLOW)
        return False

    def can_follow_to_initial(self, glyph_to_add, group2, resulting=None):
        return self.can_follow_before(glyph_to_add, group2, resulting)

    def has_valid_start(self, glyph_group):
        if glyph_group.generate_type == "INITIAL":
            return True
        return (glyph_group.token_count() > 0
                and self.can_follow_before("", glyph_group.glyph_group,
                                           glyph_group))

    def is_valid(self, glyph_group):
        if not self.has_valid_start(glyph_group):
            return False
        for i in range(1, glyph_group.token_count()):
            previous = glyph_group.get_token(i - 1)
            following = glyph_group.get_token(i)
            if not (self.can_follow_after(previous, following, glyph_group)
                    and self.can_follow_before(previous, following,
                                               glyph_group)):
                return False
        return True
