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

def cmd_set_stock(args) -> int:
    sf = SaveFile.load(_save_path(args))
    sf.set_stock(args.category, args.index, args.stock)
    return 0

def cmd_set_play_time(args) -> int:
    sf = SaveFile.load(_save_path(args))
    sf.play_time_seconds = args.seconds
    if not args.dry_run:
        sf.save(out=Path(args.out) if args.out else None, reason="playtime")
    print(f"play_time\t{sf.play_time_seconds}")
    return 0

def cmd_set_island(args) -> int:
    sf = SaveFile.load(_save_path(args))
    sf.island_name = args.name
    if not args.dry_run:
        sf.save(out=Path(args.out) if args.out else None, reason="island")
    print("island_len\t", len(sf.island_name))
    return 0

def cmd_set_name(args) -> int:
    sf = SaveFile.load(_save_path(args))
    print(f"name_before\t{sf.character_name}")
    sf.character_name = args.name
    if not args.dry_run:
        sf.save(out=Path(args.out) if args.out else None, reason="name")
    print(f"name_after\t{sf.character_name}")
    return 0

def cmd_set_rank(args) -> int:
    sf = SaveFile.load(_save_path(args))
    sf.set_life_rank(args.life, args.rank)
    if not args.dry_run:
        sf.save(out=Path(args.out) if args.out else None, reason="rank")
    print(f"set\t{args.life}\trank\t{args.rank}")
    return 0

def cmd_set_exp(args) -> int:
    sf = SaveFile.load(_save_path(args))
    sf.set_life_exp(args.life, args.exp)
    if args.dry_run:
        return 0
    sf.save(out=Path(args.out) if args.out else None, reason="exp")
    print(f"set\t{args.life}\texp\t{args.exp}")
    return 0

def cmd_set_level(args) -> int:
    sf = SaveFile.load(_save_path(args))
    sf.set_life_level(args.life, args.level)
    if args.dry_run:
        print(f"packed_bytes\t{len(sf.packed_bytes())}")
        return 0
    sf.save(out=Path(args.out) if args.out else None, reason="level")
    print(f"set\t{args.life}\t{args.level}")
    return 0

def cmd_set_money(args) -> int:
    sf = SaveFile.load(_save_path(args))
    print(f"gold_before\t{sf.money}")
    sf.money = args.value
    print(f"gold_after\t{sf.money}")
    out = Path(args.out) if args.out else None
    if args.dry_run:
        packed = sf.packed_bytes()
        print(f"packed_bytes\t{len(packed)}")
        return 0
    sf.save(out=out, reason="gold")
    print("wrote\t", out or sf.path)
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
    p_money = sub.add_parser("set-money", help="set Dosh (gold)")
    p_money.add_argument("value", type=int)
    p_money.add_argument("--dry-run", action="store_true")
    p_money.add_argument("--out", help="write a copy instead of replacing the save")
    p_lv = sub.add_parser("set-level", help="set one Life level")
    p_lv.add_argument("life", help="life0000 .. life0014")
    p_lv.add_argument("level", type=int)
    p_lv.add_argument("--dry-run", action="store_true")
    p_lv.add_argument("--out")
    p_exp = sub.add_parser("set-exp", help="set one Life exp")
    p_exp.add_argument("life")
    p_exp.add_argument("exp", type=int)
    p_exp.add_argument("--dry-run", action="store_true")
    p_exp.add_argument("--out")
    p_rank = sub.add_parser("set-rank", help="set one Life license rank (0-7)")
    p_rank.add_argument("life")
    p_rank.add_argument("rank", type=int)
    p_rank.add_argument("--dry-run", action="store_true")
    p_rank.add_argument("--out")
    p_name = sub.add_parser("set-name", help="set character name (same length)")
    p_name.add_argument("name")
    p_name.add_argument("--dry-run", action="store_true")
    p_name.add_argument("--out")
    p_island = sub.add_parser("set-island", help="set island name (same length)")
    p_island.add_argument("name")
    p_island.add_argument("--dry-run", action="store_true")
    p_island.add_argument("--out")
    p_pt = sub.add_parser("set-play-time", help="set play time in seconds")
    p_pt.add_argument("seconds", type=int)
    p_pt.add_argument("--dry-run", action="store_true")
    p_pt.add_argument("--out")
    p_st = sub.add_parser("set-stock", help="set a stack count (needs matching inventory schema)")
    p_st.add_argument("category")
    p_st.add_argument("index", type=int)
    p_st.add_argument("stock", type=int)
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    if args.cmd == "info":
        return cmd_info(args)
    if args.cmd == "verify":
        return cmd_verify(args)
    if args.cmd == "set-money":
        return cmd_set_money(args)
    if args.cmd == "set-level":
        return cmd_set_level(args)
    if args.cmd == "set-exp":
        return cmd_set_exp(args)
    if args.cmd == "set-rank":
        return cmd_set_rank(args)
    if args.cmd == "set-name":
        return cmd_set_name(args)
    if args.cmd == "set-island":
        return cmd_set_island(args)
    if args.cmd == "set-play-time":
        return cmd_set_play_time(args)
    if args.cmd == "set-stock":
        return cmd_set_stock(args)
    return cmd_gui(args)
