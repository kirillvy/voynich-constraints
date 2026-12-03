# Three Constraints on Explanations of the Voynich Manuscript

**Draft paper.** Every number is reproduced by the commands in Section 12;
experiment records are in `results/`, the canon is in
`scripts/lib/core/canon.py`, and the literature overview is in
`docs/research/publications.md`.

## Abstract

The Voynich Manuscript (Beinecke MS 408) has been explained in dozens of ways:
as a cipher, as shorthand, as a lost language, as a hoax. The argument is
usually about how plausible an explanation is, not about which explanations
are compatible with the numbers at all. We state three constraints on classes
of mechanisms; each is tested independently of the others and reproduced by a
single command.

1. **A substitution with an alphabet of at most 31 symbols is impossible.**
   A letter-to-symbol bijection preserves the within-word association of
   prose, and homophony only blurs it; the manuscript has 1.50, prose 0.5–0.8.
   Homophony additionally drives concentration, entropy and continuations away
   from the manuscript.
2. **A mixture of lexical registers explains concentration, but not the
   vocabulary and not the word boundary.** Sampling words from the dictionaries
   of the seven sections gives the manuscript's h2, top-10 and within-word
   association, but not its types, hapax, length and boundary.
3. **The manuscript is separable from eight external sources.** Over seven
   measures, the nearest source is the “list + transition table” device (0.16
   corridor half-widths); the nearest prose is 23 times farther; the Timm &
   Schinner generator is at 1.71.

Together the constraints narrow the field to mechanisms that change the
structure of the word, and show that the statistics of the manuscript yield no
external key for reading. The formulation we do not strengthen: we have an
accurate description, not an explanation.

## 1. Introduction

The Voynich Manuscript is 227 pages of an unknown script, about 35 thousand
words, five sections with different illustrations (herbal, astrological,
biological, pharmaceutical, textual; the analysis uses seven keys, because the
cosmological and astronomical sections are counted separately). Over a
century it has been explained as substitution, homophony, polyalphabetic
cipher, syllabary, shorthand, abbreviation, a lost language, a codebook, a
hoax.

Such hypotheses are hard to test: each has many free parameters, and fitting
can produce almost any number. Our strategy is not to propose a new mechanism
but to **constrain classes** of mechanisms: if a mechanism of class X cannot
mathematically produce the manuscript's profile, it can be discarded without
knowing the details.

Contributions:

- a canon of eight numbers on a single ruler, and the core corridor within
  which a mechanism is accepted (`canon.py`, `docs/PROTOCOL.md`);
- three independent constraints (Sections 6–8) with reproducible experiments;
- a recount of seven publications on that ruler (Section 5), including a
  byte-exact Python reproduction of the Timm & Schinner generator;
- an honest boundary: the device, which reproduces 6–7 of 7 measures, remains
  a description rather than an explanation (Section 9).

## 2. Data

The manuscript is taken in EVA transliteration (Takahashi line, 2023,
CC BY 4.0, `data/third_party/eva_lines.jsonl`). We use two rulers:

- **EVA** — 25 symbols; the digraphs `ch`, `sh`, `cth`, `ckh`, `cfh`, `cph`
  are pairs of symbols that collapse to one on the glyph ruler;
- **glyphs** — 31 symbols, digraphs collapsed to one (`MAP` in `canon.py`).

Main numbers are computed on the glyph ruler, because it is closer to what a
reader sees and because the core corridor is built on it.

External corpora are eleven texts of the same period and region: a Venetian
recipe book (Cucina, 16,930 words), a Latin recipe book (Martino), Italian
Meditazioni, Dante, Latin alchemy (emlap), medical Latin (medlat), Tractatus
de herbis, Summa, Pliny, an antidotarium, Cato. Some corpora are shorter than
30,000 words; this is stated where it matters.

Corpora and their sizes (details and licences in `data/SOURCES.md`):

