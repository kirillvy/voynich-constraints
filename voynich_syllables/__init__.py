"""voynich_syllables — слоговый генератор текста «как в рукописи Войнича».

Автономный: только стандартная библиотека и таблицы в `data/`.
"""

from .generate import generate
from .tables import Tables

__all__ = ["Tables", "generate"]
__version__ = "0.1.0"
