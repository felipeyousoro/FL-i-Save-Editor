"""Locate Steam, the game install, and *gamedata.bin saves."""

from __future__ import annotations

import os
import re
import string
from dataclasses import dataclass, field
from pathlib import Path

from . import paths

_TOKEN = re.compile(r'"((?:[^"\\]|\\.)*)"|([{}])')
_COMMON_STEAM = (r"Program Files (x86)\Steam", r"Program Files\Steam", r"Steam", r"Games\Steam")
_COMMON_LIBS = (r"SteamLibrary", r"Steam", r"Games\SteamLibrary", r"Games\Steam")
STEAMID64_BASE = 76561197960265728

def is_gamedata_save(path: Path) -> bool:
    """Steam writes <id>-00-gamedata.bin; copies may be *-gamedata*.bin."""
    name = path.name.lower()
    return name.endswith(".bin") and "gamedata" in name

def iter_gamedata_saves(folder: Path):
    try:
        files = folder.iterdir()
    except OSError:
        return
    for f in files:
        if f.is_file() and is_gamedata_save(f):
            yield f

def parse_vdf(text: str) -> dict:
    text = re.sub(r"//[^\n]*", "", text)
    root: dict = {}
    stack = [root]
    key = None
    for m in _TOKEN.finditer(text):
        s, brace = m.group(1), m.group(2)
        if brace == "{":
            child: dict = {}
            stack[-1][key if key is not None else ""] = child
            stack.append(child)
            key = None
        elif brace == "}":
            if len(stack) > 1:
                stack.pop()
            key = None
        else:
            s = s.replace("\\\\", "\\").replace('\\"', '"')
            if key is None:
                key = s
            else:
                stack[-1][key] = s
                key = None
    return root

