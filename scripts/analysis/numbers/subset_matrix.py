"""Матрица восьми чисел по подмножествам рукописи: раздел, рука, язык Курье.

Зачем: у «рукописи в целом» есть одно значение каждой мерки, но она состоит из
частей, которые друг от друга отличаются. Матрица задаёт коридор нормы внутри
самой рукописи: если кандидат (механизм, шифр, чужой текст) выходит за этот
коридор — его отличие значимо; если нет — это обычный разброс между тетрадями.

Запуск:
    ./run -m scripts.analysis.numbers.subset_matrix              # таблица + запись results/
    ./run -m scripts.analysis.numbers.subset_matrix score <файл> # сравнить текст с матрицей
"""

import json
import re
import statistics as st
import sys

from scripts.lib.core import metrics as C
from scripts.lib.core.canon import MAP  # noqa: F401  (единственный источник)
from scripts.lib.core.target import to_glyphs
from scripts.lib.out import corpus
from scripts.lib.out import report as rep  # вывод
from scripts.lib.out import results as R  # куда писать
from scripts.lib.out.tables import (  # единое оформление (scripts/lib/tables.py)
    FMT,
    HEAD,
    METRICS,
    MIN_TOK,
)
from scripts.lib.text import ivtff


def load_lines():
    out = []
    with open(corpus.path(corpus.EVA_LINES), encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            if d.get("line_type") != "paragraph":
                continue
            toks = ivtff.tokens(d.get("text_raw") or "")
            toks = [to_glyphs(w) for w in toks if w and re.fullmatch(r"[a-z]+", w)]
            if not toks:
                continue
            out.append(
                {
                    "section": d.get("section") or "?",
                    "hand": str(d.get("hand") or "?"),
                    "currier": d.get("currier_language") or "?",
                    "toks": toks,
                }
            )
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
        env[k] = {
            "lo": lo,
            "hi": hi,
            "mean": mean,
            "sd": st.pstdev(vals),
            "cv": cv,
            "ratio": hi / lo if lo else float("inf"),
        }
    return env


def fmt_row(name, m):
    if not m:
        return f"| {name} | | | | | | | | | |"
    return (
        "| %s | %d | " % (name, m["tokens"])
        + " | ".join(FMT[k] % m[k] for k in METRICS)
        + " |"
    )


def write_md(rows, env):
    head = (
        "| подмножество | токен | " + " | ".join(HEAD[k] for k in METRICS) + " |\n"
        "|---|---|" + "---|" * len(METRICS)
    )
    body = []
    for title, key, m in rows:
        body.append(fmt_row(f"{title}: {key}", m))
    envrows = []
    for k in METRICS:
        e = env[k]
        envrows.append(
            "| {} | {} | {} | {} | {:.0f}% | {:.1f}× |".format(
                HEAD[k],
                FMT[k] % e["lo"],
                FMT[k] % e["hi"],
                FMT[k] % e["mean"],
                e["cv"],
                e["ratio"],
            )
        )
    md = (
        "# Матрица восьми чисел по подмножествам\n\n"
        "Глифовая линейка (31 знак), только строки абзацев, минимум %d токенов в группе.\n"
        "Коридор — разброс между частями одной и той же рукописи.\n\n## Значения\n\n%s\n\n"
        "## Коридор (минимум / максимум / среднее / коэффициент вариации / отношение)\n\n"
        "| мерка | мин | макс | среднее | CV | макс/мин |\n|---|---|---|---|---|---|\n%s\n"
        % (MIN_TOK, head + "\n" + "\n".join(body), "\n".join(envrows))
    )
    R.write(R.NUMBERS, R.SUBSETS, md)

    payload = {
        "groups": [
            {
                "group": t,
                "key": k,
                **{x: (m[x] if m else None) for x in METRICS + ["tokens"]},
            }
            for t, k, m in rows
        ],
        "_envelope": env,
    }
    json.dump(
        payload,
        open(R.raw_path(R.RAW_SUBSETS), "w", encoding="utf-8"),
        ensure_ascii=False,
        indent=1,
        default=str,
    )
    print(md)


def score(path):
    toks = [
        to_glyphs(C.norm(w))
        for w in open(path, encoding="utf-8", errors="ignore").read().split()
    ]
    toks = [w for w in toks if w][:40000]
    m = C.metrics(toks)
    rows = matrix()
    env = envelope(rows)
    print("файл:", path, "токенов:", len(toks))
    rep.note("| мерка | текст | рукопись | z | коридор |")
    rep.note("|---|---|---|---|---|")
    for k in METRICS:
        z = (m[k] - env[k]["mean"]) / env[k]["sd"] if env[k]["sd"] else 0.0
        print(
            "| {} | {} | {} | {:+.1f} | {}–{} |".format(
                HEAD[k],
                FMT[k] % m[k],
                FMT[k] % env[k]["mean"],
                z,
                FMT[k] % env[k]["lo"],
                FMT[k] % env[k]["hi"],
            )
        )
    # ближайшая группа по нормированному расстоянию
    best = []
    for title, key, mm in rows:
        d = (
            sum(((m[k] - mm[k]) / env[k]["sd"]) ** 2 for k in METRICS if env[k]["sd"])
            ** 0.5
        )
        best.append((d, f"{title}: {key}"))
    best.sort()
    rep.note("\nближайшие группы (нормированное расстояние по 8 меркам):")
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
    rep.note("| группа | расстояние | макс z |")
    rep.note("|---|---|---|")
    for d, mz, t, key, _ in scored:
        print(f"| {t}: {key} | {d:.1f} | {mz:.1f} |")
    rep.note(
        "\nвыброшено:", ", ".join(f"{t}: {key}" for _, _, t, key, _ in dropped) or "—"
    )
    rep.note("\n| мерка | полный коридор | коридор ядра | сжатие |")
    rep.note("|---|---|---|---|")
    full, coreenv = {}, {}
    for k in RATIO:
        vals = [m[k] for _, _, m in grp]
        cv = [m[k] for _, _, _, _, m in core]
        full[k] = (min(vals), max(vals))
        coreenv[k] = (min(cv), max(cv)) if cv else (None, None)
        a, b = full[k]
        c, d2 = coreenv[k]
        print(
            "| {} | {}–{} | {}–{} | {:.0f}% |".format(
                HEAD[k],
                FMT[k] % a,
                FMT[k] % b,
                FMT[k] % c if c is not None else "—",
                FMT[k] % d2 if d2 is not None else "—",
                100 * (1 - (d2 - c) / (b - a)) if cv and b > a else 0,
            )
        )
    return coreenv, dropped


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "core":
        robust(matrix())
    elif len(sys.argv) > 2 and sys.argv[1] == "score":
        score(sys.argv[2])
    else:
        rows = matrix()
        write_md(rows, envelope(rows))
