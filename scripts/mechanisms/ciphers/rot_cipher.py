"""Ротационный шифр: код слова зависит от предыдущего слова (идея пользователя).

Проверяем, может ли ротация объяснить три вещи одновременно:
  (1) отсутствие эха имён в тексте (у рукописи 1.8%),
  (2) связь на стыке слов (см. canon.EVA["boundary"]),
  (3) связь внутри слова (1.67).
"""
import importlib.util, re
import corpus  # пути к данным
from repo import find_file as _repo  # пути к файлам scripts/
import tables as T  # эталон и таблицы
from regexes import DE_HEADING, LETTER_RUN  # именованные регулярки# именованные регулярки


def imp(name, path):
    spec = importlib.util.spec_from_file_location(name, _repo(path))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


D = imp("D", "decode.py")
C = imp("C", "metrics.py")
H = D.build_table(2)          # буква -> 4 кода


CODES = sorted({c for lst in H.values() for c in lst})
IDX = {c: i for i, c in enumerate(CODES)}


def encode(seq, mode="plain", seed=0, lastv=0):
    """seq — список слов; возвращает список закодированных слов и новое состояние."""
    out = []
    for w in seq:
        k0 = seed % 4
        codes, first = [], True
        for ch in w:
            v = H.get(ch)
            if not v:
                continue
            if mode == "rotor":
                codes.append(v[k0])
                seed = (seed + 1) % 4
                continue
            if first and mode == "chain":
                k = lastv % 4
            elif first and mode == "chain2":
                k = lastv % len(v)
            else:
                k = seed % 4
            codes.append(v[k])
            first = False
            seed = (seed + 1) % 4
        if not codes:
            continue
        out.append("".join(codes))
        lastv = IDX.get(codes[-1][-2:], IDX.get(codes[-1][-1:], 0)) if mode == "chain2" else seed
        if mode == "rotor":
            seed = (seed + ord(w[-1])) % 4
        elif mode == "len":
            seed = (seed + len(w)) % 4
        elif mode == "prev":
            seed = (seed + sum(ord(c) for c in w)) % 4
        elif mode == "last":
            seed = (seed + ord(w[-1])) % 4
        elif mode == "last2":
            seed = (seed + sum(ord(c) for c in w[-2:])) % 4
        elif mode == "chain":
            seed = (seed + ord(w[-1]) + len(w)) % 4
    return out, seed, lastv


def load_entries(path=corpus.path(corpus.TRACTATUS)):
    raw = open(path, encoding="utf-8").read()
    parts = DE_HEADING.split(raw)
    out = []
    for p in parts[1:]:
        toks = LETTER_RUN.findall(p)
        if len(toks) >= 5:
            out.append((toks[:2], toks[2:]))
    return out


def main():
    entries = load_entries()
    flat = [w for n, b in entries for w in n + b]
    print("статей %d, слов %d" % (len(entries), len(flat)))
    for mode in ("plain", "last", "chain2", "rotor"):
        enc_flat, _, _ = encode(flat, mode)
        n_first = n_seq = tot = 0
        for name, body in entries:
            enc, _, _ = encode(name + body, mode)
            en, eb = enc[:len(name)], enc[len(name):]
            if not en or not eb:
                continue
            tot += 1
            if en[0] in eb:
                n_first += 1
            if " ".join(en) in " ".join(eb):
                n_seq += 1
        m = C.metrics(enc_flat)
        print("%-6s эхо: первый токен %4.1f%%, вся цепочка %4.1f%%  | внутри %.2f h2 %.2f прод %5.1f топ %.1f стык %.3f" % (
            mode, 100 * n_first / max(tot, 1), 100 * n_seq / max(tot, 1),
            m["within"], m["h2"], m["succ"], m["top10"], m["boundary"]))
    print("рукопись: " + T.ref_line())


if __name__ == "__main__":
    main()
