"""Semantic analysis: checks the AST against MiniGraph's rules (spec 6).

Each edge is checked in the order S2 -> S6 -> S5 -> S3/S4:
  SEM002 undeclared endpoint, SEM006 weight out of range,
  SEM005 self-loop, SEM003/SEM004 duplicate / reversed duplicate.
Edges with an undeclared endpoint or a self-loop are left out of the duplicate
check. Every error is collected and reported sorted by position.
"""

from .ast_nodes import Graph, Vertex
from .errors import SemanticError, SemanticErrors

MAX_WEIGHT = 2147483647


def weight_value(digits: str) -> int | None:
    """Value of a weight string, or None if it is above MAX_WEIGHT.

    Leading zeros are dropped first ("007" -> 7). A string still longer than
    10 digits is out of range without converting it, so a huge number can never
    crash int().
    """
    digits = digits.lstrip("0")
    if len(digits) > 10:
        return None
    value = int(digits or "0")
    return value if value <= MAX_WEIGHT else None


def build_symbol_table(graph: Graph) -> tuple[dict[str, Vertex], list[SemanticError]]:
    """Map vertex name -> its first declaration. A repeated name is SEM001 and is not added."""
    table: dict[str, Vertex] = {}
    errors = []
    for v in graph.vertices:
        first = table.get(v.name)
        if first is None:
            table[v.name] = v
        else:
            errors.append(SemanticError(
                "SEM001",
                f"duplicate vertex '{v.name}' (first declared at {first.line}:{first.col})",
                v.line, v.col))
    return table, errors


def analyze(graph: Graph) -> dict[str, Vertex]:
    """Return the symbol table if the graph is valid, else raise SemanticErrors."""
    table, errors = build_symbol_table(graph)
    seen = {}  # sorted (name, name) pair -> first Edge with that pair

    for e in graph.edges:
        # S2: both endpoints declared ("Z -- Z" gives two errors)
        declared = True
        for name, line, col in ((e.src, e.line, e.col), (e.dst, e.dst_line, e.dst_col)):
            if name not in table:
                errors.append(SemanticError("SEM002", f"undeclared vertex '{name}'", line, col))
                declared = False

        # S6: weight range (does not affect the duplicate check)
        if e.weight is not None and weight_value(e.weight) is None:
            errors.append(SemanticError(
                "SEM006", f"weight is out of range (0 to {MAX_WEIGHT})",
                e.weight_line, e.weight_col))

        if not declared:
            continue

        # S5: no self-loops
        if e.src == e.dst:
            errors.append(SemanticError(
                "SEM005", f"self-loop '{e.src} -- {e.dst}' is not allowed", e.line, e.col))
            continue

        # S3/S4: A -- B and B -- A are the same edge; weights are not compared
        a, b = sorted((e.src, e.dst))
        first = seen.get((a, b))
        if first is None:
            seen[(a, b)] = e
            continue
        where = f"first declared at {first.line}:{first.col}"
        if (first.src, first.dst) == (e.src, e.dst):
            errors.append(SemanticError(
                "SEM003", f"duplicate edge '{e.src} -- {e.dst}' ({where})", e.line, e.col))
        else:
            errors.append(SemanticError(
                "SEM004",
                f"duplicate edge '{e.src} -- {e.dst}' is the reverse of "
                f"'{first.src} -- {first.dst}' ({where})",
                e.line, e.col))

    if errors:
        errors.sort(key=lambda err: (err.line, err.col))
        raise SemanticErrors(errors)
    return table
