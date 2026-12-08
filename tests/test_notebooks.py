"""Jupyter-среда (ADR-0013): хелперы, сохранение словаря и исполнение ноутбука.

Проверяет то, что легко сломать молча: запись TSV, согласие чисел с `scripts/lib`,
и то, что `01_dictionary.ipynb` проходит `nbconvert --execute` без ошибок.
"""
import tempfile
import unittest
from pathlib import Path
from typing import Any

import nbformat
from nbclient import NotebookClient

from notebooks import api as V
from scripts.lib.out import corpora, corpus

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK = ROOT / "notebooks" / "01_dictionary.ipynb"
AMBIGUITY = ROOT / "notebooks" / "01b_ambiguity.ipynb"
JARS = ROOT / "notebooks" / "02_jars.ipynb"
JARS_ROOTS = ROOT / "notebooks" / "02b_jars_roots.ipynb"
ROOTS = ROOT / "notebooks" / "03_roots.ipynb"
GENERATOR = ROOT / "notebooks" / "04_generator.ipynb"
ENCODER = ROOT / "notebooks" / "05_encoder.ipynb"
F57V = ROOT / "notebooks" / "06_f57v.ipynb"


def run_notebook(notebook, out):
    """Исполнить ноутбук в этом процессе и записать результат."""
    nb = nbformat.read(notebook, as_version=4)
    client = NotebookClient(
        nb, timeout=10, startup_timeout=10, kernel_name="python3",
        shutdown_kernel="immediate",
        resources={"metadata": {"path": str(ROOT)}})
    client.execute()
    nbformat.write(nb, out)
    return nb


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
    def test_extra_ky_coarsens_qoky(self):
        voc = {"qo": {"core": "qo"}}
        units = V.learned_units(voc)
        self.assertIn(("qo", "ky"),
                      V.coarsest_decompositions("qoky", units))
    def test_extra_eky_coarsens_cheeky(self):
        voc = {"che": {"core": "che"}}
        units = V.learned_units(voc)
        self.assertIn(("che", "eky"),
                      V.coarsest_decompositions("cheeky", units))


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


class TestSimilarWords(unittest.TestCase):
    """Похожие формы ищутся по вхождению слова/слога, а не по контексту."""

    def test_containing_returns_only_matches_by_frequency(self):
        rows = V.containing("pch", limit=10)
        self.assertTrue(rows)
        for word, _ in rows:
            self.assertIn("pch", word)
        self.assertEqual([n for _, n in rows],
                         sorted((n for _, n in rows), reverse=True))

    def test_card_shows_similar_block(self):
        h = V.word_card_html("pchedy", syllables=("p", "ch", "edy"))
        self.assertIn("Похожие слова", h)
        self.assertIn("содержат слово", h)
        self.assertIn("содержат слог", h)

