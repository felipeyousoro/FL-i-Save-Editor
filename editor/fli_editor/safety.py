from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import os
import shutil
import subprocess
from pathlib import Path

from . import paths

class SafetyError(RuntimeError):
    pass

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()

def running_game_processes() -> list[str]:
    if os.name != "nt":
        return []
    out = subprocess.run(
        ["tasklist", "/FO", "CSV", "/NH"],
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ).stdout
    wanted = {n.lower() for n in paths.GAME_PROCESS_NAMES}
    found = {row[0] for row in csv.reader(io.StringIO(out)) if row and row[0].lower() in wanted}
    return sorted(found)

def require_game_closed() -> None:
    procs = running_game_processes()
    if procs:
        raise SafetyError(f"game is running ({', '.join(procs)}); file writes are locked")

def backup(save: Path, reason: str) -> Path:
    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    dest_dir = paths.BACKUP_ROOT / f"{stamp}_{reason}"
    n = 1
    while dest_dir.exists():
        n += 1
        dest_dir = paths.BACKUP_ROOT / f"{stamp}_{reason}-{n}"
    dest_dir.mkdir(parents=True, exist_ok=False)
    dest = dest_dir / save.name
    shutil.copy2(save, dest)
    digest = sha256_file(dest)
    if digest != sha256_file(save):
        raise SafetyError("backup copy hash does not match the source")
    (dest_dir / "SHA256.txt").write_text(f"{digest}  {save.name}\n", encoding="ascii")
    return dest

def list_backups() -> list[dict]:
    out = []
    root = paths.BACKUP_ROOT
    if not root.is_dir():
        return out
    for d in sorted((p for p in root.iterdir() if p.is_dir()), reverse=True):
        bins = sorted(d.glob("*.bin"))
        if not bins:
            continue
        sums = d / "SHA256.txt"
        noted = ""
        if sums.exists():
            noted = sums.read_text(encoding="ascii", errors="replace").split()[0].upper()
        _stamp, sep, rest = d.name.partition("_")
        reason = rest if sep else d.name
        out.append({
            "path": bins[0],
            "dir": d,
            "name": d.name,
            "reason": reason,
            "intact": noted == sha256_file(bins[0]) if noted else None,
        })
    return out

def restore(save: Path, backup_file: Path) -> Path:
    require_game_closed()
    backup_file = Path(backup_file)
    save = Path(save)
    if not backup_file.is_file():
        raise SafetyError("backup file is missing")
    sums = backup_file.parent / "SHA256.txt"
    if sums.exists():
        noted = sums.read_text(encoding="ascii", errors="replace").split()[0].upper()
        if noted and noted != sha256_file(backup_file):
            raise SafetyError("backup does not match its SHA-256 record")
    dest = backup(save, "before-restore")
    atomic_write(save, backup_file.read_bytes())
    return dest

def copy_save(save: Path, dest: Path) -> Path:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(save, dest)
    digest = sha256_file(dest)
    if digest != sha256_file(save):
        raise SafetyError("copy hash does not match the source")
    dest.with_name(dest.name + ".SHA256.txt").write_text(f"{digest}  {dest.name}\n", encoding="ascii")
    return dest

def atomic_write(target: Path, data: bytes) -> None:
    tmp = target.with_name(target.name + ".flieditor.tmp")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, target)

def write_save(path: Path, data: bytes, original_raw: bytes, reason: str = "edit") -> Path:
    require_game_closed()
    if path.exists() and path.read_bytes() != original_raw:
        raise SafetyError("save file changed on disk since it was loaded")
    dest = backup(path, reason)
    atomic_write(path, data)
    return dest
