"""Латынь писем: «Epistolarum medicinalium volumen tripartitum» (Ланге, 1605).

Источник: CAMENA (Universität Mannheim), TEI-разметка 1999 г.:
`data/third_party/Lange_epistolae.xml` (в git не лежит, как и все third_party).
Скрипт вытаскивает текст из <body> и пишет `data/third_party/lange_epistolae.txt`.

Это **не** средневековая латынь, а гуманистическая латынь рубежа XVI–XVII вв.
(Johannes Lange, 1485–1565; издание 1605). Регистр — медицинские письма.

Запуск из корня:

    ./run -m scripts.corpora.lange
"""

import os
import re
from xml.etree import ElementTree as ET

from scripts import REPO
from scripts.lib.out import corpus


def text():
    """Текст из TEI: только <body>, без заголовка и разметки."""
    root = ET.parse(corpus.path("Lange_epistolae.xml")).getroot()
    body = root.find(".//body")
    if body is None:
        body = root
    raw = " ".join("".join(e.itertext()) for e in body)
    return (raw.replace("\u017f", "s").replace("\u1e9b", "s")
            .replace("\u00e6", "ae").replace("\u0153", "oe"))


def main():
    raw = text()
    out = os.path.join(REPO, "data", "third_party", "lange_epistolae.txt")
    open(out, "w", encoding="utf-8").write(raw)
    print(f"lange: {out} — {len(re.findall(r'[a-z]+', raw.lower()))} слов (TEI)")


if __name__ == "__main__":
    main()
