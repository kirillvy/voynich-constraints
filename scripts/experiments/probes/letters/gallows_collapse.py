"""Схлопывание галлоузов: что меняется в числах.

Гипотеза A (ADR-0015): внутри слова `k` и `t` — один знак в двух формах,
а выбор в начале слова привязан к слову. Тогда:

- слияние только внутренних `k/t` должно уменьшить число типов, но не токенов;
- слияние `k/t` везде — контроль: если разница с «только внутри» мала,
  позиция начала слова не важна;
- сильное слияние всех восьми — верхняя граница, а не доказательство.

Это наблюдение, а не приёмка механизма: канон и словарь не меняются.

Запуск: ./run -m scripts.experiments.probes.letters.gallows_collapse
"""
from __future__ import annotations

from scripts.lib.core import canon
from scripts.lib.core.metrics import metrics
from scripts.lib.out import corpus, results

BENCHES = ("cth", "ckh", "cfh", "cph")
SIMPLE = ("k", "t", "p", "f")


def _merge_letters(word: str, letters: str, representative: str, *, internal: bool) -> str:
    """Заменить letters на representative; internal — не трогать первую букву."""
    start = 1 if internal else 0
    return word[:start] + "".join(
        representative if c in letters else c for c in word[start:]
    )


def _merge_benches(word: str) -> str:
    """cth/ckh/cfh/cph -> cth; сначала длинные, иначе ch не трогаем."""
    for bench in BENCHES:
        word = word.replace(bench, "cth")
    return word


def collapse(toks, mode):
    """Преобразование корпуса; mode — имя строки таблицы."""
    out = []
    for w in toks:
        x = w
        if mode in ("k_t_internal", "k_t_global", "all_internal", "all_global"):
            x = _merge_letters(x, "kt", "t", internal=mode.endswith("internal"))
        if mode in ("p_f_internal", "p_f_global", "all_internal", "all_global"):
            x = _merge_letters(x, "pf", "f", internal=mode.endswith("internal"))
        if mode in ("benches", "all_internal", "all_global"):
            x = _merge_benches(x)
        out.append(x)
    return out


def pair_rows(toks):
    """Минимальные пары: частоты и доля в разделах (для A)."""
    pairs = [
        ("okaiin", "otaiin"),
        ("qokaiin", "qotaiin"),
        ("qokeedy", "qoteedy"),
        ("qokedy", "qotedy"),
        ("okeedy", "oteedy"),
    ]
    counts = {}
    pages = {}
    for row in corpus.manuscript_records():
        for w in row["tokens"]:
            counts[w] = counts.get(w, 0) + 1
            pages.setdefault(w, set()).add(row["page_id"])
    out = []
    for a, b in pairs:
        out.append((a, b, counts.get(a, 0), counts.get(b, 0), len(pages.get(a, ())), len(pages.get(b, ()))))
    return out


def main() -> None:
    toks = list(corpus.manuscript())
    modes = [
        ("baseline", "как есть"),
        ("k_t_internal", "k/t внутри слова"),
        ("k_t_global", "k/t везде"),
        ("p_f_internal", "p/f внутри слова"),
        ("p_f_global", "p/f везде"),
        ("benches", "cth/ckh/cfh/cph -> cth"),
        ("all_internal", "все восемь, только внутри"),
        ("all_global", "все восемь везде"),
    ]
    lines = [
        "# Схлопывание галлоузов: наблюдение",
        "",
        "Статус: наблюдение. Гипотеза A из [ADR-0015](../../../docs/adr/0015-gallows-one-letter.md):",
        "внутри слова `k` и `t` — один знак в двух формах; в начале слова выбор",
        "привязан к слову. Числа — только диагностика, не приёмка механизма.",
        "",
        "Данные: `data/third_party/eva_lines.jsonl`, только абзацные строки,",
        f"`corpus.manuscript()`; базовый объём — {len(toks)} токенов.",
        "",
        "| режим | что слито | типы | h2 | succ | within | top10 | length | hapax | стык |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    base = metrics(toks)
    for mode, title in modes:
        m = metrics(collapse(toks, mode))
        lines.append(
            f"| `{mode}` | {title} | {m['types']} | {m['h2']:.3f} | {m['succ']:.2f} | "
            f"{m['within']:.3f} | {m['top10']:.1f} | {m['length']:.2f} | {m['hapax']:.1f} | "
            f"{m['boundary']:.3f} |"
        )
    lines += [
        "",
        "Для сравнения канон EVA: h2 {:.2f}, succ {:.2f}, within {:.2f}, top10 {:.1f}, "
        "length {:.2f}, hapax {:.1f}, стык {:.3f} (всего {} типов).".format(
            canon.EVA["h2"], canon.EVA["succ"], canon.EVA["within"], canon.EVA["top10"],
            canon.EVA["length"], canon.EVA["hapax"], canon.EVA["boundary"], canon.EVA["types"],
        ),
        "",
        "## Минимальные пары",
        "",
        "| пара | частота A | частота B | страниц A | страниц B |",
        "|---|---:|---:|---:|---:|",
    ]
    for a, b, ca, cb, pa, pb in pair_rows(toks):
        lines.append(f"| `{a}` / `{b}` | {ca} | {cb} | {pa} | {pb} |")
    lines += [
        "",
        "## Что это значит",
        "",
        (
            f"Базовый профиль: {base['types']} типов, h2 {base['h2']:.3f}, "
            f"succ {base['succ']:.2f}, within {base['within']:.3f}, "
            f"top10 {base['top10']:.1f}, length {base['length']:.2f}, "
            f"hapax {base['hapax']:.1f}, стык {base['boundary']:.3f}."
        ),
        "",
        "Слияние только внутренних `k/t` уменьшает словарь, но не число токенов;",
        "если после этого профиль меняется не сильнее, чем при слиянии всех восьми,",
        "позиционная гипотеза A остаётся жизнеспособной. Если различия `k/t`",
        "сохраняются и в минимальных парах (разные разделы/соседи), A отвергается.",
        "",
        "Ограничения: это не тест условных распределений и не нуль; для A нужен",
        "отдельный прогон с контролем позиции и случайной перестановкой меток.",
    ]
    path = results.write(results.NUMBERS, "gallows_collapse.md", "\n".join(lines))
    print("\n".join(lines))
    print(f"\nзаписано: {path}")


if __name__ == "__main__":
    main()
