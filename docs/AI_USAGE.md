# AI usage

## 1\. AI tools and phases

We used **Claude** for every phase: lexer, parser, semantic analysis, IR generation, and tests.

- **We** designed the MiniGraph grammar and the compiler structure: the four phases (lexer → parser → semantic analysis → IR), which check belongs to which phase, the error codes, and the IR instructions.  
- **Claude** wrote the code to fit that structure.  
- **We** wrote the list of test cases. Then we asked Claude to run them and check the results, and we fixed the errors and problems it found.

## 2\. One example where AI was helpful

We understood how this compiler is structured, but turning that structure into working code was hard for us. For example, we knew the parser should be recursive descent with one method per grammar rule, and that the lexer should try token patterns in a fixed order. Writing that so every error prints the exact message and position required by our specification was difficult. Claude implemented each phase from our design (for example, the ordered pattern table in `lexer.py` and the per-edge checks in `semantic.py`), and we checked the results against the specification.

## 3\. One example where AI was wrong, and what we did

- **Problem:** In the first version, the parser converted every edge weight to an integer with `int()` right away. If a weight had thousands of digits, Python raised a `ValueError` (Python 3.11 and later refuses to convert strings longer than 4,300 digits). The compiler then crashed with exit code 1 instead of reporting an error.  
- **How we found it:** We prompted Claude to check the compiler again against our test list, including extreme inputs such as very large weights. This showed the crash.  
- **Fix:** The parser now keeps the weight as the digit string written in the source. `weight_value()` in `semantic.py` removes leading zeros. If more than 10 digits remain, it reports SEM006 (`weight is out of range`) without converting. Otherwise it converts the string and compares it with 2147483647\. We added `tests/cases/err_sem_weight_huge.mg` (a 6,000-digit weight) so this cannot happen again.

## 4\. How we tested

- **Written by us:** the test list. It contains valid programs and at least one bad program for every error code in `docs/errors.md`.  
- **Expected outputs:** the files in `tests/golden/` are written from the examples and rules in the specification, not copied from compiler output.  
- **Generated:** `tests/make_cases.py` builds the test files from our list and computes each expected `line:col` from the source text. `tests/fuzz.py` runs 24,000 programs (valid programs with 1–2 tokens changed) and checks that the compiler never exits with code 1\.  
- **How to run:** `python3 -m unittest discover -s tests` checks exit codes, every error line exactly, and every `--phase` value.

## 5\. Two files we can explain line by line

- `minigraph/lexer.py`  
- `minigraph/semantic.py`