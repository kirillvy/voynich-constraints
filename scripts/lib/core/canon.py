"""Канонические числа рукописи — без импортов, чтобы не было циклов.

Модуль-данные: только значения. Всё остальное (отклонения, приёмка) — в `target.py`.
Менять здесь = менять канон; после изменения перегенерировать baseline/compare/glyph.
"""
EVA = {"types": 7045, "hapax": 68.0, "length": 4.98, "h2": 2.32,
           "succ": 8.23, "top10": 35.6, "within": 1.67, "boundary": 0.164}

GLYPH = {"types": 7045, "hapax": 68.02, "length": 4.456, "h2": 2.503,
             "succ": 9.699, "top10": 34.23, "within": 1.503, "boundary": 0.174}

CORRIDOR = {
    "hapax":    (66.4, 83.4),
    "length":   (4.11, 4.75),
    "h2":       (2.07, 2.65),
    "succ":     (6.19, 10.28),
    "top10":    (30.0, 44.9),
    "within":   (1.39, 1.81),
    "boundary": (0.117, 0.326),
}

FOR_CALIBRATION = ("types", "length", "within", "top10")
HELD_OUT = ("h2", "succ", "hapax", "boundary")
NOT_IN_ACCEPTANCE = ("types",)

MAP = [("cth", "C"), ("ckh", "K"), ("cfh", "F"), ("cph", "P"), ("ch", "H"), ("sh", "S")]
