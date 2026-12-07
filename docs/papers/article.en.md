# Fitting is not explaining: what can be squeezed out of the eight numbers of the Voynich Manuscript

**Draft paper.** Every number is reproduced by the commands in Section 12;
experiment records are in `results/`, the canon is in
`scripts/lib/core/canon.py`, and the literature overview is in
`docs/research/publications.md`.

## Abstract

The Voynich Manuscript (Beinecke MS 408) has been explained in dozens of ways:
as a cipher, as shorthand, as a lost language, as a hoax. The argument is
usually about how plausible an explanation is, not about what is testable at
all. We tried the opposite: **to squeeze out of the eight numbers everything
they can give** — seven model families through one ruler (cross-entropy on a
held-out half), unconstrained fitting, transfer to prose, structural
decomposition (sections, core, drift, chain order).

The result is negative and precise. Matching all eight numbers is achievable
only for a model whose capacity equals the entropy of the manuscript's
vocabulary (10.2 bits per word): it is an encoder that copies frequencies, and
on a real text it gives 2 of 7. Natural families — topics, syllables,
phonotactics — give 3–5 of 7 and do not close hapax and the boundary. We
therefore say honestly: **we have not replicated the manuscript**. We can say
what cannot give its profile, and cannot say what did.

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
external key for reading. On top of that come three things not present before:
a scale for comparing families, a quantitative difference between the
manuscript's chain and language, and a vocabulary closed from within.
A constructive result is added to the constraints (Section 9): the statistics
are reproduced with a deviation of a few percent by a model of "two-part word +
null cores anywhere in the word + rare layer". But this is form, not content:
statistics choose neither the vocabulary (which units are real, which are null
markers) nor the encryption mechanism, and the jar labels are mutated on
purpose (Section 11). The formulation we do not strengthen: we have an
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
but to **squeeze the maximum out of the numbers and name the boundary**: which
classes of mechanisms cannot mathematically produce the manuscript's profile,
and in what sense we may speak of replication. Replication is defined strictly
here (Section 11): a mechanism must both give all eight numbers, and transfer
to a foreign text, and yield new testable consequences. We pass only the first
criterion — and only at the price of copying frequencies; hence "fitting", not
"explanation".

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

**How to reproduce the table.**

```bash
./run -m scripts.analysis.numbers.baseline          # eight measures per corpus (full volume)
```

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

**How to reproduce the table.**

```bash
./run -m scripts.tools.canon_doc --check            # canon table vs scripts/lib/core/canon.py
```

At 30,000 words the number of types is 6,298 — vocabulary density matches prose
at equal volume.

The core corridor is the range a mechanism must hit to be accepted
(`CORE_BAND`): hapax 67.4–72.4%; length 4.11–4.75; h2 2.26–2.65;
continuations 8.28–10.28; top-10 32.0–39.9%; within 1.40–1.72; boundary
0.117–0.241. The full spread of corpora (`SPREAD`) is wider and serves as
context, not as acceptance.

**Where “within” stops being comparable.** “Within” is measured over adjacent
*symbols*; switching to syllable units changes the comparison. On letters the
manuscript gives 1.50 and prose 0.52–0.77. If the same words are split into
syllable units learned separately for each corpus (MDL set, 100% coverage):

| unit | manuscript | Cucina | Martino | Pliny | Dante | Medit | MedLat |
|---|---|---|---|---|---|---|---|
| letters | 1.50 | 0.74 | 0.77 | 0.63 | 0.70 | 0.59 | 0.52 |
| own syllable units | 1.34 | 2.29 | 1.83 | 1.60 | 2.05 | 1.58 | 2.01 |