def _read_vdf(path: Path) -> dict:
    try:
        return parse_vdf(path.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return {}

def _ci(d: dict, key: str):
    for k, v in d.items():
        if k.lower() == key.lower():
            return v
    return None

def _drives() -> list[Path]:
    return [Path(f"{d}:\\") for d in string.ascii_uppercase if os.path.exists(f"{d}:\\")]

def _registry_steam_paths() -> list[Path]:
    out = []
    try:
        import winreg
    except ImportError:
        return out
    for hive, sub, name in (
        (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath"),
    ):
        try:
            with winreg.OpenKey(hive, sub) as k:
                out.append(Path(winreg.QueryValueEx(k, name)[0]))
        except OSError:
            pass
    return out

def _is_steam_root(p: Path) -> bool:
    return (p / "steamapps").is_dir() and ((p / "steam.exe").is_file() or (p / "userdata").is_dir())

def _valid_roots(cands: list[Path]) -> list[Path]:
    seen, out = set(), []
    for c in cands:
        try:
            r = c.resolve()
        except OSError:
            continue
        if str(r).lower() not in seen and _is_steam_root(r):
            seen.add(str(r).lower())
            out.append(r)
    return out

def find_steam_roots() -> list[Path]:
    cands: list[Path] = []
    if os.environ.get(paths.ENV_STEAM):
        cands.append(Path(os.environ[paths.ENV_STEAM]))
    out = _valid_roots(cands + _registry_steam_paths())
    if out:
        return out
    return _valid_roots([d / c for d in _drives() for c in _COMMON_STEAM])

def library_folders(steam_root: Path) -> list[Path]:
    libs = [steam_root]
    for name in ("steamapps/libraryfolders.vdf", "config/libraryfolders.vdf"):
        data = _ci(_read_vdf(steam_root / name), "libraryfolders") or {}
        for k, v in data.items():
            if isinstance(v, dict) and _ci(v, "path"):
                libs.append(Path(_ci(v, "path")))
            elif k.isdigit() and isinstance(v, str):
                libs.append(Path(v))
    seen, out = set(), []
    for p in libs:
        key = str(p).lower()
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out

def _is_game_dir(p: Path) -> bool:
    return (p / paths.SHIPPING_REL).is_file()

def game_dir_in_library(lib: Path) -> Path | None:
    manifest = lib / "steamapps" / f"appmanifest_{paths.APP_ID}.acf"
    if manifest.is_file():
        state = _ci(_read_vdf(manifest), "AppState") or {}
        installdir = _ci(state, "installdir")
        if installdir and _is_game_dir(lib / "steamapps" / "common" / installdir):
            return lib / "steamapps" / "common" / installdir
    common = lib / "steamapps" / "common"
    if common.is_dir():
        for d in common.iterdir():
            if d.is_dir() and _is_game_dir(d):
                return d
    return None

def remembered_shipping_exe() -> Path | None:
    try:
        p = Path(paths.GAME_EXE_FILE.read_text(encoding="utf-8").strip())
    except OSError:
        return None
    return p if p.is_file() else None

def remember_shipping_exe(exe: Path) -> None:
    paths.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    paths.GAME_EXE_FILE.write_text(str(Path(exe).resolve()), encoding="utf-8")

def shipping_exe_from_hint(hint: Path) -> Path | None:
    hint = Path(hint)
    if hint.is_file() and hint.name.lower() == paths.SHIPPING_EXE_NAME.lower():
        return hint
    if hint.is_dir():
        cand = hint / paths.SHIPPING_REL
        if cand.is_file():
            return cand
        deep = hint / paths.SHIPPING_EXE_NAME
        if deep.is_file():
            return deep
    return None

def find_shipping_exes() -> list[Path]:
    out: list[Path] = []

    def add(p: Path | None) -> None:
        if p and p.is_file() and all(str(p).lower() != str(o).lower() for o in out):
            out.append(p)

    add(remembered_shipping_exe())
    env = os.environ.get(paths.ENV_GAME)
    if env:
        add(shipping_exe_from_hint(Path(env)))
    for game in find_game_dirs():
        add(game / paths.SHIPPING_REL)
    return out

def find_game_dirs() -> list[Path]:
    out: list[Path] = []

    def add(p: Path | None) -> None:
        if p and _is_game_dir(p) and all(str(p).lower() != str(o).lower() for o in out):
            out.append(p)

    if os.environ.get(paths.ENV_GAME):
        add(Path(os.environ[paths.ENV_GAME]))
    for root in find_steam_roots():
        for lib in library_folders(root):
            add(game_dir_in_library(lib))
    if not out:
        for d in _drives():
            for c in _COMMON_LIBS:
                add(game_dir_in_library(d / c))
    return out

@dataclass
class SaveLocation:
    path: Path
    kind: str
    account_id: str | None = None
    persona: str | None = None
    most_recent_user: bool = False
    mtime: float = field(default=0.0)

def _login_users(steam_root: Path) -> dict[str, tuple[str | None, bool]]:
    users = _ci(_read_vdf(steam_root / "config" / "loginusers.vdf"), "users") or {}
    out = {}
    for sid64, info in users.items():
        if sid64.isdigit() and isinstance(info, dict):
            out[str(int(sid64) - STEAMID64_BASE)] = (
                _ci(info, "PersonaName"),
                _ci(info, "MostRecent") == "1",
            )
    return out

def _saves_under_userdata(ud: Path, users: dict[str, tuple[str | None, bool]] | None = None) -> list[SaveLocation]:
    found: list[SaveLocation] = []
    if not ud.is_dir():
        return found
    users = users or {}
    try:
        accounts = list(ud.iterdir())
    except OSError:
        return found
    for acct in accounts:
        if not acct.is_dir() or not acct.name.isdigit():
            continue
        remote = acct / paths.APP_ID / "remote"
        if not remote.is_dir():
            continue
        persona, recent = users.get(acct.name, (None, False))
        for f in iter_gamedata_saves(remote):
            try:
                mtime = f.stat().st_mtime
            except OSError:
                mtime = 0.0
            found.append(SaveLocation(f, "steam", acct.name, persona, recent, mtime))
    return found

def find_saves() -> list[SaveLocation]:
    found: list[SaveLocation] = []
    seen: set[str] = set()

    def add_all(items: list[SaveLocation]) -> None:
        for s in items:
            key = str(s.path).lower()
            if key not in seen:
                seen.add(key)
                found.append(s)

    for root in find_steam_roots():
        add_all(_saves_under_userdata(root / "userdata", _login_users(root)))
    local = os.environ.get("LOCALAPPDATA")
    if local:
        d = Path(local) / "Game" / "Saved" / "SaveGames"
        if d.is_dir():
            for f in iter_gamedata_saves(d):
                try:
                    mtime = f.stat().st_mtime
                except OSError:
                    mtime = 0.0
                add_all([SaveLocation(f, "direct-launch", mtime=mtime)])
    found.sort(key=lambda s: (s.kind == "steam", s.most_recent_user, s.mtime), reverse=True)
    return found

def default_save() -> Path | None:
    if os.environ.get(paths.ENV_SAVE):
        return Path(os.environ[paths.ENV_SAVE])
    saves = find_saves()
    return saves[0].path if saves else None
