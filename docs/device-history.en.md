# The first device: list + wheel + table

*Russian version: [device-history.md](device-history.md).*

The first attempt was a statistical device. It showed that the eight numbers can be
described mechanically, but it could only generate text, not read it back: its list and
table had to be taken from the manuscript, and from a foreign text it produced ordinary
prose. It is kept as the project's history — the step that formulated the statistics,
not the current frontier.

![The first device: list → wheel → table → queue](../figures/device.en.png)

*The first device: list → wheel → table → queue.*

1. **List** — 7 thousand names (substances, plants, operations), each written once;
   frequent ones return to the queue.
2. **Wheel** — splits a name into syllables: onset + root + vowel + tail; the tail
   depends on the vowel (after `-e` come `-dy/-edy/-ey`, after `-o` — `-l/-n/-r`).
3. **12×12 table** — sets which word may start the next one so that the letter at the
   junction (`last letter` → `first letter`) is right.

It looks like a plausible 15th-century apparatus: a list of substances, an alphabetical
index of syllables for writing, and a table for links. But it is history: it generates,
and does not parse back.

![The wheel and the junction table](../figures/tool.png)

*Left: the “letter → four syllables” volvelle (the historical encoder). Right: the
device's junction table — P(next word's first glyph | last glyph), and on the right the
share of words ending with that glyph.*

## Layout

A line in the manuscript is ended not by the language but by the drawing: the text is
written into a rectangle set by a plant. Within a paragraph, line lengths are nearly
equal (CV 0.230 vs 0.346 if lengths were drawn independently), 66% of lines are “full” —
the next word no longer fits the paragraph width, fill 0.839. The first line is longer
than average (58.6 symbols vs 51.8), the last is shorter (35.1). `layout.py` replaces
“length from a common distribution” with wrapping by paragraph width: CV 0.205,
fill 0.820, 8.52 words per line — against 0.230 / 0.839 / 8.52 for the manuscript.

## Where it lives

In `device/` are ready files: `lexicon.tsv` (7109 words with frequencies),
`transitions.tsv` (243 transitions with conditional probabilities), `lengths.tsv`
(line-length distribution) and `wheel.tsv` (45 wheel nodes). They are built from the
corpus by `build_device.py`, and `device.py` generates text only from these files, never
touching the corpus.

## What it gave and what it did not

The device fitted the eight numbers with an error of 1.2–1.6%
([results/device/rot_layer.md](../results/device/rot_layer.md),
[results/device/tune.md](../results/device/tune.md)), but on held-out pages it predicted
not a single new type (0 of 837, [results/device/holdout.md](../results/device/holdout.md)),
and from a foreign text it produced ordinary prose (mean error 37–44%). It is therefore
a statistical portrait, not a reading mechanism.

The current frontier is the constructor with null cores: [README](../README.md),
[docs/article.en.md](article.en.md) §9.
