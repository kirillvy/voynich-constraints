import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def text_of(p):
    try: root=ET.parse(p).getroot()
    except (ET.ParseError, OSError): return ""
    out=[]
    for el in root.iter():
        tag=el.tag.split("}")[-1]
        if tag in ("String","TextLine","Unicode") and el.get("CONTENT"):
            out.append(el.get("CONTENT"))
        elif tag=="Unicode" and el.text:
            out.append(el.text)
    return "\n".join(out)
if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("extract.py <каталог с ALTO.xml> <куда записать .txt>")
        sys.exit(0)
    src, dst = sys.argv[1], sys.argv[2]
    parts = [text_of(p) for p in Path(src).rglob("*.xml")]
    t = "\n".join(x for x in parts if x)
    open(dst, "w", encoding="utf-8").write(t)
    print(dst, "файлов", len(parts), "слов", len(t.split()))
