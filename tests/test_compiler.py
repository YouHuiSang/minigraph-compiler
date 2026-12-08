"""Tests. Run with:  python3 -m unittest discover -s tests

tests/golden/  the example from spec section 3 and its exact expected output per phase.
tests/cases/   one file per scenario. Each file ends with "# expect: ok" or with one
               "# expect: L:C: error[CODE]: message" line per expected error.
               Files that cannot carry a comment (empty, binary) are listed in NO_COMMENT.
"""

import re
import subprocess
import unittest
from pathlib import Path

from minigraph.errors import LexError
from minigraph.lexer import Lexer
from minigraph.semantic import MAX_WEIGHT, weight_value
from minigraph.tokens import TokenKind as K

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "tests" / "cases"
GOLDEN = ROOT / "tests" / "golden"
RUN = ROOT / "run.sh"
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


def run(phase: str, path: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run([str(RUN), "--phase", phase, str(path), *extra],
                          capture_output=True, text=True, check=False)


class GoldenTests(unittest.TestCase):
    """Output of every phase must equal the spec's example output exactly."""

    def test_spec_example(self):
        src = GOLDEN / "example.mg"
        for phase, ext, extra in [("lex", "lex", ()), ("parse", "parse", ()),
                                  ("sema", "sema", ()), ("ir", "ir", ()),
                                  ("ir", "json", ("--json",))]:
            with self.subTest(output=ext):
                proc = run(phase, src, *extra)
                self.assertEqual(proc.returncode, 0)
                self.assertEqual(proc.stderr, "")
                self.assertEqual(proc.stdout, (GOLDEN / f"example.{ext}").read_text())

    def test_json_ignored_outside_ir(self):
        proc = run("sema", GOLDEN / "example.mg", "--json")
        self.assertEqual(proc.stdout, (GOLDEN / "example.sema").read_text())


class CaseFileTests(unittest.TestCase):
    """Every file in tests/cases/, through ./run.sh: exit code, stdout/stderr, exact messages."""

    def test_every_case_file(self):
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

    def test_every_phase_runs(self):
        for phase in ("lex", "parse", "sema", "ir"):
            with self.subTest(phase=phase):
                self.assertEqual(run(phase, CASES / "ok_medium.mg").returncode, 0)

    def test_phase_stops_early(self):
        """A semantic error must not show up when only lex/parse is requested."""
        path = CASES / "err_sem_self_loop.mg"
        self.assertEqual(run("parse", path).returncode, 0)
        self.assertEqual(run("sema", path).returncode, 2)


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

    def test_every_documented_code_is_produced(self):
        """docs/errors.md must not list a code that no test triggers."""
        doc = (ROOT / "docs" / "errors.md").read_text()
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


if __name__ == "__main__":
    unittest.main()
