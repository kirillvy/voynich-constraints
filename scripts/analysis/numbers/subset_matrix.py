#!/usr/bin/env python3
"""Матрица восьми чисел по подмножествам рукописи: раздел, рука, язык Курье.

Зачем: у «рукописи в целом» есть одно значение каждой мерки, но она состоит из
частей, которые друг от друга отличаются. Матрица задаёт коридор нормы внутри
самой рукописи: если кандидат (механизм, шифр, чужой текст) выходит за этот
коридор — его отличие значимо; если нет — это обычный разброс между тетрадями.

Запуск:
    python3 scripts/analysis/subset_matrix.py              # таблица + запись results/
    python3 scripts/analysis/subset_matrix.py score <файл> # сравнить текст с матрицей
"""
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
_sys.path.insert(0, _os.path.join(_SCRIPTS, "lib"))

import json, os, re
import sys
import statistics as st
import metrics as C
import corpus
import syllables as S

MAP = [("cth", "C"), ("ckh", "K"), ("cfh", "F"), ("cph", "P"), ("ch", "H"), ("sh", "S")]
METRICS = ["types", "hapax", "length", "h2", "succ", "top10", "within", "boundary"]
HEAD = {"types": "типы", "hapax": "гапакс", "length": "длина", "h2": "h2",
        "succ": "продолж", "top10": "топ-10", "within": "внутри", "boundary": "стык"}
FMT = {"types": "%.0f", "hapax": "%.1f", "length": "%.2f", "h2": "%.2f", "succ": "%.2f",
       "top10": "%.1f", "within": "%.2f", "boundary": "%.3f"}
MIN_TOK = 300


def to_glyphs(w):
    for a, b in MAP:
        w = w.replace(a, b)
    return w


