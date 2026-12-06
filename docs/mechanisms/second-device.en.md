# The second device: two wheels and how it differs from earlier approaches

## 0. What is borrowed here

The class of device was not invented by us:
- Rugg (2004, Cryptologia 28:31–46) — a three-column syllable table (prefix, root, suffix) plus a modified Cardano grille; these are the "two objects".
- Aylward & Rugg — a study of the statistics that come out of grille tables.
- Fanti (2018) — reading the manuscript's two circular diagrams as volvelles: a counting one and a substitution one.
- Esenov (Zenodo, 2026) — a four-disc combinatorial volvelle.
- Quevedo Vinuesa (viXra, 2026) — "words" as volvelle coordinates.

Ours: the carrier element (the first sign of a word copies a sign from the table according to the last sign of the previous word) and the quantitative test of the eight numbers on a foreign corpus. Everything else is a reinvention of what has already been described.

**Not to be confused with the letter homophone disc.** In the "What has been tested and rejected" table there is a separate row `cipher (letter homophones, disc)`: there the code is per letter, 4–12 variants per letter. Here the code is per syllable: 14 syllable codes × 3 homophones plus the carrier. These are different devices, and their numbers are different.

## 1. What exactly is built

The device has three parts.

1. **Counting wheel.** Sets the number of syllables in a word. In the working version it is taken from the word itself (how many syllables it has), plus with probability 0.15 one more syllable is added. This sets the word length — 4.88 signs vs 4.98 in the manuscript.
2. **Substitution wheel.** Maps a syllable to a code. There are 14 codes, each with 3 homophones (42 variants); the homophone is chosen by the word's position. The code is two signs.
3. **Carrier.** With probability 0.27 the first sign of a word does not belong to the word but copies a sign from the table according to the last sign of the previous word. It is this that creates the link between words.

The device key: a 14-row "syllable → code" table plus the carrier rule. Nothing from the manuscript's vocabulary is built into the device.

The result on a foreign text (Cucina, 27 thousand words) is in `../results/mechanisms/generators/devices/twowheel.md`. The numbers in that record are on the old ruler (continuations 12.78 vs the current canon 8.23), so the average error of 3.7% does not reproduce on the current ruler; on the current ruler the error is 9–11% (Cucina 10.5, medit 9.4, Martino 9.2), and almost all of it is in the number of types: their count is inherited from the source vocabulary.

## 2. How it differs from the three earlier lines

**Line 1 — cipher (`encode_old.py`, `decode.py`).** 21 letters → 84 syllables, reversible in both directions (99.4% of letters round-trip). But its output does not look like the manuscript: length 12.4 vs 4.98, within-word association 0.5–0.9 vs 1.67, boundary 0. The cipher exploits the form of the notation but not its statistics.

**Line 2 — the `data/device/` device (word list + transition table + queue).** Reproduces the eight numbers almost perfectly, but only if the list and table are taken from the manuscript itself; from any foreign text the same machine gives ordinary prose (average error 37–44%, up to 96% on individual measures). This is a redescription of the manuscript, not a generative model.

**Line 3 — imitators.** A word as a composition of codes. The first variant (84 two-sign codes) hit the types but gave length 3.5 and within 0.57. A wheel with a vowel marker hit length and within but gave boundary 0.006. The carrier letter gave boundary 1.5 and killed within. The current variant is the first in which no number falls out.

**The essence of the difference:** earlier lines either described the manuscript with its own details or built a cipher with no regard for statistics. Here, for the first time, a foreign text run through a small device gives the same statistics as the manuscript — and this is testable on any corpus.

## 3. What this changes in the problem statement

The question used to be "language or cipher". Now it is different: **the manuscript behaves like the output of a device with a small inventory of signs, which has a counter and a substitution.** Such a device:

- explains the vocabulary density (combinations of codes, not a vocabulary);
- explains the within-word association (the syllable as the unit of the code);
- explains the weak but non-zero boundary (the carrier);
- explains the absence of syntax (the counter knows no grammar);
- and at the same time requires neither a language nor a hoax.

## 3a. The carrier test on the manuscript is NEGATIVE

Model prediction: if 27% of words begin with a noise carrier, then the first link of a word is weaker than the internal ones, and removing the first sign raises the within-word association. Measured (32,607 words): within-word MI as is 1.700; without the first sign 1.582 (it fell); MI of the first link 1.651 vs 1.582 for the internal ones.

The first link is STRONGER than the internal ones, i.e. the first sign is the most predictable, not noise. The carrier is our invention; it is not in the manuscript (`../../results/structure/lexicon/carrier_test.md`).

## 4. What this does not prove

- **Key size.** 14 signs × 3 homophones = 42 codes. The manuscript has 1,604 different syllables. If the device is of this class, there should be at least ~40 two-sign codes. Our model is smaller than the real one and works as an imitator, not as a recovered key.
- **Types depend on the source.** On medit the output gives 9,209 types instead of 7,045 — so the number of types is set by the input vocabulary, not by the mechanism.
- **Two parameters were fitted** (14 signs, 0.27 carrier). The plateau around them is wide (homo 3–5, carrier 0.15–0.30, error 10–15%), but there is fitting.

## 5. What follows for decipherment

1. If the device is right in its class, then **the key is small** — a table of a few dozen rows, not a 7,000-word vocabulary. This makes a crib realistic: a few recognized labels are enough to fill in the table.
2. **The carrier is the main enemy of decipherment.** 27% of words begin with a noise sign. Any dictionary search that does not discard the first sign will choke.
3. **An evaluation function has appeared.** The eight numbers are now reproduced by a generative model with an error of 9–11%, so any decoding variant can be checked: does it give manuscript statistics. This is an external criterion that did not exist before.
