"""L4b: целевые числа рукописи живут только в scripts/lib/canon.py.

Ловит появление в любом скрипте «своих» копий эталона — именно из-за них
проект дважды жил на двух наборах чисел.
"""
import os
import re
import unittest
from typing import ClassVar

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALLOWED = {os.path.join("scripts", "lib", "core", "canon.py"),
           os.path.join("scripts", "lib", "core", "metrics.py")}  # metrics: резервный REF без импорта
PAT = re.compile(r"""["']?types["']?\s*[:=]\s*7045""")


class TestNoMagicTargets(unittest.TestCase):
    def test_scripts(self):
        bad = []
        for base, _dirs, files in os.walk(os.path.join(ROOT, "scripts")):
            for f in files:
                if not f.endswith(".py"):
                    continue
                p = os.path.join(base, f)
                rel = os.path.relpath(p, ROOT)
                if rel in ALLOWED:
                    continue
                txt = open(p, encoding="utf-8", errors="ignore").read()
                if PAT.search(txt):
                    bad.append(rel)
        self.assertEqual(bad, [], "свои копии эталона (импортируйте canon/target): {}".format(", ".join(sorted(bad))))


class TestNoDuplicatedLists(unittest.TestCase):
    """L4c: MAP и списки корпусов живут только в lib (canon.py / corpora.py)."""

    ALLOWED: ClassVar[set[str]] = {os.path.join("scripts", "lib", "core", "canon.py"),
               os.path.join("scripts", "lib", "out", "corpora.py"),
               os.path.join("scripts", "lib", "core", "metrics.py")}
    PAT: ClassVar[list] = [re.compile(r"^MAP\s*=\s*\[", re.MULTILINE),
           re.compile(r"^(FILES|CORPORA)\s*=\s*\[", re.MULTILINE)]

    def test_lists(self):
        bad = []
        for base, _dirs, files in os.walk(os.path.join(ROOT, "scripts")):
            for f in files:
                if not f.endswith(".py"):
                    continue
                p = os.path.join(base, f)
                rel = os.path.relpath(p, ROOT)
                if rel in self.ALLOWED:
                    continue
                txt = open(p, encoding="utf-8", errors="ignore").read()
                for pat in self.PAT:
                    if pat.search(txt):
                        bad.append(rel)
                        break
        self.assertEqual(bad, [], "свои копии MAP/списка корпусов: {}".format(", ".join(sorted(set(bad)))))


class TestNoLocalTableCode(unittest.TestCase):
    """L4d: список мерок, подписи и форматы — только в lib/tables.py."""

    ALLOWED: ClassVar[set[str]] = {os.path.join("scripts", "lib", "out", "tables.py")}
    PAT: ClassVar[list] = [re.compile(r"^(METRICS|HEAD|FMT)\s*=\s*[\[{]", re.MULTILINE),
           re.compile(r'\| корпус \| типы')]

    def test_tables(self):
        bad = []
        for base, _dirs, files in os.walk(os.path.join(ROOT, "scripts")):
            for f in files:
                if not f.endswith(".py"):
                    continue
                p = os.path.join(base, f)
                rel = os.path.relpath(p, ROOT)
                if rel in self.ALLOWED:
                    continue
                txt = open(p, encoding="utf-8", errors="ignore").read()
                if any(pat.search(txt) for pat in self.PAT):
                    bad.append(rel)
        self.assertEqual(bad, [], "своё оформление таблиц (импортируйте tables): {}".format(", ".join(sorted(bad))))


class TestNoLocalInventories(unittest.TestCase):
    """L4e/L4f: инвентари слогов и формула метрик — только в lib/."""

    def test_inventories(self):
        pat = re.compile(r"^(ONS_FULL|ONS|COD|CODAS|ONSETS|MULTI|VOW|PRE|CORE|SUF|NUCLEI|ARROWS|RHYMES|RC|SYL|TABLE_START|AVOID_START|NAMES)\s*=\s*[\[\{]")
        allowed = {os.path.join("scripts", "lib", "text", "inventory.py"),
                   os.path.join("scripts", "lib", "text", "syllables.py")}
        bad = []
        for base, _d, files in os.walk(os.path.join(ROOT, "scripts")):
            for f in files:
                if not f.endswith(".py"):
                    continue
                p = os.path.join(base, f)
                rel = os.path.relpath(p, ROOT)
                if rel in allowed:
                    continue
                if any(pat.match(ln) for ln in open(p, encoding="utf-8", errors="ignore")) :
                    bad.append(rel)
        self.assertEqual(bad, [], "свои инвентари слогов (импортируйте inventory): {}".format(", ".join(sorted(bad))))

    def test_metrics_definition(self):
        allowed = {os.path.join("scripts", "lib", "core", "metrics.py"),
                   os.path.join("scripts", "experiments", "attacks", "attack.py")}
        bad = []
        for base, _d, files in os.walk(os.path.join(ROOT, "scripts")):
            for f in files:
                if not f.endswith(".py"):
                    continue
                rel = os.path.relpath(os.path.join(base, f), ROOT)
                if rel in allowed:
                    continue
                if re.search(r"^def metrics\(", open(os.path.join(base, f),
                                                     encoding="utf-8",
                                                     errors="ignore").read(), re.MULTILINE):
                    bad.append(rel)
        self.assertEqual(bad, [], "свои формулы метрик (импортируйте metrics): {}".format(", ".join(sorted(bad))))


