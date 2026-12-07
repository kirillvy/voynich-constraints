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
    def test_adapter_matches_the_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "bundle"
            B.build(dest)
            sys.path.insert(0, str(dest))
            try:
                import playground  # noqa: PLC0415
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
