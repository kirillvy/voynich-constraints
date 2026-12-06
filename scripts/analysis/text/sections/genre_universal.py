"""Слова, которые есть везде, и слова, которые уникальны жанру.

Латынь: 3 жанра (медицина, астрономия, алхимия), 6 текстов по 30 000 токенов.
Рукопись: 8 разделов. Сравниваем состав и вес «вездесущих» и «своих» слов.

Запуск: ./run -m scripts.analysis.text.sections.genre_universal
"""
import collections
import json
import statistics

from scripts.lib.out import corpora
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "genre_universal"
GENRE = {"tractatus": "медицина", "medlat": "медицина",
         "manilius": "астрономия", "almagesti": "астрономия",
         "emlap": "алхимия", "summa": "алхимия"}
G = ("медицина", "астрономия", "алхимия")
RU = {"herbal": "травник", "pharmaceutical": "фармацевтика",
      "astronomical": "астрономия", "zodiac": "зодиак",
      "cosmological": "космология", "biological": "биология",
      "stars": "звёзды", "text_only": "текст"}


def cv(rates):
    m = statistics.mean(rates)
    return statistics.pstdev(rates) / m


def latin():
    per = collections.defaultdict(collections.Counter)
    cnt = collections.Counter()
    tot = collections.Counter()
    for key, g in GENRE.items():
        for w in corpora.sample(key, 30000, seed=1):
            per[w][g] += 1
            cnt[w] += 1
            tot[g] += 1
    uni = [w for w in per if len(per[w]) == 3]
    tok = sum(sum(per[w].values()) for w in uni)
    top = sorted(uni, key=lambda w: -sum(per[w].values()))[:12]
    rows = []
    for w in top:
        rates = [1000 * per[w][g] / tot[g] for g in G]
        rows.append((w, sum(per[w].values()), rates, cv(rates)))
    cvs = [r[3] for r in rows]
    own = {}
    for g in G:
        only = [w for w in per if len(per[w]) == 1 and g in per[w]]
        own[g] = (len(only), sum(cnt[w] for w in only) / tot[g],
                  sorted(only, key=lambda w: -cnt[w])[:5],
                  sum(cnt[w] for w in only))
    return len(uni), tok, sum(tot.values()), rows, statistics.median(cvs), own


def manuscript():
    sec = collections.defaultdict(collections.Counter)
    tot = collections.Counter()
    with open(C.path(C.EVA_LINES)) as f:
        for line in f:
            r = json.loads(line)
            s = r.get("section") or "?"
            for chunk in (r.get("text_clean") or "").split("."):
                w = "".join(c for c in chunk.lower() if "a" <= c <= "z")
                if len(w) >= 2:
                    sec[s][w] += 1
                    tot[s] += 1
    seen = collections.defaultdict(set)
    cnt = collections.Counter()
    for s, c in sec.items():
        for w, n in c.items():
            seen[w].add(s)
            cnt[w] += n
    S = list(tot)
    uni = [w for w in seen if len(seen[w]) == len(S)]
    tok = sum(cnt[w] for w in uni)
    top = sorted(uni, key=lambda w: -cnt[w])[:12]
    rows = []
    for w in top:
        rates = [1000 * sec[s][w] / tot[s] for s in S]
        rows.append((w, cnt[w], rates, cv(rates)))
    cvs = [r[3] for r in rows]
    own = {}
    for s in S:
        only = [w for w in sec[s] if len(seen[w]) == 1]
        own[s] = (len(only), sum(sec[s][w] for w in only) / tot[s],
                  sorted(only, key=lambda w: -sec[s][w])[:5],
                  sum(sec[s][w] for w in only))
    return len(uni), tok, sum(tot.values()), rows, statistics.median(cvs), own, S


def main():
    ln, ltok, ltot, lrows, lcv, lown = latin()
    mn, mtok, mtot, mrows, mcv, mown, ms = manuscript()

    md = ["# Вездесущие и уникальные слова: латынь по жанрам и рукопись по разделам", "",
          "## Вездесущие", "",
          f"Латынь: {ln} слов во всех трёх жанрах — {100*ltok/ltot:.0f}% текста.",
          f"Рукопись: {mn} слов во всех восьми разделах — {100*mtok/mtot:.0f}% текста.", "",
          "Топ-12; у латыни — на 1000 токенов жанра (медицина / астрономия / алхимия),",
          "у рукописи — всего вхождений и разброс по восьми разделам (CV).", "",
          "| слово | латынь, на 1000 | CV | слово | рукопись, всего | CV |",
          "|---|---|---|---|---|---|"]
    for i in range(12):
        lw, _lc, lr, lcv_ = lrows[i]
        mw, mc, _mr, mcv_ = mrows[i]
        md.append(f"| `{lw}` | " + " / ".join(f"{r:.0f}" for r in lr) +
                  f" | {lcv_:.2f} | `{mw}` | {mc} | {mcv_:.2f} |")
    md += ["", f"Медиана CV по этим словам: латынь {lcv:.2f}, рукопись {mcv:.2f}.", "",
           "## Уникальные", "",
           "| единица | своих типов | своих, % текста | частые |", "|---|---|---|---|"]
    for g in G:
        n, share, top, _tok_own = lown[g]
        md.append(f"| {g} (латынь) | {n} | {100*share:.0f} | " +
                  ", ".join(f"`{w}`" for w in top) + " |")
    for s in sorted(ms, key=lambda s: -mown[s][1]):
        n, share, top, _tok_own = mown[s]
        md.append(f"| {RU[s]} (рукопись) | {n} | {100*share:.0f} | " +
                  ", ".join(f"`{w}`" for w in top) + " |")
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