class TestNoBootstrap(unittest.TestCase):
    """L1: блок _scripts_root() в скриптах больше не нужен — путь даёт пакет."""

    PAT = re.compile(r"def _scripts_root|_SCRIPTS = _scripts_root\(\)")

    def test_no_bootstrap(self):
        bad = []
        for base, _d, files in os.walk(os.path.join(ROOT, "scripts")):
            if "__pycache__" in base:
                continue
            for f in files:
                if f.endswith(".py") and self.PAT.search(
                        open(os.path.join(base, f), encoding="utf-8",
                             errors="ignore").read()):
                    bad.append(os.path.relpath(os.path.join(base, f), ROOT))
        self.assertEqual(bad, [], "уберите _scripts_root(): запускайте через -m "
                                  "scripts.<путь>: {}".format(", ".join(sorted(bad))))


class TestNoDataPaths(unittest.TestCase):
    """L4g: в скриптах не должно быть строковых путей к data/ — только corpus.path()."""

    PAT = re.compile(r'^[A-Z][A-Z0-9_]*\s*=\s*"data/')

    def test_no_data_strings(self):
        bad = []
        for base, _d, files in os.walk(os.path.join(ROOT, "scripts")):
            if "__pycache__" in base:
                continue
            for f in files:
                if not f.endswith(".py"):
                    continue
                p = os.path.join(base, f)
                if any(self.PAT.match(ln) for ln in open(p, encoding="utf-8", errors="ignore")):
                    bad.append(os.path.relpath(p, ROOT))
        self.assertEqual(bad, [], "пути к данным — через corpus.path(): {}".format(", ".join(sorted(bad))))


class TestCorpusNameConstants(unittest.TestCase):
    """L4h: имена файлов данных не пишутся строками — только corpus.<ИМЯ>."""

    PAT = re.compile(r'corpus\.(?:path|file)\("([^"]+\.(?:txt|jsonl|tsv|json|parquet))"\)')

    def test_no_literal_filenames(self):
        bad = []
        for base, _d, files in os.walk(os.path.join(ROOT, "scripts")):
            if "__pycache__" in base:
                continue
            for f in files:
                if not f.endswith(".py") or f == "corpus.py":
                    continue
                p = os.path.join(base, f)
                for i, ln in enumerate(open(p, encoding="utf-8", errors="ignore"), 1):
                    m = self.PAT.search(ln)
                    if m:
                        bad.append("%s:%d %s" % (os.path.relpath(p, ROOT), i, m.group(1)))
        self.assertEqual(bad, [], "имена файлов — через corpus.<ИМЯ>: " + ", ".join(bad[:8]))


class TestNamedRegexes(unittest.TestCase):
    """L4i: повторяющиеся регулярки — из regexes.py, а не литералом на месте."""

    PAT = re.compile(r're\.(?:sub|findall|search)\(\s*r"(?:<\[\^>\]\*>|\\\[\[\^\\\]\]\*\\\]|\[\^a-zA-Z\.\])"')
    ALLOW: ClassVar[set[str]] = {"scripts/lib/text/regexes.py"}

    def test_no_repeated_literals(self):
        bad = []
        for base, _d, files in os.walk(os.path.join(ROOT, "scripts")):
            if "__pycache__" in base:
                continue
            for f in files:
                if not f.endswith(".py"):
                    continue
                rel = os.path.relpath(os.path.join(base, f), ROOT)
                if rel in self.ALLOW:
                    continue
                txt = open(os.path.join(base, f), encoding="utf-8", errors="ignore").read()
                if self.PAT.search(txt):
                    bad.append(rel)
        self.assertEqual(bad, [], "регулярки — из regexes.py: " + ", ".join(sorted(bad)))


class TestNoHardcodedReference(unittest.TestCase):
    """L4j: эталонные числа не пишутся в скриптах — только из canon.py/tables.py."""

    NUM = re.compile(r"\b(7045|7121|8\.23|12\.78|35\.6|1\.667|1\.670|0\.171|0\.164)\b")
    ALLOW: ClassVar[set[str]] = {"lib/core/canon.py", "lib/out/tables.py", "lib/core/target.py"}

    def test_no_reference_numbers(self):
        bad = []
        for base, _d, files in os.walk(os.path.join(ROOT, "scripts")):
            if "__pycache__" in base:
                continue
            for f in files:
                if not f.endswith(".py"):
                    continue
                rel = os.path.relpath(os.path.join(base, f), os.path.join(ROOT, "scripts"))
                if rel in self.ALLOW:
                    continue
                for i, ln in enumerate(open(os.path.join(base, f), encoding="utf-8", errors="ignore"), 1):
                    code = re.sub(r"#.*$", "", ln)          # комментарий не считаем
                    if code.strip().startswith('"""') or code.strip().startswith('#'):
                        continue
                    if self.NUM.search(code):
                        bad.append("%s:%d" % (rel, i))
        self.assertEqual(bad, [], "эталон — из canon.py: " + ", ".join(bad[:8]))