| corpus | words | what it is | source |
|---|---|---|---|
| Cucina | 16,930 | *Libro della cucina del sec. XIV*, Venetian recipe book | Project Gutenberg #33954, public domain |
| Martino | 5,241 | Maestro Martino, *Libro de arte coquinaria* | ConstiDami transcription (GitHub), licence unclear |
| Meditazioni | 34,653 | *Meditazioni*, Italian prose | HTRomance-Project, medieval-italian (ALTO) |
| Dante | 97,087 | *Divina Commedia* | Project Gutenberg #1000, public domain |
| EMLAP | 4,993,759 | Latin alchemy, 1515–1648 | EMLAP (Leipzig), licence unclear |
| medical Latin | 109,794 | medical prose | HTRomance-Project, medieval-latin (ALTO) |
| Tractatus de herbis | 84,783 | herbal | text from ancientlibrary.net, edition unclear |
| Summa perfectionis | 30,925 | *Summa perfectionis* (alchemy) | ed. W. Newman, not free |
| Pliny | 9,992 | *Naturalis historia* | public domain |
| antidotarium | 13,565 | Latin antidotarium (stream of letters) | manual transcription, licence unclear |
| Cato | 15,662 | *De agri cultura* | public domain |

Normalisation is the same for all texts: lower case, `u/v` and `i/j` merged,
symbols outside the EVA alphabet dropped. External texts are not published in
the repository (see `.gitignore` and `data/SOURCES.md`); they are restored by
`scripts/corpora/fetch_all.py` and `build_emlap.py`, partly by hand from
editions that are not public.

All comparisons use an equal volume of 30,000 words unless stated otherwise.
Corpora shorter than the limit are used whole, and this is flagged, because
vocabulary density depends on volume: at 16,930 words it gives 2,802 types,
not 5,000.

## 3. Metrics and canon

The eight measures are computed over symbol sequences and do not depend on a
hypothesis about the language. Two of them — “within” and “boundary” — are
built on the same quantity, mutual information (MI), and appear most often in
the paper, so we start with it.

**What MI is.** Let `p(a,b)` be the share of pairs in which symbol `a` stands
immediately before `b`, and `p(a)`, `p(b)` the shares of the symbols
themselves. Then

$$I = \sum p(a,b) \log_2 \frac{p(a,b)}{p(a)\,p(b)}.$$

This is “how much more often `a` and `b` stand next to each other than if they
were chosen independently”. Zero means independence; a positive value means
the neighbourhood is more frequent than chance (as `q` before `u`); a
negative one means the symbols avoid each other. It is measured in bits: one
bit means “twice as often as chance”.

**“Within”** is the MI of adjacent symbol pairs inside a word. It answers: how
predictable is the next symbol from the previous one while we stay inside a
word. For prose it is 0.5–0.8 bits; for the manuscript, 1.50.

**“Boundary”** is the same MI, but for pairs “last symbol of a word — first
symbol of the next word”. A null is subtracted: the mean MI after shuffling
first symbols. The null removes the frequency contribution (frequent symbols
co-occur often anyway) and leaves only the order contribution. Hence the
boundary can be negative; 0.174 means the end of a word predicts the beginning
of the next noticeably better than a random shuffle.

The eight measures and what they count:

| measure | what it counts |
|---|---|
| types | number of distinct words |
| hapax | share of words seen once |
| length | mean number of symbols per word |
| h2 | second-order entropy over symbols, $H_2 = -\sum p(a) \sum p(b|a) \log_2 p(b|a)$ |
| continuations | `2` to the power of the conditional entropy of the word's first symbol given the previous word's last symbol |
| top-10 | share of the ten most frequent symbol **pairs** |
| within | MI of adjacent symbols inside a word (above) |
| boundary | MI at the word boundary minus the shuffled null (above) |

Manuscript canon (glyphs, 34,960 words):

| measure | EVA | glyphs |
|---|---|---|
| types | 7,045 | 7,045 |
| hapax | 68.0% | 68.0% |
| length | 4.98 | 4.46 |
| h2 | 2.32 | 2.50 |
| continuations | 8.23 | 9.70 |
| top-10 | 35.6% | 34.2% |
| within | 1.67 | 1.50 |
| boundary | 0.164 | 0.174 |

At 30,000 words the number of types is 6,298 — vocabulary density matches prose
at equal volume.

The core corridor is the range a mechanism must hit to be accepted
(`CORE_BAND`): hapax 67.4–72.4%; length 4.11–4.75; h2 2.26–2.65;
continuations 8.28–10.28; top-10 32.0–39.9%; within 1.40–1.72; boundary
0.117–0.241. The full spread of corpora (`SPREAD`) is wider and serves as
context, not as acceptance.

