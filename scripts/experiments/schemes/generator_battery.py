"""Батарея для любого порождающего механизма.

Один и тот же набор мер для внешних генераторов (Timm и его варианты),
устройства и рукописи: числа, попадания в CORE_BAND, отношение к рукописи.

Генератор — функция `make(seed) -> [слово, ...]`, слова в EVA; глифовая
линейка применяется здесь же. Чтобы сравнивать честно, все тексты берутся
на равном объёме (по умолчанию — объём рукописи).

Запуск из своего скрипта:
    from scripts.experiments.schemes.generator_battery import run
    run("Timm default", lambda seed: timm.generate(seed=seed, lines=4300))
"""
from scripts.lib.core import canon
from scripts.lib.core import metrics as C
from scripts.lib.core.target import to_glyphs
from scripts.lib.out import tables as T

# объём рукописи в токенах — эталон для выравнивания
MANUSCRIPT_TOKENS = 34960


def measure(make, seed=1, n=MANUSCRIPT_TOKENS, glyphs=True):
    words = make(seed)
    if glyphs:
        words = [to_glyphs(w) for w in words]
    words = words[:n]
    m = C.metrics(words)
    hits = [k for k in canon.CORE_BAND
            if canon.CORE_BAND[k][0] <= m[k] <= canon.CORE_BAND[k][1]]
    spread = [k for k in canon.SPREAD
              if canon.SPREAD[k][0] <= m[k] <= canon.SPREAD[k][1]]
    return m, hits, spread, len(words)


def run(name, make, seed=1, n=MANUSCRIPT_TOKENS, glyphs=True):
    m, hits, spread, size = measure(make, seed=seed, n=n, glyphs=glyphs)
    order = ["types", "hapax", "length", "h2", "succ", "top10",
             "within", "boundary"]
    rows = [(name, m), ("рукопись", canon.EVA)]
    print(f"\n{name}: {len(hits)}/{len(canon.CORE_BAND)} в коридоре ядра "
          f"({', '.join(hits) or '—'}); {len(spread)}/{len(canon.SPREAD)} в полном "
          f"разбросе; объём {size} слов\n")
    print(T.table(rows))
    return m, hits, spread


if __name__ == "__main__":
    from scripts.lib.out import corpus

    def manuscript(seed=0):
        return corpus.manuscript()

    run("рукопись", manuscript)

    from scripts.mechanisms.generators import timm
    run("Timm (порт)", lambda seed: timm.generate_words(lines=4300, seed=seed))
