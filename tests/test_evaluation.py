import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import evaluate_rake
import optimize_rake
import rake
import test_data


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)

    def document(self, name, text, reference, encoding="utf-8"):
        (self.directory / (name + ".txt")).write_text(text, encoding=encoding)
        (self.directory / (name + ".key")).write_text(reference, encoding=encoding)

    def run_cli(self, command, top=10, status=0):
        script = Path(rake.__file__).parent / (command + "_rake.py")
        result = subprocess.run(
            [sys.executable, "-B", str(script), str(self.directory), str(top)],
            capture_output=True, text=True, cwd=self.directory, timeout=15,
        )
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout if not status else result.stderr

    def test_no_predictions_and_all_zero_grid(self):
        self.document("empty", "watermelon. watermelon.", "plum")
        self.assertIn("Precision 0.0 Recall 0.0 F-Measure 0.0", self.run_cli("evaluate"))
        output = self.run_cli("optimize")
        self.assertIn("Best result at 0.0", output)
        self.assertIn("min_keyword_frequency 1", output)

    def test_commands_use_same_macro_f1_when_top_exceeds_number_returned(self):
        self.document("one", "mercury. " * 4, "mercury\nmars")
        self.document("two", "mercury. venus. " * 4, "mercury")
        self.assertIn("Precision 75.0 Recall 75.0 F-Measure 66.67", self.run_cli("evaluate"))
        self.assertIn("5 3 4 \t 66.67", self.run_cli("optimize"))

    def test_cached_grid_matches_independent_extractions_including_tied_scores(self):
        self.document("one", "bright planet. mercury. mercury. " * 2, "mercury\nmars")
        self.document("two", "mercury. venus. " * 4, "venus")
        docs = test_data.read_data(self.directory)
        method = rake.Rake.run_with_counts
        with patch.object(rake.Rake, "run_with_counts", autospec=True, side_effect=method) as rank:
            results = list(optimize_rake.search(docs, 1))
            self.assertEqual(len(results), 90)
            self.assertEqual(rank.call_count, 15 * len(docs))
        for params, score in results:
            extractor = rake.Rake(evaluate_rake.STOPLIST, *params)
            expected = 0.0
            for doc in docs.values():
                top = extractor.run(doc.text)[:1]
                if top and top[0][0] in doc.keywords:
                    expected += 2 / (1 + len(doc.keywords))
            self.assertAlmostEqual(score, expected * 100 / len(docs))

    def test_utf8_and_latin1_labels_are_canonical_and_distinct(self):
        self.document("legacy", "école. " * 4, "ÉCOLE\t1\n", "latin-1")
        self.document("modern", "E\u0301COLE. École. " * 2,
                      "ÉCOLE\n  e\u0301cole \t2\n", "utf-8-sig")
        (self.directory / "unrelated.txt").mkdir()
        (self.directory / "extra.key").write_text("extra", encoding="utf-8")
        self.assertIn("Precision 100.0 Recall 100.0 F-Measure 100.0", self.run_cli("evaluate"))

    def test_invalid_cutoff_and_missing_or_empty_references(self):
        self.assertIn("No .txt documents", self.run_cli("evaluate", status=2))
        self.assertIn("positive integer", self.run_cli("optimize", top=0, status=2))
        (self.directory / "one.txt").write_text("hello", encoding="utf-8")
        self.assertIn("one.key", self.run_cli("evaluate", status=2))
        self.document("one", "hello", "  \n")
        self.assertIn("No reference keywords", self.run_cli("optimize", status=2))
