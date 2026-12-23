"""Tests for add_java.py's injected Java tabs.

Run: python3 -m unittest scripts.test_add_java (from the repo root).
The script itself runs at import time, so it is exercised as a subprocess
in --check mode, which writes nothing.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

BASE = pathlib.Path(__file__).resolve().parent.parent


class AddJavaTest(unittest.TestCase):
    def test_index_is_up_to_date_with_injection(self):
        result = subprocess.run(
            [sys.executable, str(BASE / "scripts" / "add_java.py"), "--check"],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("up to date", result.stdout)

    def test_injected_loader_handles_failure_and_dedupes(self):
        html = (BASE / "index.html").read_text()
        # A failed question-data fetch must say so (and allow retry by
        # reopening the tab), not leave a blank list with an unhandled
        # rejection; concurrent tab clicks share one in-flight fetch.
        self.assertIn("Could not load Java questions", html)
        self.assertIn("JAVA_P", html)
        self.assertIn("if(!r.ok)throw new Error('HTTP '+r.status)", html)

    def test_orphan_injection_marker_fails_without_writing(self):
        # Deleting <!--JAVA-END--> used to leave the old injection in
        # place and add a second copy (duplicate tabs/ids) on re-run.
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            (base / "scripts").mkdir()
            (base / "data").mkdir()
            shutil.copy(BASE / "scripts" / "add_java.py",
                        base / "scripts" / "add_java.py")
            for name in ("java-coding.json", "java-output.json"):
                shutil.copy(BASE / "data" / name, base / "data" / name)
            broken = (BASE / "index.html").read_text().replace(
                "<!--JAVA-END-->", "")
            (base / "index.html").write_text(broken)
            result = subprocess.run(
                [sys.executable, str(base / "scripts" / "add_java.py")],
                capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0,
                                result.stdout + result.stderr)
            self.assertIn("mismatched injection markers", result.stderr)
            self.assertEqual((base / "index.html").read_text(), broken)

    def test_copy_question_uses_sample_input_output_fields(self):
        html = (BASE / "index.html").read_text()
        # PROBS tests are {sample, input, output} objects, so indexing
        # them as p.tests[j][0] copies "undefined" sample I/O.
        self.assertIn("p.tests[j].input", html)
        self.assertIn("p.tests[j].output", html)
        self.assertNotIn("p.tests[j][0]", html)
        self.assertNotIn("p.tests[j][1]", html)

    def test_judge_credits_the_problem_that_was_submitted(self):
        html = (BASE / "index.html").read_text()
        # Prev/Next/select stay enabled while tests run, so using the
        # live `cur` on completion would mark whichever problem the
        # user navigated to as solved and paint results onto it.
        self.assertIn("const judged=cur", html)
        self.assertIn("done[judged]=1", html)
        self.assertIn("go(${judged+1})", html)
        self.assertIn("if(cur===judged)", html)
        self.assertNotIn("done[cur]=1", html)


if __name__ == "__main__":
    unittest.main()
