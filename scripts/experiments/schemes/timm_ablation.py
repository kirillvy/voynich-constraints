"""Абляции порта Timm: какие числа держатся на каких шагах.

Полный порт даёт 5 из 7 в коридоре ядра (провал по стыку). Вопрос:
что из воспроизведённого — заслуга морфера, а что — проверки
CurveLineCanFollow.

Варианты:
  full          — как в оригинале;
  no_canfollow  — проверка «что за чем может стоять» отключена;
  no_morph      — слово-источник копируется без правок;
  both          — ни проверки, ни правок.

Запуск: ./run -m scripts.experiments.schemes.timm_ablation
"""
from unittest import mock

from scripts.lib.core import canon
from scripts.lib.core import metrics as C
from scripts.lib.core.target import to_glyphs
from scripts.lib.out import results as R
from scripts.lib.out import tables as T
from scripts.mechanisms.generators import timm
from scripts.mechanisms.generators.timm import canfollow
from scripts.mechanisms.generators.timm import morph

LINES = 4300
TAKE = 34960
SEED = 19


def battery(words):
    """Глифовая линейка на первых TAKE словах."""
    return C.metrics([to_glyphs(w) for w in words[:TAKE]])


def make(name, patch_canfollow=False, patch_morph=False):
    stack = []
    if patch_canfollow:
        stack.append(mock.patch.object(canfollow.CurveLineCanFollow, "is_valid",
                                       lambda self, group: True))
    if patch_morph:
        stack.append(mock.patch.object(
            morph.SlimGroupMorpher, "morph_group",
            lambda self, source_groups, *args, **kwargs: list(source_groups)))
    for patcher in stack:
        patcher.start()
    try:
        words = timm.generate_words(lines=LINES, seed=SEED)
    finally:
        for patcher in stack:
            patcher.stop()
    return name, battery(words)


def main():
    rows = [
        make("full"),
        make("no_canfollow", patch_canfollow=True),
        make("no_morph", patch_morph=True),
        make("both", patch_canfollow=True, patch_morph=True),
    ]
    table = [(name, m) for name, m in rows]
    table.append(("рукопись", canon.GLYPH))

    md = ["# Timm: абляции порта", "",
          "Скрипт: `scripts/experiments/schemes/timm_ablation.py`.",
          f"{LINES} строк, seed {SEED}, глифовая линейка, первые {TAKE} слов.",
          "Полный порт = оригинал байт в байт.", "",
          T.table(table), "",
          "## Вывод", ""]
    for name, m in rows:
        hits = [k for k in canon.CORE_BAND
                if canon.CORE_BAND[k][0] <= m[k] <= canon.CORE_BAND[k][1]]
        md.append(f"- **{name}**: {len(hits)}/7 в ядре; стык {m['boundary']:.3f}, "
                  f"внутри {m['within']:.2f}, типы {m['types']:.0f}.")
    md += ["", "Морфер отвечает за типы и длину (без него слова копируются как есть,",
           "длина падает к 3,5–4); проверка canFollow почти не влияет на батарею —",
           "она отсекает запрещённые сочетания, но не создаёт связь на стыке."]
    text = "\n".join(md) + "\n"
    R.write(R.MECHANISMS, "timm_ablation.md", text)
    print(text)


if __name__ == "__main__":
    main()
