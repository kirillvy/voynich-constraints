# The Voynich Manuscript: a Precise Description, Not an Explanation

Report draft, 2026-12-03. Every claim below is reproducible with the commands in
"Reproducing the numbers"; figures are canonical (`scripts/lib/core/canon.py`),
the one-page summary is `SUMMARY.md`, the full analysis is `RESULTS.md`.

## 1. The question

The Voynich Manuscript (Beinecke MS 408, 227 pages, ~37,000 words) looks like a
text, yet it reads neither as a known language nor as a known cipher. This work
answers a narrow question: **which statistical properties of the manuscript
cannot be explained by an ordinary language, an ordinary cipher, or a simple
mechanical device of the fifteenth century — and what follows from that.**

The short answer: **we have a precise description, not an explanation.** Four
facts are not reproduced by any mechanism tested; everything else — including
vocabulary density — is. The formulation must not be strengthened: a description
is not a proof of how the text was made.

## 2. Data and metrics

Eight numbers are computed identically for any text (`scripts/lib/core/metrics.py`):
vocabulary density (number of types), hapax share, mean word length, second-order
entropy (h2), the number of possible continuations (how many different glyphs may
follow a given one), concentration of the ten most frequent pairs, coupling inside
a word, and coupling across the word boundary. The last is mutual information
between the last glyph of a word and the first glyph of the next, minus a
null-correction; the earlier formula (3.04) was not that quantity and has been
removed (`results/numbers/acceptance/boundary_metric.md`).

Comparison is against 12 real corpora: Venetian and Latin recipe books, Latin
alchemy, manuscript Latin, Dante, an Occitan collection, and others. All
comparisons are on an equal volume of 30,000 tokens (or with an explicit caveat),
because density depends on volume: 0.266 versus 0.221 is not a property of a
language but of a sample size.

Every claim about glyphs is checked twice: on EVA (26 letters) and on glyphs
(31 signs; `ch/sh/cth/ckh/cfh/cph` count as one sign). A mechanism is accepted
only if it falls inside the **core corridor** on all seven measures in three
regimes: fitted, blind, and from a foreign corpus. The core corridor
(`CORE_BAND`) is not "mean ± margin": it is the range that contains all 12
corpora; the full spread (`SPREAD`) is wider and is not used for acceptance.

Half of the measures are training (`types, length, within, top-10`), half are test
(`h2, continuations, hapax, boundary`); the test ones may not be looked at during
fitting. This rule was followed in every experiment; breaking it is grounds for
re-checking.

## 3. What is established

**(1) Coupling inside a word is 2–3 times higher than in any prose.** The
manuscript gives 1.67; the 12 corpora give 0.52–0.91. This is not a genre and not
a language: the coupling comes from the previous letter strongly predicting the
next, which prose does not do.

**(2) Word-boundary coupling is weak and flat: 0.164.** In prose it is higher
(0.17–0.22); in syllabic schemes 0.02–0.06. Words therefore hardly predict each
other, yet are not fully independent: a boundary exists, it simply does not grow
along a line.

**(3) There is no digital layer at all.** No numbers, no calendar marks, no
counting; every "digital" hypothesis runs into the absence of material.

**(4) Labels do not echo in the text.** Names of jars, stars, and zodiac signs
do not recur in the paragraphs and do not share a vocabulary with them; lists of
labels across pages do not repeat (Jaccard 0.02).

Two clarifications that change the reading of older conclusions:

**Vocabulary density is not anomalous.** The famous "the vocabulary is twice as
dense as any language" was an error of comparing different volumes: 7,109 types
over 35k tokens against 4,222 over 10k. At 30,000 tokens the manuscript gives
6,298 types — within the ordinary range.

**The manuscript is a mixture of regimes.** The five sections give different
numbers: continuations 5.7–7.5 against 8.3–10.3 for the manuscript as a whole,
top-10 share 41–51% against 35.6%. On equal volume (800-token windows) the
differences persist, so these are regimes, not sample size. A section cannot be
judged by the global corridor: the global corridor describes the manuscript on
average, not its parts.