On syllable units prose gives as much or more: “within” exceeds prose only on
the letter ruler. This does not change the canonical number — it is defined on
letters — but it means the measure reflects the predictability of adjacent
**letters**, not “coherence of the language”, and can be compared across texts
only with a fixed unit. The gap survives a change of alphabet: at equal
coverage 0.59–0.60 Italian syllables on the manuscript give 1.86 against 1.55
for manual units (glyphs); cutting the inventory to 60 units while keeping
coverage 0.43 (average length 1.85 against 2.00 for manual units) gives 1.63
against 1.34, so size, coverage and length do not explain the gap either. The Latin inventory fits the manuscript even worse:
it covers 19% of its tokens against 67–82% for prose, and on it prose scores
1.39–2.39 against 1.25 for the manuscript.
`results/mechanisms/boundary/corpus_units.md`,
`results/mechanisms/syllables/within_heterogeneity.md`,
`syllables/latin_within.md`.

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
generator v1.0.1 is run as is (seed 19); of its 38,833 words the first 34,960 are
taken, giving 5,180 types,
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
(all 31,200 words match word for word; `results/mechanisms/generators/devices/rugg_generator.md`),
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

**How to reproduce the table.**

```bash
./run -m scripts.mechanisms.generators.timm               # Timm & Schinner row
./run -m scripts.experiments.probes.sections.montemurro_section_mi  # Montemurro & Zanette row
./run -m scripts.experiments.probes.sections.currier_within_section  # Currier row (0 of 6)
```

The remaining rows (Hauer, Cheshire, Rugg, Reddy) are records in
`docs/research/publications.md`; their commands are listed under their tables.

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

**How to reproduce the table.**

```bash
./run -m scripts.experiments.schemes.substitution_bounds  # all rows (homophony <= 31 symbols)
```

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

**How to reproduce the table.**

```bash
./run -m scripts.experiments.probes.sections.regimes_mixture       # the register-mixture rows
```

Concentration is explained by lexical heterogeneity. The vocabulary, length and
boundary are not: the mixture gives longer words, 1.5 times fewer hapax, and a
boundary two orders of magnitude lower. Part of the failure is an artefact of
sampling with replacement, but the conclusion is robust to it: the boundary
does not appear under any mixing.

**Consequence.** “Different sections are different registers” is true as a
description of lexis, but not as a mechanism.

The boundary needs no separate mechanism: a pairwise table “last letter →
first letter” reproduces 0.166 as 0.164 (Δ −0.002), and cross-validation (a
table from one half, a prediction for the other) gives +0.025 on EMLAP books
at an in-sample +0.024 — the remainder is a volume effect, not prose. Hence
comparisons with the manuscript must also be made within a section: at equal
volume of 2,249 tokens sections give herbal 0.150 … biological 0.262, and the
corpus value 0.174 is a mixture. The same holds for `h2` and continuations:
by section 2.09–2.66 and 7.4–10.3 (full sections), i.e. these measures are
mixtures too. `results/mechanisms/boundary/crossval.md`,
`boundary/sections.md`, `syllables/latin_within.md`.

**Testing Vatne's reading: what holds and what does not.** His cipher is a
v101-enciphered substitution, and a substitution preserves every letter-level
measure: a bijection leaves entropy and MI unchanged. The question "is this
Middle English?" therefore needs no key — only the measures. Middle English
(*Selections from Early Middle English 1130–1250*, Gutenberg 26413; 30,000
words) against the manuscript's glyphs:

| measure | ME 17179 | manuscript (glyphs) |
|---|---|---|
| h2 | 3.60 | 2.52 |
| within | 0.86 | 1.49 |
| boundary | 0.09 | 0.17 |
| length | 4.46 | 4.41 |
| types | 3,186 | 6,298 |
| hapax | 55.6% | 68.0% |

The ME corpus is *The Book of Quinte Essence* (Gutenberg 17179), 15th century.
Its head is `the` 3.3%, `and` 2.8%, `of` 2.4%; the manuscript has no such
function-word layer.
The closest ME register is the cookery roll *The Forme of Cury* (1390): at equal
3,000 words, within 1.33 vs 1.43 in the manuscript, but h2 3.20 vs 2.61, and its
head is `and` 13.5%, `take` 7.3%, `hem` 6.9% - a function-word layer the manuscript
does not have. Only the within measure moves toward the manuscript. At the full 30,000-word volume (two 15th-century cookery books, ed. Austin)
within is 1.17, boundary 0.221, h2 3.37, length 3.99: the register moves within
and boundary toward the manuscript, but h2, length and hapax do not, and the head
is again function words (`and` 8.4%, `a` 3.8%, `take` 2.7%).

