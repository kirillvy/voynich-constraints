# --- path bootstrap: скрипты переехали в scripts/, общие модули в scripts/lib ---
import os as _os, sys as _sys

def _scripts_root():
    _d = _os.path.dirname(_os.path.abspath(__file__))
    while _d != _os.path.dirname(_d) and not _os.path.isdir(_os.path.join(_d, "lib")):
        _d = _os.path.dirname(_d)
    return _d
_SCRIPTS = _scripts_root()
for _sub in ("lib", "mechanisms", "experiments", "corpora"):
    _sys.path.insert(0, _os.path.join(_SCRIPTS, _sub))
    for _d in ("wheels", "paths", "disks", "ciphers", "generators"):
        _p = _os.path.join(_SCRIPTS, _sub, _d)
        if _os.path.isdir(_p):
            _sys.path.insert(0, _p)
def _repo(name):
    import os as _o
    for _base, _dirs, _files in _o.walk(_SCRIPTS):
        if name in _files:
            return _o.path.join(_base, name)
    return name
_sys.path.insert(0, _os.path.join(_SCRIPTS, "lib"))
"""Лемматизация EMLAP: частоты лемм по POS и словарь содержательных слов.

    PYTHONPATH=../.pylibs /opt/homebrew/bin/python3.12 emlap_lemmas.py ../corpora/EMLAP_ETL
Пишет results/raw/emlap_lemmas.tsv (лемма, POS, частота) и печатает сводку.
"""
import sys, os
import pandas as pd

src = sys.argv[1] if len(sys.argv) > 1 else "../corpora/EMLAP_ETL"
path = os.path.join(src, "data/emlap_corpus_public/emlap_tokens_df.parquet")
df = pd.read_parquet(path, columns=["lemma", "pos", "blocktype"])
df = df[df["lemma"].notna() & (df["lemma"].str.strip() != "")]

cnt = df.groupby(["lemma", "pos"]).size().reset_index(name="n").sort_values("n", ascending=False)
os.makedirs("results", exist_ok=True)
cnt.to_csv("results/raw/emlap_lemmas.tsv", sep="\t", index=False)

tot = len(df)
print("токенов", tot, "лемм", cnt["lemma"].nunique())
print("\nPOS:")
for pos, n in df["pos"].value_counts().head(8).items():
    print("  %-6s %8d  %5.1f%%" % (pos, n, 100 * n / tot))
print("\nтоп-15 существительных:")
nouns = cnt[cnt["pos"] == "NOUN"].head(15)
for _, r in nouns.iterrows():
    print("  %-14s %6d" % (r["lemma"], r["n"]))
print("\nтоп-10 глаголов:")
for _, r in cnt[cnt["pos"] == "VERB"].head(10).iterrows():
    print("  %-14s %6d" % (r["lemma"], r["n"]))
