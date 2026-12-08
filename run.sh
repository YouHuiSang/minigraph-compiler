#!/usr/bin/env bash
# Usage: ./run.sh --phase {lex|parse|sema|ir} FILE [--json]
PYTHONPATH="$(cd "$(dirname "$0")" && pwd)" exec python3 -m minigraph "$@"
