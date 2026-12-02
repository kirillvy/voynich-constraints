"""Одна выгрузка: четыре уцелевших утверждения о рукописи против контролей.
A adjMI  B стыковая/внутрисловная MI  C новизна словаря  D числовой слой
"""
import json, re, math, collections, sys

def clean_v(t):
    t = re.sub(r"<[^>]*>", "", t); t = re.sub(r"\[[^\]]*\]", "", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [x.lower() for x in re.sub(r"[^a-zA-Z.]", ".", t).split(".") if x]

def load_ms():
    recs = [json.loads(l) for l in open("data/eva_lines.jsonl")]
    L = [[w for w in clean_v(r.get("text_clean") or "") if w]
         for r in recs if r.get("line_type") == "paragraph"]
    return [l for l in L if l]

def load_plain(path):
    raw = open(path, encoding="utf-8").read()
    return [w.lower() for w in re.findall(r"[A-Za-z]+", raw)]

def lineify(words, lo=6, hi=12):
    out, i, n = [], 0, len(words)
    while i < n:
        k = lo + (i % (hi - lo + 1))
        out.append(words[i:i+k]); i += k
    return out

def mi(xs, ys):
    n = len(xs)
    if n < 50: return 0.0, 0.0
    c = collections.Counter(zip(xs, ys))
    cx = collections.Counter(xs); cy = collections.Counter(ys)
    m = 0.0
    for (a, b), v in c.items():
        p = v / n
        m += p * math.log2(p / ((cx[a]/n) * (cy[b]/n)))
    return m, n

def adj_mi(lines):
    xs, ys = [], []
    for l in lines:
        for i in range(len(l) - 1):
            xs.append(l[i]); ys.append(l[i+1])
    m, n = mi(xs, ys)
    # нормировка на H(следующее слово)
    c = collections.Counter(ys); N = len(ys)
    H = -sum(v/N * math.log2(v/N) for v in c.values()) if N else 0
    return m, (100*m/H if H else 0), n

def boundary(lines):
    ws, wt = [], []
    for l in lines:
        for i, w in enumerate(l):
            if len(w) < 2: continue
            for a, b in zip(w, w[1:]):
                ws.append(a); wt.append(b)
    if n_ms:
        pass

def compute(name, lines):
    # внутрисловная MI
    gx, gy = [], []
    for l in lines:
        for w in l:
            for a, b in zip(w, w[1:]):
                gx.append(a); gy.append(b)
    wm, wn = mi(gx, gy) if gx else (0, 0)
    # стыковая MI
    bx, by = [], []
    for l in lines:
        for i in range(len(l) - 1):
            a, b = l[i], l[i+1]
            if a and b: bx.append(a[-1]); by.append(b[0])
    bm, bn = mi(bx, by)
    # новизна
    words = [w for l in lines for w in l]
    seen = set(); nov = []
    for i in range(0, len(words), 170):
        ch = words[i:i+170]
        if len(ch) < 102: break
        new = sum(1 for w in ch if w not in seen); seen.update(ch)
        nov.append(100*new/len(ch))
    am, an, anum = adj_mi(lines)
    # числовой слой: токены только из римских цифр
    roman = sum(1 for w in words if re.fullmatch(r"[ivxlcdm]+", w))
    tok = len(words)
    return dict(name=name, tok=tok, types=len(set(words)),
                adj=am, adjp=an, wmi=wm, bmi=bm,
                nov_avg=(sum(nov)/len(nov) if nov else 0),
                nov_end=(sum(nov[-10:])/min(10,len(nov)) if nov else 0),
                roman=100*roman/tok)

rows = []
ms = load_ms()
rows.append(compute("рукопись", ms))
for f, name in (("data/pliny.txt","Плиний"), ("data/cucina.txt","Cucina"),
                ("data/martino_epub.txt","Martino"), ("data/latin.txt","Цезарь")):
    try:
        rows.append(compute(name, lineify(load_plain(f))))
    except FileNotFoundError:
        pass

print("| корпус | токенов | типов | adjMI, бит | adjMI %H | внутри, бит | стык, бит | новизна ср | новизна конец | рим. ‰ |")
print("|---|---|---|---|---|---|---|---|---|---|")
for r in rows:
    print("| %s | %d | %d | %.3f | %.1f%% | %.3f | %.3f | %.1f%% | %.1f%% | %.1f |" % (
        r["name"], r["tok"], r["types"], r["adj"], r["adjp"], r["wmi"], r["bmi"],
        r["nov_avg"], r["nov_end"], r["roman"]))

# --- предсказательный adjMI: выигрыш биграмм на отложенных строках ---
def predictive(lines):
    tr, te = [], []
    for i, l in enumerate(lines):
        (te if i % 5 == 0 else tr).append(l)
    uni = collections.Counter(w for l in tr for w in l)
    bi = collections.Counter((l[i], l[i+1]) for l in tr for i in range(len(l)-1))
    V = len(uni); N = sum(uni.values())
    K = 0.5
    def pu(w): return (uni[w] + K) / (N + K*V)
    b = []
    for l in te:
        for i in range(1, len(l)):
            a, w = l[i-1], l[i]
            num = bi[(a, w)] + K * pu(w) * 0.5
            den = uni[a] + K*0.5
            pb = num/den
            b.append(-math.log2(max(pb, 1e-12)))
    l_uni = []
    for l in te:
        for w in l:
            l_uni.append(-math.log2(pu(w)))
    return sum(b)/len(b), sum(l_uni)/len(l_uni)

print("\nпредсказательный adjMI, 1 из 5 строк отложено (интерполяция lambda=0.6):")
print("| корпус | биграмма, бит/слово | униграмма | выигрыш | бит | % |")
print("|---|---|---|---|---|")
for f, name in (("рукопись", None), ("data/pliny.txt","Плиний"), ("data/cucina.txt","Cucina"),
                ("data/martino_epub.txt","Martino"), ("data/latin.txt","Цезарь")):
    lines = ms if name is None else lineify(load_plain(f))
    b, u = predictive(lines)
    print("| %s | %.3f | %.3f | %.3f | %.1f%% |" % (name or "рукопись", b, u, u-b, 100*(u-b)/u))
