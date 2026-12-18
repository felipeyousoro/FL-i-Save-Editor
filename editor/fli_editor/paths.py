from __future__ import annotations

import os
import sys
from pathlib import Path

def _roots() -> list[Path]:
    out: list[Path] = []
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            out.append(Path(meipass))
        out.append(Path(sys.executable).resolve().parent)
    out.append(Path(__file__).resolve().parents[2])
    seen: set[str] = set()
    uniq: list[Path] = []
    for p in out:
        key = str(p).lower()
        if key not in seen:
            seen.add(key)
            uniq.append(p)
    return uniq

REPO_ROOT = _roots()[-1]
EDITOR_DIR = Path(__file__).resolve().parents[1]
PACKAGE_DIR = Path(__file__).resolve().parent

ENV_STEAM = "FLI_STEAM_DIR"
ENV_GAME = "FLI_GAME_DIR"
ENV_SAVE = "FLI_SAVE"
ENV_PATTERN = "FLI_PATTERN"
ENV_KEY = "FLI_AES_KEY"

KEY_FILE = next(
    (r / "local" / "aes_key.hex" for r in _roots() if (r / "local" / "aes_key.hex").is_file()),
    _roots()[-1] / "local" / "aes_key.hex",
)
PATTERN_CANDIDATES = [
    r / "reference" / "pattern" / "fli_sav_pattern.txt" for r in _roots()
] + [
    r / "reference" / "fli_save_editor" / "fli_sav_pattern.txt" for r in _roots()
] + [
    r / "fli_sav_pattern.txt" for r in _roots()
] + [
    r / "local" / "fli_sav_pattern.txt" for r in _roots()
]

APP_ID = "2993780"
SHIPPING_REL = Path("Game") / "Binaries" / "Win64" / "NFL1-Win64-Shipping.exe"
GAME_PROCESS_NAMES = ("NFL1-Win64-Shipping.exe", "EACLauncher.exe")

CONFIG_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) / "FLiSaveEditor"
BACKUP_ROOT = CONFIG_DIR / "backups"
GAME_EXE_FILE = CONFIG_DIR / "game_exe.txt"
AES_KEY_FILE = CONFIG_DIR / "aes_key.txt"
SHIPPING_EXE_NAME = "NFL1-Win64-Shipping.exe"

def pattern_file() -> Path | None:
    if os.environ.get(ENV_PATTERN):
        p = Path(os.environ[ENV_PATTERN])
        return p if p.is_file() else None
    for p in PATTERN_CANDIDATES:
        if p.is_file():
            return p
    return None
