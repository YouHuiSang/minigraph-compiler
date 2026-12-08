"""Regenerate tests/cases/*.mg:  python3 tests/make_cases.py tests/cases

Each expected error line is computed from the source text (positions are found
by searching for a substring), independently of the compiler.
"""

import sys
from pathlib import Path

RANGE = "weight is out of range (0 to 2147483647)"
cases: list[tuple[str, str, list[str]]] = []


def pos(text: str, needle: str, nth: int = 1) -> str:
    """'line:col' of the nth occurrence of `needle` in `text`."""
    i = -1
    for _ in range(nth):
        i = text.index(needle, i + 1)
    before = text[:i]
    return f"{before.count(chr(10)) + 1}:{i - (before.rfind(chr(10)) + 1) + 1}"


def g(vertices: str, *edges: str) -> str:
    """Standard program layout: vertices on line 2, edges from line 4."""
    body = "".join(f"        {e}\n" for e in edges)
    return f"GRAPH G {{\n    VERTICES {{ {vertices}; }}\n    EDGES {{\n{body}    }}\n}}\n"


def case(name: str, src: str, *errors: str) -> None:
    cases.append((name, src, list(errors)))


def dup(s: str, later: str, first: str, nth: int = 1) -> str:
    """Expected SEM003/SEM004 line for the edge `later` duplicating the first edge `first`."""
    where = f"first declared at {pos(s, first)}"
    if later == first:
        return f"{pos(s, later, nth)}: error[SEM003]: duplicate edge '{later}' ({where})"
    return (f"{pos(s, later, nth)}: error[SEM004]: duplicate edge '{later}' "
            f"is the reverse of '{first}' ({where})")


# ---------- valid ----------
case("ok_single_vertex.mg", "GRAPH Single { VERTICES { A; } EDGES { } }\n")
case("ok_medium.mg",
     "# 주석 안에는 한글도 쓸 수 있다\n"
     "GRAPH city_map {\n"
     "    VERTICES { Seoul, Busan, gwangju, _depot, node_2,\n"
     "               DIRECTED, graph, GRAPHX, WEIGHTS; }\n"
     "    EDGES {\n"
     "        Seoul -- Busan WEIGHT 325;   # 서울-부산\n"
     "        gwangju -- Seoul WEIGHT 268;\n"
     "        _depot -- node_2 WEIGHT 0;   # zero is allowed\n"
     "        node_2 -- Busan WEIGHT 007;  # leading zeros: value 7\n"
     "        DIRECTED -- graph;           # these are IDs, not keywords\n"
     "        GRAPHX -- WEIGHTS WEIGHT 2147483647;\n"
     "    }\n"
     "}\n")
case("ok_tabs_crlf.mg",
     "GRAPH T {\r\n\tVERTICES { A, B; }\r\n"
     "\tEDGES { B -- A WEIGHT 000000000000000000009; }\r\n}\r\n")

# ---------- lexer ----------
s = g("A, B", "A @ B;")
case("err_lex_illegal_char.mg", s, f"{pos(s, '@')}: error[LEX001]: unexpected character '@'")
s = g("A, 서울", "A -- 서울;")
case("err_lex_hangul.mg", s, f"{pos(s, '서')}: error[LEX001]: unexpected character '서'")
s = g("A, B", "A -- B WEIGHT -3;")
case("err_lex_negative_weight.mg", s,
     f"{pos(s, '-3')}: error[LEX001]: unexpected character '-'")
s = g("A, B", 'A -- B WEIGHT "3";')
case("err_lex_string.mg", s, f"{pos(s, chr(34))}: error[LEX001]: unexpected character '\"'")
s = g("A, B", "A -- B\x00;")
case("err_lex_unprintable.mg", s,
     f"{pos(s, chr(0))}: error[LEX001]: unexpected character U+0000")

# ---------- parser ----------
s = g("A, B", "A -- B }")
case("err_parse_missing_semicolon.mg", s,
     f"{pos(s, '}', 2)}: error[PAR001]: expected WEIGHT or SEMICOLON, found RBRACE '}}'")
s = "GRAPH G {\n    VERTICES { A; }\n    EDGES { }\n"
case("err_parse_missing_brace.mg", s, "{EOF}: error[PAR001]: expected RBRACE, found end of file")
s = g("A, B", "A -> B;")
case("err_parse_arrow.mg", s, f"{pos(s, '->')}: error[PAR001]: expected EDGE, found ARROW '->'")
s = g("A, B", "A -- B WEIGHT 1.5;")
case("err_parse_decimal.mg", s,
     f"{pos(s, '1.5')}: error[PAR001]: expected NUMBER, found DECIMAL '1.5'")
s = "GRAPH G {\n    VERTICES { }\n    EDGES { }\n}\n"
case("err_parse_no_vertices.mg", s,
     f"{pos(s, '}')}: error[PAR001]: expected ID, found RBRACE '}}'")
s = "GRAPH G { VERTICES { A, B,; } EDGES { } }\n"
case("err_parse_trailing_comma.mg", s,
     f"{pos(s, ';')}: error[PAR001]: expected ID, found SEMICOLON ';'")
s = "GRAPH G { VERTICES { A B; } EDGES { } }\n"
case("err_parse_missing_comma.mg", s,
     f"{pos(s, 'B;')}: error[PAR001]: expected COMMA or SEMICOLON, found ID 'B'")
