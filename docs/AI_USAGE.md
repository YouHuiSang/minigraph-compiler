# AI usage

<!-- TODO: fill in every part with your own experience before the demo. One page is enough. -->

## 1. Tools and phases
- Claude: the first compiler skeleton; the rewrite to follow our final specification v1.1 (all phases); the test case generator.
- TODO: what each member wrote or changed by hand, and in which phase.

## 2. One example where AI helped
TODO (an idea: the golden-file test that compares each phase with the spec's example output character by character).

## 3. One example where AI was wrong, and what we did
TODO. Write a real case you found yourselves. Real cases from this project:
- The tree printer and the error messages are not ASCII (`├──`, `'서'`). The compiler crashed with exit code 1 when the terminal encoding was ASCII. We found it with `PYTHONIOENCODING=ascii` and fixed it by forcing UTF-8 output.
- The test case generator first located the "second A" in `VERTICES { A, B, A; }` by searching the whole file, so it found the `A` inside `GRAPH`. The expected position was wrong, not the compiler.

## 4. How we tested
- Hand-written: TODO
- Golden files: the example from spec section 3, typed from the spec, compared for all five outputs (lex, parse, sema, ir, json).
- Generated: `tests/cases/*.mg`. The expected positions are computed from the source text, independently of the compiler. We also ran 24,000 random inputs to check that the compiler never exits with code 1.

## 5. Two files we can explain line by line
- `minigraph/semantic.py`
- `minigraph/parser.py`
