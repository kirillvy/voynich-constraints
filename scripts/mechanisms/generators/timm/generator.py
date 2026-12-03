"""Главный цикл SelfCitationTextGenerator и публичные функции."""
from .constants import (COMBINED_DISMISS_PROBABILITY, CURRIER, INITIAL_LINES,
                            LINES_PER_PAGE, LINES_TO_CREATE, MAX_LINE_LENGTH,
                            MAX_REPEAT_COUNT, MIN_LINE_LENGTH, RANDOM_SEED)
from .java import JavaRandom
from .glyph import replace_line_final_glyph, search_shorter_glyph
from .canfollow import CurveLineCanFollow
from .statistics import Statistics

from .constants import *  # noqa: F401,F403
from .glyph import GlyphGroup
from .java import JavaMap
from .source import PageSourceGroupChooser
from .morph import SlimGroupMorpher


class SelfCitationTextGenerator:
    """Главный цикл SelfCitationTextGenerator.generateText/generateLine."""

    def __init__(self, seed=RANDOM_SEED, lines=LINES_TO_CREATE,
                 initial_lines=INITIAL_LINES, stitch=0.0, stitch_mode="replace"):
        self.seed = seed
        self.stitch = stitch
        self.stitch_mode = stitch_mode
        self.carrier = {}
        self.lines_to_create = lines
        self.initial_lines = initial_lines
        self.rng = JavaRandom(seed)
        self.can_follow = CurveLineCanFollow()
        self.statistics = Statistics(self.rng, self.can_follow, CURRIER)
        self.chooser = PageSourceGroupChooser(self.rng, self.statistics)
        self.morpher = SlimGroupMorpher(self.rng, self.can_follow,
                                        self.statistics)
        self.generated_text = []
        self.line_arrays = []
        self.paragraph_initial_arrays = []

    def run(self):
        """Сгенерировать текст; возвращает список строк."""
        self.generated_text = []
        self.line_arrays = []
        self.paragraph_initial_arrays = []
        self._init_statistics()
        self._generate_text()
        return self.generated_text

    def _init_statistics(self):
        word_count = 0
        for line in self.initial_lines:
            words = line.split(" ")
            word_count += len(words)
            for word in words:
                group = GlyphGroup(word, "INITIAL")
                self.statistics.remember(group)
            if len(line) > MAX_LINE_LENGTH:
                self.generated_text.append(self._trim_initial_line(words))
            else:
                self.generated_text.append(line)
        if word_count < 6:
            self.statistics.remember(GlyphGroup("daiin", "INITIAL"))
            self.statistics.remember(GlyphGroup("ol", "INITIAL"))
            self.statistics.remember(GlyphGroup(
                "cheody" if CURRIER == "A" else "chedy", "INITIAL"))

    @staticmethod
    def _trim_initial_line(words):
        result = ""
        for word in words:
            if len(result) < MAX_LINE_LENGTH:
                result = word if not result else result + " " + word
        return result

    def _generate_text(self):
        self.statistics.lines_in_paragraph = len(self.generated_text)
        self.statistics.lines_in_page = len(self.generated_text)

        for i in range(len(self.generated_text), self.lines_to_create):
            is_paragraph_initial = self.statistics.lines_in_paragraph == 0
            is_paragraph_final = False

            self.statistics.new_line()
            if (self.statistics.lines_in_page == LINES_PER_PAGE
                    or i == self.lines_to_create - 1):
                is_paragraph_final = True
                self.statistics.new_page()
            elif (self.statistics.lines_in_page < LINES_PER_PAGE - 2
                  and self.statistics.lines_in_paragraph > 3
                  and i < self.lines_to_create - 2):
                rand = self.rng.rand(100)
                if rand < self.statistics.lines_in_paragraph * 10:
                    is_paragraph_final = True
                    self.statistics.new_paragraph()

            self.generated_text.append(self._generate_line(
                is_paragraph_initial, is_paragraph_final))

    def _generate_line(self, is_paragraph_initial, is_paragraph_final):
        is_line_initial = True
        line = ""
        max_line_length = MAX_LINE_LENGTH
        if is_paragraph_final:
            max_line_length = self.rng.rand(max_line_length)
            if max_line_length < MIN_LINE_LENGTH:
                max_line_length = MIN_LINE_LENGTH

        count = 0
        tries = 0
        groups = []
        last_generated = None
        last_source = None

        while len(line) + max(tries - 3, 0) < max_line_length:
            count += 1
            available = max_line_length - len(line)

            source = self.chooser.choose(
                self.line_arrays, self.paragraph_initial_arrays, groups,
                is_paragraph_initial, is_line_initial, 1)
            source = self._select_source(source, last_generated)

            use_source = False
            if source[0].token_count() > 5:
                rand = self.rng.rand(4)
                if len(source[0].glyph_group) < 4 + rand:
                    use_source = True
            else:
                use_source = True

            if (use_source and last_source is not None
                    and last_source[0] == source[0]):
                use_source = False

            if COMBINED_DISMISS_PROBABILITY > 0 and use_source:
                if source[0].generate_type == "COMBINE":
                    if source[1].generate_type == "COMBINE":
                        use_source = False
                    elif self.rng.rand(100) < COMBINED_DISMISS_PROBABILITY:
                        use_source = False

            force_usage = False
            if (not use_source and count > 100) or count > 105:
                source = self.statistics.suggest_groups_force(count - 100)
                use_source = True
                if count > 110:
                    force_usage = True
            if count > 130:
                raise RuntimeError("генератор зациклился на строке %r" % line)

            if not use_source:
                continue

            morphed = self.morpher.morph_group(
                source, last_generated, is_paragraph_initial, is_line_initial)
            if not morphed:
                continue

            first_group = morphed[0]
            use_morphed = self.can_follow.has_valid_start(first_group)

            equal_last = bool(groups) and first_group == groups[-1]
            if equal_last:
                use_morphed = self.rng.rand(100) < 50
            else:
                is_i = first_group.is_type_i()
                is_dy = first_group.is_type_dy()
                is_ol = first_group.is_type_ol()
                if is_i and self.statistics.repeated_i > MAX_REPEAT_COUNT:
                    use_morphed = False
                if is_dy and self.statistics.repeated_dy > MAX_REPEAT_COUNT:
                    use_morphed = False
                if is_ol and self.statistics.repeated_ol > MAX_REPEAT_COUNT:
                    use_morphed = False
                if (not is_i and not is_dy and not is_ol
                        and self.statistics.repeated_unknown > MAX_REPEAT_COUNT):
                    use_morphed = False

            if not use_morphed and not force_usage:
                continue

            morphed = self._stitch(morphed, last_generated)

            count = 0
            for index, morphed_group in enumerate(morphed):
                if available - len(morphed_group.glyph_group) <= 0:
                    morphed_group = self._try_to_trim(morphed_group, available)

                if available - len(morphed_group.glyph_group) >= 0:
                    if index == 0:
                        if is_line_initial:
                            is_line_initial = False
                        else:
                            line += " "
                            available -= 1
                    else:
                        line += " "
                        available -= 1
                    groups.append(morphed_group)
                    self.statistics.remember(morphed_group)
                    last_generated = morphed_group
                    line += morphed_group.glyph_group
                    available -= len(morphed_group.glyph_group)
                    tries = 0
                else:
                    tries += 1

        self._learn_carrier(groups)
        self.line_arrays.append(groups)
        if is_paragraph_initial:
            self.paragraph_initial_arrays.append(groups)
        return line

    def _carrier_target(self, previous):
        """Самый частый первый глиф после последнего глифа прошлого слова."""
        counts = self.carrier.get(previous.tokens[-1])
        if not counts:
            return None
        best = max(counts.values())
        return sorted(k for k, v in counts.items() if v == best)[0]

    def _select_source(self, source, previous):
        """Режим select: источник выбирается по носителю, а не переписывается."""
        if (self.stitch_mode != "select" or self.stitch <= 0
                or previous is None):
            return source
        if self.rng.rand(1000) >= self.stitch * 1000:
            return source
        target = self._carrier_target(previous)
        if target is None:
            return source
        candidates = [g for g in self.statistics.valid_groups
                      if g.tokens and g.tokens[0] == target]
        if not candidates:
            return source
        chosen = candidates[self.rng.rand(len(candidates))]
        return [chosen, source[1]]

    def _stitch(self, morphed, previous):
        """Перенос последнего глифа прошлого слова в начало следующего.

        Механизма связи слов у Тима нет; это добавка, которой в оригинале нет.
        Режимы:
          replace — первый глиф нового слова заменяется последним глифом
                    предыдущего (случайный перенос);
          prepend — последний глиф дописывается перед словом;
          carrier — первый глиф заменяется на самый частый продолжатель
                    этого глифа по уже сгенерированному тексту (таблица
                    переходов, как «носитель» в устройстве).
        """
        if (self.stitch <= 0 or previous is None or not morphed
                or self.stitch_mode == "select"):
            return morphed
        if self.rng.rand(1000) >= self.stitch * 1000:
            return morphed
        last = previous.tokens[-1]
        first = morphed[0]
        tokens = first.tokens[:]
        if self.stitch_mode == "prepend":
            if tokens and tokens[0] == last:
                return morphed
            tokens = [last] + tokens
        elif self.stitch_mode == "carrier":
            counts = self.carrier.get(last)
            if not counts:
                return morphed
            best = max(counts.values())
            candidates = sorted(k for k, v in counts.items() if v == best)
            tokens[0] = candidates[self.rng.rand(len(candidates))]
        else:
            tokens[0] = last
        return [GlyphGroup(tokens, first.generate_type)] + morphed[1:]

    def _learn_carrier(self, groups):
        """Запомнить переход «последний глиф слова → первый глиф следующего»."""
        for i in range(1, len(groups)):
            last = groups[i - 1].tokens[-1]
            start = groups[i].tokens[0]
            counts = self.carrier.setdefault(last, {})
            counts[start] = counts.get(start, 0) + 1

    @staticmethod
    def _try_to_trim(group, available):
        length = len(group.glyph_group)
        changed = False
        tokens = group.tokens[:]

        last_token = tokens[-1]
        new_token = replace_line_final_glyph(last_token)
        if last_token != new_token:
            length += len(new_token) - len(last_token)
            tokens[-1] = new_token
            changed = True

        for i, token in enumerate(tokens):
            if available < length:
                shorter = search_shorter_glyph(token)
                if shorter is not None:
                    tokens[i] = shorter[0]
                    length += len(shorter[0]) - len(token)
                    changed = True

        while available < length and len(tokens) > 2:
            removed = tokens.pop(0)
            length -= len(removed)
            changed = True

        if changed:
            return GlyphGroup(tokens, "SHORTEN")
        return group


def generate(lines=LINES_TO_CREATE, seed=RANDOM_SEED,
             initial_lines=INITIAL_LINES, stitch=0.0, stitch_mode="replace"):
    """Сгенерировать `lines` строк; список строк, как в файле джара.

    `stitch` — вероятность переноса последнего глифа в начало следующего
    слова (0 — оригинальное поведение Тима).
    """
    return SelfCitationTextGenerator(seed=seed, lines=lines,
                                     initial_lines=initial_lines,
                                     stitch=stitch,
                                     stitch_mode=stitch_mode).run()


def generate_words(lines=LINES_TO_CREATE, seed=RANDOM_SEED, stitch=0.0,
                   stitch_mode="replace"):
    """Плоский список слов сгенерированного текста."""
    return [word for line in generate(lines=lines, seed=seed, stitch=stitch,
                                      stitch_mode=stitch_mode)
            for word in line.split() if word]
