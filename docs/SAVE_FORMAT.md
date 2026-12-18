# Save format notes

## Container

See [FINDINGS.md](FINDINGS.md). Implement in `editor/fli_editor/container.py`.

Key discovery: UTF-16LE runs of 32 printable ASCII characters in `NFL1-Win64-Shipping.exe`. A candidate is valid when decrypted byte 4 is a zlib CMF with method 8 and the CMF/FLG pair is a multiple of 31, then a full unpack succeeds.

Optional local key file (gitignored): `local/aes_key.hex` (64 hex chars). Used by unpack, tests, and the command line — not a window field. Prefer the game exe when the file key fails after a game update.

## GVAS header (`SaveFile.header`)

Native layout from the community pattern (names only):

| Field | Type |
|---|---|
| magic | u32 (`GVAS` little-endian) |
| save_game_version | u32 — this is the **save file version** shown in the GUI |
| package_version_ue4 | u32 |
| package_version_ue5 | u32 |
| engine_major / minor / patch | u16 × 3 |
| engine_build | u32 |
| engine_version | FString |
| customVersionFormat | u32 |
| hashableIndexMap | Map GUID→u32 |
| saveDataClassName | FString (`/Script/DP1Project.SaveData`) |

FString: s32 length. `> 0` UTF-8 including trailing NUL. `< 0` UTF-16LE character count including NUL. `0` empty.

## Body

`SaveData` is native serialization. A generic tagged-property GVAS tool will not roundtrip it.

Root after header: `saveData` then the `m_*` groups (`m_PlayData`, `m_CharaStatus`, …).

Life ids: `life0000` Brand New through `life0014` Artist.

Inventory handles (verify locally): `((slot+1)*4) << 16 | (bagBase + slot)` with bag bases Consume `0x0000`, Weapon `0x1000`, Material `0x7000`, Recipe `0x8000`, Important `0x9000`.

## Roundtrip gate

1. Decrypt + decompress.
2. Parse the whole GVAS.
3. Reserialize; bytes must match step 1.
4. Recompress + encrypt with zlib level 6, memLevel 8, wbits 15; bytes must match the original file.

If either check fails, refuse to edit and write the mismatch in FINDINGS.
