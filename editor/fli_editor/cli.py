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

def cmd_verify(args) -> int:
    from . import container, safety

    path = _save_path(args)
    sf = SaveFile.load(path)
    print(f"save_game_version\t{sf.save_game_version}")
    print(f"header_ok\tyes")
    print(f"play_data_ok\t{'yes' if sf.play is not None else 'no'}")
    print(f"full_body_ok\t{'yes' if sf.full_data is not None else 'no'}")
    packed = sf.packed_bytes()
    print(f"ciphertext_unchanged\t{packed == sf.raw}")
    print(f"game_running\t{', '.join(safety.running_game_processes()) or 'no'}")
    gvas = container.unpack(packed, sf.key).gvas
    print(f"repack_gvas_ok\t{gvas == sf.gvas}")
    return 0

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fli-editor", description="Offline Fantasy Life i save editor")
    parser.add_argument("--save", help="path to *gamedata.bin")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("gui", help="open the window")
    sub.add_parser("info", help="print save file version")
    sub.add_parser("verify", help="check container, header, and write guard")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    if args.cmd == "info":
        return cmd_info(args)
    if args.cmd == "verify":
        return cmd_verify(args)
    return cmd_gui(args)
