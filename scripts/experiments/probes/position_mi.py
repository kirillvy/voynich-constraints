"""Позиционная связь слов: есть ли у рукописи «ключевые слова» у краёв строки.

Montemurro & Zanette (2013) утверждали, что слова рукописи группируются по
позициям в строке сильнее, чем в сравнимых текстах, и что это признак языка
(семантические «ключевые слова»). Проверка прямая: взаимная информация между
словом и позицией (начало/середина/конец строки) на равном объёме, с нулём —
перестановкой слов внутри каждой строки (длины строк сохраняются).

Предсказание до кода: в любой прозе есть функциональные слова у краёв (артикли,
предлоги), поэтому MI > нуля ожидается везде. Вопрос не «есть ли связь», а
«больше ли она, чем у латыни того же объёма». Если MI рукописи лежит в
диапазоне латыни — «ключевые слова» ничего специфического не доказывают.

Запуск: ./run -m scripts.experiments.probes.position_mi
"""
import collections
import math
import random

from scripts.lib.core.target import to_glyphs
from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.lib.out import tables as T

N = 30000
SHUFFLES = 100


def mi(rows):
    """MI(слово; позиция) для списка строк-токенов."""
    joint = collections.Counter()
    wcount = collections.Counter()
    pcount = collections.Counter()
    total = 0
    for line in rows:
        L = len(line)
        for i, w in enumerate(line):
            if L == 1:
                pos = "mid"
            elif i == 0:
                pos = "first"
            elif i == L - 1:
                pos = "last"
            else:
                pos = "mid"
            joint[(w, pos)] += 1
            wcount[w] += 1
            pcount[pos] += 1
            total += 1
    m = 0.0
    for (w, pos), c in joint.items():
        p = c / total
        m += p * math.log2(p * total * total / (wcount[w] * pcount[pos]))
    return m


def shuffle_within(rows, rng):
    out = []
    for line in rows:
        line = list(line)
        rng.shuffle(line)
        out.append(line)
    return out


def load_manuscript():
    import json
    rows = []
    with open(corpus.path(corpus.EVA_LINES), encoding="utf-8") as f:
        for raw in f:
            r = json.loads(raw)
            if r.get("line_type") != "paragraph":
                continue
            toks = [to_glyphs(t) for t in r["text_clean"].split(".") if t]
            if toks:
                rows.append(toks)
    return rows


def load_lines(name, min_words=3, limit=N):
    """Строки настоящего текста: файл читается построчно, слова — буквы."""
    rows, total = [], 0
    with open(corpus.path(name), encoding="utf-8") as f:
        for raw in f:
            line = [w for w in
                    ("".join(ch.lower() for ch in word if ch.isalpha())
                     for word in raw.split())
                    if w]
            if len(line) >= min_words:
                rows.append(line)
                total += len(line)
                if total >= limit:
                    break
    return rows


def main():
    man = load_manuscript()
    md = ["# Позиционная связь слов (Montemurro & Zanette)",
          "",
          "Скрипт: `scripts/experiments/probes/position_mi.py`.",
          f"MI между словом и позицией (начало/середина/конец) — наблюдаемая и нуль "
          f"({SHUFFLES} перестановок внутри строк).",
          "",
          "| текст | слов | строк | MI | нуль (медиана) | 95% нуля |",
          "|---|---|---|---|---|---|"]
    out = {}
    dante = load_lines(corpus.DANTE)
    medit = load_lines(corpus.MEDIT)
    for name, rows in (("рукопись", man), ("Данте (стихи)", dante),
                       ("Meditazioni (проза)", medit)):
        obs = mi(rows)
        rng = random.Random(1)
        nulls = sorted(mi(shuffle_within(rows, rng)) for _ in range(SHUFFLES))
        q95 = nulls[int(0.95 * (SHUFFLES - 1))]
        med = nulls[SHUFFLES // 2]
        out[name] = (obs, med, q95, sum(len(r) for r in rows), len(rows))
        md.append(f"| {name} | {sum(len(r) for r in rows)} | {len(rows)} | "
                  f"{obs:.4f} | {med:.4f} | {q95:.4f} |")
    o_man, m_man, q_man, _, _ = out["рукопись"]
    refs = {k: out[k] for k in out if k != "рукопись"}
    md += ["", "## Вывод", ""]
    md.append(f"- Рукопись: MI {o_man:.4f}, нуль {m_man:.4f} "
              f"(сдвиг {o_man - m_man:+.4f}).")
    for name, (o, m, q, _, _) in refs.items():
        md.append(f"- {name}: MI {o:.4f}, нуль {m:.4f} (сдвиг {o - m:+.4f}).")
    best = max(refs.items(), key=lambda kv: kv[1][0])
    md.append("")
    if o_man <= best[1][0]:
        md.append(f"MI рукописи не выше лучшего контрольного текста ({best[0]}, "
                  f"{best[1][0]:.4f}): позиционная связь у краёв строки есть и в "
                  "обычных текстах той же эпохи. То есть мера не различает рукопись "
                  "и прозу: у рукописи связь даже слабее. Утверждение об аномальной "
                  "позиционной организации по этой мере не воспроизводится, и на "
                  "вопрос «язык или нет» мера не отвечает.")
    else:
        md.append(f"MI рукописи выше контрольных текстов (лучший — {best[0]}, "
                  f"{best[1][0]:.4f}): есть специфика, надо смотреть, какие слова "
                  "создают связь, и проверять на отложенных страницах.")
    md += ["", "Оговорка: позиции — три класса (начало/середина/конец), слова не "
           "лемматизированы; вывод относится к этой гранулярности, а не к статье "
           "целиком."]
    text = "\n".join(md) + "\n"
    R.write(R.STRUCTURE, "position_mi.md", text)
    print(text)


if __name__ == "__main__":
    main()
