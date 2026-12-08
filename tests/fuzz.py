"""Grammar-based mutation fuzzer.  Usage: python3 tests/fuzz.py [N] [SEED]

1. Build a program that follows the grammar (random vertices and edges; small vertex
   sets make self-loops, duplicates and undeclared names happen on their own).
2. Mutate about half of them: delete, insert or replace 1-2 tokens, or add a bad byte.
3. Run the whole pipeline (--phase ir) through main() and record the result.

Purely random bytes would almost always stop in the lexer, so semantic analysis and
IR generation would never be tested. The only failure is exit code 1 (internal error).
The seed is fixed, so every run uses the same inputs.
"""

import contextlib
import io
import random
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

# Lets "python3 tests/fuzz.py" find the minigraph package in the repository root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

NAMES = ["A", "B", "C", "D", "node_1", "_x", "DIRECTED", "graph"]
WEIGHTS = ["0", "1", "007", "2147483647", "2147483648", "99999999999", "0000000005"]
JUNK = ["@", "-", "->", "1.5", "서", "\x00", '"', ",", ";", "{", "}", "--", "WEIGHT",
        "GRAPH", "EDGES", "3", "Z", "# comment\n"]


def make_program(rng: random.Random) -> list[str]:
    """A token list that follows the grammar (it may still break semantic rules)."""
    vertices = rng.sample(NAMES, rng.randint(1, 4))
    if rng.random() < 0.1:
        vertices.append(rng.choice(vertices))  # duplicate vertex
    toks = ["GRAPH", "G", "{", "VERTICES", "{"]
    for i, v in enumerate(vertices):
        toks += ([","] if i else []) + [v]
    toks += [";", "}", "EDGES", "{"]
    for _ in range(rng.randint(0, 6)):
        u, v = (rng.choice(vertices if rng.random() < 0.95 else ["Z"]) for _ in range(2))
        toks += [u, "--", v]
        if rng.random() < 0.6:
            toks += ["WEIGHT", rng.choice(WEIGHTS)]
        toks.append(";")
    return toks + ["}", "}"]


def mutate(rng: random.Random, toks: list[str]) -> None:
    for _ in range(rng.randint(1, 2)):
        i = rng.randrange(len(toks))
        action = rng.choice(("delete", "insert", "replace"))
        if action == "delete" and len(toks) > 1:
            del toks[i]
        elif action == "insert":
            toks.insert(i, rng.choice(JUNK))
        else:
            toks[i] = rng.choice(JUNK)


def make_input(rng: random.Random) -> bytes:
    toks = make_program(rng)
    if rng.random() < 0.5:
        mutate(rng, toks)
    data = "".join(t + rng.choice(" \n\t") for t in toks).encode("utf-8")
    if rng.random() < 0.05:  # invalid UTF-8 somewhere
        i = rng.randrange(len(data) + 1)
        data = data[:i] + b"\xff" + data[i:]
    if rng.random() < 0.05:
        data = b"\xef\xbb\xbf" + data  # BOM
    return data


def fuzz(n: int, seed: int = 2026) -> tuple[Counter, list[bytes]]:
    """Return (result counts, inputs that gave exit code 1)."""
    from minigraph.__main__ import main  # after the sys.path line above
    rng = random.Random(seed)
    counts: Counter = Counter()
    crashes = []
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "input.mg"
        for _ in range(n):
            data = make_input(rng)
            path.write_bytes(data)
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                code = main(["--phase", "ir", str(path)])
            if code == 1:
                crashes.append(data)
                counts["INTERNAL"] += 1
            elif code == 0:
                counts["ok"] += 1
            else:
                counts[re.search(r"error\[(\w+)\]", err.getvalue()).group(1)] += 1
    return counts, crashes


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 24000
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 2026
    counts, crashes = fuzz(n, seed)
    for key in sorted(counts, key=lambda k: (k != "ok", k)):
        print(f"{key:<10}{counts[key]:>7}")
    print(f"{n} inputs, seed {seed}: {len(crashes)} internal errors")
    for data in crashes[:5]:
        print("  crash input:", data)
    sys.exit(1 if crashes else 0)
