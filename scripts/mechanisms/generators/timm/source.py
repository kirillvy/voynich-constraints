"""PageSourceGroupChooser: выбор источника по странице."""
from .constants import (PARAGRAPH_INITIAL_PROBABILITY, SAME_POSITION_PROBABILITY,
                            SUGGESTIONS_PROBABILITY)

from .constants import *  # noqa: F401,F403
from .glyph import GlyphGroup
from .statistics import Statistics


class PageSourceGroupChooser:
    """PageSourceGroupChooser: источник — уже написанные строки страницы."""

    def __init__(self, rng, statistics):
        self.rng = rng
        self.statistics = statistics
        self.same_position_probability = SAME_POSITION_PROBABILITY
        self.line_initial_probability = max(
            10, SAME_POSITION_PROBABILITY // 2)

    def choose(self, generated_lines, paragraph_lines, actual_line,
               is_paragraph_initial, is_line_initial, initial_line_count):
        mode = "LOCALY"
        if len(generated_lines) < initial_line_count:
            mode = "RANDOM"

        rand = self.rng.rand(100)
        if (is_paragraph_initial and len(paragraph_lines) > 1
                and (is_line_initial
                     or (len(actual_line) > 1
                         and rand < PARAGRAPH_INITIAL_PROBABILITY))):
            mode = "PARAGRAPH_INITIAL"

        if self.statistics.has_suggested_groups():
            rand = self.rng.rand(100)
            if rand < SUGGESTIONS_PROBABILITY:
                mode = "SUGGESTION"

        if mode == "RANDOM":
            result = self.choose_randomly(self.statistics.valid_groups)
        elif mode == "LOCALY":
            result = self.choose_from_page(generated_lines, actual_line,
                                           is_line_initial)
        elif mode == "PARAGRAPH_INITIAL":
            result = self.choose_from_paragraph(paragraph_lines)
        else:
            result = self.choose_suggestion()

        self.remove_initial_gallow(result)
        return result

    def choose_randomly(self, dictionary):
        groups = list(dictionary)
        if not groups:
            raise RuntimeError("пустой словарь источников")
        first = self.rng.rand(len(groups))
        second = self.rng.rand(len(groups))
        return [groups[first], groups[second]]

    def choose_from_page(self, generated_lines, actual_line, is_line_initial):
        lines_in_page = self.statistics.lines_in_page
        index = len(generated_lines) - (
            1 + self.rng.rand(max(2, lines_in_page) - 2))
        if index < 0:
            index = len(generated_lines) - 1
        source_line = generated_lines[index]

        rand = self.rng.rand(100)
        probability = (self.line_initial_probability if is_line_initial
                       else self.same_position_probability)
        if rand <= probability:
            pos = self.calc_line_position(actual_line, source_line)
        else:
            pos = self.rng.rand(len(source_line))
        return self._neighbours(source_line, pos)

    def choose_from_paragraph(self, paragraph_lines):
        line = paragraph_lines[self.rng.rand(len(paragraph_lines))]
        pos = self.rng.rand(len(line))
        return self._neighbours(line, pos)

    @staticmethod
    def _neighbours(source_line, pos):
        result = [source_line[pos]]
        if pos < len(source_line) - 1:
            result.append(source_line[pos + 1])
        elif pos > 0:
            result.append(source_line[pos - 1])
        else:
            result.append(source_line[pos])
        return result

    def choose_suggestion(self):
        result = self.statistics.suggest_groups()
        if len(result) == 1:
            result = result + [self.choose_randomly(
                self.statistics.valid_groups)[0]]
        return result

    @staticmethod
    def calc_line_position(actual_line, source_line):
        writing_pos = 0
        for group in actual_line:
            writing_pos += len(group.glyph_group) + 1
        source_pos = 0
        for i, group in enumerate(source_line):
            source_pos += len(group.glyph_group) + 1
            if writing_pos <= source_pos:
                return i
        return min(len(source_line) - 1, len(actual_line))

    @staticmethod
    def remove_initial_gallow(result):
        for i, group in enumerate(result):
            if group.starts_with_gallow():
                tokens = group.tokens[1:]
                if tokens:
                    result[i] = GlyphGroup(tokens, group.generate_type)