## 4. Method

The rules of testing are fixed before the experiments (`docs/PROTOCOL.md`):

1. **A single ruler.** All numbers only through `metrics()`; targets only from
   `canon.py`. Own formulas are forbidden: they have already produced false
   conclusions.
2. **Blind split.** A mechanism may be tuned on four measures (types, length,
   within, top-10); the four test measures (h2, continuations, hapax, boundary)
   must not be looked at until tuning is finished.
3. **Acceptance by corridor**, not by average: a mechanism is accepted if it
   lands in the core corridor on all seven measures in three regimes — fitted,
   blind, and from a foreign corpus.
4. **Transfer is mandatory.** A mechanism tuned on the manuscript is tested on
   three foreign corpora; if from a foreign text it yields prose, it describes
   a recoding, not the text.
5. **Reversibility.** If a cipher is claimed, it must decode.

The main result of the method is negative: none of the twelve mechanisms
tested in the project (ADR-0007) passes the corridor on a foreign text. That is
the ground for the constraints below.

## 5. Literature

All publications are recounted on one ruler (`docs/research/publications.md`,
`results/numbers/`). In brief:

**Timm & Schinner (2019, 2020).** A self-citation generator. The official Java
generator v1.0.1 is run as is (seed 19, 38,833 words) and gives 5,180 types,
53.5% hapax, length 4.16, h2 2.50, continuations 8.45, top-10 36.9%, within
1.42, boundary **0.016**. It is in the core corridor on 5 of 7 measures; the
boundary is 10 times below the manuscript. The Python port reproduces the jar
**byte for byte** on 4,300 lines (and on seeds 1, 7, 42), which makes all
further conclusions checkable without Java. Adding “glyph transfer” raises the
boundary to 0.17 but drops within to 1.34: the scheme has a single MI budget.

**Montemurro & Zanette (2013).** Statistical structure of sections. Their
measure (mutual information of word and section) is 0.930 against a null of
0.670 (z ≈ +90) in our data, normalised 0.425 — within the range of control
texts (Dante 0.195, Cucina 0.316, Meditazioni 0.496). The structure is
confirmed; there is no anomaly.

**Currier (1976).** Two “languages” A and B. Globally A and B differ, but when
split into windows inside a section the difference does not exceed the spread
of windows (0 of 6 tests). The global difference is explained by the
composition of sections; Currier's orthographic argument is not tested by this.

**Hauer & Kondrak (2016).** Hebrew anagrams. An alphabet bijection preserves
all eight measures, so “encoded Hebrew” is indistinguishable from prose; an
anagram drives the profile away (within 0.14 against 1.67). Refuted.

**Cheshire (2019).** Proto-Romance without vowels. Removing vowels from
Cucina, Meditazioni and Dante gives within 0.40–0.52 and boundary 0.02–0.05 —
the abjad does not approach the manuscript. Refuted.

**Rugg (2004).** Table and grille. Stolfi's script is reproduced in Python
(all 31,200 words match word for word; `results/mechanisms/rugg_generator.md`),
but its table is the Vietnamese Pentateuch, i.e. a demonstration of the method.
On 31,200 words: 7,760 types, 41% hapax, within 1.86, boundary 0.024 — only
length is in the core. The table is a free parameter; if it is assembled from
the manuscript, it is fitting.

Summary:

| work | claim | our verdict |
|---|---|---|
| Timm & Schinner | self-citations give the profile | partly: 5/7, boundary 0.016 |
| Montemurro & Zanette | section structure | confirmed, not anomalous |
| Currier | two languages A/B | not confirmed within sections |
| Hauer & Kondrak | anagrammed Hebrew | refuted |
| Cheshire | proto-Romance abjad | refuted |
| Rugg | table + grille | method demo, not a model |
| Reddy & Knight | Zipf, closed ending | consistent |

**Reddy & Knight (2011).** A review. Zipf R² = 0.92 (slope 0.93), last-symbol
entropy 2.49 bits against 3.37 for the middle and 3.21 for the first; 58.8% of
words end in `y`, `d`, `n`. This agrees with our within 1.67 and with a “closed
ending”.

