# MiniGraph: An Undirected Graph Definition Language Compiler

MiniGraph is a small DSL for describing undirected graphs: vertices, edges, and optional non-negative integer weights.
The compiler runs four phases: lexer → parser (AST) → semantic analysis → Graph IR.
It follows the language specification v1.1.

```
GRAPH G {
    VERTICES { A, B, C, D; }

    EDGES {
        A -- B WEIGHT 3;
        A -- C WEIGHT 2;
        B -- D WEIGHT 5;
        C -- D;
    }
}
```

## Requirements

Python 3.10 or newer, standard library only.

## Running

```
./run.sh --phase lex   FILE          # one token per line: line:col<TAB>KIND<TAB>text
./run.sh --phase parse FILE          # AST as a tree
./run.sh --phase sema  FILE          # "OK" + symbol table (numbers = IR vertex numbers)
./run.sh --phase ir    FILE [--json] # text IR, or JSON with --json
```

Only the requested phases run; for example, `sema` runs lex → parse → sema. `--json` is ignored outside `ir`. The file extension is not checked.

| Exit code | Meaning |
|---|---|
| 0 | valid; the result is on stdout and stderr is empty |
| 2 | user error (bad source, unreadable file, bad arguments); see `docs/errors.md` |
| 1 | internal compiler error: one line on stderr, never a traceback |

## Tests

```
python3 -m unittest discover -s tests
```

The full run takes about 10 seconds.

- `tests/golden/`: expected outputs written by hand from the spec (never copied from the compiler). This covers the spec section 3 example for every phase, plus selected outputs of `tests/cases/ok_*.mg`.
- `tests/cases/`: one file per scenario. The last lines (`# expect: ok`, or `# expect: L:C: error[CODE]: message`) are checked exactly through `./run.sh`, for all four `--phase` values. To regenerate: `python3 tests/make_cases.py tests/cases`.
- `tests/fuzz.py`: a grammar-based mutation fuzzer. `python3 tests/fuzz.py` runs 24,000 inputs with a fixed seed and fails if any input gives exit code 1. The unit tests run a short version of it.

Some test files contain deliberate bytes (CRLF, BOM, invalid UTF-8, NUL). `.gitattributes` keeps git from changing them. **Do not open and save them in an editor.** If they get damaged, regenerate them with `make_cases.py`.

## Git notes (Windows)

Git on Windows does not record that `run.sh` is executable. Run this once before committing, or `./run.sh` fails with "Permission denied" on Linux and macOS:

```
git update-index --chmod=+x run.sh
git ls-files -s run.sh        # must start with 100755
```

## Language

```
program     ::= GRAPH ID LBRACE
                VERTICES LBRACE vertex_list SEMICOLON RBRACE
                EDGES LBRACE edge_list RBRACE
                RBRACE EOF
vertex_list ::= ID (COMMA ID)*
edge_list   ::= edge_decl*
edge_decl   ::= ID EDGE ID weight_opt SEMICOLON
weight_opt  ::= WEIGHT NUMBER | ε
```

- There are four keywords: `GRAPH VERTICES EDGES WEIGHT`. Everything else that matches the ID pattern (`DIRECTED`, `graph`, `GRAPHX`) is an ID.
- `->` (ARROW) and `1.5` (DECIMAL) are tokens, but no grammar rule uses them, so the parser rejects them.
- An omitted weight means 1. A weight must be an integer from 0 to 2147483647; leading zeros are allowed (`007` is 7).
- `#` starts a comment that runs to the end of the line (any characters are allowed inside, including Korean).
- No duplicate vertices, no duplicate edges (`A -- B` and `B -- A` are the same edge), and no self-loops.

## Graph IR

```
GRAPH_BEGIN  "G"
VERTEX       0  "A"
VERTEX       1  "B"
VERTEX       2  "C"
EDGE         0  1  3      ; A -- B
EDGE         2  0  1      ; C -- A  (default weight)
GRAPH_END    3  2
```

Compared with the AST, the IR:
1. replaces vertex names with numbers (declaration order, from 0),
2. fills in the default weight and turns weight strings into integers,
3. flattens the tree into instructions,
4. precomputes the vertex and edge counts, and
5. drops source positions and `{ } ;`.

`EDGE 0 1 3` means an edge between vertex 0 (A, left of `--`) and vertex 1 (B, right of `--`) with weight 3.
`--json` builds JSON (`graph`, `vertices`, `edges[{u, v, weight}]`, `vertex_count`, `edge_count`) from this instruction list, not from the AST.

## Layout

```
run.sh                 entry point
minigraph/
  tokens.py            TokenKind, Token, the four keywords
  lexer.py             Lexer(source).tokenize() -> list[Token]
  ast_nodes.py         Graph / Vertex / Edge + tree printer
  parser.py            Parser(tokens).parse() -> Graph   (recursive descent)
  semantic.py          analyze(graph) -> symbol table, or SemanticErrors; weight range
  ir.py                generate_ir, format_ir, ir_to_json
  errors.py            CompileError and its subclasses
  compiler.py          decode_source (BOM, LEX002), run_phase
  __main__.py          CLI, exit codes
docs/  errors.md  AI_USAGE.md  DEMO.md
tests/ test_compiler.py  make_cases.py (regenerates cases/)  fuzz.py  golden/  cases/
```
