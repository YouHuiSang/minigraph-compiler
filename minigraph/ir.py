"""Graph IR generation: validated AST -> linear instruction list (spec 8).

What the IR does that the AST does not:
  1. Vertex names become integer numbers (declaration order, from 0).
  2. Omitted weights get the default value 1; weight strings become ints.
  3. The tree is flattened into a list of instructions.
  4. GRAPH_END carries the vertex and edge counts.
  5. Source positions and syntax-only tokens ({ } ;) are gone.

Instructions:
  GRAPH_BEGIN  name
  VERTEX       number  name
  EDGE         u  v  weight      (u = left of --, v = right of --, not reordered)
  GRAPH_END    vertex_count  edge_count

The JSON form (--json) is built from this instruction list, not from the AST.
"""

import json
from dataclasses import dataclass

from .ast_nodes import Graph
from .semantic import weight_value

DEFAULT_WEIGHT = 1


@dataclass(frozen=True)
class Instr:
    op: str
    args: tuple
    comment: str = ""  # EDGE only: "A -- B" or "A -- B  (default weight)"


def generate_ir(graph: Graph) -> list[Instr]:
    """Assumes `graph` already passed semantic analysis."""
    number = {v.name: i for i, v in enumerate(graph.vertices)}
    code = [Instr("GRAPH_BEGIN", (graph.name,))]
    for v in graph.vertices:
        code.append(Instr("VERTEX", (number[v.name], v.name)))
    for e in graph.edges:
        comment = f"{e.src} -- {e.dst}"
        if e.weight is None:
            weight = DEFAULT_WEIGHT
            comment += "  (default weight)"
        else:
            weight = weight_value(e.weight)
        code.append(Instr("EDGE", (number[e.src], number[e.dst], weight), comment))
    code.append(Instr("GRAPH_END", (len(graph.vertices), len(graph.edges))))
    return code


def format_ir(code: list[Instr]) -> str:
    """Name left-aligned in 12 columns, 1 space, arguments 2 spaces apart, strings quoted."""
    lines = []
    for ins in code:
        args = "  ".join(f'"{a}"' if isinstance(a, str) else str(a) for a in ins.args)
        line = f"{ins.op:<12} {args}"
        if ins.comment:
            line += f"      ; {ins.comment}"
        lines.append(line)
    return "\n".join(lines)


def ir_to_json(code: list[Instr]) -> str:
    result: dict = {"graph": None, "vertices": [], "edges": [],
                    "vertex_count": 0, "edge_count": 0}
    for ins in code:
        if ins.op == "GRAPH_BEGIN":
            result["graph"] = ins.args[0]
        elif ins.op == "VERTEX":
            result["vertices"].append(ins.args[1])
        elif ins.op == "EDGE":
            u, v, w = ins.args
            result["edges"].append({"u": u, "v": v, "weight": w})
        elif ins.op == "GRAPH_END":
            result["vertex_count"], result["edge_count"] = ins.args
    return json.dumps(result, indent=2)
