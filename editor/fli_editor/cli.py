"""Command-line entry."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import steam
from .savefile import SaveFile

def _save_path(args) -> Path:
    if args.save:
        return Path(args.save)
    found = steam.default_save()
    if found is None:
        raise SystemExit("no save path; pass --save")
    return found

def cmd_gui(_args) -> int:
    from .gui import run

    run()
    return 0

def cmd_info(args) -> int:
    sf = SaveFile.load(_save_path(args))
    print(f"file\t{sf.path}")
    print(f"save_game_version\t{sf.save_game_version}")
    print(f"engine\t{sf.engine_version_string}")
    print(f"class\t{sf.save_class}")
    return 0

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fli-editor", description="Offline Fantasy Life i save editor")
    parser.add_argument("--save", help="path to *gamedata.bin")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("gui", help="open the window")
    sub.add_parser("info", help="print save file version")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    if args.cmd == "info":
        return cmd_info(args)
    return cmd_gui(args)
