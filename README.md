# Voynich: fitting is not explaining

*Russian version: [README.ru.md](README.ru.md).*

Interactive vocabulary map: **https://kirillvy.github.io/voynich-constraints/** —
9,236 unique words, private words, bridges and clouds.

Interactive syllable generator: **https://kirillvy.github.io/voynich-constraints/demos/generator/** —
sample, seven numbers against the canon, mode switches.

A repository with a statistical analysis of the Voynich Manuscript text (Beinecke MS 408)
and an attempt to find out what its eight numbers can and cannot say.

The question the work answers: **can the Voynich text be produced by a mechanism whose
output matches its statistics — and does such a match explain the manuscript?**

The short answer: **no.** We deliberately tried to squeeze everything out of the eight
numbers: seven families of mechanisms on one ruler (cross-entropy), the best-fit
constructor, section structure, order chains, a codebook, an encoder. All eight numbers
are reproducible — but only by a mechanism that copies the manuscript's own frequency
tables, and only as an apparatus: it does not transfer to any other text and does not
read the manuscript. Natural mechanisms stop at 3–5 of 7. **We did not replicate the
manuscript; we measured where fitting stops being evidence.** The full report, tables
and limitations are in [RESULTS.md](RESULTS.md); the article is [here](docs/papers/article.md).

## Overview

This work has not read the manuscript's meaning and has not proved it is a forgery. It
did two things.

First, it tested the usual explanations and showed that none of them passes in full:
this is not Latin, not Italian, not a Venetian recipe book, not a simple substitution
cipher, not abbreviated writing. Each explanation fits part of the numbers, but then
another part breaks — and it breaks on real texts, not on invented ones.

Second, it pushed fitting to the limit instead of proposing yet another mechanism.
Seven families were run through the same ruler: letter Markov, syllable n-grams,
phonotactics, Latin paradigms, topic mixtures, capacity/codebook, CV skeletons. Only the
encoder reaches 7 of 7 — and only because its capacity equals the entropy of the
manuscript's word list (10.2 bits per word); on an outside text it gives 2 of 7. So the
numbers describe a class ("generator"), never a single mechanism: statistics choose
neither the vocabulary, nor the mechanism, nor the meaning.

We had two implementations. The first, naive one — list, wheel and table — is kept as
history: [docs/mechanisms/device-history.en.md](docs/mechanisms/device-history.en.md). The second, scientific
one — two wheels, built from assumptions in the literature — is here:
[docs/mechanisms/second-device.en.md](docs/mechanisms/second-device.en.md). We do not announce a third
device: the current result is a measured boundary, not a new apparatus.

## What is claimed, and what is not

| claim | status |
|---|---|
| the eight numbers on one ruler (`canon.py`, `CORE_BAND`) | reproducible: `./run -m scripts.analysis.numbers.baseline` |
| three constraints on classes of explanations (§6–8 of the article) | reproducible |
| seven model families on one cross-entropy ruler | reproducible: `./run -m scripts.experiments.generators.ce_models` |
| 7 of 7 only by an encoder whose capacity = H(word) | reproducible; on an outside text 2 of 7 |
| “the constructor reproduces the numbers” | true only with tables learned from the manuscript, and only as an apparatus (no transfer, no reading) |
| “we replicated the manuscript” | **false**: no transfer, no new testable consequences, no reading |
| “we found the mechanism or the language” | **false** |

## Where it stands now (2026-12-07)

The manuscript can be described at the level of parts, not meaning:

- words decompose into **cores** (a consonant plus an optional vowel: `ch`, `k`,
  `d`, `dy`, `t`…), **non-cores** (vowels and final forms: `o`, `y`, `e`, `a`,
  `ol`, `iin`, `ar`…) and **initial markers** (`qo`, `q` — 99.4% word-initial);
  a core can stand anywhere in the word and may be absent;
- a constructor of *prefix + optional core + suffix* with ~24% missing cores,
  3% rare extensions (`EXT`) and 5% prefix drift (`BOUND`) reproduces the herbal section
  within 4.3% on all eight measures of the herbal section it was tuned on (table below; the 3,324 types coincide by construction — same inventory);
