# --- path bootstrap: скрипты переехали в scripts/, общие модули в scripts/lib ---
import os as _os, sys as _sys
def _repo(name):
    import os as _o
    here = _o.path.dirname(_o.path.abspath(__file__))
    for d in ("lib", "mechanisms", "analysis", "experiments", "corpora"):
        q = _o.path.join(here, "..", d, name)
        if _o.path.exists(q): return q
    return name
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
import sys, re, xml.etree.ElementTree as ET
from pathlib import Path
def text_of(p):
    try: root=ET.parse(p).getroot()
    except Exception: return ""
    out=[]
    for el in root.iter():
        tag=el.tag.split("}")[-1]
        if tag in ("String","TextLine","Unicode") and el.get("CONTENT"):
            out.append(el.get("CONTENT"))
        elif tag=="Unicode" and el.text:
            out.append(el.text)
    return "\n".join(out)
src,dst=sys.argv[1],sys.argv[2]
parts=[text_of(p) for p in Path(src).rglob("*.xml")]
t="\n".join(x for x in parts if x)
open(dst,"w",encoding="utf-8").write(t)
print(dst,"файлов",len(parts),"слов",len(t.split()))
