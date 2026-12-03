"""Лемматизация EMLAP: частоты лемм по POS и словарь содержательных слов.

    PYTHONPATH=../.pylibs /opt/homebrew/bin/python3.12 emlap_lemmas.py ../corpora/EMLAP_ETL
Пишет results/raw/emlap_lemmas.tsv (лемма, POS, частота) и печатает сводку.
"""
import os
import sys

import pandas as pd

from scripts.lib.out import report as rep  # вывод
from scripts.lib.out import results as R  # куда писать

src = sys.argv[1] if len(sys.argv) > 1 else "../corpora/EMLAP_ETL"
path = os.path.join(src, "data/emlap_corpus_public/emlap_tokens_df.parquet")
df = pd.read_parquet(path, columns=["lemma", "pos", "blocktype"])
df = df[df["lemma"].notna() & (df["lemma"].str.strip() != "")]

cnt = df.groupby(["lemma", "pos"]).size().reset_index(name="n").sort_values("n", ascending=False)
os.makedirs("results", exist_ok=True)
cnt.to_csv(R.raw_path(R.RAW_EMLAP_LEMMAS), sep="\t", index=False)

tot = len(df)
print("токенов", tot, "лемм", cnt["lemma"].nunique())
rep.note("\nPOS:")
for pos, n in df["pos"].value_counts().head(8).items():
    print("  %-6s %8d  %5.1f%%" % (pos, n, 100 * n / tot))
rep.note("\nтоп-15 существительных:")
nouns = cnt[cnt["pos"] == "NOUN"].head(15)
for _, r in nouns.iterrows():
    print("  %-14s %6d" % (r["lemma"], r["n"]))
rep.note("\nтоп-10 глаголов:")
for _, r in cnt[cnt["pos"] == "VERB"].head(10).iterrows():
    print("  %-14s %6d" % (r["lemma"], r["n"]))