- no ordinary language tested sits in the corridor of within-word association
  (1.40–1.72): Occitan 0.77, Lombard 0.90, Middle English 0.84–1.26, Tyrolean 1.04,
  Middle High German 0.98, medical Latin 0.66; the closest, Middle English recipes (1.26), fails
  length and h2 as well. A 3,000-token Middle English recipe excerpt gives 1.33,
  still below the corridor.
- the boundary (cross-word association) is a cheap first-order measure, not a mystery:
  a first-order letter table learned on the manuscript reproduces it, 0.164 vs 0.166,
  while prose needs more than first order. On fewer than 30k tokens boundary is noisy,
  so we report window medians (2,000-token windows): manuscript 0.160, Middle English
  recipes 0.276, literary prose 0.06–0.13, medical Latin 0.026;
- plant names do not work as a crib without a positional anchor: 577 names against
  1,185 label words match on letter pattern at noise level (3,400 vs 3,394 expected),
  with zero syllable-level matches and zero cross-folio repeats (`ADR-0031`).

What encrypting the Latin *Tractatus de herbis* (a 15th-century herbal, ~85k
words, 442 articles; §2) gives, next to the manuscript's herbal section (record:
`results/mechanisms/codes/word_cipher/word_cipher.md`):

| variant | types | hapax | length | h2 | continuations | top-10 | within | boundary |
|---|---|---|---|---|---|---|---|---|
| herbal (target) | 3,324 | 68.7 | 4.77 | 2.40 | 7.98 | 35.66 | 1.60 | 0.118 |
| word cipher | 5,838 | 55.2 | 5.83 | 2.60 | 9.53 | 31.3 | 1.44 | 0.006 |
| + 10% chain | 7,269 | 61.3 | 6.22 | 2.59 | 8.99 | 31.7 | 1.38 | 0.139 |
| constructor with null cores (parses back 97%) | 3,324 | 69.1 | 4.88 | 2.41 | 8.32 | 35.57 | 1.59 | 0.119 |
| manuscript (canon) | 7,045 | 68.0 | 4.98 | 2.32 | 8.23 | 35.6 | 1.67 | 0.164 |

How to reproduce the table:

```bash
./run -m scripts.experiments.cribs.codes.schemes.word_cipher          # word cipher row
./run -m scripts.experiments.cribs.codes.schemes.word_cipher chain    # + 10% chain row
./run -m scripts.mechanisms.generators.constructor_null # constructor with null cores
./run -m scripts.analysis.numbers.herbal_target          # herbal row (manuscript row = canon.EVA)
./run -m scripts.mechanisms.nullable_cypher.constructor  # the same apparatus as a decoder
./run -m scripts.experiments.cribs.control.parse_back             # 96.8% / 86.8% / 87.0% decoding rows
```

The constructor is a cipher apparatus rather than a text generator: its output
parses back into *prefix + core + ending* with the same tables (96.8% of words).
Each run rewrites its record under `results/mechanisms/` (`word_cipher.md`,
`word_cipher_chain.md`, `constructor_null.md`); the target rows come from
`results/numbers/ciphers/herbal_target.md` (herbal = paragraphs only, no headings or
labels; manuscript = `canon.EVA`). Targets are rebased to the current normalisation:
herbal = the `herbal (target)` row in the table above (paragraphs only); the older
3,866 was the target the model was once tuned on and is no longer used.


- **null cores** are the source of entropy and hapaxes: insertions raise both
  types and single-occurrence words.

What statistics do **not** settle: the vocabulary (which units are real
prefixes/suffixes, which are null markers), the encryption mechanism
(several mechanisms give close numbers), and the position of a name in the
text: plant names are known for 138 folios, but not which word on the folio
is the name. Jar labels are deliberately mutated
(null cores plus 0–2 edge changes), so a crib cannot be selected
mathematically: the shift-and-strip rule gives 31% (78 of 250) as an upper
bound.