What holds: Vatne's names are real words in v101 (49.1% match their own folio
exactly, 31% are the first token of a line); his "unknown alphabet" agrees with
our `v101_alphabet.tsv` on part of the cells. What does not: reading it as
Middle English — the measures diverge so far that no letter substitution can
close the gap (for the 49% of names that map character by character, the
substitution is exactly that). Not tested: individual plants — the three
sources agree on genus only 5–16% of the time; a word-level test on a clean ME
corpus (Gutenberg 26413 carries editorial apparatus).
`results/mechanisms/cribs/vatne_me.md`.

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

**How to reproduce the table.**

```bash
./run -m scripts.experiments.schemes.benchmark           # distance by source, the "device" row
```

The nearest generator is at 1.71, the nearest prose at 3.70 — 23 times farther
than the device. The manuscript is recognised as a separate source: its profile
is not confused with prose or with a generator.

**Consequence.** An explanation must be closer than the device on every measure
at once, not “on average”. None of the tested models does that.

## 9. What is reproduced: grammar, null cores, hapaxes

The main result of the latest stage is not "the cipher is found" but that the
manuscript's statistics can be reproduced with small deviations, and that this
requires three things: a word grammar, entropy in the form of null cores, and a
fixed vocabulary.

### 9.1. Word grammar

A word decomposes into three classes of units
(`results/structure/grammar/grammar_table.md`):

- **cores** — a consonant (`ch/sh/cth/ckh/cph` count as one) and optionally one
  vowel: `ch`, `k`, `d`, `dy`, `t`, `sh`, `s`, `p`… 24 units, 43% of tokens;
- **non-cores** — vowels and final forms: `o`, `y`, `e`, `a`, `ol`, `ee`,
  `iin`, `ar`, `al`, `or`, `in`… 39 units, 53% of tokens;
- **initial markers** — `qo` and `q`: 5,436 occurrences, 99.4% word-initial,
  practically never word-medial.

Parses: `qokeedy` = `qo` + `ke` + `edy`; `daiin` = `da` + `iin`;
`oteol` = `ot` + `eol`. A core need not sit between syllables: it may stand
at the beginning, in the middle or at the end and may wander through the word.
Words are two-part — prefix and suffix — and the marker supplies entropy.

### 9.2. Null cores produce hapaxes

Without markers the "prefix + suffix" constructor yields too few types. Adding
null cores — an inserted unit that carries no meaning — raises both types and
hapaxes. The final model (`results/mechanisms/generators/constructors/constructor_null.md`): 24% of
words have no core; `EXT=0.03` appends a core+ending, `BOUND=0.05` inserts an
attested prefix. At the herbal volume its numbers are the `constructor with null
cores` row in the table in §9.3 (paragraphs only): all measures within 4.3%; types coincide by construction (same inventory).
Parameters (EXT=0.03, P_CORE=0.66, BOUND=0.05) are fitted to the current
target.

Full-volume values are in `results/mechanisms/generators/constructors/constructor_null.md`. That is,
**the statistics are reproducible**; the question is not whether the profile
is reachable, but how its parts are arranged.

### 9.3. Encrypting the Tractatus against the herbal section

Summary: what happens if a Latin text is encoded with a word-level code, and
how that compares with the manuscript's herbal section (records:
`results/mechanisms/codes/word_cipher/word_cipher.md`, `word_cipher_chain.md`,
`constructor_null.md`).

| variant | types | hapax | length | h2 | continuations | top-10 | within | boundary |
|---|---|---|---|---|---|---|---|---|
| herbal (target) | 3,324 | 68.7 | 4.77 | 2.40 | 7.98 | 35.66 | 1.60 | 0.118 |
| word cipher | 5,838 | 55.2 | 5.83 | 2.60 | 9.53 | 31.3 | 1.44 | 0.006 |
| + 10% chain | 7,269 | 61.3 | 6.22 | 2.59 | 8.99 | 31.7 | 1.38 | 0.139 |
| constructor with null cores | 3,324 | 69.1 | 4.88 | 2.41 | 8.32 | 35.57 | 1.59 | 0.119 |
| manuscript (canon) | 7,045 | 68.0 | 4.98 | 2.32 | 8.23 | 35.6 | 1.67 | 0.164 |