class TestAmbiguity(unittest.TestCase):
    """Спорные разборы: только несравнимые варианты, решение — отдельно."""

    def test_daiin_has_coarse_reading(self):
        units = V.learned_units()
        variants = V.coarsest_decompositions("daiin", units)
        self.assertIn(("da", "iin"), variants)
        self.assertNotIn(("d", "a", "i", "in"), variants)

    def test_chedy_has_two_incomparable(self):
        units = V.learned_units()
        variants = V.coarsest_decompositions("chedy", units)
        self.assertEqual(set(variants), {("ch", "edy"), ("che", "dy")})
        # измельчение не должно попадать в спор
        self.assertNotIn(("ch", "e", "dy"), variants)

    def test_save_and_remove_decision(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "decompositions.tsv"
            V.save_decision("chedy", ("ch", "edy"), "тест", path=path)
            self.assertEqual(V.decisions(path)["chedy"]["decomposition"], "ch·edy")
            rows = V.ambiguity_rows(min_frequency=1, include_decided=True,
                                    decisions_path=path, limit=10)
            self.assertTrue(any(r["word"] == "chedy" and r["decided"] == "ch·edy"
                                for r in rows))
            self.assertTrue(V.remove_decision("chedy", path=path))
            self.assertNotIn("chedy", V.decisions(path))

    def test_decision_must_join_to_word(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "decompositions.tsv"
            with self.assertRaises(ValueError):
                V.save_decision("chedy", ("ch", "dy"), path=path)

    def test_stats_count_decided(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "decompositions.tsv"
            st = V.ambiguity_stats(decisions_path=path)
            self.assertGreater(st["types"], 0)
            self.assertEqual(st["decided"], 0)
            V.save_decision("chedy", ("ch", "edy"), path=path)
            st = V.ambiguity_stats(decisions_path=path)
            self.assertEqual(st["decided"], 1)


class TestFragments(unittest.TestCase):
    """Слишком мелкая нарезка: детектор и безопасное укрупнение статьи."""

    def _vocab(self, tmp):
        path = Path(tmp) / "vocabulary.tsv"
        path.write_text(
            "type\tprefix\tcore\tending\tmeaning\tconfidence\tsource\tpages\tupdated\n"
            "daiin\td\ta\tiin\tтрава\tguess\tюнит-тест\t\t2026-01-01T00:00:00Z\n"
            "da\t\tda\t\t\tunknown\t\t\t2026-01-01T00:00:00Z\n"
            "iin\t\tiin\t\t\tunknown\t\t\t2026-01-01T00:00:00Z\n",
            encoding="utf-8")
        return path

    def test_detects_refinement(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._vocab(tmp)
            rows = V.fragmented_entries(path=path)
        by_word = {r["word"]: r for r in rows}
        self.assertIn("daiin", by_word)
        self.assertEqual(by_word["daiin"]["target"], ("da", "iin"))
        self.assertEqual(by_word["daiin"]["current"], ("d", "a", "iin"))

    def test_coarsen_preserves_meaning(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._vocab(tmp)
            V.coarsen_entry("daiin", ("da", "iin"), path=path)
            entry = V.vocabulary(path)["daiin"]
            self.assertEqual((entry["prefix"], entry["core"], entry["ending"]),
                             ("da", "", "iin"))
            self.assertEqual(entry["meaning"], "трава")
            self.assertEqual(entry["confidence"], "guess")
            self.assertEqual(V.fragmented_entries(path=path), [])

    def test_coarsen_must_join(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._vocab(tmp)
            with self.assertRaises(ValueError):
                V.coarsen_entry("daiin", ("d", "x"), path=path)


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

    def test_unresolved_are_not_decomposable_and_sorted(self):
        rows = V.unresolved(limit=10, voc={})
        self.assertTrue(rows)
        self.assertEqual([n for _, n in rows], sorted((n for _, n in rows),
                                                      reverse=True))
        units = V.learned_units({})
        for word, _ in rows:
            self.assertIsNone(V.decompose(word, units), word)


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
    def test_dictionary_notebook_runs(self):
        """ADR-0013: ноутбук исполняется без ошибок (дымовой прогон)."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "executed.ipynb"
            nb = run_notebook(NOTEBOOK, out)
        errors = [o for cell in nb.cells
                  for o in cell.get("outputs", []) if o.get("output_type") == "error"]
        self.assertEqual(errors, [], f"ошибки в ячейках: {errors}")


class TestTypos(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "vocabulary.tsv"

    def tearDown(self):
        self.tmp.cleanup()

    def test_layout_fix(self):
        self.assertEqual(V.layout_fix("chу"), "che")

    def test_repair_entry(self):
        V.save_entry("cheody", "chу", "o", "dy", path=self.path)
        issues = V.vocabulary_issues(self.path)
        self.assertEqual([i["word"] for i in issues], ["cheody"])
        self.assertEqual(issues[0]["suggestion"]["prefix"], "che")
        V.repair_entry("cheody", self.path)
        self.assertEqual(V.vocabulary(self.path)["cheody"]["prefix"], "che")
        self.assertEqual(V.vocabulary_issues(self.path), [])

    def test_repair_all(self):
        V.save_entry("cheody", "chу", "o", "dy", path=self.path)
        V.save_entry("daiin", "da", "", "iin", path=self.path)
        self.assertEqual(V.repair_all(self.path), 1)
        self.assertEqual(V.vocabulary(self.path)["cheody"]["prefix"], "che")
        self.assertEqual(V.vocabulary(self.path)["daiin"]["prefix"], "da")


class TestJars(unittest.TestCase):
    """ADR-0011: подпись банки сводится к слову одной операцией."""

    def test_labels(self):
        labels = V.jar_labels()
        self.assertEqual(len(labels), 42)
        self.assertEqual(len({r["label"] for r in labels}), 42)

    def test_prefix_removed(self):
        rows = V.match_label("oldar")
        self.assertTrue(rows)
        self.assertIn(("dar", "−префикс ol"), [(r["base"], r["operation"]) for r in rows])
        self.assertTrue(rows[0]["readings"])

    def test_suffix_removed(self):
        rows = V.match_label("dary")
        self.assertTrue(rows)
        self.assertIn(("dar", "−суффикс y"), [(r["base"], r["operation"]) for r in rows])

    def test_unmatched_is_empty(self):
        self.assertEqual(V.match_label("otorchety"), [])

    def test_otorchety_can_be_compound(self):
        comps = V.compound_splits("otorchety")
        self.assertTrue(comps)
        self.assertEqual((comps[0]["left"], comps[0]["right"]), ("otor", "chety"))

    def test_two_edit_candidate_for_unmatched(self):
        rows = V.two_edit_candidates("okoraldy")
        self.assertTrue(rows)
        self.assertIn("okaldy", [r["base"] for r in rows])
        self.assertEqual(rows[0]["edits"], 2)
        self.assertTrue(rows[0]["operation"].startswith("2 правки"))

    def test_alternatives_prefer_compound_then_two_edits(self):
        rows = V.alternatives("otorchety")
        self.assertTrue(rows)
        self.assertEqual(rows[0]["kind"], "compound")

    def test_alternatives_keep_single_mutation(self):
        rows = V.alternatives("oldar")
        self.assertTrue(rows)
        self.assertEqual(rows[0]["base"], "dar")

    def test_compound_candidate_can_be_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "jar_interpretations.tsv"
            V.ensure_interpretations(path)
            cand = V.compound_candidates("otorchety")[0]
            V.save_interpretation("otorchety", cand["base"], cand["operation"],
                                  cand["readings"][0][0], path=path)
            self.assertEqual(V.interpretations(path)["otorchety"]["base"], "otor+chety")

    def test_interpretation_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "jar_interpretations.tsv"
            V.ensure_interpretations(path)
            V.save_interpretation("oldar", "dar", "−префикс ol", "d·ar",
                                  path=path)
            self.assertEqual(V.interpretations(path)["oldar"]["base"], "dar")
            V.remove_interpretation("oldar", path)
            self.assertEqual(V.interpretations(path), {})


class TestJarsNotebook(unittest.TestCase):
    def test_jars_notebook_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "executed.ipynb"
            nb = run_notebook(JARS, out)
        errors = [o for cell in nb.cells
                  for o in cell.get("outputs", []) if o.get("output_type") == "error"]
        self.assertEqual(errors, [], f"ошибки в ячейках: {errors}")


class TestAmbiguityNotebook(unittest.TestCase):
    def test_ambiguity_notebook_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "executed.ipynb"
            nb = run_notebook(AMBIGUITY, out)
        errors = [o for cell in nb.cells
                  for o in cell.get("outputs", []) if o.get("output_type") == "error"]
        self.assertEqual(errors, [], f"ошибки в ячейках: {errors}")


class TestRoots(unittest.TestCase):
    def test_images_are_available(self):
        images = V.image_files()
        self.assertGreaterEqual(len(images), 200)
        self.assertIn("001.jpg", images)
        self.assertIn("yale-1037112.jpg", images)

    def test_prefilled_yale_box(self):
        box = V.jar_box("otorchety")
        self.assertEqual(box["image"], "yale-1037112.jpg")
        self.assertAlmostEqual(float(box["x"]), 21.59, places=1)
        self.assertEqual(V.image_for_page("f88r"), "yale-1037112.jpg")
        self.assertIn("yale-pages/yale-1037112.jpg", V.image_src("yale-1037112.jpg"))

    def test_astrid_order_fallback(self):
        self.assertEqual(V.image_for_page("f4v"), "010.jpg")
        self.assertEqual(V.image_order()["f88r"], "161.jpg")

    def test_overlay_draws_red_box(self):
        html = V.overlay_html("001.jpg", {"x": "10", "y": "20", "w": "30", "h": "5"})
        self.assertIn("/files/data/third_party/voynich-images/001.jpg", html)
        self.assertIn("border:3px solid #d62728", html)
        self.assertIn("left:10.00%", html)

    def test_word_crops_have_boxes(self):
        self.assertGreaterEqual(len(V.word_boxes()), 8000)
        rows = V.crop_occurrences("otor", "f88r")
        self.assertTrue(rows)
        self.assertEqual(rows[0]["text"], "otor")
        html = V.word_crops_html("otor", "f88r")
        self.assertIn("v-crop", html)
        self.assertIn("yale-pages/", html)

    def test_word_boxes_on_page(self):
        boxes = V.word_boxes_on_page("otor", "f88r")
        self.assertTrue(boxes)
        # ячейки рамки разнотипны (строки-проценты, номера строк): для проверки
        # приводим их к Any, чтобы не спорить с типажом dict[str, object]
        box: dict[str, Any] = boxes[0]
        self.assertIn("image", box)
        self.assertGreater(float(box["w"]), 0)
        html = V.overlay_boxes_html(box["image"], boxes, height="720px")
        self.assertIn("border:3px solid #d62728", html)
        self.assertIn("v-lens", html)

    def test_one_image_has_several_page_bindings(self):
        self.assertEqual(V.pages_for_image("yale-1006251.jpg"), ["f102r1", "f102r2"])
        self.assertEqual(V.pages_for_image("yale-1006233.jpg"), ["f88v", "f89r1", "f89r2"])

    def test_approx_box_is_yellow_and_captioned(self):
        box = V.jar_box("korainy")
        self.assertTrue(box)
        html = V.overlay_html(box["image"], box, caption="korainy")
        self.assertIn("#f0c000", html)
        self.assertIn("v-box-label", html)
        self.assertIn("korainy", html)

    def test_foldout_panel(self):
        panel = V.foldout_panel("f89r2")
        self.assertEqual(panel["image"], "yale-1006233.jpg")
        self.assertGreater(float(panel["w"]), 0)
        html = V.overlay_boxes_html("yale-1006233.jpg", [], panel=panel)
        self.assertIn("yale-1006233.jpg", html)
        self.assertIn("overflow:hidden", html)

    def test_overlay_has_magnifier(self):
        html = V.overlay_html("001.jpg", None, height="720px")
        self.assertIn("v-lens", html)
        self.assertIn("vLensMove", html)
        self.assertIn("height:720px", html)

    def test_eva_overlay_has_magnifier(self):
        rows = V.labels_on_page("f101v")
        html = V.overlay_eva_html("179.jpg", rows[8:9], total=len(rows), index=8)
        self.assertIn("v-lens", html)
        self.assertIn("vLensMove", html)
        self.assertIn("soraly", html)
        self.assertNotIn("sairaly", html)

    def test_candidate_bases_and_pages(self):
        bases = V.candidate_bases("otorchety")
        self.assertIn("otor+chety", bases)
        pages = V.candidate_pages("otor")
        self.assertTrue(pages)
        self.assertIn("page", pages[0])

class TestRootsNotebook(unittest.TestCase):
    def test_crops_have_magnifier(self):
        """У лупы на кропах контейнер не обрезает её (overflow)."""
        row = V.crop_occurrences("odory", "f89r2")[0]
        html = V.word_crop_html(row, width=560)
        self.assertIn("v-crop-wrap", html)
        self.assertIn("vLensMove", html)
        region = V.region_crop_html("yale-1006233.jpg", [{"x": 61, "y": 12, "w": 10, "h": 4}],
                                    width=560, aspect=2.4)
        self.assertIn("v-crop-wrap", region)
        self.assertIn("v-lens", region)
        full = V.region_crop_html("yale-1006233.jpg", [{"x": 61, "y": 12, "w": 10, "h": 4}],
                                  width=560, aspect=2.4, eva="saloiinsheol",
                                  full_height=True, caption="окрестность")
        self.assertIn("v-eva-word", full)
        self.assertIn("saloiinsheol", full)
        self.assertRegex(full, r"height:10\d\d\.\dpx")

    def _run(self, notebook):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "executed.ipynb"
            nb = run_notebook(notebook, out)
        errors = [o for cell in nb.cells
                  for o in cell.get("outputs", []) if o.get("output_type") == "error"]
        self.assertEqual(errors, [], f"ошибки в ячейках: {errors}")

    def test_jars_roots_notebook_runs(self):
        self._run(JARS_ROOTS)

    def test_objects_roots_notebook_runs(self):
        self._run(ROOTS)

    def test_generator_notebook_runs(self):
        self._run(GENERATOR)

    def test_encoder_notebook_runs(self):
        self._run(ENCODER)

    def test_f57v_notebook_runs(self):
        self._run(F57V)


if __name__ == "__main__":
    unittest.main()