s = g("A, B", "3 -- B;")
case("err_parse_edge_start.mg", s,
     f"{pos(s, '3')}: error[PAR001]: expected ID or RBRACE, found NUMBER '3'")
s = "GRAPH G DIRECTED { VERTICES { A; } EDGES { } }\n"
case("err_parse_old_directed.mg", s,
     f"{pos(s, 'DIRECTED')}: error[PAR001]: expected LBRACE, found ID 'DIRECTED'")
s = "graph G { VERTICES { A; } EDGES { } }\n"
case("err_parse_lowercase_keyword.mg", s,
     f"{pos(s, 'graph')}: error[PAR001]: expected GRAPH, found ID 'graph'")
s = "GRAPH G { EDGES { } VERTICES { A; } }\n"
case("err_parse_block_order.mg", s,
     f"{pos(s, 'EDGES')}: error[PAR001]: expected VERTICES, found EDGES 'EDGES'")
s = "GRAPH G { VERTICES { A; } EDGES { } } }\n"
case("err_parse_extra_brace.mg", s,
     f"{pos(s, '}', 4)}: error[PAR001]: expected EOF, found RBRACE '}}'")

# ---------- semantic ----------
s = g("A, B, A")
case("err_sem_duplicate_vertex.mg", s,
     f"{pos(s, 'A;')}: error[SEM001]: duplicate vertex 'A' (first declared at {pos(s, 'A, B')})")
s = g("A, B", "A -- B;", "A -- Z;")
case("err_sem_undeclared.mg", s, f"{pos(s, 'Z')}: error[SEM002]: undeclared vertex 'Z'")
s = g("A, B", "A -- B WEIGHT 1;", "A -- B WEIGHT 2;")
case("err_sem_duplicate_edge.mg", s, dup(s, "A -- B", "A -- B", 2))
s = g("A, B", "A -- B;", "B -- A;")
case("err_sem_reverse_edge.mg", s, dup(s, "B -- A", "A -- B"))
s = g("A, B", "A -- A;")
case("err_sem_self_loop.mg", s,
     f"{pos(s, 'A -- A')}: error[SEM005]: self-loop 'A -- A' is not allowed")
s = g("A, B", "A -- B WEIGHT 99999999999;")
case("err_sem_weight_range.mg", s, f"{pos(s, '999')}: error[SEM006]: {RANGE}")
s = g("A, B", "A -- B WEIGHT 0000002147483648;")
case("err_sem_weight_just_over.mg", s, f"{pos(s, '000000')}: error[SEM006]: {RANGE}")
s = g("A, B", "A -- B WEIGHT " + "9" * 6000 + ";")
case("err_sem_weight_huge.mg", s, f"{pos(s, '999')}: error[SEM006]: {RANGE}")
s = g("A, B", "A -- B WEIGHT 99999999999;", "A -- B;")  # rule 8: SEM006 edge still counts
case("err_sem_range_still_duplicate.mg", s,
     f"{pos(s, '999')}: error[SEM006]: {RANGE}", dup(s, "A -- B", "A -- B", 2))
s = g("A", "Z -- Z;")
case("err_sem_undeclared_loop.mg", s,
     f"{pos(s, 'Z')}: error[SEM002]: undeclared vertex 'Z'",
     f"{pos(s, 'Z', 2)}: error[SEM002]: undeclared vertex 'Z'")
s = g("A, B", "A -- B;", "B -- A;", "A -- B WEIGHT 5;")
case("err_sem_triple.mg", s, dup(s, "B -- A", "A -- B"), dup(s, "A -- B", "A -- B", 2))
s = g("A, A, B", "A -- Q;", "B -- B WEIGHT 99999999999;", "A -- B;", "B -- A WEIGHT 3;")
case("err_sem_multiple.mg", s,
     f"{pos(s, 'A, B')}: error[SEM001]: duplicate vertex 'A' (first declared at {pos(s, 'A, A')})",
     f"{pos(s, 'Q')}: error[SEM002]: undeclared vertex 'Q'",
     f"{pos(s, 'B -- B')}: error[SEM005]: self-loop 'B -- B' is not allowed",
     f"{pos(s, '999')}: error[SEM006]: {RANGE}",
     dup(s, "B -- A", "A -- B"))

# ---------- files that cannot carry an "# expect" comment (see NO_COMMENT in the tests) ----------
RAW = {
    "err_parse_empty_file.mg": b"",
    "err_lex_garbage.mg": b"\x00\xff\xfe GRAPH \x89PNG\r\n",
    "err_lex_bad_utf8_after_bom.mg": b"\xef\xbb\xbfGRAPH G {\n  VERTICES { A\xe9; }\n",
    "ok_bom.mg": b"\xef\xbb\xbfGRAPH G { VERTICES { A; } EDGES { } }\n",
}


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for name, src, errors in cases:
        text = src + "".join(f"# expect: {e}\n" for e in (errors or ["ok"]))
        lines = text.split("\n")
        text = text.replace("{EOF}", f"{len(lines)}:{len(lines[-1]) + 1}")
        (out / name).write_bytes(text.encode("utf-8"))
    for name, data in RAW.items():
        (out / name).write_bytes(data)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