## 6. Constraint I: substitution with an alphabet of at most 31

**Setup.** The mechanism is homophonic substitution: each letter of the text is
replaced by one of several symbols; words are preserved; there are at most 31
symbols.

**Argument.** A letter-to-symbol bijection is a renaming: every measure that
depends on the joint distribution of pairs is preserved. The within-word MI of
prose is 0.5–0.8 (0.75 for Cucina on the glyph ruler). Homophony adds
independent noise and can only decrease MI. Hence no substitution of a
natural-language text with at most 31 symbols gives within = 1.50.

**Count.** Cucina (16,930 words, 20 letters) is encoded with a cipher on at
most 31 symbols: each of the 20 letters gets a code, and the 10 most frequent
get a second homophone. Five layouts per number of homophones:

| measure | 0 homophones | +10 homophones | manuscript |
|---|---|---|---|
| top-10 | 14.5% | 5.8% | 34.2% |
| h2 | 3.37 | 4.16 | 2.50 |
| continuations | 14.3 | 20.7 | 9.70 |
| within | 0.75 | 0.76 | 1.50 |

Homophony drives every measure away from the manuscript; within barely changes
(0.75 → 0.76). Therefore homophonic substitution with an alphabet of at most
31 symbols cannot produce the manuscript's profile — with any natural language.

**Consequence.** If there is a cipher, it must change the structure of the word
(syllabic codes) or the order of symbols. This does not prove there is no
cipher, but it excludes a whole class of explanations, including most “simple
substitutions”.

## 7. Constraint II: a mixture of registers does not explain the vocabulary or the boundary

**Setup.** The manuscript is not one text but a mixture of section dictionaries
(herbal, astrological, biological, pharmaceutical, textual, cosmological,
astronomical — seven analysis keys).

**Count.** Each section is replaced by a random sample of its words with their
original frequencies; 32,607 words, glyphs:

| measure | mixture of sections | manuscript |
|---|---|---|
| h2 | 2.43 | 2.50 |
| top-10 | 34.7% | 34.2% |
| within | 1.70 | 1.50 |
| types | 6,260 | 7,045 |
| hapax | 44% | 68% |
| length | 5.46 | 4.46 |
| boundary | 0.002 | 0.174 |

Concentration is explained by lexical heterogeneity. The vocabulary, length and
boundary are not: the mixture gives longer words, 1.5 times fewer hapax, and a
boundary two orders of magnitude lower. Part of the failure is an artefact of
sampling with replacement, but the conclusion is robust to it: the boundary
does not appear under any mixing.

**Consequence.** “Different sections are different registers” is true as a
description of lexis, but not as a mechanism. The boundary of 0.174 needs a
separate explanation.

## 8. Constraint III: the manuscript is separable from external sources

**Setup.** If the manuscript's profile is a property of a class (prose, cipher,
generator), the nearest representative of the class should be close. We compute
distance: mean |x − canon| / corridor half-width over seven measures (types
excluded: they cannot be compared without equal volume).

**Sources:** six corpora of at least 30,000 words (out of eleven), the Timm
generator, the “list + transition table” device, and the manuscript itself. All
on the glyph ruler, 30,000 words.

| source | distance |
|---|---|
| device (C = 200, share = 0.35) | **0.16** |
| Timm (seed 19) | 1.71 |
| Dante | 3.70 |
| Latin alchemy (emlap) | 3.93 |
| Tractatus de herbis | 4.33 |
| Summa | 4.40 |
| Meditazioni | 5.58 |
| medical Latin | 7.17 |

The nearest generator is at 1.71, the nearest prose at 3.70 — 23 times farther
than the device. The manuscript is recognised as a separate source: its profile
is not confused with prose or with a generator.

**Consequence.** An explanation must be closer than the device on every measure
at once, not “on average”. None of the tested models does that.

## 9. The device as a description, not an explanation

The device (`device/`) is a word list, a transition table, a queue and line
widths. It reproduces 6–7 of 7 measures depending on the seed (hapax
66.8–68.8% against the 67.4% bound), and the blind regime (Cucina + Martino)
puts 7 of 7 measures outside the corridor. So the numbers hold as long as every
detail is taken from the manuscript.

