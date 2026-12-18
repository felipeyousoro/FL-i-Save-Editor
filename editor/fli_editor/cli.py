"""Command-line entry. Subcommands are added in later phases."""

from __future__ import annotations

import argparse
import sys

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fli-editor", description="Offline Fantasy Life i save editor")
    parser.add_argument("--save", help="path to *gamedata.bin")
    parser.parse_args(argv if argv is not None else sys.argv[1:])
    parser.print_help()
    return 0
