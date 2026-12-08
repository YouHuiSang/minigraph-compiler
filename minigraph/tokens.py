"""Token kinds and the Token record produced by the lexer."""

from dataclasses import dataclass
from enum import Enum


class TokenKind(Enum):
    # keywords (only these four; DIRECTED, graph, GRAPHX ... are IDs)
    GRAPH = "GRAPH"
    VERTICES = "VERTICES"
    EDGES = "EDGES"
    WEIGHT = "WEIGHT"
    # values
    ID = "ID"
    NUMBER = "NUMBER"
    DECIMAL = "DECIMAL"  # not in the grammar: recognised so the parser can reject 1.5
    # operators
    EDGE = "EDGE"        # --
    ARROW = "ARROW"      # -> not in the grammar: recognised so the parser can reject it
    # delimiters
    LBRACE = "LBRACE"
    RBRACE = "RBRACE"
    COMMA = "COMMA"
    SEMICOLON = "SEMICOLON"
    EOF = "EOF"


# A word read with the ID pattern becomes a keyword only on an exact match.
KEYWORDS = {
    "GRAPH": TokenKind.GRAPH,
    "VERTICES": TokenKind.VERTICES,
    "EDGES": TokenKind.EDGES,
    "WEIGHT": TokenKind.WEIGHT,
}


@dataclass(frozen=True)
class Token:
    kind: TokenKind
    text: str
    line: int  # 1-based
    col: int   # 1-based, counted in characters

    def describe(self) -> str:
        """Form used in parser error messages: KIND 'text', or 'end of file'."""
        if self.kind is TokenKind.EOF:
            return "end of file"
        return f"{self.kind.value} '{self.text}'"
