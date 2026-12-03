"""SlimGroupMorpher: морфинг скопированного слова."""
from .constants import (ADD_REMOVE_PROBABILITY, COMBINABLE, COMBINABLE_REMOVE,
                            COMBINE_SPLIT_PROBABILITY, GALLOWS,
                            PARAGRAPH_STARTS_WITH_GALLOW, PREFIX_GLYPHS,
                            REUSE_LAST_PROBABILITY, USE_WORD_FINAL_SUBSTITUTIONS)
from .glyph import (contains_first_line_gallow, is_gallow, random_gallow,
                    random_line_initial, replace_first_line_gallow,
                    replace_gallows, replace_group_final_glyph,
                    replace_ingroup_glyph)

from .constants import *  # noqa: F401,F403
from .glyph import (GlyphGroup, contains_gallow, similar_glyph)
from .canfollow import CurveLineCanFollow


class SlimGroupMorpher:
    """SlimGroupMorpher + AbstractBaseGroupMorpher: правка слова-источника."""

    def __init__(self, rng, can_follow, statistics):
        self.rng = rng
        self.can_follow = can_follow
        self.statistics = statistics
        self.add_remove_probability = ADD_REMOVE_PROBABILITY
        self.combine_split_probability = COMBINE_SPLIT_PROBABILITY

    # --- вспомогательные проверки -------------------------------------------
    def _before(self, glyph_to_add, group2):
        return self.can_follow.can_follow_before(glyph_to_add, group2, None)

    def _after(self, group1, glyph_to_add):
        return self.can_follow.can_follow_after(group1, glyph_to_add, None)

    def _to_initial(self, glyph_to_add, group2):
        return self.can_follow.can_follow_to_initial(glyph_to_add, group2, None)

    # --- главный вход --------------------------------------------------------
    def morph_group(self, source_groups, previous_group, is_paragraph_initial,
                    is_line_initial):
        source = source_groups[0]
        length = len(source.glyph_group)
        result = []

        if is_paragraph_initial and is_line_initial:
            rand = 0
        else:
            rand = self.rng.rand(100)
        if rand <= self.add_remove_probability and source.generate_type != "COMBINE":
            method = "add_remove"
        elif rand <= self.add_remove_probability + self.combine_split_probability:
            method = "combine_split"
        else:
            method = "replace"

        if method == "add_remove":
            morphed = (self.add_random_glyph(source, previous_group,
                                             is_paragraph_initial,
                                             is_line_initial)
                       if length < 6 else source)
            if morphed != source:
                result.append(morphed)
            else:
                morphed = self.try_to_delete_prefix(source)
                if morphed != source:
                    result.append(morphed)
        elif method == "combine_split":
            rand = self.rng.rand(100)
            if source.generate_type != "COMBINE":
                if length < 6:
                    combine = length <= 2 or rand < 96
                else:
                    combine = rand < 4 and length <= 8
            else:
                combine = False
            if combine and len(source_groups) > 1:
                morphed = self.combine_glyphgroups(source_groups)
                if morphed != source:
                    result.append(morphed)
            else:
                result.extend(self.split_glyphgroup(source))
        else:
            rand = self.rng.rand(100)
            if rand <= 30:
                temp = self.replace_random_token(source, is_paragraph_initial)
                if source == temp:
                    temp = self.replace_random_token(source,
                                                     is_paragraph_initial)
                if source != temp:
                    result.append(temp)
            elif rand <= 40:
                temp = self.replace_random_token(source, is_paragraph_initial)
                temp2 = self.replace_random_token(temp, is_paragraph_initial)
                if source == temp2:
                    temp2 = temp
                temp3 = self.replace_random_token(temp2,
                                                  is_paragraph_initial)
                if source == temp3:
                    temp3 = temp2
                if source != temp3:
                    result.append(temp3)
            else:
                temp = self.replace_random_token(source, is_paragraph_initial)
                temp2 = self.replace_random_token(temp, is_paragraph_initial)
                if source == temp2:
                    temp2 = temp
                if source != temp2:
                    result.append(temp2)

        if not result:
            return result

        self.handle_gallows(is_paragraph_initial, is_line_initial, result)
        if REUSE_LAST_PROBABILITY > 0:
            self.reuse_last_morphed_group(is_paragraph_initial, result)
        return result

    # --- добавление глифа ----------------------------------------------------
    def add_random_glyph(self, group, previous_group, is_paragraph_initial,
                         is_line_initial):
        if is_paragraph_initial:
            rand = self.rng.rand(100)
            if rand < 80:
                return self.add_gallow(group, is_paragraph_initial,
                                       is_line_initial)
            return self.try_to_add_prefix(group, previous_group, is_line_initial)
        rand = self.rng.rand(100)
        if rand < 8:
            return self.add_gallow(group, is_paragraph_initial, is_line_initial)
        return self.try_to_add_prefix(group, previous_group, is_line_initial)

    def _choose_prefix(self, j, previous_group, tried):
        rand = self.rng.rand(100)
        if (j == 0 and previous_group is not None
                and previous_group.ends_with_dy_token() and rand < 90):
            return "q"
        if rand < 5 and "l" not in tried:
            return "l"
        if rand < 34 and "o" not in tried:
            return "o"
        if rand < 40 and "y" not in tried:
            return "y"
        if rand < 61 and "ch" not in tried:
            return "ch"
        if rand < 72 and "sh" not in tried:
            return "sh"
        if rand < 88 and "q" not in tried:
            return "q"
        if rand < 99:
            return "d"
        if j == 0:
            return "x"
        return "o"

    def try_to_add_prefix(self, group, previous_group, is_line_initial):
        tried = []
        for j in range(7):
            prefix = self._choose_prefix(j, previous_group, tried)
            tried.append(prefix)
            if prefix == "q":
                if group.tokens[0] in ("o", "y"):
                    tokens = group.tokens[:]
                    tokens[0] = "qo"
                    return GlyphGroup(tokens, self._add_type(group))
            elif prefix == "x":
                for glyph in PREFIX_GLYPHS[prefix]:
                    if group.has_prefix(glyph):
                        tokens = group.tokens[:]
                        tokens.insert(0, prefix)
                        return GlyphGroup(tokens, self._add_type(group))
            else:
                for glyph in PREFIX_GLYPHS.get(prefix, ()):
                    if not group.has_prefix(glyph):
                        continue
                    tokens = group.tokens[:]
                    if (len(tokens) > 2
                            and tokens[0] in ("d", "ch", "sh")):
                        gallow = random_gallow(False, self.rng)
                        if (self._before(gallow, tokens[1])
                                and self._after(prefix, gallow)):
                            if self.rng.rand(100) < 70:
                                tokens[0] = gallow
                    tokens.insert(0, prefix)
                    return GlyphGroup(tokens, self._add_type(group))
        return group

    @staticmethod
    def _add_type(group):
        return "COMBINE" if group.generate_type == "COMBINE" else "ADD"

    def add_gallow(self, group, is_paragraph_initial, is_line_initial):
        length = group.token_count()
        if is_paragraph_initial and is_line_initial:
            gallow = random_gallow(True, self.rng)
            result = self.try_to_place_gallow(gallow, group, 0)
            if result.get_token(0) != gallow:
                tokens = result.tokens[:]
                if self._before("o", result.glyph_group):
                    tokens.insert(0, "o")
                elif self._before("a", result.glyph_group):
                    tokens.insert(0, "a")
                tokens.insert(0, gallow)
                result = GlyphGroup(tokens, result.generate_type)
            return result
        if length > 1:
            doit = True
            if group.contains_gallow():
                if self.rng.rand(100) < 90:
                    doit = False
            if doit:
                for _ in range(5):
                    if is_paragraph_initial:
                        pos = self.rng.rand(length)
                    elif length == 2:
                        pos = 1
                    else:
                        pos = self.rng.rand(length - 2) + 1
                    gallow = random_gallow(is_paragraph_initial, self.rng)
                    result = self.try_to_place_gallow(gallow, group, pos)
                    if result != group:
                        return result
        return group

    def try_to_place_gallow(self, gallow, group, pos):
        token = group.get_token(pos)
        if is_gallow(token):
            tokens = group.tokens[:]
            tokens[pos] = gallow
            return GlyphGroup(tokens, group.generate_type)

        last = "" if pos == 0 else group.get_token(pos - 1)
        following = "" if pos == group.token_count() else group.get_token(pos)
        last_ok = self._after(last, gallow)
        next_ok = self._before(gallow, following)

        if last_ok and next_ok:
            tokens = group.tokens[:]
            tokens.insert(pos, gallow)
            return GlyphGroup(tokens, group.generate_type)
        if last_ok:
            if group.token_count() > pos + 1:
                tokens = group.tokens[:]
                alternative = group.get_token(pos + 1)
                tokens[pos] = gallow
                candidate = GlyphGroup(tokens, group.generate_type)
                if self._before(gallow, alternative):
                    return candidate
            return group
        if next_ok:
            if pos - 2 > 0:
                tokens = group.tokens[:]
                tokens[pos - 1] = gallow
                candidate = GlyphGroup(tokens, group.generate_type)
                if self._after(group.get_token(pos - 2), gallow):
                    return candidate
            return group
        return group

    # --- склейка и разрезание ------------------------------------------------
    def calc_length(self, tokens):
        return sum(len(t) for t in tokens)

    def choose_subgroups_for_combine(self, group, is_first_group):
        if (is_first_group and group.token_count() <= 2) or (
                not is_first_group and group.token_count() <= 3):
            return group.tokens[:]
        pos = self.calc_split_position(group)
        if pos >= 0:
            splitted = self.split_at_position(group, pos)
            if splitted:
                if is_first_group or len(splitted) == 1:
                    return splitted[0].tokens[:]
                return splitted[1].tokens[:]
        return []

    def combine_glyphgroups(self, source_groups):
        group1, group2 = source_groups[0], source_groups[1]
        tokens1 = self.choose_subgroups_for_combine(group1, True)
        if tokens1 and self.calc_length(tokens1) > 1:
            last1 = tokens1[-1]
            tokens2 = self.choose_subgroups_for_combine(group2, False)
            remove = COMBINABLE_REMOVE.get(last1)
            if remove:
                for token in remove:
                    if tokens2 and tokens2[0] == token:
                        tokens2.pop(0)
            if tokens2 and self.calc_length(tokens2) > 1:
                merged = tokens1 + tokens2
                if self.calc_length(merged) < 9:
                    candidate = GlyphGroup(merged, "COMBINE")
                    if ((last1 in COMBINABLE
                         or self._before(last1, tokens2[0]))
                            and self._after(tokens2[-1], "")):
                        return candidate
        return self._base_combine(source_groups)

    def _base_combine(self, source_groups):
        group1, group2 = source_groups[0], source_groups[1]
        if group1.token_count() == 2 or (
                group1.token_count() == 1
                and group1.glyph_group in COMBINABLE):
            if self.rng.rand(100) < 60:
                combined = self.self_combine(group1)
                if combined != group1:
                    return combined

        tokens2 = self.choose_subgroups(group2)
        if tokens2:
            tokens1 = group1.tokens[:]
            last1 = tokens1[-1]
            if last1 in COMBINABLE:
                for token in COMBINABLE_REMOVE.get(last1, ()):
                    if tokens2 and tokens2[0] == token:
                        tokens2.pop(0)
            if tokens2 and len(tokens1) + len(tokens2) < 9:
                merged = tokens1 + tokens2
                candidate = GlyphGroup(merged, "COMBINE")
                if (self._before(last1, tokens2[0])
                        and self._after(tokens2[-1], "")):
                    return candidate
        if group1.token_count() <= 2:
            return self.self_combine(group1)
        return group1

    def choose_subgroups(self, group):
        rand = self.rng.rand(100)
        if rand <= 39:
            result = []
            if group.token_count() > 1:
                count = self.rng.rand(group.token_count() - 1) + 1
                for i in range(count):
                    result.append(group.get_token(i))
            return result
        if rand <= 59:
            return group.tokens[:-1]
        result = []
        subgroup = group.first_combinable_ligature()
        if subgroup is not None:
            result.append(subgroup)
            return result
        return group.tokens[:-1]

    def self_combine(self, group):
        if group.token_count() == 0:
            return group
        first = group.get_token(0)
        last = group.get_token(group.token_count() - 1)
        if not self._before(last, first):
            return group

        new_tokens = group.tokens[:]
        echo = group.tokens[:]
        last_new = new_tokens[-1]
        ingroup = replace_ingroup_glyph(last_new)
        final = replace_group_final_glyph(last_new)
        if last_new != final:
            if self.rng.rand(100) < 80:
                new_tokens[-1] = final
        if last_new != ingroup:
            echo[-1] = ingroup
        if (self._before("k", first) and self._before(last_new, "k")):
            if self.rng.rand(100) < 30:
                new_tokens.insert(1, random_gallow(False, self.rng))
        for i in range(len(echo)):
            new_tokens.insert(i, echo[i])
        return GlyphGroup(new_tokens, "COMBINE")

    def split_glyphgroup(self, group):
        pos = self.calc_split_position(group)
        result = self.split_at_position(group, pos) if pos >= 0 else []
        if not result:
            result.append(group)
        return result

    def calc_split_position(self, group):
        for i in range(1, group.token_count()):
            last = group.get_token(i - 1)
            following = group.get_token(i)
            if (not self._before(last, following)
                    or last in COMBINABLE or is_gallow(following)):
                if i > 1 or len(last) > 1:
                    return i
        return -1

    def split_at_position(self, group, pos):
        tokens = group.tokens[:]
        first = tokens[:pos]
        second = tokens[pos:]
        result = []
        group1 = GlyphGroup(first, "SPLIT")
        if ((group1.token_count() > 1 or group1.glyph_group in COMBINABLE)
                and self._after(group1.get_token(group1.token_count() - 1),
                                "")):
            result.append(group1)
        group2 = GlyphGroup(second, "SPLIT")
        if group2.token_count() > 1:
            result.append(group2)
        return result

    # --- удаление префикса ---------------------------------------------------
    def try_to_delete_prefix(self, group):
        if group.token_count() > 2:
            start_token = group.get_token(0)
            tokens = group.tokens[1:]
            if self._before("", start_token):
                first = tokens[0]
                second = tokens[1]
                if is_gallow(first):
                    rand = self.rng.rand(100)
                    if second.startswith("a") and rand < 50:
                        tokens[0] = "d"
                    if (second.startswith("e") or second.startswith("o")) \
                            and rand < 50:
                        tokens[0] = "ch"
                return GlyphGroup(tokens, "DELETE")
        return group

    def remove_line_initial_glyph(self, group):
        if group.starts_with_line_initial() and group.token_count() > 2:
            tokens = group.tokens[1:]
            first = tokens[0]
            second = tokens[1]
            if is_gallow(first):
                if second.startswith("a"):
                    tokens[0] = "d"
                if second.startswith("e"):
                    tokens[0] = "ch"
            return GlyphGroup(tokens, group.generate_type)
        return group

    # --- замена токена -------------------------------------------------------
    def replace_random_token(self, group, is_paragraph_initial):
        positions = []
        for i in range(group.token_count()):
            positions.append(i)
            positions.append(i)
        j = 0
        while j < len(positions):
            pos_to_try = self.rng.rand(len(positions)) if len(positions) > 1 else 0
            pos = positions.pop(pos_to_try)
            token = group.get_token(pos)
            substitutions = similar_glyph(
                token,
                USE_WORD_FINAL_SUBSTITUTIONS
                and j > 0 and pos == group.token_count() - 1)
            if substitutions is not None:
                substitute = self._choose(substitutions)
                next_token = (group.get_token(pos + 1)
                              if pos + 1 < group.token_count() else "")
                remove_next = (any(contains_gallow(t) for t in substitute)
                               and is_gallow(next_token))
                if self._is_replacable(substitute, group, pos, remove_next):
                    tokens = group.tokens[:]
                    tokens.pop(pos)
                    if remove_next:
                        tokens.pop(pos)
                    for i, part in enumerate(substitute):
                        tokens.insert(pos + i, part)
                    kind = ("COMBINE" if group.generate_type == "COMBINE"
                            else "REPLACE")
                    candidate = GlyphGroup(tokens, kind)
                    if candidate != group:
                        return candidate
            j += 1
        return group

    def _choose(self, substitutions):
        rand = self.rng.rand(100)
        for tokens, probability in substitutions:
            if probability > rand:
                return tokens
        raise RuntimeError("maxProbability < 100")

    def _is_replacable(self, substitute, group, pos, remove_next):
        last = "" if pos == 0 else group.get_token(pos - 1)
        next_pos = pos + 2 if remove_next else pos + 1
        following = ("" if next_pos >= group.token_count()
                     else group.get_token(next_pos))
        last_ok = self._after(last, substitute[0])
        next_ok = self._before(substitute[-1], following)
        if (last_ok and next_ok and group.contains(substitute[0])
                and substitute[0] not in COMBINABLE):
            compare = 80
            if substitute[0] == last or substitute[-1] == following:
                compare = 100
            if self.rng.rand(100) < compare:
                return False
        return last_ok and next_ok

    # --- галлоузы и начало строки -------------------------------------------
    def handle_gallows(self, is_paragraph_initial, is_line_initial, result):
        if is_line_initial:
            rand = self.rng.rand(100)
            if is_paragraph_initial and rand < PARAGRAPH_STARTS_WITH_GALLOW:
                result[0] = self.add_gallow(result[0], True, True)
            else:
                result[0] = self.add_line_initial_glyph(result[0])
        else:
            if result[0].starts_with_line_initial():
                rand = self.rng.rand(8)
                if rand < 3 and result[0].token_count() > 3:
                    result[0] = self.remove_line_initial_glyph(result[0])

        if result[0].contains_gallow():
            if not is_paragraph_initial:
                rand = self.rng.rand(100)
                if rand < PARAGRAPH_STARTS_WITH_GALLOW:
                    result[0] = self.replace_first_line_gallows(result[0])
            else:
                result[0] = self.replace_with_first_line_gallows(result[0])

    def add_line_initial_glyph(self, group):
        if group.starts_with_line_initial():
            return group
        rand = self.rng.rand(100)
        if rand >= 30:
            return group
        length = group.token_count()
        glyph = random_line_initial(self.rng)
        tokens = group.tokens[:]
        if (length > 2 and glyph in ("o", "y")
                and tokens[0] in ("d", "ch")):
            rand = self.rng.rand(100)
            if rand < 90:
                gallow = random_gallow(False, self.rng)
                if self._before(gallow, tokens[1]):
                    tokens[0] = gallow
        tokens.insert(0, glyph)
        candidate = GlyphGroup(tokens, group.generate_type)
        if self._to_initial(glyph, candidate.get_token(0)):
            return candidate
        return group

    def replace_first_line_gallows(self, group):
        tokens = group.tokens[:]
        for i, token in enumerate(tokens):
            if contains_first_line_gallow(token):
                tokens[i] = replace_first_line_gallow(
                    token, random_gallow(False, self.rng))
        return GlyphGroup(tokens, group.generate_type)

    def replace_with_first_line_gallows(self, group):
        tokens = group.tokens[:]
        for i, token in enumerate(tokens):
            if any(g in token for g in GALLOWS):
                tokens[i] = replace_gallows(token,
                                            random_gallow(True, self.rng))
        return GlyphGroup(tokens, group.generate_type)

    def reuse_last_morphed_group(self, is_paragraph_initial, result):
        if len(result) > 1:
            return
        if self.rng.rand(100) >= REUSE_LAST_PROBABILITY:
            return
        last_group = result[0]
        if last_group.contains_combinable_ligature():
            ligature = last_group.first_combinable_ligature()
            group_to_add = GlyphGroup(ligature, "SPLIT")
            if self.rng.rand(100) < 50:
                group_to_add = self.replace_random_token(group_to_add,
                                                         is_paragraph_initial)
            result.append(group_to_add)
        else:
            morphed = self.try_to_delete_prefix(last_group)
            if morphed != last_group:
                if self.rng.rand(100) < 50:
                    morphed = self.replace_random_token(morphed,
                                                        is_paragraph_initial)
                result.append(morphed)
