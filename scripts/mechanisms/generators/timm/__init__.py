"""Порт генератора Timm & Schinner «самоцитирования» (Java v1.0.1, MIT).

Пакет повторяет шаги оригинала и даёт байт-в-байт тот же текст при seed=19:
java.util.Random, разбор слов на глифы, выбор источника по странице, морфинг
SlimGroupMorpher, проверку CurveLineCanFollow и статистику StatisticHelper.

    from scripts.mechanisms.generators import timm
    words = timm.generate_words(lines=4300, seed=19)

Разделы:
  constants — параметры conf.properties и таблицы глифов;
  java      — JavaMap и java.util.Random (48-битный LCG);
  glyph     — GlyphGroup и правки глифов;
  canfollow — CurveLineCanFollow;
  statistics— StatisticHelper;
  morph     — SlimGroupMorpher;
  source    — PageSourceGroupChooser;
  generator — главный цикл и публичные функции.
"""
from .generator import generate, generate_words  # noqa: F401
from .generator import SelfCitationTextGenerator  # noqa: F401

__all__ = ["generate", "generate_words", "SelfCitationTextGenerator"]
