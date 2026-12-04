# Voynich: the “list + wheel + table” device

*Russian version: [README.ru.md](README.ru.md).*

Interactive vocabulary map: **https://kirillvy.github.io/voynich-constraints/** —
9,236 unique words, private words, bridges and clouds (Russian: [ru.html](https://kirillvy.github.io/voynich-constraints/ru.html)).

A repository with a statistical analysis of the Voynich Manuscript text (Beinecke MS 408)
and an attempt to reproduce its statistics with a generator available in the 15th century.

The question the work answers: **can the Voynich text have been produced by a simple
mechanical device — a list of names split into syllables and linked by a transition
table — rather than being either a language in the ordinary sense or a cipher.**

The short answer: **there is neither plain text nor a simple cipher; the manuscript's
profile is described by a two-level “list + table” device — but it is described by
fitting, not generated (see “What this proves and what it does not”).** The full
report, all tables and limitations are in [RESULTS.md](RESULTS.md).

![The device end to end: list → wheel → table → queue](figures/device.en.png)

*The device end to end: list → wheel → table → queue. The eight numbers are reproduced
with an error of about 1.2% — but only if the list and the table are taken from the
manuscript itself; from a foreign text the same machine gives ordinary prose.*

![The device: the wheel and the junction table](figures/tool.png)

*Left: the “letter → four syllables” volvelle (the encoder). Right: the device's
junction table — P(next word's first glyph | last glyph), and on the right the share
of words ending with that glyph.*

---

## In plain words

This work has not deciphered the manuscript and has not proved it is a forgery. It did
two things.

First, it tested the usual explanations and showed that none of them passes in full:
this is not Latin, not Italian, not a Venetian recipe book, not a simple substitution
cipher, not abbreviated writing. Each explanation fits part of the numbers, but then
another part breaks — and it breaks on real texts, not on invented ones.

Second, it found how the manuscript is built: it behaves like a list of several thousand
short units consumed by a simple transition rule. Such a machine can be built, and it
will give exactly the same numbers — but only if its details are taken from the
manuscript itself. Given a foreign text, the same machine produces ordinary prose.

Hence the main thing to keep in mind: **we have a description, but not an explanation.**
We know what the manuscript looks like statistically, and we do not know who made it so
and why. The reproduced numbers prove neither alchemy, nor a cipher, nor a hoax — they
are equally compatible with all three.

## Main result

The eight numbers that distinguish the manuscript from everything else we tried. A
device variant with fitted parameters (C=200, r=0.30, eps=0.10, share=0.35):

| metric | manuscript | device | deviation |
|---|---|---|---|
| distinct words (types) | 7045 | 6919 | −1.8% |
| share of words seen once | 68.0% | 68.5% | +0.7% |
| mean word length | 4.98 | 4.99 | +0.2% |
| continuations per glyph (2^H) | 8.23 | 7.91 | −3.9% |
| share of top-10 bigrams | 35.6% | 35.4% | −0.7% |
| word-boundary association, bits | 0.164 | 0.162 | −1.2% |
| within-word association, bits | 1.67 | 1.66 | −0.6% |
| adjacent-symbol association (h2), bits | 2.32 | 2.33 | +0.2% |

Mean error 1.2%, maximum 3.9%. **But that alone proves nothing — see “What this proves
and what it does not” below.**

None of the tested “natural” explanations gives such a profile: neither a cipher, nor a
neural network, nor n-grams. Five real 14th–15th-century corpora (Italian, Venetian,
Occitan, Latin, EMLAP) give within-word association 0.52–0.80 and top-10 14–19%
against 1.67 and 36% for the manuscript — the gap is the same for all, so “a bad corpus”
is excluded as an explanation (table in [RESULTS.md](RESULTS.md), section 4).

## Where it stands now (2026-12-04)

The manuscript can be described at the level of parts, not meaning:

- words decompose into **cores** (a consonant plus an optional vowel: `ch`, `k`,
  `d`, `dy`, `t`…), **non-cores** (vowels and final forms: `o`, `y`, `e`, `a`,
  `ol`, `iin`, `ar`…) and **initial markers** (`qo`, `q` — 99.4% word-initial);
  a core can stand anywhere in the word and may be absent;
- a constructor of *prefix + optional core + suffix* with ~24% missing cores,
  3% rare extensions (`EXT`) and 5% prefix drift (`BOUND`) reproduces the herbal section
  within 4.3% on all eight measures (herbal volume: 3,324 / 69.1 / 4.88 /
  2.41 / 8.32 / 35.57 / 1.59 / 0.119 vs herbal 3,324 / 68.7 / 4.77 / 2.40 / 7.98 /
  35.66 / 1.60 / 0.118; types coincide);

What encrypting the Latin *Tractatus de herbis* (a 15th-century herbal, ~85k
words, 442 articles; §2) gives, next to the manuscript's herbal section (record:
`results/mechanisms/word_cipher.md`):

| variant | types | hapax | length | h2 | continuations | top-10 | within | boundary |
|---|---|---|---|---|---|---|---|---|
| herbal (target) | 3,324 | 68.7 | 4.77 | 2.40 | 7.98 | 35.66 | 1.60 | 0.118 |
| word cipher | 5,838 | 55.2 | 5.83 | 2.60 | 9.53 | 31.3 | 1.44 | 0.006 |
| + 10% chain | 7,269 | 61.3 | 6.22 | 2.59 | 8.99 | 31.7 | 1.38 | 0.139 |
| constructor with null cores (decodes 97%) | 3,324 | 69.1 | 4.88 | 2.41 | 8.32 | 35.57 | 1.59 | 0.119 |
| manuscript (canon) | 7,045 | 68.0 | 4.98 | 2.32 | 8.23 | 35.6 | 1.67 | 0.164 |

How to reproduce the table:

```bash
./run -m scripts.experiments.cribs.word_cipher          # word cipher row
./run -m scripts.experiments.cribs.word_cipher chain    # + 10% chain row
./run -m scripts.mechanisms.generators.constructor_null # constructor with null cores
./run -m scripts.analysis.numbers.herbal_target          # herbal row (manuscript row = canon.EVA)
./run -m scripts.mechanisms.nullable_cypher.constructor  # the same apparatus as a decoder
```

The constructor is a cipher apparatus rather than a text generator: its output
parses back into *prefix + core + ending* with the same tables (96.8% of words).
Each run rewrites its record under `results/mechanisms/` (`word_cipher.md`,
`word_cipher_chain.md`, `constructor_null.md`); the target rows come from
`results/numbers/herbal_target.md` (herbal = paragraphs only, no headings or
labels; manuscript = `canon.EVA`). Targets are rebased to the current normalisation: herbal = 3,324 / 68.7 /
4.77 / 2.40 / 7.98 / 35.66 / 1.60 / 0.118 (paragraphs only); the older 3,866
is kept in the article only as the target the model was tuned on.


- **null cores** are the source of entropy and hapaxes: insertions raise both
  types and single-occurrence words.

What statistics do **not** settle: the vocabulary (which units are real
prefixes/suffixes, which are null markers) and the encryption mechanism
(several mechanisms give close numbers). Jar labels are deliberately mutated
(null cores plus 0–2 edge changes), so a crib cannot be selected
mathematically: the shift-and-strip rule gives 31% (78 of 250) as an upper
bound.

The next step is manual: annotate the real parts of ordinary-text words and
test them on held-out pages. Details — [article.md](docs/article.md) §9–12,
`results/structure/grammar_table.md`, `results/mechanisms/constructor_null.md`.

---

---

## The device

1. **List** — 7 thousand names (substances, plants, operations), each written once;
   frequent ones return to the queue.
2. **Wheel** — splits a name into syllables: onset + root + vowel + tail; the tail
   depends on the vowel (after `-e` come `-dy/-edy/-ey`, after `-o` — `-l/-n/-r`).
3. **12×12 table** — sets which word may start the next one so that the letter at the
   junction (`last letter` → `first letter`) is right.

This is exactly the device an alchemist would have kept: a list of substances, an
alphabetical index of syllables for writing, and a table for links.

**Layout.** A line in the manuscript is ended not by the language but by the drawing:
the text is written into a rectangle set by a plant. Within a paragraph, line lengths
are nearly equal (CV 0.230 vs 0.346 if lengths were drawn independently), 66% of lines
are “full” — the next word no longer fits the paragraph width, fill 0.839. The first
line is longer than average (58.6 symbols vs 51.8), the last is shorter (35.1).
`layout.py` replaces “length from a common distribution” with wrapping by paragraph
width: CV 0.205, fill 0.820, 8.52 words per line — against 0.230 / 0.839 / 8.52 for the
manuscript.

**Where it lives.** In `device/` are ready files: `lexicon.tsv` (7109 words with
frequencies), `transitions.tsv` (243 transitions with conditional probabilities),
`lengths.tsv` (line-length distribution) and `wheel.tsv` (45 wheel nodes). They are
built from the corpus by `build_device.py`, and `device.py` generates text only from
these files, never touching the corpus.

The honest status of the artefacts and of the fact that all eight numbers are not an
independent check is in the next section.

---

## Two different machines — do not confuse them

We have built two things, and they solve different problems.

**1. Encoder (`decode.py`).** 21 Latin letters → 84 syllabic codes (each letter has
four homophones). It is honestly reversible: Latin text is encoded into syllabic
tokens, then decoded back — 99.4% of letters, 95% of words when spaces are restored
(`roundtrip.py`). This is a working tool; the volvelle drawing and the tables were made
with it too.

But its output **does not look like the manuscript**: within-word association 0.74
(the manuscript has 1.67), top-10 17.5% (35.6%), boundary 0.019 (0.164) — because 84
codes do not cover even a thousand Latin syllables, and words glue together.

**1a. Rotor cipher (`results/mechanisms/CIPHER.md`).** 21 letters → 4 syllabic
homophones, shifted by the last two symbols of the previous word, reset at line start.
It is built from a foreign text and reproduces five numbers: h2 2.33–2.35 on three
different corpora, boundary 0.156–0.186, a break at the line boundary, density and
hapax. It does not reproduce within-word association (1.4 vs 1.67) or the line profile.
The manuscript does not read with this key (3.8% of words).

**2. Device (`device/`, `device.py`).** This is NOT an encoder. It is a statistical
model: a list of words with frequencies, a transition table “last letter → first letter
of the next word” and a queue rule by which a word is consumed and returned. It encodes
and decodes nothing — it **generates text with the required numbers**. Its input is the
manuscript itself: the dictionary and the table are extracted from it, so the table in
the “Device” section describes not a cipher but a statistical portrait.

In short: **we have an encoder, but it is not the Voynich cipher; we have a description
of the statistics, but it is not an explanation.**

## What this proves and what it does not

**Fitting.** The machine has four knobs: `C` (closed-class size), `r` (probability of a
word returning to the queue), `eps` (share of choices bypassing the table), `share`
(share of closed words). By search, all eight numbers are brought to the manuscript with
a mean error of 1.2–1.6% ([results/device/rot_layer.md](results/device/rot_layer.md), [results/device/tune.md](results/device/tune.md)). The point
where this happens is not distinguished by anything — it is simply a spot in the
four-dimensional grid where the metrics matched. The earlier claim that “the manuscript
lies outside the curve” was a consequence of turning only `eps` while `C` and `share`
were frozen.

**Source.** If the same machine is built not from the manuscript but from a real text —
Cucina, Martino, Pliny — it produces ordinary prose:

| source | within-word | h2 | continuations | top-10 | mean error |
|---|---|---|---|---|---|
| manuscript (fitted device) | 1.65 | 2.33 | 8.1 | 35.2% | **0.016** |
| Cucina | 0.84 | 3.45 | 16.1 | 14.8% | 0.365 |
| Martino | 1.08 | 3.20 | 15.1 | 16.6% | 0.414 |
| Pliny | 0.85 | 3.37 | 15.6 | 17.7% | 0.443 |

No parameter tuning changes this: the manuscript's numbers are obtained only when its
own dictionary and its own table are already built into the machine.

**Held-out pages.** A machine trained on 165 of 207 pages covers 86% of tokens on the
remaining 42 with its dictionary, but of 837 unseen types it predicts **not a single
one** ([results/device/holdout.md](results/device/holdout.md)). This is a property of
the construction: the generator takes words only from the list and physically cannot
produce a new one, and the wheel does not participate in the final machine.

**Acceptance criterion.** The manuscript's average numbers are not a criterion: within
the manuscript itself the spread is wider than the errors of many mechanisms. Acceptance
goes by the **core corridor** — the spread between sections, hands and languages,
without four extreme groups (biology, cosmology, hands 4 and 5). A mechanism is accepted
only if it is inside the corridor on all seven “relational” measures — both in the
fitted form, in a blind test, and when assembled from foreign texts. Formally —
[docs/PROTOCOL.md](docs/PROTOCOL.md), step 2a; the corridor is `CORE_BAND` in
`scripts/lib/core/canon.py`, the check is
[results/numbers/acceptance.md](results/numbers/acceptance.md).

```
./run -m scripts.analysis.numbers.subset_matrix core     # corridor
./run -m scripts.analysis.numbers.subset_matrix score X  # check text X
```

**Conclusion.** Eight matched numbers are a redescription, not a generation. They say
“such a machine can describe the manuscript”, and they do not say “the manuscript was
made by such a machine”. Only a prediction of something absent from the manuscript (a
new word, a new page) could distinguish the two — and the device does not pass such a
check.

---

## Why a “catalogue” rather than a “language” or a “cipher”

- **Word order is nearly uninformative.** The mutual information of adjacent words is 1%
  of their entropy; in Latin it is 10–30%. Removing the first and last word of a line
  changes nothing.
- **Line style is stronger than content.** The beginning of a line predicts the end
  weaker than noise (0.006 bits vs 0.247 for Latin).
- **Within one recipe words repeat more than chance, but across the whole corpus
  less.** That is the signature of a catalogue: each recipe talks about two or three
  substances (and repeats them), while different recipes introduce new names.
- **Vocabulary is tied to the section** (U(section|word start) = 0.29), and this tie is
  reproduced only if each section has its own list (a common list gives 0.10).

---

## What has been tested and rejected

| hypothesis | what was done | verdict |
|---|---|---|
| cipher (homophones, disc) | encoding Latin through a homophone disc, 4–12 variants per letter | association right, vocabulary collapses (1–5 thousand types instead of 7) |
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
./run -m scripts.analysis.text.paragraphs            # statistics within a recipe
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
MECHANISM.md            description of the mechanisms and their history
docs/PROTOCOL.md        how to test a new hypothesis (mandatory order of steps)
scripts/README.md       map of scripts by folder
scripts/lib/            shared modules: metrics, corpus, cipher, decoder, device
scripts/analysis/       measurements and checks
  numbers/ device/ blind/ text/
scripts/mechanisms/     generators and ciphers
  wheels/ paths/ disks/ ciphers/ generators/
scripts/corpora/        corpus building
scripts/experiments/    one-off runs
  attacks/ cracking/ cribs/ schemes/ probes/
data/                   corpora
device/                 the device itself: list, transition table, wheel, line lengths
results/                summary numbers and tables
voynich_words.xlsx      word and affix table
pater_encoded.txt       “Our Father” encoded through the homophone disc
voynich_generated_sample.txt  sample of generated text
```

All scripts run from the repository root, for example:

```
./run -m scripts.analysis.numbers.baseline     # eight numbers across all corpora
./run -m scripts.analysis.numbers.glyph_rebase         # the same on glyphs
./run -m scripts.corpora.build_device          # build device/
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

**The mechanism and how it differs from earlier approaches:** MECHANISM.md.

## License

Code (`scripts/`, `tests/`, `run`, `bootstrap.sh`) — MIT, see [LICENSE](LICENSE).
Text, data and figures (`docs/`, `results/`, `data/` except `data/third_party/`) —
CC BY 4.0, see [LICENSE-CONTENT](LICENSE-CONTENT). Materials in `data/third_party/`
are distributed under their own licenses and are not part of the repository.
