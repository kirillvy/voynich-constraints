"""Тесты следа генерации: команда и HEAD в каждом .md (L4n)."""
import tempfile
import unittest

from scripts.lib.out import provenance, record, results


class TestStamp(unittest.TestCase):
    def test_stamp_has_command_and_head(self):
        out = provenance.stamp("# x\n\n| a |\n|---|\n| 1 |\n",
                               cmd="./run -m x", sha="abc1234")
        self.assertIn(provenance.MARK, out)
        self.assertIn("`./run -m x`", out)
        self.assertIn("`abc1234`", out)
        self.assertIn("*Дата:*", out)

    def test_stamp_replaces_old(self):
        once = provenance.stamp("# x\n", cmd="cmd-a", sha="1111111")
        twice = provenance.stamp(once, cmd="cmd-b", sha="2222222")
        self.assertEqual(twice.count(provenance.MARK), 1)
        self.assertIn("`cmd-b`", twice)
        self.assertIn("`2222222`", twice)
        self.assertIn("*Дата:*", twice)
        self.assertNotIn("`cmd-a`", twice)

    def test_current_shapes(self):
        self.assertTrue(provenance.command().startswith("./run "))
        self.assertRegex(provenance.head(), r"^([0-9a-f]{7,40}|\?)$")
        self.assertRegex(provenance.commit_date(), r"^(\d{4}-\d\d-\d\dT|\?)")


class TestWriteStamps(unittest.TestCase):
    def setUp(self):
        self._dir = results.DIR
        self._tmp = tempfile.TemporaryDirectory()
        results.DIR = self._tmp.name

    def tearDown(self):
        results.DIR = self._dir
        self._tmp.cleanup()

    def test_results_write_md(self):
        p = results.write(results.DATA, "x.md", "# x\n\n| a |\n|---|\n| 1 |\n")
        with open(p, encoding="utf-8") as f:
            text = f.read()
        self.assertIn(provenance.MARK, text)
        self.assertIn("*Команда:*", text)
        self.assertIn("*HEAD:*", text)

    def test_record_write_md_uses_stored_provenance(self):
        rec = record.make("x", columns=[("a", "a", "%s")], rows=[{"a": 1}])
        self.assertTrue(rec["command"].startswith("./run "))
        self.assertRegex(rec["head"], r"^([0-9a-f]{7,40}|\?)$")
        rec["command"] = "./run -m old.cmd"
        rec["head"] = "deadbee"
        p = record.write_md(rec)
        with open(p, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("`./run -m old.cmd`", text)
        self.assertIn("`deadbee`", text)


if __name__ == "__main__":
    unittest.main()