class TestResultsRegistry(unittest.TestCase):
    """L4k: записи результатов — через results.py, а не строкой `results/...`."""

    PAT = re.compile(r'["\']results/')

    def test_no_results_literals(self):
        bad = []
        for base, _d, files in os.walk(os.path.join(ROOT, "scripts")):
            if "__pycache__" in base:
                continue
            for f in files:
                if not f.endswith(".py"):
                    continue
                rel = os.path.relpath(os.path.join(base, f), os.path.join(ROOT, "scripts"))
                if rel in ("lib/out/results.py",):
                    continue
                for i, ln in enumerate(open(os.path.join(base, f), encoding="utf-8", errors="ignore"), 1):
                    code = re.sub(r"#.*$", "", ln)
                    if self.PAT.search(code):
                        bad.append("%s:%d" % (rel, i))
        self.assertEqual(bad, [], "записи — через results.py: " + ", ".join(bad[:8]))


class TestRawNames(unittest.TestCase):
    """L4l: имена сырых выгрузок — константы results.RAW_*, а не строки."""

    PAT = re.compile(r'raw_path\(\s*["\']')

    def test_no_raw_literals(self):
        bad = []
        for base, _d, files in os.walk(os.path.join(ROOT, "scripts")):
            if "__pycache__" in base:
                continue
            for f in files:
                if not f.endswith(".py"):
                    continue
                rel = os.path.relpath(os.path.join(base, f), os.path.join(ROOT, "scripts"))
                if rel == "lib/out/results.py":
                    continue
                for i, ln in enumerate(open(os.path.join(base, f), encoding="utf-8", errors="ignore"), 1):
                    if self.PAT.search(re.sub(r"#.*$", "", ln)):
                        bad.append("%s:%d" % (rel, i))
        self.assertEqual(bad, [], "имена выгрузок — results.RAW_*: " + ", ".join(bad[:8]))


class TestRecords(unittest.TestCase):
    """L5: записи в results/data — валидные и одного формата."""

    def test_records_schema(self):
        import glob
        import json
        files = glob.glob(os.path.join(ROOT, "results", "data", "*.json"))
        for p in files:
            with open(p, encoding="utf-8") as f:
                rec = json.load(f)
            name = os.path.basename(p)
            self.assertEqual(rec.get("schema"), 1, name + ": schema")
            self.assertIn("columns", rec, name)
            self.assertIn("rows", rec, name)
            from scripts.lib.out import results as R
            self.assertIn(rec["name"], R.RECORDS, name + ": имя не в results.RECORDS")
            keys = {c["key"] for c in rec["columns"]}
            for row in rec["rows"]:
                self.assertTrue(set(row) <= keys, name + ": колонка вне схемы")


class TestOutputs(unittest.TestCase):
    """L6: в строгих каталогах нет незарегистрированных файлов."""

    def test_no_unknown_outputs(self):
        from scripts.lib.out import outputs
        self.assertEqual(outputs.audit(), [],
                         "файлы вне инвентаря outputs.KNOWN")


class TestCanonDoc(unittest.TestCase):
    """L4l: числа в документации — проекция canon.py; приёмка — по коридору ядра."""

    def test_index_matches_canon(self):
        from scripts.tools import canon_doc
        for path in canon_doc.DOCS:
            self.assertEqual(canon_doc.current_block(canon_doc.read_doc(path)),
                             canon_doc.render(),
                             f"{path} разошёлся с canon.py; "
                             "прогоните canon_doc --write")

    def test_acceptance_uses_core_band(self):
        from unittest import mock

        from scripts.lib.core import canon, metrics, target
        m = dict(canon.GLYPH)
        m["hapax"] = 81.7   # внутри полного разброса (66,4–83,4), вне ядра (67,4–72,4)
        with mock.patch.object(metrics, "metrics", return_value=m):
            r = target.check(["a"], glyphs=False)
        self.assertEqual(r["failed"], ["hapax"],
                         "check() обязан принимать по CORE_BAND, а не по SPREAD")

    def test_no_stale_corridor(self):
        import glob
        import os

        from scripts import REPO
        names = ["README.md", "SUMMARY.md", "RESULTS.md", "docs/mechanisms/second-device.md",
                 "TESTING.md", "AGENTS.md", "AUDIT.md", "TODO.md"]
        paths = [os.path.join(REPO, n) for n in names]
        paths += glob.glob(os.path.join(REPO, "docs", "**", "*.md"), recursive=True)

        bad = [os.path.relpath(p, REPO) for p in paths
               if os.path.isfile(p) and "11,77" in open(p, encoding="utf-8").read()]
        self.assertEqual(bad, [], "устаревший коридор продолжений 11,77–16,09: "
                                  + ", ".join(bad))
