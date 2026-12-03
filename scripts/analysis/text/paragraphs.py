from scripts.lib.out import corpus

"""Статистика внутри отдельного рецепта (абзаца) против всего корпуса.
Абзацы размечены маркерами <%> ... <$> в поле text."""
import collections
import json
import statistics as st

from scripts.lib.out import report as rep  # вывод
from scripts.lib.text.regexes import (  # именованные регулярки
    BRACKETS,
    NOT_LETTER_DOT,
    TAGS,
)


def clean(t):
    t = TAGS.sub("", t); t = BRACKETS.sub("", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [x.lower() for x in NOT_LETTER_DOT.sub(".", t).split(".") if x]

recs = [json.loads(l) for l in open(corpus.path(corpus.EVA_LINES))]
recs = [r for r in recs if r.get("line_type") == "paragraph"]

# сборка абзацев по маркерам
paras, cur = [], None
for r in recs:
    raw = r.get("text") or ""
    words = clean(raw)
    if "<%>" in raw:
        if cur: paras.append(cur)
        cur = {"section": r.get("section"), "page": r.get("page_id"), "words": list(words)}
    elif cur is not None:
        cur["words"] += words
    if "<$>" in raw and cur is not None:
        paras.append(cur); cur = None
if cur: paras.append(cur)
paras = [p for p in paras if 3 <= len(p["words"]) <= 200]

allw = [w for p in paras for w in p["words"]]
N = len(allw); C = collections.Counter(allw); V = len(C)
print("абзацев: %d, слов: %d, словарь: %d" % (len(paras), N, V))
lens = [len(p["words"]) for p in paras]
print("слов в абзаце: медиана %.0f, среднее %.1f, диапазон %d–%d" % (st.median(lens), st.mean(lens), min(lens), max(lens)))

def distinct_obs(p):
    return len(set(p["words"]))
def distinct_exp(p):
    n = len(p["words"])
    return sum(1 - (1 - C[w]/N)**n for w in C)

obs = [distinct_obs(p) for p in paras]
exp = [distinct_exp(p) for p in paras]
rep.note("\nразных слов в абзаце (наблюдаемое против ожидаемого при случайном выборе из словаря):")
print(f"  наблюдаемое: {st.mean(obs):.2f}")
print(f"  ожидаемое:   {st.mean(exp):.2f}")
print("  отношение:   %.3f" % (st.mean(obs)/st.mean(exp)))
print("  доля повторов: наблюдаемая {:.1f}%, ожидаемая {:.1f}%".format(
    100*(1 - sum(obs)/sum(len(p['words']) for p in paras)),
    100*(1 - sum(exp)/sum(len(p['words']) for p in paras))))

rep.note("\nпо разделам (наблюд./ожид. разных слов на абзац):")
by = collections.defaultdict(list)
for p in paras: by[p["section"]].append(p)
for s, ps in sorted(by.items(), key=lambda x: -len(x[1])):
    o = st.mean([distinct_obs(p) for p in ps]); e = st.mean([distinct_exp(p) for p in ps])
    print("  %-14s абзацев %4d, слов %5d, набл %.2f, ожид %.2f, отн %.3f" % (
        s, len(ps), sum(len(p['words']) for p in ps), o, e, o/e))

# перекрытие словаря соседних абзацев на одной странице
ov = []
for i in range(1, len(paras)):
    if paras[i]["page"] == paras[i-1]["page"]:
        a, b = set(paras[i-1]["words"]), set(paras[i]["words"])
        if a and b: ov.append(len(a & b)/len(a | b))
rep.note(f"\nперекрытие словаря соседних абзацев одной страницы (Jaccard): {st.mean(ov):.3f}" if ov else "")
