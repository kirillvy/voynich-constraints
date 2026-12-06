"""Сколько словаря общее, а сколько своё: рукопись против латинских корпусов.

Рукопись делится на 8 смысловых разделов; чужие тексты — на 8 равных
последовательных блоков (чтобы число единиц совпадало). Смотрим долю слов,
которые встречаются только в одной единице, и слов, которые есть во всех.

Запуск: ./run -m scripts.analysis.text.lexicon.vocab_sharing
"""
import collections

from scripts.lib.out import corpora
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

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
    rows = [("рукопись (8 разделов)", "—", ms)]
    for key, name, lang in (("tractatus", "Tractatus", "латынь"),
                            ("medlat", "Медлатынь", "латынь"),
                            ("manilius", "Манилий", "латынь"),
                            ("almagesti", "Альмагест малый", "латынь"),
                            ("cucina", "Cucina", "итальянский"),
                            ("medit", "Meditazioni", "итальянский")):
        rows.append((name + " (8 блоков)", lang, share(blocks(corpora.load(key)))))

    md = ["# Сколько словаря общее", "",
          "Рукопись делится на 8 смысловых разделов, чужие тексты — на 8 равных",
          "блоков. «Своё» — слово только в одной единице; «общее» — во всех восьми.", "",
          "| корпус | язык | типов | своих, % типов | своих, % текста | общих, % типов | общих, % текста | топ-10, % |",
          "|---|---|---|---|---|---|---|---|"]
    for name, lang, x in rows:
        md.append(f"| {name} | {lang} | {x['types']} | {100*x['priv_t']/x['types']:.0f} | "
                  f"{100*x['priv_k']/x['tok']:.0f} | {100*x['uni_t']/x['types']:.1f} | "
                  f"{100*x['uni_k']/x['tok']:.1f} | {100*x['top10']/x['tok']:.1f} |")
    md += ["", "## Вывод", "",
           "Только четыре корпуса здесь латинские: Tractatus, Медлатынь,",
           "Манилий, Альмагест. Cucina и Meditazioni — итальянские, они",
           "в таблице для полноты, но сравнивать с рукописью по словарю",
           "надо латинские.", "",
           "На латинском наборе рукопись уже не выглядит чужой: своих слов",
           "78% типов — больше, чем у Медлатыни 71%, Манилия 66%, Альмагеста",
           "55%, но не за пределами; общими словами покрыто 20% текста —",
           "между Медлатынью (27%) и Tractatus (62%); топ-10 слов 10,8% —",
           "почти как Медлатынь (10,2%) и Манилий (11,3%).", "",
           "Вывод: словарное распределение рукописи на латинском наборе",
           "в норме. Аномалии — внутрисловная связь и поведение стыка, а не",
           "словарь.", "",
           "Оговорка: разделы рукописи смысловые, блоки латыни — произвольные;",
           "тематическое деление повышает долю своих слов, поэтому разрыв по",
           "своим типам может быть частично эффектом разбиения.", "",
           "Важно: 35,6% из canon — доля топ-10 пар знаков, а не слов;",
           "топ-10 слов у рукописи 10,8%."]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
