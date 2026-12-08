"""Compiler errors. Every error has a code listed in docs/errors.md."""


class CompileError(Exception):
    """An error in the user's MiniGraph program (exit code 2)."""

    def __init__(self, code: str, message: str, line: int, col: int):
        super().__init__(message)
        self.code = code
        self.message = message
        self.line = line
        self.col = col

    def format(self, filename: str) -> str:
        return f"{filename}:{self.line}:{self.col}: error[{self.code}]: {self.message}"


class LexError(CompileError):
    pass


class ParseError(CompileError):
    pass


class SemanticError(CompileError):
    pass


class SemanticErrors(CompileError):
    """Semantic analysis collects every error before stopping."""

    def __init__(self, errors: list[SemanticError]):
        first = errors[0]
        super().__init__(first.code, first.message, first.line, first.col)
        self.errors = errors

    def format(self, filename: str) -> str:
        return "\n".join(e.format(filename) for e in self.errors)
