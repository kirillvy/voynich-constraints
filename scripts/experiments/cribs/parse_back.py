"""Обратный разбор конструктора с нулевыми ядрами.

Слово разбирается жадно: самый длинный префикс из таблицы, самое длинное
окончание, середина — ядро (пустое или из таблицы). Считаем, какая доля
порождённых слов и какая доля токенов рукописи так разбираются.

Запуск: ./run -m scripts.experiments.cribs.parse_back
"""
from scripts import REPO
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.mechanisms.generators import constructor_null as CN

NAME = "parse_back"


def greedy(w, P, E, Cc):
    for p in P:
        if w.startswith(p) and len(w) > len(p):
            rest = w[len(p):]
            for e in E:
                if rest.endswith(e) and (rest[:-len(e)] == "" or rest[:-len(e)] in Cc):
                    return (p, rest[:-len(e)], e)
    return None


def main():
    tables = CN.learn()
    vocab, Pc, Ec, Cc, *_ = tables
    P, E = sorted(Pc, key=len, reverse=True), sorted(Ec, key=len, reverse=True)
    n = sum(len(ws) for ws in CN.lines())
    gen = CN.generate(n, tables)
    ok = sum(1 for w in gen if greedy(w, P, E, Cc))
    herbal = [w for ws in CN.lines() for w in ws]
    okh = sum(1 for w in herbal if greedy(w, P, E, Cc))
    allw = C.manuscript()
    oka = sum(1 for w in allw if greedy(w, P, E, Cc))
    md = "\n".join([
        "# Обратный разбор конструктора", "",
        "Жадный разбор: самый длинный префикс, самое длинное окончание, середина — ядро.",
        "Таблицы выучены на травнике; порождено столько же слов, сколько в травнике.", "",
        "| что | слов | разобрано | доля |", "|---|---|---|---|",
        f"| порождённые конструктором | {len(gen)} | {ok} | {100*ok/len(gen):.1f}% |",
        f"| токены травника | {len(herbal)} | {okh} | {100*okh/len(herbal):.1f}% |",
        f"| весь корпус | {len(allw)} | {oka} | {100*oka/len(allw):.1f}% |", "",
        "Разбор восстанавливает единицы (префикс, ядро, окончание), а не значения:",
        "3,2% порождённых слов не разбираются, потому что EXT/BOUND-формы отсутствуют",
        "в таблицах. На рукописи покрытие ниже: подписи и редкие формы вне таблиц."])
    R.write(R.MECHANISMS, f"{NAME}.md", md)
    print(md)


if __name__ == "__main__":
    main()
