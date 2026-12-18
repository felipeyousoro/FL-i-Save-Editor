# FL-i Save Editor

Offline save editor for **Fantasy Life i: The Girl Who Steals Time** (Steam app 2993780).

The game must be closed. This project does not live-edit a running process.

## Requirements

- Python 3.15 on PATH (this repo does not install another interpreter)
- A Steam install of the game (the editor reads the save key from `NFL1-Win64-Shipping.exe`; the window never shows or accepts that key)
- A `*gamedata.bin` save

```
python -m pip install -r editor/requirements.txt
```

Schema for the native save body: clone the save pattern into gitignored `reference/pattern/` so `fli_sav_pattern.txt` is present. That file is not shipped in this repo.

## Run

```
python -m fli_editor
python -m fli_editor info --save path\to\gamedata.bin
python -m fli_editor verify --save path\to\gamedata.bin
```

Environment: `FLI_SAVE`, `FLI_GAME_DIR`, `FLI_STEAM_DIR`, `FLI_PATTERN`.

Every write makes a SHA-256 backup under `%LOCALAPPDATA%\FLiSaveEditor\backups\` and refuses if the game is running.

Do not commit save files or keys.

Windows exe: GitHub Actions workflow `.github/workflows/windows-exe.yml` (Python 3.15, PyInstaller **onefile** `FLiSaveEditor.exe`). Local build: `python -m PyInstaller --windowed --onefile --name FLiSaveEditor --paths editor --hidden-import PIL --hidden-import PIL.Image --hidden-import PIL.ImageDraw --collect-all PIL --add-data "assets/icons;assets/icons" editor/launcher.py` then run `dist\FLiSaveEditor.exe`. Do not copy only the onedir `FLiSaveEditor.exe` without `_internal`. Drop optional life and stat PNGs into `assets/icons/` before packaging.
