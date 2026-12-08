"""Runs the pipeline up to the requested phase and returns the text to print."""

from .ast_nodes import format_tree
from .errors import LexError
from .ir import format_ir, generate_ir, ir_to_json
from .lexer import Lexer
from .parser import Parser
from .semantic import analyze

PHASES = ("lex", "parse", "sema", "ir")
BOM = b"\xef\xbb\xbf"


def decode_source(data: bytes) -> str:
    """Bytes -> text. A leading UTF-8 BOM is removed; invalid UTF-8 is LEX002.

    LEX002 position (counted after the BOM is removed):
    line = number of \\n before the bad byte + 1, column = bytes from line start + 1.
    """
    data = data.removeprefix(BOM)
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        before = data[:exc.start]
        line = before.count(b"\n") + 1
        col = exc.start - (before.rfind(b"\n") + 1) + 1
        raise LexError("LEX002", "file is not valid UTF-8 text", line, col) from None


def run_phase(phase: str, source: str, as_json: bool = False) -> str:
    tokens = Lexer(source).tokenize()
    if phase == "lex":
        return "\n".join(
            f"{t.line}:{t.col}\t{t.kind.value}" + (f"\t{t.text}" if t.text else "")
            for t in tokens)

    graph = Parser(tokens).parse()
    if phase == "parse":
        return format_tree(graph)

    table = analyze(graph)
    if phase == "sema":
        rows = [f"OK: graph '{graph.name}' is valid",
                f"symbol table ({len(table)} vertices):"]
        rows += [f"  {i}  {v.name}  @{v.line}:{v.col}" for i, v in enumerate(table.values())]
        return "\n".join(rows)

    code = generate_ir(graph)
    return ir_to_json(code) if as_json else format_ir(code)
