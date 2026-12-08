"""Recursive descent parser: token stream -> AST.

Grammar (one method per nonterminal):
  program     ::= GRAPH ID LBRACE
                  VERTICES LBRACE vertex_list SEMICOLON RBRACE
                  EDGES LBRACE edge_list RBRACE
                  RBRACE EOF
  vertex_list ::= ID (COMMA ID)*
  edge_list   ::= edge_decl*
  edge_decl   ::= ID EDGE ID weight_opt SEMICOLON
  weight_opt  ::= WEIGHT NUMBER | epsilon

There are exactly three places with two choices, and the error message names
both: after a vertex ID (COMMA or SEMICOLON), inside the edge block (ID or
RBRACE), and after the destination ID (WEIGHT or SEMICOLON).
"""

from .ast_nodes import Edge, Graph, Vertex
from .errors import ParseError
from .tokens import Token
from .tokens import TokenKind as K


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    # ---- helpers -------------------------------------------------------
    def _check(self, *kinds: K) -> Token:
        """Return the next token without consuming it; PAR001 if it is not one of `kinds`."""
        tok = self.tokens[self.pos]
        if tok.kind not in kinds:
            wanted = " or ".join(k.value for k in kinds)
            raise ParseError("PAR001", f"expected {wanted}, found {tok.describe()}",
                             tok.line, tok.col)
        return tok

    def _expect(self, kind: K) -> Token:
        """Consume the next token, which must be `kind`."""
        tok = self._check(kind)
        self.pos += 1
        return tok

    # ---- grammar rules -------------------------------------------------
    def parse(self) -> Graph:
        start = self._expect(K.GRAPH)
        name = self._expect(K.ID)
        self._expect(K.LBRACE)

        self._expect(K.VERTICES)
        self._expect(K.LBRACE)
        vertices = self._vertex_list()
        self._expect(K.SEMICOLON)
        self._expect(K.RBRACE)

        self._expect(K.EDGES)
        self._expect(K.LBRACE)
        edges = self._edge_list()
        self._expect(K.RBRACE)

        self._expect(K.RBRACE)
        self._expect(K.EOF)
        return Graph(name.text, vertices, edges, start.line, start.col)

    def _vertex_list(self) -> list[Vertex]:
        vertices = []
        while True:
            tok = self._expect(K.ID)  # "VERTICES { }" and "A, B,;" fail here
            vertices.append(Vertex(tok.text, tok.line, tok.col))
            if self._check(K.COMMA, K.SEMICOLON).kind is K.SEMICOLON:
                return vertices
            self.pos += 1  # consume COMMA

    def _edge_list(self) -> list[Edge]:
        edges = []
        while self._check(K.ID, K.RBRACE).kind is K.ID:
            edges.append(self._edge_decl())
        return edges

    def _edge_decl(self) -> Edge:
        src = self._expect(K.ID)
        self._expect(K.EDGE)  # "A -> B" fails here: expected EDGE, found ARROW '->'
        dst = self._expect(K.ID)
        weight = self._weight_opt()
        self._expect(K.SEMICOLON)
        w_line, w_col = (weight.line, weight.col) if weight else (0, 0)
        return Edge(src.text, dst.text, weight.text if weight else None,
                    src.line, src.col, dst.line, dst.col, w_line, w_col)

    def _weight_opt(self) -> Token | None:
        if self._check(K.WEIGHT, K.SEMICOLON).kind is K.SEMICOLON:
            return None  # epsilon
        self.pos += 1  # consume WEIGHT
        return self._expect(K.NUMBER)  # "WEIGHT 1.5" fails here: found DECIMAL '1.5'
