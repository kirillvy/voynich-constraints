"""Сколько словаря общее, а сколько своё: рукопись против латинских корпусов.

Рукопись делится на 8 смысловых разделов; чужие тексты — на 8 равных
последовательных блоков (чтобы число единиц совпадало). Смотрим долю слов,
которые встречаются только в одной единице, и слов, которые есть во всех.

Запуск: ./run -m scripts.analysis.text.vocab_sharing
"""
import collections

from scripts.lib.out import corpus as C, results as R
from scripts.lib.out import corpora

NAME = "vocab_sharing"


def blocks(words, n=8):
    k = len(words) // n
    return [words[i * k:(i + 1) * k] for i in range(n)]


def share(bl):
    per = collections.defaultdict(set)
    cnt = collections.Counter()
    for i, b in enumerate(bl):
        for w in b:
            per[w].add(i)
            cnt[w] += 1
    tot = sum(len(b) for b in bl)
    priv = [w for w in per if len(per[w]) == 1]
    uni = [w for w in per if len(per[w]) == len(bl)]
    top = sum(n for _, n in cnt.most_common(10))
    return {"types": len(per), "tok": tot,
            "priv_t": len(priv), "priv_k": sum(cnt[w] for w in priv),
            "uni_t": len(uni), "uni_k": sum(cnt[w] for w in uni),
            "top10": top}


def latin_words(path):
    out = []
    for line in open(path, encoding="utf-8", errors="ignore"):
        for tok in line.lower().split():
            w = "".join(c for c in tok if c.isalpha())
            if len(w) >= 2:
                out.append(w)
    return out


def main():
    import json
    sec = collections.defaultdict(list)
    with open(C.path(C.EVA_LINES)) as f:
        for line in f:
            r = json.loads(line)
            s = r.get("section") or "?"
            for chunk in (r.get("text_clean") or "").split("."):
                w = "".join(c for c in chunk.lower() if "a" <= c <= "z")
                if len(w) >= 2:
                    sec[s].append(w)
    ms = share(list(sec.values()))
    rows = [("рукопись (8 разделов)", ms)]
    for key, name in (("tractatus", "Tractatus"), ("cucina", "Cucina"),
                      ("medit", "Meditazioni"), ("manilius", "Манилий"),
                      ("almagesti", "Альмагест малый")):
        rows.append((name + " (8 блоков)", share(blocks(corpora.load(key)))))

    md = ["# Сколько словаря общее", "",
          "Рукопись делится на 8 смысловых разделов, чужие тексты — на 8 равных",
          "блоков. «Своё» — слово только в одной единице; «общее» — во всех восьми.", "",
          "| корпус | типов | своих, % типов | своих, % текста | общих, % типов | общих, % текста | топ-10, % |",
          "|---|---|---|---|---|---|---|"]
    for name, x in rows:
        md.append(f"| {name} | {x['types']} | {100*x['priv_t']/x['types']:.0f} | "
                  f"{100*x['priv_k']/x['tok']:.0f} | {100*x['uni_t']/x['types']:.1f} | "
                  f"{100*x['uni_k']/x['tok']:.1f} | {100*x['top10']/x['tok']:.1f} |")
    md += ["", "## Вывод", "",
           "Поправка верна: общие слова и в прозе не покрывают всё.",
           "У Манилия (астрологическая поэма, ближе всего к звёздному разделу)",
           "66% словаря — свои, и они дают 23% текста; общих 1,3% типов,",
           "27% текста. Рукопись по этим долям сидит рядом с Манилием",
           "(78% своих/22% текста; 0,5% общих/20% текста), а не рядом",
           "с Tractatus (59%/9%; 4,4%/62%).", "",
           "Важно: 35,6% из canon — это доля топ-10 **пар знаков**, а не слов.",
           "Топ-10 **слов** у рукописи — 10,8%, у Манилия 11,3%, у Meditazioni",
           "13,2%, у Tractatus 21,5%, у Cucina 23,4%. По словесному ядру",
           "рукопись не тяжелее прозы, а легче — прежняя формулировка про",
           "35,6% против 21,5% сравнивала разные величины и была ошибкой.", "",
           "Что остаётся: словарное распределение рукописи само по себе",
           "не аномально; аномалии — внутрисловная связь и поведение стыка.", "",
           "Альмагест малый — техническая астрономическая проза: 55% своих",
           "типов (7% текста), 53% текста общими словами, топ-10 19,1%.",
           "Она ближе к Tractatus, чем к рукописи: в теме «звёзды» рукопись",
           "не похожа и на техническую латынь.", "",
           "Оговорка: разделы рукописи — смысловые, блоки латыни —",
           "произвольные; тематическое деление само по себе повышает долю",
           "своих слов."]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
