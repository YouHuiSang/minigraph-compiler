"""Tests. Run with:  python3 -m unittest discover -s tests

tests/golden/  expected outputs written by hand from the spec: the spec section 3 example
               (all five outputs) and selected outputs of tests/cases/ok_*.mg.
tests/cases/   one file per scenario (regenerate with tests/make_cases.py). Each file ends
               with "# expect: ok" or with one "# expect: L:C: error[CODE]: message" line
               per expected error. Files that cannot carry a comment are in NO_COMMENT.
tests/fuzz.py  grammar-based mutation fuzzer; a short run is part of these tests.
"""

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from fuzz import fuzz

from minigraph.errors import LexError
from minigraph.lexer import Lexer
from minigraph.semantic import MAX_WEIGHT, weight_value
from minigraph.tokens import TokenKind as K

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "tests" / "cases"
GOLDEN = ROOT / "tests" / "golden"
RUN = ROOT / "run.sh"
PHASES = ("lex", "parse", "sema", "ir")
FIRST_FAILING_PHASE = {"LEX": 0, "PAR": 1, "SEM": 2}  # index into PHASES
NO_COMMENT = {
    "err_parse_empty_file.mg": ["1:1: error[PAR001]: expected GRAPH, found end of file"],
    "err_lex_garbage.mg": ["1:2: error[LEX002]: file is not valid UTF-8 text"],
    "err_lex_bad_utf8_after_bom.mg": ["2:15: error[LEX002]: file is not valid UTF-8 text"],
    "ok_bom.mg": [],
}


def expectations(path: Path) -> list[str]:
    """[] means the file is valid; otherwise the expected stderr lines without the file name."""
    if path.name in NO_COMMENT:
        return NO_COMMENT[path.name]
    text = path.read_bytes().decode("utf-8")
    found = re.findall(r"^# expect: (.*)$", text, re.MULTILINE)
    return [] if found == ["ok"] else found


def run(phase: str, path: Path, *extra: str, env: dict | None = None):
    return subprocess.run([str(RUN), "--phase", phase, str(path), *extra],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=env, check=False)


class GoldenTests(unittest.TestCase):
    """Outputs must equal the hand-written expected files exactly."""

    def test_spec_example(self):
        src = GOLDEN / "example.mg"
        for phase, ext, extra in [("lex", "lex", ()), ("parse", "parse", ()),
                                  ("sema", "sema", ()), ("ir", "ir", ()),
                                  ("ir", "json", ("--json",))]:
            with self.subTest(output=ext):
                proc = run(phase, src, *extra)
                self.assertEqual((proc.returncode, proc.stderr), (0, ""))
                self.assertEqual(proc.stdout, (GOLDEN / f"example.{ext}").read_text("utf-8"))

    def test_valid_case_outputs(self):
        """Tab and \\r are 1 column; 007 -> 7; 0 and 2147483647 kept; DIRECTED is a name."""
        for name, phase in [("ok_tabs_crlf", "lex"), ("ok_tabs_crlf", "ir"),
                            ("ok_medium", "ir")]:
            with self.subTest(case=name, phase=phase):
                proc = run(phase, CASES / f"{name}.mg")
                self.assertEqual(proc.stdout, (GOLDEN / f"{name}.{phase}").read_text("utf-8"))

    def test_bom_is_removed(self):
        """ok_bom.mg must give exactly the same output as the same bytes without the BOM."""
        data = (CASES / "ok_bom.mg").read_bytes()
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"), "ok_bom.mg lost its BOM")
        with tempfile.TemporaryDirectory() as tmp:
            plain = Path(tmp) / "plain.mg"
            plain.write_bytes(data[3:])
            for phase in PHASES:
                with self.subTest(phase=phase):
                    self.assertEqual(run(phase, CASES / "ok_bom.mg").stdout,
                                     run(phase, plain).stdout)

    def test_json_ignored_outside_ir(self):
        proc = run("sema", GOLDEN / "example.mg", "--json")
        self.assertEqual(proc.stdout, (GOLDEN / "example.sema").read_text("utf-8"))