The next step is manual: annotate the real parts of ordinary-text words and
test them on held-out pages. Details — [article.md](docs/papers/article.md) §9–12,
`results/structure/grammar/grammar_table.md`, `results/mechanisms/generators/constructors/constructor_null.md`.

---

## The constructor with null cores (a fitting apparatus, not a reading)

The constructor reproduces the eight numbers because its tables are learned from the
manuscript itself: prefix, optional core, ending — from the herbal section, with 24%
missing cores, 3% rare extensions (`EXT`) and 5% prefix drift (`BOUND`). The same tables
parse back 96.8% of the words it produces; that is an invertibility of the apparatus,
not a meaning. On the manuscript the parser covers 86.8% of herbal tokens (87.0% of
paragraph tokens).

The price: the apparatus is not transferable. A machine assembled from Cucina, Martino
or Pliny gives ordinary prose (mean error 37–44%); on an outside text it gives 2 of 7.
Hence it is a description of an apparatus that could have produced the text — not an
explanation of what the text says. The 97% round-trip must not be read as "we can read
the manuscript". Acceptance still goes by the core corridor (`CORE_BAND`), not by the
average.

## What has been tested and rejected

| hypothesis | what was done | verdict |
|---|---|---|
| first device (list + wheel + table) | text generated from the manuscript's own list and transition table | reproduces the eight numbers within 1.2–1.6%, but does not parse back; 0 of 837 held-out types; foreign text gives ordinary prose |
| second device (two wheels, not the letter-homophone disc) | syllabic counting + substitution wheel (14 codes × 3 homophones) + carrier, built from assumptions in the literature | statistics close on a foreign text (9–11% on the current ruler), but the carrier prediction is negative on the manuscript; key only 42 codes vs 1604 syllables; types inherited from the source |
| cipher (letter homophones, disc) | encoding Latin through a homophone disc, 4–12 variants per letter | association right, vocabulary collapses (1–5 thousand types instead of 7) |
| cipher, 5 schemes | small syllabary, large, with homophones, with a junction table, λ-sweep | none collects 8 numbers: short codes give within 1.66 at 6 thousand types, long ones give the vocabulary but a 7.7-symbol word |
| 14th–15th-century corpora | medieval-italian, medieval-latin (HTR), Martino, Frati, 1863 edition | within 0.52–0.80, top-10 14–16%, there is a numeric channel — the manuscript is outside the interval on three numbers |
| neural network | char transformer on MLX, 419 thousand parameters | 1.86 → 1.81 bits at T=128; Latin gains more (0.15) |
| n-grams | interpolated discounting, k=1..6 | plateau after k=2, unseen n-grams are not to blame (21% vs 39% for Latin) |
| “two languages” A/B | cross-transfer between sections and hands | A↔B gap (+0.87) = gap between two Latin authors (+0.70) |
| lorem ipsum | comparison with a “filler” control | manuscript is below lorem in h2 and richer in vocabulary |
| measures and weights | search for a numeric layer | no digits in any channel (see below) |

**Measures and weights.** There are no Roman numerals: `i` 3 times, `ii/iii/v/x` — 0.
There are no Arabic numerals in the EVA alphabet, the signs `℥`/`ʒ` are not letters. A
numeral as a class would have to be common to all sections and frequent — nothing of the
kind exists.

---

## Statistics within a single recipe

The manuscript is marked with `<%>` (paragraph start) and `<$>` (end) markers. This
yields 734 recipes, median 39 words.

| | observed | expected under random choice |
|---|---|---|
| distinct words in a recipe | 38.6 | 41.6 |
| repeat share | 14.8% | 8.0% |

So within a recipe words repeat **more** often than chance (ratio 0.927), while across
the whole corpus — **less** (7,045 types against the expected 5,152, +37%). For Latin at
the same sizes the ratio is 0.978 (Pliny) and 0.982 (Caesar) — almost no repetition
above chance.

87% of recipes contain at least one repeated word; the most frequent repeats are
`daiin`, `chedy`, `aiin`, `ol`, `y`, `shedy`, `chol`, `or`. The vocabulary overlap of
adjacent recipes on one page is only 0.066 (Jaccard).