**How to reproduce the table.**

```bash
./run -m scripts.experiments.cribs.codes.schemes.word_cipher              # “word cipher” row
./run -m scripts.experiments.cribs.codes.schemes.word_cipher chain        # “+ 10% chain” row
./run -m scripts.mechanisms.generators.constructor_null     # “constructor with null cores” row
./run -m scripts.analysis.numbers.herbal_target             # “herbal (target)” and “manuscript (canon)” rows
```

What is missing is visible: a plain word code gives the right length and
boundary (with chaining), but too rich a vocabulary (7,269 types against
3,324) and too low a hapax; null cores restore types and hapax but lower
within. The match in types (3,324) and the closeness of the other measures
(within 4.3%) argue that the model captured the **composition** of the word, not
the language.


### 9.4. What removing null signs does

How the herbal section changes if a sign is removed whenever the word without it
is also in the dictionary (`results/structure/hypotheses/null_cleanup.md`):

| variant | types | hapax | length | h2 | continuations | top-10 | within | boundary | removed |
|---|---|---|---|---|---|---|---|---|---|
| as is | 3,362 | 68.6 | 4.74 | 2.40 | 7.91 | 35.61 | 1.596 | 0.138 | 0 |
| without e | 2,784 | 68.3 | 4.53 | 2.39 | 7.88 | 37.90 | 1.593 | 0.138 | 2,453 |
| without i | 3,213 | 68.1 | 4.54 | 2.48 | 7.91 | 34.27 | 1.491 | 0.137 | 2,350 |
| without y | 2,910 | 68.0 | 4.49 | 2.45 | 7.85 | 37.48 | 1.618 | 0.118 | 2,868 |
| without e+i+y | 2,288 | 68.6 | 4.03 | 2.53 | 7.83 | 37.24 | 1.501 | 0.116 | 8,220 |
| without ke+ky+e+y | 2,344 | 68.4 | 4.16 | 2.42 | 7.82 | 39.96 | 1.624 | 0.107 | 6,004 |

**How to reproduce the table.**

```bash
./run -m scripts.analysis.text.grammar.null_cleanup                 # every row
```

`ke/ky/e/y` are not decoration: without them the boundary falls from 0.138 to
0.107; the gap of 0.031 is about a quarter of the original boundary 0.138 and comes from null
signs.


## 10. Two factors: vocabulary and mechanism

What follows depends on two things, and statistics determine neither.

**Vocabulary.** The constructor reproduces the shape, not the words. Reading
the manuscript requires a vocabulary matching its real units: which of them are
prefixes and suffixes, which are null markers, which are whole words. There is
no single understanding here, and the vocabulary is not selected
statistically or algorithmically: it is manual work with the text and external
sources.

**Mechanism.** We roughly understand which steps are needed to reproduce the
statistics (two-part words, null cores, a rare layer, link by the last sign),
but statistics do not choose the mechanism itself. Several mechanisms give
close numbers with small deviations: the composition constructor (8 measures
close), a syllable code from ligatures (5 of 7 in the corridor), the rotation
cipher (5 of 6, but it hits the continuation measure). All of them are
descriptions, not proofs of origin.

## 11. Seven model families: only capacity gives 7 of 7

The eight numbers can be fitted; the question is what remains after fitting.
We ran seven model families through one ruler (cross-entropy, bits per word on
a held-out half) and checked them against the core band (`ADR-0034`,
`results/mechanisms/generators/ce_models.md`).

| family | CE, bits/word | measures in band (of 7) |
|---|---|---|
| letter Markov, k=2 | 2.002 (10.01) | 4 |
| positional syllables (order 1) | 11.908 | 3 |
| phonotactics on attested pairs | — | 3 |
| Latin paradigm (stem + ending) | — | 0 |
| topics by sections | 10.257 | 5 |
| capacity encoder (cipher) | 10.2 = H(word) | **7** |
| CV skeleton + vowels | — | 0 |

