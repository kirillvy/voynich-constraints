import math,collections
from scripts.mechanisms.generators import section_gen as _section_gen  # пути к файлам scripts/
import report as rep  # вывод
exec(open(_section_gen.__file__).read().split('SECT=')[0])
def train(lines,k=2):
    c=collections.Counter(); ctx=collections.Counter()
    for l in lines:
        s="§".join(l)
        for i in range(len(s)-k+1):
            c[s[i:i+k]]+=1
            if i: ctx[s[i:i+k-1]]+=1
    return c,ctx,k
def xent(model,lines,k=2):
    c,ctx,_=model; tot=0; n=0
    for l in lines:
        s="§".join(l)
        for i in range(len(s)-k+1):
            g=s[i:i+k]; p=(c[g]+0.1)/(ctx[s[i:i+k-1]]+0.1*1000) if i else 1/1000
            tot+=-math.log2(p); n+=1
    return tot/n
G={s:gen(BY[s],1) for s in ("herbal","pharmaceutical","stars","biological")}
M={s:BY[s] for s in ("herbal","pharmaceutical","stars","biological")}
rep.note("перекрёстная энтропия, бит/символ, модель обучена на ботанике (k=2):")
for name,D in (("РУКОПИСЬ",M),("ГЕНЕРАТОР",G)):
    mtr=train(D["herbal"])
    row=" ".join("%s %.2f"%(s[:6],xent(mtr,D[s])) for s in ("herbal","pharmaceutical","stars","biological"))
    print("  %-10s %s"%(name,row))
