from scripts.lib.out import corpus

"""Простейший шифр: один знак на слог (силлабарий, без омофонов, без позиционных правил).
Код = слог рукописи; соответствие — по рангу частоты: i-й итальянский слог -> i-й код.
"""
import collections

from scripts.lib.core import metrics as C
from scripts.lib.text import syllables as S

ms = [w for w in S.load_manuscript() if w]
inv = collections.Counter()
for w in ms:
    inv.update(S.syllabify(w))
codes = [s for s, _ in inv.most_common()]

from scripts.lib.out import report as rep  # вывод
from scripts.lib.text.regexes import LETTER_RUN  # именованные регулярки

raw = open(corpus.path(corpus.CUCINA), encoding="utf-8").read()
words = [w.lower() for w in LETTER_RUN.findall(raw)]

it_inv = collections.Counter()
for w in words:
    it_inv.update(S.syllabify(w))
it_syll = [s for s, _ in it_inv.most_common()]

rep.note("| N кодов | итальянских слогов покрыто | токенов | типов | гапакс | длина | h2 | внутри | топ-10 | стык |")
rep.note("|---|---|---|---|---|---|---|---|---|---|")
for N in (50, 150, 400, len(codes)):
    tab = {}
    for i, s in enumerate(it_syll):
        tab[s] = codes[i] if i < min(N,len(codes)) else codes[-1 - (i % max(1,len(codes)//20))]
    toks = ["".join(tab.get(s, codes[0]) for s in S.syllabify(w)) for w in words]
    m = C.metrics(toks)
    cov = sum(v for _, v in [(s, it_inv[s]) for s in it_syll[:N]]) / sum(it_inv.values())
    print("| %d | %.0f%% | %d | %d | %.0f%% | %.2f | %.2f | %.2f | %.1f%% | %.3f |" % (
        N, 100*cov, len(toks), m["types"], m["hapax"],
        m["length"], m["h2"], m["within"], m["top10"], m["boundary"]))