The only 7 of 7 is the encoder whose capacity equals the entropy of the
manuscript's vocabulary (10.2 bits per word; 30,000 words fit in 37.4 KB). It
reproduces the text because it carries the manuscript's own frequencies. On a
real text (Pliny, 1,500 characters) the same encoder gives 2 of 7:
`results/mechanisms/generators/capacity/`. This is not an explanation but a
demonstration that the whole number set is obtained by copying — the eight
numbers describe form, they do not identify a mechanism.

Topics turned out to be the only family that lands in the band without tuning
numbers: the section is predicted from a page's bag of words at 67% (shuffled
labels 19–32%, majority 34%), a core of 1,747 types covers 82.5% of tokens, and
the topic drifts across pages (cosine of neighbouring pages 0.380 versus 0.221
for distant ones). The "topic + drift" model takes 4 of 7 and lands h2 and
length, but hapax collapses (42–44 versus 67–72): the page reuses words, and
the manuscript turns out more repetitive than the model.
`results/mechanisms/generators/section_predictive.md`, `section_core.md`,
`section_drift.md`.

The same gap shows in chain order: for the manuscript Δ1 = 1.52 bits and
Δ2 = −0.06 (pairs of syllables suffice), for prose Δ2 = 0.29–0.39 — language
needs second order, the manuscript does not
(`results/mechanisms/generators/order_chain.md`). And the vocabulary is closed
from within: a book of adjacent syllable pairs and boundary links, built on
half the words, explains 95.4% of tokens of the other half (the 4.6% residual
is rare combinations, not missing data;
`results/mechanisms/generators/codebook_exhaustion.md`).

Together this gives what was not there before: not "one more model" but a
scale of comparison — one CE across families, and the point where matching
eight numbers stops proving anything.


### What it would mean to "replicate the manuscript"

We use four criteria and honestly mark which ones we meet.

| criterion | what it requires | how we fare |
|---|---|---|
| 1. numbers | all eight measures in `CORE_BAND` | only the encoder whose capacity equals vocabulary entropy (10.2 bits/word) |
| 2. transfer | a mechanism tuned on the manuscript gives prose on a foreign text | not met: the encoder gives 2 of 7 on Pliny |
| 3. consequences | the mechanism predicts a number that was not in the fit | not met: every prediction was tested and closed |
| 4. reading | an arbitrary fragment decodes into meaningful text | not met: there is no vocabulary |

Criterion 1 without 2–4 is fitting: a model with capacity equal to the
entropy of the data reproduces any eight numbers by construction. So "we
replicated the manuscript" would be false; the correct claim is "we exhausted
the statistical class of explanations and showed where matching stops being
proof".

## 12. Crib from jars: mutated names

A crib from jar labels can be built only with allowance for the fact that the
names are **deliberately mutated**. Mutations are of two kinds:

1. **null cores** — a unit carrying no meaning is inserted: `orchor` = `oror`
   + `ch`, `chokam` = `cham` + `o` + `k`;
2. **prefix or suffix mutation** — 0–2 changes at the edges: `sorory` = `s` +
   `oror` + `y` (label) while `orchor` = `oror` + `ch` (paragraph word);
   `cpheor` is a variant of `cheor`.

Tested directly as well: of 42 jar labels none has a consistent match
against 284 names (0 decisions; a synthetic control with a known key yields 0
as well), of 192 object labels a word occurs in the paragraphs of its own page
13 times (6.8%), of 42 jar labels — never, of 126 herbal headwords — twice.
`results/mechanisms/cribs/crib_labels.md`, `cribs/object_labels.md`.

Two consequences. First, such a crib cannot be selected mathematically: the
rule "strip up to two signs + remove `ch/ke/ky`" yields 31% matches (78 of 250
labels) — an upper bound, not a solution. Second, once the vocabulary from §10
is known, mutations can be localised: label and paragraph word share a base,
and the edge differences and insertions show where the marker was applied.

## 13. Conclusion

The manuscript's statistics are reproduced with deviations of a few percent,
and three ingredients suffice: two-part words, null cores (entropy anywhere in
the word) and a rare layer. But this speaks about the **shape of the text**,
not its content.

What matters most and remains open is the vocabulary of the ordinary text:
which units are real prefixes and suffixes, which are null markers, and which
are whole words. Without it one can neither choose a mechanism (several give
close numbers) nor build a crib (the labels are mutated). This is manual work,
not a matter of statistics.

