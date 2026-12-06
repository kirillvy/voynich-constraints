"""Конструктор «префикс + [ядро] + окончание» как механизм семейства.

Тот же генератор, что в `scripts.mechanisms.generators.constructor_null`,
но через интерфейс nullable_cypher: слово целиком, а не по единицам.
Служит проверкой, что «шифровальный метод, дающий цифры травника»,
доступен внутри семейства.

Запуск: ./run -m scripts.mechanisms.nullable_cypher.constructor
"""
from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.out import results as R
from scripts.mechanisms.generators.constructor_null import generate, learn, lines

NAME = "constructor"


def encode(words):
    return generate(len(words), learn())


def decode(word, tables):
    """Обратный разбор: префикс + [ядро] + окончание по тем же таблицам."""
    _vocab, P, E, Cc, _T1, _T2, _T3, _T4, _T7 = tables
    for p in sorted(P, key=len, reverse=True):
        if not word.startswith(p) or len(word) == len(p):
            continue
        rest = word[len(p):]
        for e in sorted(E, key=len, reverse=True):
            if not rest.endswith(e):
                continue
            core = rest[:-len(e)]
            if core in Cc or core == "":
                return p, core, e
    return None


def main():
    words = [w for ws in lines() for w in ws]
    tables = learn()
    out = generate(len(words), tables)
    ok = sum(1 for w in out if decode(w, tables))
    m = M.metrics(out)
    target = {"types": 3324, "hapax": 68.7, "length": 4.77, "h2": 2.40,
              "succ": 7.98, "top10": 35.66, "within": 1.60, "boundary": 0.118}
    md = ["# Нулевой конструктор как механизм семейства", "",
          f"Обратный разбор (префикс + [ядро] + окончание): {100*ok/len(out):.1f}% слов.", "",
          "| мера | конструктор | травник | рукопись |", "|---|---|---|---|"]
    for k, name in (("types", "типы"), ("hapax", "гапакс"), ("length", "длина"),
                    ("h2", "h2"), ("succ", "продолжения"), ("top10", "топ-10"),
                    ("within", "внутри"), ("boundary", "стык")):
        md.append(f"| {name} | {m[k]:.3f} | {target[k]:.3f} | {C.EVA[k]:.3f} |")
    md += ["", "## Как воспроизвести", "",
           "```bash", "./run -m scripts.mechanisms.nullable_cypher.constructor", "```"]
    R.write(R.MECHANISMS, f"generators/nullable_cypher/{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
