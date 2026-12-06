"""Генератор на слогах: слово = цепочка слогов, k/t — вставной буфер.

Публичный интерфейс пакета; ручки — `Config`. Части:

    decompositions   чтения из data/annotations/decompositions.tsv (237)
    vocabulary       prefix/core/ending из data/annotations/vocabulary.tsv (215)
    wheel            PRE_WHEEL/CORE_WHEEL/SUF_WHEEL из scripts/lib/text/inventory.py
    learned          весь словарь рукописи, разложенный на размеченные слоги

Это **инструмент, а не опыт**: в `results/` не пишет (ADR-0018). Пример:

    ./run -m scripts.mechanisms.generators.syllables
    ./run -m scripts.mechanisms.generators.syllables --model vocabulary --order 1
    ./run -m scripts.mechanisms.generators.syllables --buffer 0 --count 500

В ноутбуке те же параметры крутятся виджетами: notebooks/04_generator.ipynb.
"""
from .cli import main
from .config import BUFFERS, CONTROLS, END, MODELS, START, VOWELS, WEIGHTS, Config
from .inventory import Training, articles, learned, readings, wheel
from .model import Table, Word, generate
from .report import glyph_profile, profile, sample_text, stats

__all__ = [
    "BUFFERS", "CONTROLS", "END", "MODELS", "START", "VOWELS", "WEIGHTS",
    "Config", "Table", "Training", "Word",
    "articles", "generate", "glyph_profile", "learned", "main", "profile", "readings",
    "sample_text", "stats", "wheel",
]
