from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
EDITOR_DIR = Path(__file__).resolve().parents[1]
PACKAGE_DIR = Path(__file__).resolve().parent

ENV_STEAM = "FLI_STEAM_DIR"
ENV_GAME = "FLI_GAME_DIR"
ENV_SAVE = "FLI_SAVE"
ENV_PATTERN = "FLI_PATTERN"
ENV_KEY = "FLI_AES_KEY"

KEY_FILE = REPO_ROOT / "local" / "aes_key.hex"
PATTERN_CANDIDATES = [
    REPO_ROOT / "reference" / "pattern" / "fli_sav_pattern.txt",
    REPO_ROOT / "local" / "fli_sav_pattern.txt",
]

APP_ID = "2993780"
SHIPPING_REL = Path("Game") / "Binaries" / "Win64" / "NFL1-Win64-Shipping.exe"
GAME_PROCESS_NAMES = ("NFL1-Win64-Shipping.exe", "EACLauncher.exe")

BACKUP_ROOT = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) / "FLiSaveEditor" / "backups"

def pattern_file() -> Path | None:
    if os.environ.get(ENV_PATTERN):
        p = Path(os.environ[ENV_PATTERN])
        return p if p.is_file() else None
    for p in PATTERN_CANDIDATES:
        if p.is_file():
            return p
    return None
