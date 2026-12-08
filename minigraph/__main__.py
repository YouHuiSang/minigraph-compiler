"""CLI: ./run.sh --phase {lex,parse,sema,ir} FILE [--json]

Exit codes: 0 = valid (result on stdout, stderr empty),
            2 = user error (bad source, unreadable file, bad arguments; stdout empty),
            1 = internal compiler error (one line on stderr, never a traceback).
--json only matters for the ir phase and is ignored otherwise.
"""

import argparse
import sys

from .compiler import PHASES, decode_source, run_phase
from .errors import CompileError


def main(argv: list[str] | None = None) -> int:
    # The parse tree (├──) and messages ('서') are not ASCII: never depend on the terminal locale.
    # backslashreplace: a file name that is not valid UTF-8 (\udcff) is printed, not a crash.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")

    ap = argparse.ArgumentParser(prog="run.sh", description="MiniGraph compiler")
    ap.add_argument("--phase", choices=PHASES, required=True)
    ap.add_argument("file")
    ap.add_argument("--json", action="store_true", help="print the IR as JSON (ir phase)")
    args = ap.parse_args(argv)  # bad arguments -> argparse prints usage and exits with 2

    try:
        with open(args.file, "rb") as f:
            data = f.read()
    except OSError as exc:
        print(f"{args.file}: error[IO001]: cannot read file: {exc.strerror}", file=sys.stderr)
        return 2

    try:
        print(run_phase(args.phase, decode_source(data), args.json))
        return 0
    except CompileError as err:
        print(err.format(args.file), file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001 -- any bug in the compiler -> exit 1, no traceback
        print(f"internal compiler error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
