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
"""Ротационный шифр: код слова зависит от предыдущего слова (идея пользователя).

Проверяем, может ли ротация объяснить три вещи одновременно:
  (1) отсутствие эха имён в тексте (у рукописи 1.8%),
  (2) связь на стыке слов (0.171),
  (3) связь внутри слова (1.67).
"""
import importlib.util, re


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


def load_entries(path="data/tractatus.txt"):
    raw = open(path, encoding="utf-8").read()
    parts = re.split(r"\bDE\s+", raw)
    out = []
    for p in parts[1:]:
        toks = re.findall(r"[A-Za-z]+", p)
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
    print("рукопись: эхо 1.8%% | внутри 1.67 h2 2.32 прод 12.8 топ 35.6 стык 0.171")


if __name__ == "__main__":
    main()
