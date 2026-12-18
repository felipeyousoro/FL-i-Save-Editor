# Agent rules

Offline Fantasy Life i save editor. Game closed. Binary files only.

## Scope

- Read and write `*gamedata.bin` while `NFL1-Win64-Shipping.exe` is not running.
- Do not build live edit, UE4SS, mailbox mods, or EAC launch changes.

## Python

- Use the interpreter already on PATH (`python`). This repo targets 3.15.2.
- Do not install another Python version.
- Pip may install packages into that environment (`pycryptodome`, `pytest`, `customtkinter`, `pyinstaller`).

## Secrets and saves

- Never commit `*.bin`, `*.hex`, `*.usmap`, Steam ids, character names from real saves, or `reference/`.
- The example save in the workspace is local only. Do not upload it.
- The save AES key is read from the installed game exe at runtime, or from a gitignored key file.

## Editing rules

- A save is editable only when unpack→pack and parse→reserialize are both byte-exact.
- Refuse writes if the game process is running, if the file changed since load, or if the packed output does not roundtrip.
- Backup with SHA-256 before every write.
- One field per edit commit: gold, then life level, then exp, rank, name, island, play time, stacks.

## GUI

- Show `SaveGameVersion` and the engine version as soon as a save opens.
- Do not hardcode version 3.

## Docs and git

- Record findings in `docs/FINDINGS.md` and decisions in `docs/DECISIONS.md`.
- Each finished plan phase ends with one Conventional Commit.
- Do not push unless asked.
