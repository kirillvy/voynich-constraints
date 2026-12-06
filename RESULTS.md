# Voynich: what is established

*Russian version: [RESULTS.ru.md](RESULTS.ru.md).*

State as of 2026-12-03. All numbers are computed with a single ruler —
`scripts/lib/core/metrics.py` via `scripts/lib/out/corpus.py`; the canon is in
`docs/INDEX.md`. The previous version of the report (different structure, outdated
sections) is in `results/archive/RESULTS_v1_2026-12-02.md` and is not a source of
numbers.

## 1. Question and method

Can the Voynich Manuscript (Beinecke MS 408, 227 pages, 15th century) be an ordinary
text in an unknown language, a cipher, or an imitation? The answer is sought not by
decipherment but by comparing statistics.

Method: eight numbers are computed identically for the manuscript and for any text;
the manuscript is compared with twelve real corpora and with devices that try to
reproduce these numbers. The order of checking is in `docs/PROTOCOL.md`.

## 2. Canon: three baselines we look at

**The full manuscript** — 34,960 tokens, 7,045 types (`baseline.py`):

| measure | value |
|---|---|
| types | 7,045 |
| hapax | 68.0% |
| length | 4.98 |
| h2 | 2.32 |
| continuations (2^H) | 8.23 |
| top-10 | 35.6% |
| within a word | 1.67 |
| boundary | 0.164 |

**How to reproduce the table.**

```bash
./run -m scripts.analysis.numbers.baseline  # full manuscript, EVA
```

**The same on glyphs** (`ch/sh/cth/ckh/cfh/cph` = one symbol; `glyph_rebase.py`) —
this is the control ruler, all structural claims are checked on it:

| measure | value |
|---|---|
| length | 4.46 |
| h2 | 2.50 |
| continuations (2^H) | 9.70 |
| top-10 | 34.2% |
| within a word | 1.50 |
| boundary | 0.174 |

**How to reproduce the table.**

```bash
./run -m scripts.analysis.numbers.glyph_rebase  # same measures on glyphs
```

Below in this report numbers are given in EVA (to match earlier records), but the check
is run on glyphs: the conclusion does not change when the ruler is swapped — the gap
with prose remains (within 1.50 vs 0.52–0.91; top-10 34.2% vs 14.4–18.6%).

**Comparison with corpora** — strictly 30,000 tokens; here the manuscript has 6,298
types (`compare.py`, `results/numbers/baseline/compare.md`):

| measure | manuscript | twelve corpora + synthetic control |
|---|---|---|
| types | 6,298 | 1,459–9,995 |
| hapax | 68.0% | 7.7–70.8% |
| length | 4.95 | 3.88–6.01 |
| h2 | 2.34 | 3.33–3.63 |
| continuations | 8.18 | 14.22–16.31 |
| top-10 | 35.1% | 14.4–18.6% |
| within | 1.66 | 0.52–0.80 |
| boundary | 0.156 | 0.021–0.106 |

**How to reproduce the table.**

```bash
./run -m scripts.analysis.numbers.compare  # 30,000-token slice, 12 corpora + synthetic
```

**The corridor inside the manuscript itself** — sections, hands, A/B
(`subset_matrix.py`). The core and full-spread numbers are in `CORE_BAND`/`SPREAD` in
`scripts/lib/core/canon.py`; they are not duplicated here. One cannot compare against
“a single number of the manuscript”: half of the corridor is the difference between its
own parts.

**Sections are different regimes, not scatter.** Paragraph lines of five sections give:
top-10 41–51% against 32–40% for the core, continuations 5.7–7.5 against 8.3–10.3,
boundary 0.07–0.13. At equal volume (windows of 800 tokens, by lines) the differences
remain, and for continuations the spread even narrows (1.84 → 1.41): size does not
explain them. Hence the sections have different inventories and transition tables, and
the common corridor describes the manuscript's average, not its parts. Records:
`results/numbers/acceptance/section_corridor.md`, `results/numbers/acceptance/section_corridor_volume.md`,
`results/structure/sections/section_transitions.md`.

## 3. How the manuscript differs from all corpora

Four facts that ordinary mechanisms do not explain:

1. **Within-word association is 2–3 times higher than any prose.** 1.66 vs 0.52–0.80.
   The word is predictable from the inside, but does not predict its neighbour.
2. **Word-boundary association differs by section.** The corpus figure 0.156–0.183
   is a mixture: at equal volume herbal 0.150, pharmaceutical 0.160, cosmological
   0.205, stars 0.214, biological 0.262 (`results/mechanisms/boundary/sections.md`).
   Prose sits at 0.021–0.106; "weak and flat" describes the herbal section only,
   while stars and biological exceed any prose corpus.
3. **Entropy is lower.** h2 2.34 vs 3.33–3.63: the alphabet behaves as a more closed
   system.
4. **Template-likeness is higher.** Top-10 bigrams 35.1% vs 14.4–18.6%.