---

## Data

- `data/third_party/eva_lines.jsonl` — Zandbergen–Landini transliteration (EVA), 5385
  lines, with paragraph, section, hand and drawing line-break markup.
- `data/third_party/medit.txt` — HTRomance medieval-italian (HTR, ALTO), 34,653 words,
  14th–15th c.
- `data/third_party/medlat.txt` — HTRomance medieval-latin (HTR, ALTO), 109,794 words.
- `data/third_party/martino_clean.txt` — Martino da Como, “Libro de arte coquinaria”
  (Tuscan, 15th c.), 5,241 words, transcription of a GitHub corpus with dehyphenation.
- `data/third_party/occit.txt` — HTRomance medieval-occitan (HTR, ALTO), 12,008 words,
  “livre des sorts”.
- `data/third_party/emlap.txt` — EMLAP, 100 Latin alchemical works, 5.0 million words
  (not stored in the repository, 37 MB; build:
  `../run -m scripts.corpora.build_emlap ../corpora/EMLAP_ETL`).
- `data/third_party/frati.txt` — “Libro di cucina” (Venetian, 14th–15th c.), Frati 1899
  edition, 14,290 words, with Roman numerals and fractions.
- `data/third_party/pliny.txt` — Pliny, Natural History (Latin control).
- `data/third_party/cato.txt` — Cato, “On Agriculture” (Latin control).
- `data/third_party/latin.txt` — continuous Latin stream (for cipher tests).
- `data/third_party/antidot.txt` — Antidotarium Nicolai (Latin recipe book).
- `data/third_party/cucina.txt` — “Libro della cucina” (1863 edition, Italian control).
- `data/third_party/dante.txt` — “Divina Commedia” (Italian control).
- `data/third_party/lorem.txt` — lorem ipsum (“filler” control).

---

## Running

One interpreter for the whole project — Python 3.15 from `.venv` (system 3.9 will not
do):

```bash
./bootstrap.sh                       # installs Python 3.15 next to the repo, builds .venv,
                                     # installs requirements.txt and checks the data
```

**Manuscript data.** The ZL transliteration (`data/third_party/eva_lines.jsonl`, 43 MB)
is not in git: download `ZL3b-n.txt` from voynich.nu and parse it with
`./run -m scripts.corpora.build_zl` (details in `data/SOURCES.md`). Without the file,
`./run -m scripts.tools.doctor` says what is missing; foreign corpora are fetched by
`./run -m scripts.corpora.fetch_all`.

Then everything runs through `./run` from the repository root:

```bash
./run -m scripts.mechanisms.generators.section_gen   # section generator
./run -m scripts.analysis.text.grammar.paragraphs            # statistics within a recipe
./run -m scripts.mechanisms.generators.list_gen      # two-level device
./run -m scripts.mechanisms.wheels.wheel_final       # wheel
./run -m scripts.experiments.schemes.cipher_schemes data/third_party/pliny.txt
```

Each script prints a metrics table; some write the result to `results/`.

**pandas work with EMLAP.** The lemmatised parquet is read in the project environment
(pandas is already in `.venv`), about 1 second per 6.5 million tokens:

```bash
./run -m scripts.corpora.emlap_lemmas
```

The script writes `results/raw/emlap_lemmas.tsv` (lemma, POS, frequency; 131 thousand
lemmas).

---

## Structure

