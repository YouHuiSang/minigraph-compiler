"""Lexer: character stream -> token stream.

Patterns are tried in this order at the current position and the first match
wins (spec 4, "matching rules"). Each pattern reads as far as it can
(maximal munch), so "GRAPHX" is one ID, and DECIMAL is tried before NUMBER
so that "1.5" is one DECIMAL token.
"""

import re

from .errors import LexError
from .tokens import KEYWORDS, Token, TokenKind

_PATTERNS = [
    (None, re.compile(r"[ \t\r\n]+")),            # WHITESPACE (skip)
    (None, re.compile(r"#[^\r\n]*")),             # COMMENT (skip)
    (TokenKind.ID, re.compile(r"[A-Za-z_][A-Za-z0-9_]*")),
    (TokenKind.DECIMAL, re.compile(r"[0-9]+\.[0-9]+")),
    (TokenKind.NUMBER, re.compile(r"[0-9]+")),
    (TokenKind.EDGE, re.compile(r"--")),
    (TokenKind.ARROW, re.compile(r"->")),
    (TokenKind.LBRACE, re.compile(r"\{")),
    (TokenKind.RBRACE, re.compile(r"\}")),
    (TokenKind.COMMA, re.compile(r",")),
    (TokenKind.SEMICOLON, re.compile(r";")),
]


def show_char(ch: str) -> str:
    """'@' -> "'@'", '서' -> "'서'", NUL -> "U+0000" (unprintable characters)."""
    return f"'{ch}'" if ch.isprintable() else f"U+{ord(ch):04X}"


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.col = 1

    def tokenize(self) -> list[Token]:
        tokens: list[Token] = []
        while self.pos < len(self.source):
            kind, text = self._match()
            if kind is not None:
                if kind is TokenKind.ID:
                    kind = KEYWORDS.get(text, TokenKind.ID)
                tokens.append(Token(kind, text, self.line, self.col))
            self._advance(text)
        # EOF sits just after the last character (1:1 for an empty file)
        tokens.append(Token(TokenKind.EOF, "", self.line, self.col))
        return tokens

    def _match(self) -> tuple[TokenKind | None, str]:
        for kind, pattern in _PATTERNS:
            m = pattern.match(self.source, self.pos)
            if m:
                return kind, m.group()
        ch = self.source[self.pos]
        raise LexError("LEX001", f"unexpected character {show_char(ch)}", self.line, self.col)

    def _advance(self, text: str) -> None:
        """Move past `text`. \\n starts a new line; every other character (tab, \\r) is 1 column."""
        for ch in text:
            if ch == "\n":
                self.line += 1
                self.col = 1
            else:
                self.col += 1
        self.pos += len(text)