### What is new (2026-12-07)

Not "one more number", but three things that were not there before:

1. **A scale of comparison.** Seven model families run through one CE. For
   prose the best is 4 of 7; 7 of 7 is achieved only by capacity equal to the
   vocabulary's entropy. So matching eight numbers does not separate an
   explanation from a copy.
2. **Structure is real but does not explain.** Sections are predicted from a
   page's words at 67%, a core covers 82.5% of tokens, the topic drifts across
   pages — and all of it gives 4 of 7: hapax and the boundary stay outside the
   picture.
3. **The difference from language is quantitative.** The manuscript's chain is
   first order (Δ2 −0.06), prose is second order (Δ2 0.29–0.39); the vocabulary
   is closed from within (95.4% of tokens from observed pairs). This is a
   signature of the "generator" class, not of a language.

And an honest limit: none of these families yields a mechanism; the data name
the class but not the choice inside it.

### What could refute this

- a mechanism with ≤ 31 signs giving within 1.50 (would refute constraint I);
- a mixture of registers giving a boundary of 0.17 (constraint II);
- a generator or corpus closer than 0.5 half-widths to the canon (constraint
  III);
- a vocabulary at which the two-part grammar stops holding on held-out pages.

Limits of the method: eight measures are not a complete description of a text;
the core corridor was built around the device and may be shifted; an equal
volume of 30,000 words is unavailable for short corpora; distances are a
heuristic, not a probability.

### Why the absence of a crib does not identify a mechanism

The rarity of repeats (hapax 68%) is often read as "words do not repeat, so
rotation is at work". The check does not support this. If rotation blurred
repeats, identical words would show periodicity: the share of pairs "word =
word after k words" would peak at the period. In the herbal section (11,587
words) the share of such pairs exceeds the independent expectation (0.45%) by
1.3–2.2 times at all lags 1–30 and has no peak at 13 or any other period
(`results/structure/grammar/repeat_periodicity.md`). This is clustering within pages,
not rotation.

The same profile is produced by a P/C/S constructor with no rotation at all:
five of eight measures in range, hapax 54–61%
(`results/mechanisms/generators/constructors/constructor_pcs.md`). Hence the absence of a crib is a
property of the vocabulary, not a signature of a particular mechanism: the
data do not distinguish rotation from any other generator with rare repeats.

### What is needed to continue

Not a new mechanism but a vocabulary: manual annotation of word units into
real prefixes/suffixes and null markers, tested on held-out pages. After that
mechanisms can be compared and mutations in labels can be searched for.

## 14. Reproduction

```bash
./bootstrap.sh
./run -m scripts.analysis.numbers.baseline
./run -m scripts.analysis.numbers.glyph_rebase
./run -m scripts.analysis.numbers.core_acceptance
./run -m scripts.experiments.schemes.substitution_bounds
./run -m scripts.experiments.probes.sections.regimes_mixture
./run -m scripts.experiments.schemes.benchmark
./run -m scripts.experiments.generators.order_chain
./run -m scripts.experiments.generators.codebook_exhaustion
./run -m scripts.experiments.generators.ce_models
./run -m scripts.tools.canon_doc --check
./run -m tests.run_all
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

### The “table of 25” cipher (experiment)

One assembled scheme uses a 25-symbol table (14 pairs and 11 singles) in
which the syllable's symbol is chosen by a counter, not a coin: `r =
h(w,s) + i + seed`, then `A[r mod 14]` for pairs and `S[r mod 11]` for the
5% single-symbol layer, with a positional symbol appended after a word in
40% of cases. On the Tractatus it gives 3,885 types, 74.3% hapax, length
5.18, h2 2.18, continuations 6.96, top-10 pair share 34.8%, within-word
1.71 — only top-10 is within 5% of the herbal section (one measure of seven).

This is a **description, not a solution**: the key (table + seed) narrows a
word to thousands of candidates, and only language picks one (81% on an
encrypted Latin text). On the manuscript itself the attack returns nothing:
its tokens contain symbols outside the 14 pairs. A wheel-and-ratchet device
is buildable in the 15th century (`docs/mechanisms/mechanism-timm.md`, §8); the price
is counter discipline.
