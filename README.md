<p align="center">
  <img src="assets/banner.png" alt="Fantasy Life i Save Editor" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Windows-10%2B-0078D4" alt="Windows">
  <img src="https://img.shields.io/badge/Python-3.15-3776AB" alt="Python 3.15">
  <img src="https://img.shields.io/badge/Steam-2993780-171a21" alt="Steam app 2993780">
</p>

<p align="center"><b>Offline save editor for Fantasy Life i. The game stays closed.</b></p>

FL-i Save Editor reads and writes Steam `*gamedata.bin` for **Fantasy Life i: The Girl Who Steals Time** while `NFL1-Win64-Shipping.exe` is not running. It unpacks the AES container, edits fields in memory, and only writes after a SHA-256 backup and a byte-exact pack round-trip. The window never shows or accepts the save key.

## Install

Python 3.15 on PATH, a Steam install of the game, and a `*gamedata.bin` save. The editor takes the save key from `NFL1-Win64-Shipping.exe` (or a gitignored key file / `FLI_AES_KEY`). This repo does not install another interpreter.

```
python -m pip install -r editor/requirements.txt
python -m fli_editor
```

Schema for the native save body: clone the save pattern into gitignored `reference/pattern/` so `fli_sav_pattern.txt` is present. That file is not shipped in this repo.

**Windows exe.** GitHub Actions workflow `.github/workflows/windows-exe.yml` (Python 3.15, PyInstaller onefile `FLiSaveEditor.exe`). Local build:

```
python -m PyInstaller --windowed --onefile --name FLiSaveEditor --paths editor --hidden-import PIL --hidden-import PIL.Image --hidden-import PIL.ImageDraw --collect-all PIL --add-data "assets/icons;assets/icons" editor/launcher.py
```

Run `dist\FLiSaveEditor.exe`. Drop optional life and stat PNGs into `assets/icons/` before packaging.

## How it works

```mermaid
flowchart LR
  Closed[Game closed] --> Unpack[Unpack gamedata.bin]
  Unpack --> Memory[Edit in the window]
  Memory --> Guard{Game still closed and file unchanged?}
  Guard -->|no| Refuse[Refuse the write]
  Guard -->|yes| Backup[SHA-256 backup]
  Backup --> Pack[Pack and round-trip]
  Pack -->|mismatch| Refuse
  Pack -->|byte-exact| Write[Write save]
```

## Features

- **Player.** Character name, island name, Dosh, play time as hours and minutes.
- **Lives.** Level, exp, and license rank on grouped life cards.
- **Inventory.** Pocket stacks, and add an item into an empty same-size slot.
- **Workshop.** Grade, quality, and skills when crafting into the inventory.
- **Appearance.** BodyParam names on the avatar.
- **Events.** Weather and ActiveEventInfo.
- **Collection.** Recipe map.
- **Island.** Areas and buddies.
- **Ginormosia.** Area rank, unlock, and points.
- **Records.** Play counts from `playCountData`.
- **Backups.** List, restore, and copy SHA-256 backups from the window.

The header shows `SaveGameVersion` and the engine version as soon as a save opens.

## Command line

```
python -m fli_editor
python -m fli_editor info --save path\to\gamedata.bin
python -m fli_editor verify --save path\to\gamedata.bin
```

Environment: `FLI_SAVE`, `FLI_GAME_DIR`, `FLI_STEAM_DIR`, `FLI_PATTERN`.

Field commands (`--dry-run` and `--out` on most of them):

```
python -m fli_editor set-money 999999
python -m fli_editor set-level life0000 99
python -m fli_editor set-exp life0000 0
python -m fli_editor set-rank life0000 7
python -m fli_editor set-name Name
python -m fli_editor set-island Island
python -m fli_editor set-play-time 3600
python -m fli_editor set-stock category index stock
```

## Safety

Writes refuse if the game process is running, if the file changed since load, or if the packed output does not round-trip. Every write copies the current file under `%LOCALAPPDATA%\FLiSaveEditor\backups\` with a SHA-256 sidecar.

Do not commit `*.bin`, `*.hex`, `*.usmap`, Steam ids, character names from real saves, or `reference/`.

This is an unofficial fan tool and is not affiliated with LEVEL-5 Inc. Banner art is the published Steam library hero and logo with the words “Save Editor” added. Artwork © 2025 LEVEL5 Inc.