## 4. What is rejected

Twelve classes of mechanisms were tested by the protocol; none passes completely.

| mechanism | what it delivers | why rejected |
|---|---|---|
| simple substitution (incl. homophonic) | preserves coupling inside a word | within 0.52–0.91 versus 1.67 |
| syllabic cipher | length and density | lacks 1,003 monosyllabic Italian words (429 exist) |
| syllable wheel with a rotor | boundary or within, separately | never both: boundary 0.006–0.01 at within 1.57→1.0 |
| two wheels after Fanti | boundary 0.17 | length 8.0–8.6, continuations 5.4 versus 8.2 |
| three wheels of 20 | — | edge pairs 43%, the middle is wrong (154/240 ≤ 16) |
| morphemic code | density | blind test 88% errors at 32% trained |
| code book | boundary 0.000 | a word does not predict the next; sign = word |
| shorthand and ligatures | density | ~100 ligatures needed — an alphabet four times larger |
| crib on Simon's names | name lists | 0 solutions on 42 labels × 284 names |
| degree crib | "30 names per sign" | no published class passes; no closed list of 20–25 names |
| another reading order | boundary | length and within are invariant; best h2 3.31 versus 2.32 |
| geometry as a key | — | line width from word length R²=0.04, from frequency 0.005 |

Three of these refusals are exact negative results rather than failures: a rotor
inside a word cannot give both within-coupling and boundary at once (a property
of the mechanism, not of fitting); labels do not encode names character by
character; word order cannot affect length or within-coupling by construction.

## 5. The device and its limits

The only construction that reproduces the profile is a two-level device: a list
of words (a catalogue of names) + a transition table between the last glyph of a
word and the first glyph of the next + a queue that returns a word after a few
steps + line widths. It is a **description**, not a cipher: all its details are
taken from the manuscript itself.

If its details are taken from a foreign text, the device produces ordinary prose:
within 0.4–0.6, boundary 0.0–0.05, and does not reproduce the manuscript (mean
error 37–44%). On held-out pages it predicts 0 unseen words out of 837: it does
not "understand" the text, it recodes it.

The blind test (train on some pages, test on the rest) gives 39.9% agreement —
above chance, far from reproduction. Hence the main conclusion — "a description,
not an explanation": we know **how the profile is built**, not **what produced
it**.

## 6. What is missing

An explanation needs an external key — a pair "written word ↔ known name" obtained
not from statistics: a label on a drawing whose name is known from an independent
source. The internal crib routes are closed: Simon's names, degrees against
published lists, label prefixes as sign names. The manuscript's own statistics
cannot supply such a key — they are closed.

A second untested layer is **lossy writing** (abbreviation, ligature, notation):
not confirmed and not rejected, because testing it also needs an external anchor.

## 7. Reproducing the numbers

From the repository root (Python 3.15 in `.venv`; run `./bootstrap.sh` once):

```bash
./run -m tests.run_all                     # 35 tests
./run -m scripts.analysis.numbers.baseline # eight numbers across corpora
./run -m scripts.analysis.numbers.glyph_rebase
./run -m scripts.analysis.numbers.claims   # re-check stated numbers
./run -m scripts.analysis.numbers.core_acceptance  # device acceptance
./run -m scripts.tools.canon_doc --check   # numbers table matches the code
```

Every result in `results/` is a pair "script + record"; records marked
"superseded" are kept for history and labelled.

## 8. What this changes

Negative results here are results as much as positive ones. The work did not
decipher the manuscript, but it narrowed the space of explanations: ordinary
language, ordinary cipher, a simple device, and all known cribs do not pass; what
remains is an unknown key, lossy writing, or a text generated by rules we cannot
yet distinguish from fitting. This is a testable position, recorded so that it
can be refuted.