Three tests show why this is not an explanation:

- **Symbol rotation.** A third “rotor” layer replaces each symbol with one of
  several variants; which variant is taken is set by a counter that advances
  on every symbol (“by position”) or is reset by the word's last letter (“by
  last letter”). Such substitution destroys within (1.50 → 0.32–0.48) and h2
  (2.50 → 4.35), while the boundary rises (0.163 → 0.43–0.53).
- **Inventory limit.** A queue of 2 words raises within and top-10, but cuts
  types by 28%.
- **Transfer to a foreign text.** From Cucina the device yields prose, not the
  manuscript.

| variant | types | within | boundary | in core |
|---|---|---|---|---|
| base | 6,919 | 1.51 | 0.163 | 7/7 |
| rotor “by word” | 14,000 | 0.48 | 0.52 | 6/7 outside |
| queue of 2 words | 5,004 | 1.58 | 0.156 | 7/7 |
| from Cucina+Martino | 3,810 | 0.91 | 0.079 | 0/7 |

Hence the formulation: the device describes **which** associations exist in the
text, but not **where** they come from. It is useful as a compact record of the
profile and as proof that the profile is attainable.

## 10. A map of word classes

A separate result is not a translation but a description: words of the
manuscript can be laid out in classes by three stable features. We tested each
as a crib "anchor", and each time the outcome was the same: the feature is
stable, but it does not yield meaning.

The first feature is **scope** (in how many sections a word occurs). Forty-five
words occur in all eight sections and account for 20% of the text; 78% of types
occur in one section only and account for 22% of the text; words in two or
three sections form an intermediate layer.

The second is **position in the line**. The share of occurrences at the start of
a line is stable between corpus halves (r = 0.80), while the expected share is
13.8%. Some frequent words lean to the start (`daiin` 19%, `dar` 13%,
`qokeey` 10%), others to the end (`aiin` 0%, `chedy` 1.2%, `ol` 5.7%). In Latin
the classes differ: function words never start an article (0%), while `de`
does — 76%.

The third is **neighbourhood**. The right-neighbour profile is stable but
weakly discriminative: a word recognises itself in the other half in only 21%
of cases, against 77% in Latin. Neighbourhood works as a consistency check, not
as a translation.

The intersection of the three features yields a class table: "word of three to
seven sections in the body" (135 words, `shedy`, `qokeedy`, `qokain`), "word of
all sections in the opening" (3 words, `saiin`, `dair`, `sal`), "word of three to
seven sections at the end" (13, `cthy`, `dam`, `oly`). Unique and two-section
words hardly enter the classes: only 213 words of 9,945 pass the threshold of 25
occurrences (counted over the whole markup, labels and headings included; in
the body proper there are 7,045 types).

This result must be read literally: we have a map of classes, not a dictionary.
A class says "this word stands in the opening and occurs in three sections", not
"this is a plant name". That is the sense in which the manuscript is described
but not explained.

## 11. What this does and does not prove

Proved:

- homophonic substitution with at most 31 symbols does not give the profile;
- a mixture of sections does not give the vocabulary or the boundary;
- the manuscript is separable from 8 sources over 7 measures;
- 7 publications are recounted, 4 of them do not reproduce as anomalies.

Not proved:

- that the manuscript is not a cipher (the bounds hold only for the classes we
  parameterised);
- that the manuscript is nonsense (a negative result does not distinguish
  “nonsense” from “a mechanism outside the class”);
- that 6–7/7 of the device is a sufficient condition for an explanation.

What could refute the constraints: a mechanism with at most 31 symbols that
gives within 1.50 (this would refute Constraint I); a mixture of registers
giving boundary 0.17 (Constraint II); a generator or corpus closer than 0.5
half-widths (Constraint III). We know no such examples, but we state them as
testable rather than as belief.

Limitations: eight measures are not a complete description of a text; the core
corridor was built on the device and may be biased; equal volume of 30,000
words is unavailable for short corpora; distances are a heuristic, not a
probability.


### Why the absence of a crib does not identify a mechanism

