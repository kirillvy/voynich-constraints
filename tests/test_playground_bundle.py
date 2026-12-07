"""Бандл площадки даёт те же числа, что и репозиторий."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.lib.core import canon as C
from scripts.mechanisms.generators import syllables as S
from scripts.tools import playground_bundle as B


class TestPlaygroundBundle(unittest.TestCase):
    def test_bundle_carries_data_the_engine_reads(self):
        """Без этих файлов площадка падает уже при импорте."""
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "bundle"
            B.build(dest)
            names = {p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()}
            for need in ("data/third_party/eva_lines.jsonl",
                         "data/device/lexicon.tsv",
                         "data/words/vocabulary.tsv",
                         "scripts/mechanisms/wheels/wheel_final.py"):
                self.assertIn(need, names)
            eva = json.loads((dest / "data/third_party/eva_lines.jsonl").read_text())
            self.assertGreater(len([w for w in eva["text_clean"].split(".") if w]), 25000)

    def test_encoder_roundtrip_through_the_bundle(self):
        """Свой текст кодируется и раскодируется тем же бандлом."""
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "bundle"
            B.build(dest)
            sys.path.insert(0, str(dest))
            try:
                import playground
                enc = json.loads(playground.encode_text("Hello, Voynich! 42"))
                dec = json.loads(playground.decode_text(enc["raw"]))
            finally:
                sys.path.pop(0)
                sys.modules.pop("playground", None)
        self.assertTrue(enc["roundtrip"])
        self.assertEqual(dec["text"], "Hello, Voynich! 42")
        self.assertGreater(len(enc["stream"].split()), 3)

    def test_compact_encoder_roundtrip(self):
        """Компактный режим: 10 бит на слово, текст возвращается."""
        from scripts.mechanisms.generators import compact as K
        model = K.E.load()
        for text in ("Hello, Voynich!", "Краткий текст", "a"):
            stream = K.encode(text, model)
            self.assertEqual(K.decode(stream, model).decode("utf-8"), text)
            self.assertLessEqual(len(stream.split()), 4 + 4 * len(text.encode()))

    def test_adapter_matches_the_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "bundle"
            B.build(dest)
            sys.path.insert(0, str(dest))
            try:
                import playground
                got = json.loads(playground.run(json.dumps({
                    "model": "decompositions", "count": 600, "seed": 3,
                })))
            finally:
                sys.path.pop(0)
                sys.modules.pop("playground", None)
        cfg = S.Config(model="decompositions", count=600, seed=3)
        want = S.glyph_profile(S.generate(cfg))
        self.assertEqual(got["count"], 600)
        for k in C.CORE_BAND:
            self.assertAlmostEqual(got["metrics"][k]["value"], round(float(want[k]), 3), delta=1e-3)
        self.assertIn("sample", got)
        self.assertTrue(got["sample"])


if __name__ == "__main__":
    unittest.main()