class CaseFileTests(unittest.TestCase):
    """Every file in tests/cases/, through ./run.sh."""

    def test_every_case_file(self):
        """Exit code, empty stdout/stderr, and every error line exactly."""
        for path in sorted(CASES.iterdir()):
            want = expectations(path)
            with self.subTest(case=path.name):
                proc = run("ir", path)
                if not want:
                    self.assertEqual((proc.returncode, proc.stderr), (0, ""))
                    continue
                self.assertEqual(proc.returncode, 2, proc.stderr)
                self.assertEqual(proc.stdout, "")
                got = [line.removeprefix(f"{path}:") for line in proc.stderr.splitlines()]
                self.assertEqual(got, want)

    def test_phases_stop_where_they_should(self):
        """--phase X runs only up to X: phases before the failing one exit 0, the rest exit 2."""
        for path in sorted(CASES.iterdir()):
            want = expectations(path)
            fail_at = FIRST_FAILING_PHASE[re.search(r"error\[([A-Z]+)", want[0]).group(1)] \
                if want else len(PHASES)
            for i, phase in enumerate(PHASES):
                with self.subTest(case=path.name, phase=phase):
                    self.assertEqual(run(phase, path).returncode, 0 if i < fail_at else 2)


class CLITests(unittest.TestCase):
    def test_missing_file(self):
        proc = run("lex", CASES / "does_not_exist.mg")
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(proc.stderr.strip(), f"{CASES / 'does_not_exist.mg'}: error[IO001]: "
                                              "cannot read file: No such file or directory")

    def test_directory(self):
        proc = run("lex", CASES)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("error[IO001]: cannot read file: Is a directory", proc.stderr)

    def test_bad_arguments(self):
        proc = subprocess.run([str(RUN), "--phase", "bogus", "x"],
                              capture_output=True, text=True, check=False)
        self.assertEqual((proc.returncode, proc.stdout), (2, ""))

    @unittest.skipIf(os.name == "nt", "non-UTF-8 file names only exist on POSIX")
    def test_non_utf8_file_name(self):
        """A file name that is not valid UTF-8 must still give exit 2, not a traceback."""
        proc = run("lex", CASES / os.fsdecode(b"no_such_\xff.mg"))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("error[IO001]", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)

    def test_ascii_terminal(self):
        """Non-ASCII output (tree symbols, '서') must not crash on an ASCII terminal."""
        env = {**os.environ, "PYTHONIOENCODING": "ascii"}
        proc = run("parse", GOLDEN / "example.mg", env=env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("├──", proc.stdout)
        proc = run("ir", CASES / "err_lex_hangul.mg", env=env)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("'서'", proc.stderr)

    def test_every_documented_code_is_produced(self):
        """docs/errors.md must not list a code that no test triggers."""
        doc = (ROOT / "docs" / "errors.md").read_text("utf-8")
        documented = set(re.findall(r"\b([A-Z]{3}\d{3})\b", doc))
        produced = {"IO001"}
        for path in CASES.iterdir():
            produced |= {m for e in expectations(path) for m in re.findall(r"error\[(\w+)\]", e)}
        self.assertEqual(documented - produced, set())


class UnitTests(unittest.TestCase):
    def test_lexer_order_and_positions(self):
        toks = Lexer("A\t-- B 1.5 ->").tokenize()
        self.assertEqual([t.kind for t in toks],
                         [K.ID, K.EDGE, K.ID, K.DECIMAL, K.ARROW, K.EOF])
        self.assertEqual([(t.line, t.col) for t in toks],
                         [(1, 1), (1, 3), (1, 6), (1, 8), (1, 12), (1, 14)])

    def test_only_four_keywords(self):
        kinds = [t.kind for t in Lexer("GRAPH DIRECTED graph GRAPHX WEIGHT").tokenize()]
        self.assertEqual(kinds, [K.GRAPH, K.ID, K.ID, K.ID, K.WEIGHT, K.EOF])

    def test_unprintable_character(self):
        with self.assertRaises(LexError) as cm:
            Lexer("A \x07").tokenize()
        self.assertEqual(cm.exception.message, "unexpected character U+0007")

    def test_weight_value(self):
        self.assertEqual(weight_value("007"), 7)
        self.assertEqual(weight_value("0"), 0)
        self.assertEqual(weight_value("000"), 0)
        self.assertEqual(weight_value(str(MAX_WEIGHT)), MAX_WEIGHT)
        self.assertIsNone(weight_value(str(MAX_WEIGHT + 1)))
        self.assertIsNone(weight_value("9" * 10000))
        self.assertEqual(weight_value("0" * 10000 + "5"), 5)


class FuzzTests(unittest.TestCase):
    def test_short_fuzz_run(self):
        """A short run of tests/fuzz.py (the full run is 24,000 inputs)."""
        counts, crashes = fuzz(1500)
        self.assertEqual(crashes, [])
        self.assertGreater(counts["ok"], 0)  # some inputs reach IR generation
        self.assertTrue(any(k.startswith("SEM") for k in counts))