The rarity of repeats (68% hapax) is often read as "words do not repeat
— therefore rotation is at work". The check does not support this. If
rotation blurred repeats, identical words would be periodic: the share
of pairs "word = word k words apart" would peak at the period. In the
herbal section (11 587 words) this share exceeds the independence
expectation (0.45%) by 1.3–2.2× at **every** lag 1–30 and shows no peak
at 13 or any other period (`results/structure/repeat_periodicity.md`).
This is page-level clustering, not rotation.

The P/C/S constructor with no rotation produces the same profile: five
of eight measures in the band, hapax 54–61%
(`results/mechanisms/constructor_pcs.md`). The absence of a crib is thus
a property of the vocabulary, not a signature of a particular mechanism:
the data do not distinguish rotation from any other rare-repeat generator.

## 12. Conclusion

The statistics of the manuscript give no key to reading: all internal crib
routes (Simon's names, degrees, label prefixes) are closed by negative results,
and the external “label ↔ name” pair is absent from the data. But they give
constraints: classes that cannot produce the profile, and the only model that
does produce it — the device, which remains a description.

The next step is not a new mechanism but a test of what is left: syllabic codes
that change the structure of the word, and external data that could provide a
crib.

### What would be needed to continue

Continuing makes sense only if an external key of one of three kinds appears:
a parallel text (a bilingual version of the same content), labelled pages
(an image with known names or numbers that can be aligned with the labels),
or a historical “symbol ↔ known word” pair with verifiable provenance.
Without such a key the space of mechanisms is unconstrained: parameters can be
fitted to any of them, and there is no way to distinguish fitting from
explanation. The internal crib routes (names, degrees, label prefixes) are
already closed by negative results; repeating them without new data is pointless.

## 13. Reproduction

```bash
./bootstrap.sh
./run -m scripts.analysis.numbers.baseline
./run -m scripts.analysis.numbers.glyph_rebase
./run -m scripts.analysis.numbers.core_acceptance
./run -m scripts.experiments.schemes.substitution_bounds
./run -m scripts.experiments.probes.regimes_mixture
./run -m scripts.experiments.schemes.benchmark
./run -m scripts.tools.canon_doc --check
./run tests/run_all.py
```

## References

1. Beinecke Rare Book & Manuscript Library. MS 408 (Voynich Manuscript).
2. Currier, P. (1976). Some important new statistical findings. In *The
   Voynich Manuscript*.
3. Cheshire, G. (2019). The language and writing system of MS408 (Voynich)
   explained. *Romance Studies* 37(1), 30–67.
4. Hauer, B., & Kondrak, G. (2016). Decoding anagrammed texts written in an
   unknown language and script. *TACL* 4, 75–86.
5. Montemurro, M. A., & Zanette, D. H. (2013). Keywords and co-occurrence
   patterns in the Voynich manuscript. *PLoS ONE* 8(6), e66344.
6. Reddy, S., & Knight, K. (2011). What we know about the Voynich manuscript.
   *ACL Workshop on Language Technologies for Digital Humanities*.
7. Rugg, G. (2004). An elegant hoax? A possible solution to the Voynich
   manuscript. *Cryptologia* 28(1), 31–46.
8. Timm, T., & Schinner, A. (2020). A possible generating algorithm of the
   Voynich manuscript. *Cryptologia* 44(1), 1–19.
   Zenodo: 10.5281/zenodo.2531632.

### The “table of 25” cipher (experiment, 2026-12-03)

One assembled scheme uses a 25-symbol table (14 pairs and 11 singles) in
which the syllable's symbol is chosen by a counter, not a coin: `r =
h(w,s) + i + seed`, then `A[r mod 14]` for pairs and `S[r mod 11]` for the
5% single-symbol layer, with a positional symbol appended after a word in
40% of cases. On the Tractatus it gives 3,885 types, 74.3% hapax, length
5.18, h2 2.18, continuations 6.96, top-10 pair share 34.8%, within-word
1.71 — five of seven measures.

This is a **description, not a solution**: the key (table + seed) narrows a
word to thousands of candidates, and only language picks one (81% on an
encrypted Latin text). On the manuscript itself the attack returns nothing:
its tokens contain symbols outside the 14 pairs. A wheel-and-ratchet device
is buildable in the 15th century (`docs/mechanism-timm.md`, §8); the price
is counter discipline.
