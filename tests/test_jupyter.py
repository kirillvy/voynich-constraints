"""Jupyter-среда (ADR-0013): хелперы, сохранение словаря и исполнение ноутбука.

Проверяет то, что легко сломать молча: запись TSV, согласие чисел с `scripts/lib`,
и то, что `01_dictionary.ipynb` проходит `nbconvert --execute` без ошибок.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import _boot  # noqa: F401  — корень репозитория в sys.path (tests/_boot.py)

from jupyter import voynich as V
from scripts.lib.out import corpora, corpus

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK = ROOT / "jupyter" / "01_dictionary.ipynb"
JUPYTER = Path(sys.executable).with_name("jupyter")


class TestVocabulary(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "vocabulary.tsv"

    def tearDown(self):
        self.tmp.cleanup()

    def test_save_remove_roundtrip(self):
        e = V.save_entry("qokaiin", "qo", "k", "aiin", "проба", "guess",
                         "юнит-тест", path=self.path)
        self.assertEqual(e["type"], "qokaiin")
        self.assertTrue(e["pages"].startswith("f5r,f9v"))  # страницы для внешней сверки
        voc = V.vocabulary(self.path)
        self.assertEqual(voc["qokaiin"]["meaning"], "проба")
        self.assertEqual(voc["qokaiin"]["confidence"], "guess")
        self.assertTrue(V.remove_entry("qokaiin", path=self.path))
        self.assertNotIn("qokaiin", V.vocabulary(self.path))

    def test_empty_meaning_is_not_assigned(self):
        V.save_entry("daiin", "d", "", "aiin", "", "guess", "", path=self.path)
        voc = V.vocabulary(self.path)
        self.assertEqual(voc["daiin"]["confidence"], "unknown")
        cov = V.coverage(voc)
        self.assertEqual(cov["types_assigned"], 0)
        self.assertEqual(cov["tokens_covered"], 0)

    def test_bad_word_and_confidence_rejected(self):
        with self.assertRaises(ValueError):
            V.save_entry("Daiin!", path=self.path)
        with self.assertRaises(ValueError):
            V.save_entry("daiin", confidence="уверен", path=self.path)

    def test_split_suggestion_is_from_inventory(self):
        # пустой словарь: подсказка только из колеса, как раньше
        self.assertEqual(V.split_suggestion("qokaiin", voc={}), ("qo", "k", "aiin"))
        self.assertEqual(V.split_suggestion("chol", voc={}), ("ch", "", "ol"))

    def test_ensure_new_vocabulary_has_header(self):
        self.assertTrue(V.ensure_vocabulary(self.path))
        lines = self.path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0].split("\t"), list(V.COLUMNS))


class TestLearnedSyllables(unittest.TestCase):
    """Слоги из решений человека: `da·iin`, жадный `iin` и полное разложение."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "vocabulary.tsv"
        V.save_entry("daiin", "da", "", "iin", path=self.path)
        V.save_entry("qokaiin", "qo", "ka", "iin", path=self.path)
        V.save_entry("ol", "", "ol", "", path=self.path)
        self.voc = V.vocabulary(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_suggestion_uses_learned_units(self):
        self.assertEqual(V.split_suggestion("daiin", voc=self.voc), ("da", "", "iin"))
        self.assertEqual(V.split_suggestion("daiiin", voc=self.voc), ("da", "i", "iin"))
        self.assertEqual(V.split_suggestion("ol", voc=self.voc), ("", "ol", ""))

    def test_decompose_is_greedy_and_complete(self):
        units = V.learned_units(self.voc)
        self.assertEqual(V.decompose("daiin", units), ["da", "iin"])
        self.assertIsNone(V.decompose("daiiin", units))
        self.assertIn("da", V.learned_parts(self.voc))

    def test_long_ending_is_highlighted(self):
        r = V.split_check("daiiin", "da", "ii", "in", voc=self.voc)
        self.assertTrue(r["ok"])
        self.assertEqual(r["suggested"], ("da", "i", "iin"))
        self.assertIn("iin", r["hint"])

    def test_glyph_check_still_works(self):
        self.assertTrue(V.split_check("chol", "ch", "", "ol")["ok"])
        self.assertTrue(V.split_check("ol", "", "ol", "")["ok"])
        self.assertFalse(V.split_check("chol", "c", "hol", "")["ok"])


class TestPriorityAndDeferred(unittest.TestCase):
    """Поток: сначала слова во всех разделах, затем частые; отложенные скрыты."""

    def test_priority_sorts_by_sections_then_frequency(self):
        rows = V.priority_words(limit=50)
        self.assertTrue(rows)
        keys = [(-r["разделов"], -r["частота"]) for r in rows]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(rows[0]["разделов"], max(r["разделов"] for r in rows))

    def test_all_sections_filter(self):
        n = len(V.sections_with_text("paragraph"))
        self.assertGreaterEqual(n, 3)
        rows = V.priority_words(min_sections=n, limit=20)
        self.assertTrue(rows)
        self.assertTrue(all(r["разделов"] >= n for r in rows))

    def test_defer_hides_and_returns(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            path, dpath = tmp / "vocabulary.tsv", tmp / "deferred.tsv"
            V.defer_entry("aiin", path=dpath)
            self.assertIn("aiin", V.deferred_words(dpath))
            self.assertNotEqual(V.next_unsplit(path=path, deferred_path=dpath), "aiin")
            self.assertTrue(V.undefer_entry("aiin", path=dpath))
            self.assertNotIn("aiin", V.deferred_words(dpath))


class TestProgress(unittest.TestCase):
    """Сколько разобрано/назначено/разлагается и сколько осталось."""

    def test_empty_vocabulary(self):
        pr = V.progress(voc={})
        self.assertEqual(pr["types_split"], 0)
        self.assertEqual(pr["types_done"], 0)
        self.assertEqual(pr["decomposition"]["types_full"], 0)
        self.assertGreater(pr["remaining_split"], 0)

    def test_split_counts_as_split_not_assigned(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "vocabulary.tsv"
            V.save_entry("daiin", "da", "", "iin", path=path)
            pr = V.progress(path=path)
            self.assertGreaterEqual(pr["types_split"], 1)
            self.assertEqual(pr["types_done"], 0)
            self.assertGreater(pr["decomposition"]["types_full"], 0)

    def test_html_has_numbers(self):
        h = V.progress_html(V.progress())
        for word in ("Прогресс", "разбор", "полное разложение"):
            self.assertIn(word, h)
        self.assertIn(".v-bar", h)

    def test_missing_list_is_top_frequency(self):
        counts = V.words()
        d = V.decomposition_stats(voc={})
        expected = sorted(counts.values(), reverse=True)[:12]
        self.assertEqual([n for _, n in d["missing"]], expected)


class TestNumbersAgree(unittest.TestCase):
    def test_coverage_totals_match_corpus(self):
        man = corpus.manuscript()
        cov = V.coverage(V.vocabulary())
        self.assertEqual(cov["tokens_total"], len(man))
        self.assertEqual(cov["types_total"], len(set(man)))

    def test_gate_core_is_in_band(self):
        """Коридор ядра на рукописи — не зависит от правок словаря."""
        self.assertTrue(V.gate()["core"]["ok"])

    def test_comparison_matches_library(self):
        rows = V.comparison_rows(["cucina"], include_labels=False)
        self.assertEqual(rows[0]["корпус"], "Рукопись Войнича")
        ref = corpora.table(["cucina"], n=30000)[0]
        got = rows[1]
        self.assertEqual(got["корпус"], ref[0])
        for key in ("types", "length", "h2", "top10", "within", "boundary"):
            self.assertAlmostEqual(got[key], round(ref[1][key], 3), places=3)


class TestGlyphSplit(unittest.TestCase):
    def test_units(self):
        self.assertEqual(V.glyph_units("chol"), ["ch", "o", "l"])
        self.assertEqual(V.glyph_units("cthol"), ["cth", "o", "l"])
        self.assertEqual(V.glyph_units("qokaiin"), list("qokaiin"))

    def test_safe_split(self):
        self.assertTrue(V.split_check("chol", "ch", "o", "l")["ok"])
        self.assertTrue(V.split_check("olol", "ol", "", "ol")["ok"])

    def test_cut_inside_glyph(self):
        r = V.split_check("chol", "c", "hol", "")
        self.assertFalse(r["ok"])
        self.assertIn("ch", r["issues"][0])

    def test_html(self):
        h = V.split_check_html("chol", "ch", "o", "l")
        self.assertIn("глифы", h)
        self.assertIn("ok", h)
        self.assertEqual(V.split_check_html(""), "")


class TestLineTypes(unittest.TestCase):
    """Подписи и проза разделены: ADR-0010, переключатель «строки»."""

    def test_herbal_labels_are_separate(self):
        par = sum(V.words("herbal").values())
        lab = sum(V.words("herbal", line_type="label").values())
        all_ = sum(V.words("herbal", line_type=None).values())
        self.assertGreater(par, 0)
        self.assertGreater(lab, 0)
        self.assertEqual(par + lab, all_)

    def test_top_words_follows_filter(self):
        rows = V.top_words("herbal", 10, line_type="label")
        self.assertTrue(rows)
        total = sum(V.words("herbal", line_type="label").values())
        self.assertLessEqual(sum(r["частота"] for r in rows), total)

    def test_word_stats_follows_filter(self):
        self.assertEqual(V.word_stats("daiin")["total"],
                         V.words(line_type="paragraph")["daiin"])
        self.assertEqual(V.word_stats("daiin", line_type="label")["total"],
                         V.words(line_type="label")["daiin"])

    def test_next_unassigned_respects_filter(self):
        w = V.next_unassigned(line_type="label")
        self.assertIsNotNone(w)
        self.assertIn(w, V.words(line_type="label"))


class TestNotebook(unittest.TestCase):
    @unittest.skipUnless(JUPYTER.exists(), "jupyter не установлен: ./bootstrap.sh")
    def test_dictionary_notebook_runs(self):
        """ADR-0013: ноутбук исполняется без ошибок (дымовой прогон)."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "executed.ipynb"
            res = subprocess.run(
                [str(JUPYTER), "nbconvert", "--to", "notebook", "--execute",
                 "--output", str(out), str(NOTEBOOK),
                 "--ExecutePreprocessor.timeout=600"],
                cwd=ROOT, capture_output=True, text=True, timeout=900)
            self.assertEqual(res.returncode, 0,
                             "nbconvert упал:\n" + res.stderr[-4000:])
            nb = json.loads(out.read_text(encoding="utf-8"))
        errors = [o for cell in nb["cells"]
                  for o in cell.get("outputs", []) if o.get("output_type") == "error"]
        self.assertEqual(errors, [], f"ошибки в ячейках: {errors}")


if __name__ == "__main__":
    unittest.main()