```
RESULTS.md              full report: background, ciphers, device, limitations
SUMMARY.md              one-page summary (RU/EN)
AUDIT.md                acceptance rules and the register of withdrawn claims
TESTING.md              how the scripts are tested (tests)
docs/README.md          map of documents: what is where
docs/INDEX.md           start here + canonical numbers (RU: INDEX.ru.md)
docs/PROTOCOL.md        how to test a new hypothesis (mandatory order of steps)
docs/basis.md           what is established and how to test mechanisms
docs/adr/               line decisions: what is settled, what is open
docs/mechanisms/        devices and mechanisms (RU/EN next to each other)
docs/papers/            drafts of the paper and the report (RU/EN next to each other)
docs/research/          literature review and PDFs (not in git)
scripts/README.md       map of scripts by folder
scripts/lib/            shared modules: metrics, corpus, cipher, decoder, device
scripts/analysis/       measurements and checks
  numbers/ data/device/ blind/ text/
scripts/mechanisms/     generators and ciphers
  wheels/ paths/ disks/ ciphers/ generators/
scripts/corpora/        corpus building
scripts/experiments/    one-off runs
  attacks/ cracking/ cribs/ schemes/ probes/
data/                   corpora, annotations (images/, words/), device/, external/
results/                summary numbers and tables
voynich_words.xlsx      word and affix table
pater_encoded.txt       “Our Father” encoded through the homophone disc
voynich_generated_sample.txt  sample of generated text
```

All scripts run from the repository root, for example:

```
./run -m scripts.analysis.numbers.baseline     # eight numbers across all corpora
./run -m scripts.analysis.numbers.glyph_rebase         # the same on glyphs
./run -m scripts.corpora.build_device          # build data/device/
./run -m scripts.lib.out.device        # run the device
```

New checks are added according to `docs/PROTOCOL.md`: a prediction, a blind split of
numbers into training and test, transfer to foreign corpora, recomputation on glyphs,
a record in `results/`.

---

## Limitations

- Everything is measured on the EVA transliteration; the unit “EVA symbol” is not equal
  to a glyph (ch/sh/cth are one glyph). Recomputation on glyphs gives the same curve
  shape (+0.2 bits).
- Comparison with Latin: corpora of different epochs, OCR noise.
- The “manuscript vs generator” numbers are a match on seven metrics, not proof that
  the device was exactly this. This is a minimal model reproducing the statistics, not
  a reconstruction of a workshop.
- The content (what exactly is named) remains unread.

---

## Sources and literature

- Transliteration: Zandbergen & Landini, EVA (`data/third_party/eva_lines.jsonl`, 5385
  lines).
- Bowern C., Lindemann L. *The Linguistics of the Voynich Manuscript* // Annual
  Review of Linguistics 7:285–308 (2021). doi:10.1146/annurev-linguistics-011619-030613
- Rozanova L., Temerev A. *A Glyph Is Not a Letter, a Token Is Not a Word, a Space
  Is Not a Space* // arXiv:2608.17096 (2026).
- Rugg G. *The Voynich Manuscript: A Modern Forgery?* // Cryptologia 28(1) (2004).
- Pincar, *Character and word entropy in Voynichese* // Zenodo (2026) — self-published
  preprint, used only as a landmark for h2.
- Latin controls: Pliny, Cato, Antidotarium Nicolai, Liber Hermetis (OCR corpora,
  data in `data/`).

- Rugg G. *An Elegant Hoax? A Possible Solution to the Voynich Manuscript* //
  Cryptologia 28(1):31–46 (2004) — the syllable table (prefix/root/suffix, 40×12)
  and a modified Cardano grille as a text generator.
- Aylward L., Rugg G. *Emergent properties in text generation using tables and
  grilles* — a continuation of the same line, statistics of the table-with-grille
  output.
- Fanti M. *The Voynich Manuscript: Identification of the Author* (2018) — reading
  the two circular diagrams as volvelles: a counting one and a substitution one.
- Yesenov A. *Mechanical-combinatorial reconstruction of the Voynich Manuscript*
  (Zenodo, 2026) — a four-disc combinatorial volvelle.
- Quevedo Vinuesa C. *The Industrial Codex* (viXra, 2026) — “words” as coordinates of
  a mechanical volvelle.

**The second device — two wheels:** [docs/mechanisms/second-device.en.md](docs/mechanisms/second-device.en.md).

## License

Code (`scripts/`, `tests/`, `run`, `bootstrap.sh`) — MIT, see [LICENSE](LICENSE).
Text, data and figures (`docs/`, `results/`, `data/` except `data/third_party/`) —
CC BY 4.0, see [LICENSE-CONTENT](LICENSE-CONTENT). Materials in `data/third_party/`
are distributed under their own licenses and are not part of the repository.
