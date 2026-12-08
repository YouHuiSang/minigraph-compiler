"""AST node classes and the tree printer for `--phase parse`.

Every node keeps its source position so semantic errors can point at it.
The weight is kept as the digit string written in the source ("007");
semantic analysis checks its range and the IR converts it to an int.
"""

from dataclasses import dataclass


@dataclass
class Vertex:
    name: str
    line: int
    col: int


@dataclass
class Edge:
    src: str
    dst: str
    weight: str | None  # digits as written, or None if WEIGHT was omitted
    line: int           # position of the source ID (= position of the edge)
    col: int
    dst_line: int       # position of the destination ID
    dst_col: int
    weight_line: int    # position of the weight NUMBER (0 if omitted)
    weight_col: int


@dataclass
class Graph:
    name: str
    vertices: list[Vertex]
    edges: list[Edge]
    line: int
    col: int


def format_tree(graph: Graph) -> str:
    lines = [f"Graph {graph.name} @{graph.line}:{graph.col}"]

    lines.append(f"├── Vertices ({len(graph.vertices)})")
    for i, v in enumerate(graph.vertices):
        branch = "└──" if i == len(graph.vertices) - 1 else "├──"
        lines.append(f"│   {branch} Vertex {v.name} @{v.line}:{v.col}")

    lines.append(f"└── Edges ({len(graph.edges)})")
    for i, e in enumerate(graph.edges):
        last = i == len(graph.edges) - 1
        branch, cont = ("└──", "    ") if last else ("├──", "│   ")
        weight = "(omitted)" if e.weight is None else e.weight
        lines.append(f"    {branch} Edge @{e.line}:{e.col}")
        lines.append(f"    {cont}├── src: {e.src}")
        lines.append(f"    {cont}├── dst: {e.dst}")
        lines.append(f"    {cont}└── weight: {weight}")
    return "\n".join(lines)