Point 2 has been refined: the boundary is reproduced by a single pairwise table
"last letter of a word → first letter of the next" (Δ −0.002 on the manuscript
and 0.003–0.010 on four large foreign corpora, ADR-0019). The number did not
change, but it is a cheap measure, not independent evidence.

The fifth point — **the absence of a numeric layer**: 0.9‰ of tokens, whereas real
recipe books and alchemy have 4.8–52.4‰. The sixth — **captions are not reflected in the
text**: jar labels never occur in their own page's paragraphs (0/42), root-object
labels in 13/192 (6.8%), herbal incipits in 2/126; in a Latin herbal a plant's name
is repeated in its description in 85% of cases (`results/mechanisms/cribs/object_labels.md`).

What is **not** anomalous: vocabulary density. At equal volume the manuscript has 0.210
types per token, Dante 0.214, medit 0.239. Earlier this said “twice as dense” — that
was an error of comparing different volumes.

## 4. What has been tested and rejected

| mechanism | what came out | required numbers |
|---|---|---|
| simple substitution | within 0.27–0.55 | 1.67 |
| homophonic substitution | within 0.74, top-10 17.5% | 1.67 / 35.6% |
| syllabary | boundary 0.000, length 4–8 | 0.164 / 4.98 |
| rotor/shift | length 12.4 vs 4.98, or boundary 0 | — |
| abbreviations and ligatures | ceiling within 0.94 | 1.67 |
| morphemic code | blind test 88% with 32% training | — |
| codebook of 84 codes | reproduces only from the manuscript itself | — |
| annealing on Italian | 37.8% of words in the dictionary vs 100% for the original | — |
| crib from the names of Simon of Genoa | 2.4% matches, all degenerate | — |
| images of Egerton 747 | in the original, text is written over drawings; in Voynich 99% of line breaks go symbol–break–symbol | — |
| captions as an index | the first word of a line does not set the rest (KL 0.03) | — |
| crib from degrees (external lists) | no class passes the profile; there is no closed list of 20–25 names (`crib_degrees.md`) | — |
| caption prefixes as sign names | Jaccard 0.24 within a sign vs 0.24 between (`zodiac_prefix_sets.md`) | — |
| reading order (permutation) | length and within are invariants; best h2 3.31 with < 2.5 required (`reading_order.md`) | — |
| geometry as a key | R² of width from word length 0.04, from frequency 0.005 (`geometry_key.md`) | — |

**How to reproduce the table.**

```bash
./run -m scripts.experiments.schemes.substitution_bounds  # “simple substitution” row
```

Every other row is an archived experiment; the command is listed under its table in the corresponding `results/` file (`results/INDEX.md`).

No mechanism gives simultaneously top-10 near 35% and within-word association 1.67 (on
glyphs — 34.2% and 1.50; the ratio is the same). This pair is the main divide.

## 5. The device

A device “word list + transition table + queue + line widths” was built (`data/device/`,
`scripts/analysis/device/`). It reproduces the eight numbers with an error of about
1.2% — but only if the list and the table are taken from the manuscript itself. Given a
foreign text, the same machine produces ordinary prose: mean error 37–44%, up to 96% on
individual measures (`results/device/tune.md`).

The same holds for the encoder: it exists and is reversible (99.4% of letters, 95% of
words), but its output does not look like the manuscript — within 0.74 vs 1.67, length
12.4 vs 4.98 (on glyphs: 0.74 vs 1.50 and 11.9 vs 4.46).

Conclusion: **we have a precise description, not an explanation.** The device describes
the text that was put in front of it and does not generate it from independent
principles.

## 6. What this means

The manuscript behaves like a compact sign system with a truncated inventory: a small
set of distinguishable units, dense association inside a unit, and almost complete
freedom between units. Such a profile is equally compatible with an alchemical
catalogue, a cipher and an imitation — statistics do not distinguish them.

## 7. What this does not mean

- This is not a decipherment: not a single word has been read.
- This is not proof of a cipher: the cipher is neither refuted nor confirmed.
- This is not proof of authenticity or forgery.
- This is not “the manuscript is nonsense”: a meaningful catalogue gives the same
  numbers.

## 8. What is open

- An external anchor: tying a caption to a drawing with line coordinates.
- Publication: a description of the four facts and the corridor as a testable result.

The full list is in [`docs/adr/`](docs/adr/README.md).

## 9. Reproduction

```bash
./run -m scripts.analysis.numbers.baseline       # eight numbers, full manuscript
./run -m scripts.analysis.numbers.compare        # comparison at 30,000 tokens
./run -m scripts.analysis.numbers.glyph_rebase   # control ruler on glyphs
./run -m scripts.analysis.numbers.subset_matrix  # corridor over parts of the manuscript
./run -m scripts.analysis.numbers.claims         # check of claimed numbers
./run -m scripts.analysis.device.tune_foreign    # device from a foreign text
```

Data: `data/README.md` and `data/SOURCES.md`. Foreign texts are not part of the
repository (nor are they in its history — it has been cleaned).
