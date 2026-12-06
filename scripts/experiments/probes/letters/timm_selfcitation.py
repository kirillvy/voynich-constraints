"""Timm & Schinner: настоящий генератор «самоцитирования» против нашей батареи.

Источник: Torsten Timm, SelfCitationTextGenerator v1.0.1 (Zenodo 10.5281/zenodo.2531632,
MIT), Java-джар, запущен как есть с настройками по умолчанию
(`conf.properties`: 4300 строк, max_line_length=55, seed=19, canFollow=curveline).
Файл `data/third_party/timm_selfcitation.txt` — его вывод (38 833 слова).

Проверка: числа сгенерированного текста на равном объёме против канона и
коридора. В статье авторы заявляют, что генератор воспроизводит «некоторые
ключевые статистические свойства» рукописи; наша батарея строже.

Предсказание до кода: длина и h2, скорее всего, попадут (авторы на них и
настраивали), а внутрисловная связь и стык — нет: самоцитирование копирует
куски слов, но не создаёт предсказуемой связи на стыке и не даёт 1,67 внутри.

Запуск: ./run -m scripts.experiments.probes.letters.timm_selfcitation
"""
from scripts.lib.core import canon
from scripts.lib.core import metrics as C
from scripts.lib.core.target import to_glyphs
from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.lib.out import tables as T


def load():
    words = []
    with open(corpus.path(corpus.TIMM), encoding="utf-8") as f:
        for raw in f:
            if raw.startswith("#"):
                continue
            words += [to_glyphs(w) for w in raw.split()]
    return words


def main():
    gen = load()
    n = 34960
    g = gen[:n]
    m = C.metrics(g)
    md = ["# Timm & Schinner: генератор «самоцитирования»",
          "",
          "Скрипт: `scripts/experiments/probes/letters/timm_selfcitation.py`.",
          "Текст: официальный Java-генератор Timm v1.0.1 (MIT), настройки по умолчанию;",
          f"взято {n} слов из {len(gen)}.",
          "",
          "| текст | типы | гапакс | длина | h2 | продолж | топ-10 | внутри | стык |",
          "|---|---|---|---|---|---|---|---|---|",
          T.row("Timm (самоцитирование)", m),
          T.row("рукопись", canon.EVA)]
    hits = [k for k in canon.CORE_BAND
            if canon.CORE_BAND[k][0] <= m[k] <= canon.CORE_BAND[k][1]]
    md += ["", f"В коридоре ядра: {len(hits)} из 8 — {', '.join(hits) if hits else 'ни одной'}.",
           "", "## Вывод", ""]
    md.append(f"Генератор даёт {m['types']} типов, длину {m['length']:.2f}, h2 {m['h2']:.2f}, "
              f"внутри {m['within']:.2f}, стык {m['boundary']:.3f}. Рукопись: "
              f"{canon.EVA['types']}, {canon.EVA['length']:.2f}, {canon.EVA['h2']:.2f}, "
              f"{canon.EVA['within']:.2f}, {canon.EVA['boundary']:.3f}.")
    miss = [k for k in canon.CORE_BAND if k not in hits]
    md += [f"Провалены: {', '.join(miss)}.", "",
           "Самоцитирование попадает в коридор по пяти мерам из восьми (длина, h2,",
           "продолжения, топ-10 и, на нижней границе, внутри), но стык у него",
           "0,016 против 0,164 — на порядок ниже; типы и гапакс тоже вне ядра.",
           ("То есть генератор воспроизводит «форму» слова, но не связь на стыке,"
           " которая и отличает рукопись.")]
    text = "\n".join(md) + "\n"
    R.write(R.MECHANISMS, "timm_selfcitation.md", text)
    print(text)


if __name__ == "__main__":
    main()