def load_lines():
    out = []
    with open(corpus.path("eva_lines.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            if d.get("line_type") != "paragraph":
                continue
            raw = re.sub(r"<[^>]*>", " ", d.get("text_clean") or "")
            toks = [w.strip().lower() for w in re.split(r"[.,;?]", raw)]
            toks = [to_glyphs(w) for w in toks if w and re.fullmatch(r"[a-z]+", w)]
            if not toks:
                continue
            out.append({"section": d.get("section") or "?", "hand": str(d.get("hand") or "?"),
                        "currier": d.get("currier_language") or "?", "toks": toks})
    return out


def groups(lines, key):
    g = {}
    for L in lines:
        g.setdefault(L[key], []).append(L)
    return {k: [w for L in v for w in L["toks"]] for k, v in g.items()}


def compute(toks):
    if len(toks) < MIN_TOK:
        return None
    m = C.metrics(toks)
    m["tokens"] = len(toks)
    return m


def matrix():
    lines = load_lines()
    allt = [w for L in lines for w in L["toks"]]
    rows = []  # (группа, ключ, метрики)
    rows.append(("вся рукопись", "all", compute(allt)))
    for key, title in (("section", "раздел"), ("hand", "рука"), ("currier", "язык")):
        for k, toks in sorted(groups(lines, key).items()):
            m = compute(toks)
            if m:
                rows.append((title, k, m))
    return rows


def envelope(rows):
    env = {}
    for k in METRICS:
        vals = [m[k] for _, _, m in rows[1:] if m]
        lo, hi = min(vals), max(vals)
        mean = st.mean(vals)
        cv = 100 * st.pstdev(vals) / mean if mean else 0.0
        env[k] = dict(lo=lo, hi=hi, mean=mean, sd=st.pstdev(vals), cv=cv,
                      ratio=hi / lo if lo else float("inf"))
    return env


def fmt_row(name, m):
    if not m:
        return "| %s | | | | | | | | | |" % name
    return "| %s | %d | " % (name, m["tokens"]) + " | ".join(FMT[k] % m[k] for k in METRICS) + " |"


def write_md(rows, env):
    head = ("| подмножество | токен | " + " | ".join(HEAD[k] for k in METRICS) + " |\n"
            "|---|---|" + "---|" * len(METRICS))
    body = []
    for title, key, m in rows:
        body.append(fmt_row(f"{title}: {key}", m))
    envrows = []
    for k in METRICS:
        e = env[k]
        envrows.append("| %s | %s | %s | %s | %.0f%% | %.1f× |" % (
            HEAD[k], FMT[k] % e["lo"], FMT[k] % e["hi"], FMT[k] % e["mean"], e["cv"], e["ratio"]))
    md = ("# Матрица восьми чисел по подмножествам\n\n"
          "Глифовая линейка (31 знак), только строки абзацев, минимум %d токенов в группе.\n"
          "Коридор — разброс между частями одной и той же рукописи.\n\n## Значения\n\n%s\n\n"
          "## Коридор (минимум / максимум / среднее / коэффициент вариации / отношение)\n\n"
          "| мерка | мин | макс | среднее | CV | макс/мин |\n|---|---|---|---|---|---|\n%s\n" % (
              MIN_TOK, head + "\n" + "\n".join(body), "\n".join(envrows)))
    os.makedirs("results/numbers", exist_ok=True)
    open("results/numbers/subsets.md", "w", encoding="utf-8").write(md)
    os.makedirs("results/raw", exist_ok=True)
    payload = {"groups": [{"group": t, "key": k, **{x: (m[x] if m else None) for x in METRICS + ["tokens"]}}
                          for t, k, m in rows], "_envelope": env}
    json.dump(payload, open("results/raw/subsets.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1, default=str)
    print(md)


def score(path):
    toks = [to_glyphs(C.norm(w)) for w in open(path, encoding="utf-8", errors="ignore").read().split()]
    toks = [w for w in toks if w][:40000]
    m = C.metrics(toks)
    rows = matrix()
    env = envelope(rows)
    print("файл:", path, "токенов:", len(toks))
    print("| мерка | текст | рукопись | z | коридор |")
    print("|---|---|---|---|---|")
    for k in METRICS:
        z = (m[k] - env[k]["mean"]) / env[k]["sd"] if env[k]["sd"] else 0.0
        print("| %s | %s | %s | %+.1f | %s–%s |" % (
            HEAD[k], FMT[k] % m[k], FMT[k] % env[k]["mean"], z,
            FMT[k] % env[k]["lo"], FMT[k] % env[k]["hi"]))
    # ближайшая группа по нормированному расстоянию
    best = []
    for title, key, mm in rows:
        d = sum(((m[k] - mm[k]) / env[k]["sd"]) ** 2 for k in METRICS if env[k]["sd"]) ** 0.5
        best.append((d, f"{title}: {key}"))
    best.sort()
    print("\nближайшие группы (нормированное расстояние по 8 меркам):")
    for d, name in best[:5]:
        print("  %-28s %.2f" % (name, d))




RATIO = [k for k in METRICS if k != "types"]


def robust(rows):
    """Коридор по «ядру»: выбрасываем группы, дальние от медианы (>2.5 MAD)."""
    grp = [(t, k, m) for t, k, m in rows if m and k not in ("?",) and "?" not in str(k)]
    med, mad = {}, {}
    for k in RATIO:
        vals = [m[k] for _, _, m in grp]
        med[k] = st.median(vals)
        dev = [abs(v - med[k]) for v in vals]
        mad[k] = (st.median(dev) * 1.4826) or (st.pstdev(vals) or 1e-9)
    scored = []
    for t, key, m in grp:
        z = [(m[k] - med[k]) / mad[k] for k in RATIO]
        dist = (sum(x * x for x in z)) ** 0.5
        scored.append((dist, max(abs(x) for x in z), t, key, m))
    scored.sort()
    core = [s for s in scored if s[1] <= 2.5]
    dropped = [s for s in scored if s[1] > 2.5]
    print("групп всего:", len(scored), "в ядре:", len(core), "выброшено:", len(dropped))
    print("| группа | расстояние | макс z |")
    print("|---|---|---|")
    for d, mz, t, key, _ in scored:
        print("| %s: %s | %.1f | %.1f |" % (t, key, d, mz))
    print("\nвыброшено:", ", ".join("%s: %s" % (t, key) for _, _, t, key, _ in dropped) or "—")
    print("\n| мерка | полный коридор | коридор ядра | сжатие |")
    print("|---|---|---|---|")
    full, coreenv = {}, {}
    for k in RATIO:
        vals = [m[k] for _, _, m in grp]
        cv = [m[k] for _, _, _, _, m in core]
        full[k] = (min(vals), max(vals))
        coreenv[k] = (min(cv), max(cv)) if cv else (None, None)
        a, b = full[k]; c, d2 = coreenv[k]
        print("| %s | %s–%s | %s–%s | %.0f%% |" % (
            HEAD[k], FMT[k] % a, FMT[k] % b,
            FMT[k] % c if c is not None else "—", FMT[k] % d2 if d2 is not None else "—",
            100 * (1 - (d2 - c) / (b - a)) if cv and b > a else 0))
    return coreenv, dropped

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "core":
        robust(matrix())
    elif len(sys.argv) > 2 and sys.argv[1] == "score":
        score(sys.argv[2])
    else:
        rows = matrix()
        write_md(rows, envelope(rows))
