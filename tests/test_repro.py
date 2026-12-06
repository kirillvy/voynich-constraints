"""Тесты блока «Как воспроизвести таблицу» (L4m)."""
import unittest

from scripts.lib.out import repro


class TestRepro(unittest.TestCase):
    def test_insert_puts_block_after_table(self):
        text = "# x\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n Проза.\n"
        out = repro.insert(text, "word_cipher.md")
        self.assertIn(repro.HEAD, out)
        self.assertLess(out.index(repro.HEAD), out.index(" Проза."))

    def test_insert_is_idempotent(self):
        text = "# x\n\n| a | b |\n|---|---|\n| 1 | 2 |\n"
        once = repro.insert(text, "word_cipher.md")
        self.assertEqual(repro.insert(once, "word_cipher.md"), once)

    def test_records_have_block(self):
        import pathlib

        from scripts.lib.out import results
        for name in repro.CMDS:
            p = pathlib.Path(results.path(results.MECHANISMS, name))
            self.assertIn(repro.HEAD, p.read_text(encoding="utf-8"), name)


if __name__ == "__main__":
    unittest.main()
