"""StatisticHelper: статистика для выбора источника."""
from .constants import CURRIER, DY_MIN_PERCENTAGE, I_MIN_PERCENTAGE, OL_MIN_PERCENTAGE

from .constants import *  # noqa: F401,F403
from .glyph import GlyphGroup
from .java import JavaMap, JavaRandom


class Statistics:
    """StatisticHelper: словари для выбора источника и счётчики повторов."""

    def __init__(self, rng, can_follow, currier=CURRIER):
        self.rng = rng
        self.can_follow = can_follow
        self.currier = currier
        self.valid_groups = JavaMap()
        self.all_groups = JavaMap()
        self.lines_in_page = 0
        self.lines_in_paragraph = 0
        self.stat_tokens = 0
        self.stat_i = 0
        self.stat_dy = 0
        self.stat_ol = 0
        self.repeated_i = 0
        self.repeated_dy = 0
        self.repeated_ol = 0
        self.repeated_unknown = 0
        self.usage_i_page = JavaMap()
        self.usage_dy_page = JavaMap()
        self.usage_ol_page = JavaMap()
        self.group_i_page = JavaMap()
        self.group_dy_page = JavaMap()
        self.group_ol_page = JavaMap()

    def new_line(self):
        self.lines_in_page += 1
        self.lines_in_paragraph += 1

    def new_page(self):
        self.lines_in_page = 0
        self.lines_in_paragraph = 0
        self.usage_i_page.clear()
        self.usage_dy_page.clear()
        self.usage_ol_page.clear()
        self.group_i_page.clear()
        self.group_dy_page.clear()
        self.group_ol_page.clear()

    def new_paragraph(self):
        self.lines_in_paragraph = 0

    @staticmethod
    def _add(target, group):
        target.add(group, 1)

    def remember(self, group):
        if (group.generate_type == "INITIAL"
                or (self.can_follow.is_valid(group)
                    and group.token_count() < 8
                    and group.generate_type != "COMBINE")):
            self._add(self.valid_groups, group)
        self._add(self.all_groups, group)

        self.stat_tokens += 1
        if group.is_type_i():
            self._add(self.usage_i_page, group)
            self._add(self.group_i_page, group)
            self.repeated_dy = 0
            self.repeated_ol = 0
            self.repeated_unknown = 0
            self.stat_i += 1
            self.repeated_i += 1
        elif group.is_type_dy():
            self._add(self.usage_dy_page, group)
            self._add(self.group_dy_page, group)
            self.repeated_unknown = 0
            self.repeated_i = 0
            self.repeated_ol = 0
            self.stat_dy += 1
            self.repeated_dy += 1
        elif group.is_type_ol():
            self._add(self.usage_ol_page, group)
            self._add(self.group_ol_page, group)
            self.repeated_unknown = 0
            self.repeated_i = 0
            self.repeated_dy = 0
            self.stat_ol += 1
            self.repeated_ol += 1
        else:
            self.repeated_i = 0
            self.repeated_dy = 0
            self.repeated_ol = 0
            self.repeated_unknown += 1

    def has_suggested_groups(self):
        share_i = self.stat_i / self.stat_tokens
        share_dy = self.stat_dy / self.stat_tokens
        share_ol = self.stat_ol / self.stat_tokens
        if self.currier == "B":
            return share_i < I_MIN_PERCENTAGE or share_dy < DY_MIN_PERCENTAGE
        if self.currier == "A":
            return share_i < I_MIN_PERCENTAGE or share_ol < OL_MIN_PERCENTAGE
        return share_i < I_MIN_PERCENTAGE

    def suggest_groups(self):
        share_i = self.stat_i / self.stat_tokens
        share_dy = self.stat_dy / self.stat_tokens
        share_ol = self.stat_ol / self.stat_tokens
        if self.currier == "B":
            if share_i < I_MIN_PERCENTAGE:
                return [self._choose_i()]
            if share_dy < DY_MIN_PERCENTAGE:
                return [self._choose_dy()]
        elif self.currier == "A":
            if share_i < I_MIN_PERCENTAGE:
                return [self._choose_i()]
            if share_ol < OL_MIN_PERCENTAGE:
                return [self._choose_ol()]
        elif share_i < I_MIN_PERCENTAGE:
            return [self._choose_i()]
        return []

    def suggest_groups_force(self, try_count):
        if try_count < 12:
            result = self.suggest_groups()
            if result:
                return result
        else:
            result = []
        if self.currier == "B":
            if try_count % 3 == 0:
                result += [self._choose_i(), self._choose_dy()]
            elif try_count % 3 == 1:
                result += [self._choose_dy(), self._choose_i()]
            else:
                result += [self._choose_ol(), self._choose_i()]
        elif self.currier == "A":
            if try_count % 3 == 0:
                result += [self._choose_i(), self._choose_ol()]
            elif try_count % 3 == 1:
                result += [self._choose_ol(), self._choose_i()]
            else:
                result += [self._choose_dy(), self._choose_i()]
        else:
            result += [self._choose_i(), self._choose_ol()]
        return result

    def _choose_top(self, default, usage):
        best = default
        best_count = 0
        for group, count in usage.items():
            if count > best_count:
                best_count = count
                best = group
        return best

    def _choose_i(self):
        return self._choose_top(GlyphGroup("daiin", "INITIAL"),
                                self.usage_i_page)

    def _choose_dy(self):
        default = "cheody" if self.currier == "A" else "chedy"
        return self._choose_top(GlyphGroup(default, "INITIAL"),
                                self.usage_dy_page)

    def _choose_ol(self):
        return self._choose_top(GlyphGroup("chol", "INITIAL"),
                                self.usage_ol_page)
