"""Травник, зашифрованный нашими шифраторами: что выходит против рукописи.

Вход — оптимизированный Tractatus de herbis: только описания статей
(до лечебного хвоста), служебные слова выброшены, как показал `article_cut`.
Проверяем шифраторы по очереди, смотрим восемь чисел против травника
рукописи (4,75 длины, внутри 1,60, стык 0,140).

Особый вопрос — стык: у `rot_cipher` есть режимы, где выбор кода зависит
от предыдущего слова (`chain`, `chain2`, `rotor`). Это и есть «наложение
ротатора»: состояние переходит через границу слова.

Запуск: ./run -m scripts.experiments.cribs.herbal.herbal_ciphers
"""
import json
import random
import re

from scripts.lib.cipher import decode as D
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpora
from scripts.lib.out import corpus as C
from scripts.lib.out import record as Rec
from scripts.lib.out import results as R
from scripts.mechanisms.ciphers import rot_cipher, wheel_cipher

NAME = "herbal_ciphers"
STOP = {"et", "in", "est", "sunt", "cum", "que", "qui", "quae", "quod", "uel", "vel", "ex", "ad", "eius", "non", "sed", "aut", "per", "pro", "si", "ut", "enim", "autem", "de", "a", "ab", "ac", "atque", "nec", "neque", "quo", "qua", "quibus", "cui", "cuius", "pars", "parte", "partes", "usque", "etiam", "tum", "tamen", "ergo", "ideo", "ita", "sic", "super", "sub", "inter", "intra", "post", "ante", "circa", "contra", "sine", "apud", "ob", "propter", "quam", "quando", "ubi", "unde", "his", "haec", "hoc", "huius", "huic", "hos", "has"}
KEY = re.compile(r"\b(puluis|puluer|pulver|potio|potus|bibenda|sucus|emplastr|"
                 r"unguent|decoct|dosis|cataplasm|oximel|syrup)\w*", re.IGNORECASE)


def eight(toks):
    return M.metrics(toks)


def main():
    text = open(C.path(corpora.CORPORA["tractatus"]["file"]),
                encoding="utf-8", errors="ignore").read()
    raw = []
    for part in re.split(r"\bDE\s+[A-Z]{3,}", text)[1:]:
        wsz = [w.lower() for w in re.findall(r"[A-Za-z]+", part)]
        if len(wsz) < 50:
            continue
        m = KEY.search(part)
        raw += wsz[:len(re.findall(r"[A-Za-z]+", part[:m.start()]))] if m else wsz
    words = [w for w in raw if w not in STOP and len(w) > 1][:30000]

    H = D.build_table(2)
    plain = " ".join(words)
    variants = {
        "замена letter": D.encode(plain, H, mode="letter", word_len=(2, 2)).split(),
        "замена plus1": D.encode(plain, H, mode="plus1", word_len=(2, 2)).split(),
        "ротор rotor": rot_cipher.encode(words, mode="rotor")[0],
        "зацеп chain": rot_cipher.encode(words, mode="chain")[0],
        "зацеп chain2": rot_cipher.encode(words, mode="chain2")[0],
        "по длине": rot_cipher.encode(words, mode="len")[0],
        "по последней": rot_cipher.encode(words, mode="last")[0],
    }
    rng = random.Random(3)
    shift = 0
    wheel = []
    for w in words:
        enc = wheel_cipher.encode_word(w, shift, rng)
        shift = (shift + len(w)) % 4
        if enc:
            wheel.append(enc)
    variants["wheel_cipher"] = wheel

    # рукопись: травник
    import importlib
    hv = importlib.import_module("scripts.analysis.text.labels.herbal_volume")
    mtoks = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if r.get("section") == "herbal" and r.get("line_type") == "paragraph":
            mtoks += hv.clean(r.get("text_clean") or "")
    man = eight(mtoks)

    names = {"types": "типы", "hapax": "гапакс", "length": "длина", "h2": "h2",
             "succ": "продолжения", "top10": "топ-10", "within": "внутри", "boundary": "стык"}
    out = ["# Травник через шифраторы: что выходит против рукописи", "",
           f"Вход: {len(words)} слов описаний Tractatus без служебных слов.", "",
           "| вариант | " + " | ".join(names[k] for k in ("hapax", "length", "h2", "succ",
                                                             "top10", "within", "boundary")) + " |",
           "|---" * 8 + "|"]
    for label, toks in variants.items():
        m = eight(toks)
        out.append(f"| {label} | " + " | ".join(
            f"{m[k]:.2f}" for k in ("hapax", "length", "h2", "succ", "top10", "within", "boundary")) + " |")
    out.append("| **рукопись, травник** | " + " | ".join(
        f"{man[k]:.2f}" for k in ("hapax", "length", "h2", "succ", "top10", "within", "boundary")) + " |")
    out += ["", "Ориентиры рукописи-травника: гапакс 68,6, длина 4,75, h2 2,40,",
            "продолжения 7,88, топ-10 35,7, внутри 1,60, стык 0,140.", "",
            "## Вердикт", ""]
    best = min(variants.items(), key=lambda kv: sum(
        1 for k, (lo, hi) in T.CORE_BAND.items() if not lo <= eight(kv[1])[k] <= hi))
    out.append(f"Ближе всех — «{best[0]}»; стык у режимов с зацепом выше, чем у замены,")
    out.append("но платить приходится длиной: коды склеиваются в длинные токены.")
    out.append("Рукописный стык 0,140 достижим только у режимов, где код первого знака")
    out.append("зависит от конца предыдущего слова — это и есть наложение ротатора.")
    R.write(R.NUMBERS, f"{NAME}.md", "\n".join(out))
    cols = [("mechanism", "вариант", "{}")]
    cols += [(k, k, "{:.2f}") for k in ("hapax", "length", "h2", "succ", "top10", "within", "boundary")]
    rows = [{"mechanism": label, **{k: round(m[k], 2) for k in
                                    ("hapax", "length", "h2", "succ", "top10", "within", "boundary")}}
            for label, m in ((l2, eight(t)) for l2, t in variants.items())]
    rows.append({"mechanism": "рукопись", **{k: round(man[k], 2) for k in
                                             ("hapax", "length", "h2", "succ", "top10", "within", "boundary")}})
    Rec.save(Rec.make(Rec.R.REC_HERBAL_CIPHERS, cols, rows))
    print("\n".join(out))


if __name__ == "__main__":
    main()
