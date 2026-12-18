# Findings

Verified facts. Update this file when a check lands.

This project is a closed-game binary editor. It does not live-edit a running process.

Schema is not vendored in git. Load it from gitignored `reference/pattern/` when present.

## Sample save (local, not in git)

| Fact | Value |
|---|---|
| Workspace file | `002DAE74-00-gamedata - Copy.bin` |
| Size | 204,928 bytes |
| First bytes | ciphertext (no plaintext magic) |
| Earlier published sample of the same name | 153,360 bytes (October 2026) |
| Unpacked GVAS | 8,132,517 bytes, magic `GVAS` |
| SaveGameVersion | 3 |
| Package UE4 / UE5 | 522 / 1012 |
| Engine | 5.4.4 |

Unpack with the community AES key succeeds. **Recompress with Python 3.15 zlib level 6 / memLevel 8 / wbits 15 is not byte-identical** (204,992 vs original zlib 204,879). An earlier sample reported an exact match on their smaller sample under Python 3.12. No-op writes therefore keep the original ciphertext. Edits recompress with those zlib settings and a new MD5 footer; the game is expected to accept any valid zlib stream.

This file is larger than their published sample. Field layout must be proved on **this** file before edits.

## Container

```
gamedata.bin = AES-256-ECB( PKCS#7( u32 gvas_size | zlib(gvas) | footer ) )
footer (34 bytes) = u32 1 | MD5(u32 gvas_size + zlib stream) | 14 x 0x00
zlib: level 6, memLevel 8, wbits 15
```

- No `L5SV` header, no XOR layer, no Oodle.
- File size is a multiple of 16.
- The 32-byte key is a 32-character ASCII string stored as UTF-16LE in `NFL1-Win64-Shipping.exe`. Scan candidates, keep the one that decrypts the first block to a size prefix plus a zlib header and then fully unpacks. The desktop window never shows or accepts the key. Tests and the command line may use a gitignored key file or `FLI_AES_KEY`. Do not commit the hex.

## GVAS body

- Header: `GVAS`, SaveGameVersion 3 on their October 2026 sample (UE4 522, UE5 1012, engine 5.4.4). Do not assume this file is version 3 until parsed.
- Class: `/Script/DP1Project.SaveData`
- After the class name: native field-by-field serialization, not tagged properties.
- Uncompressed body on their sample: about 8.1 MB.

## Game / save locations

- Steam app id `2993780`
- Shipping exe: `Game\Binaries\Win64\NFL1-Win64-Shipping.exe`
- Steam save: `userdata\<account>\2993780\remote\*gamedata.bin`
- Direct-launch save: `%LOCALAPPDATA%\Game\Saved\SaveGames` (if the exe is started by hand)

## This save vs the 2.2.0 pattern (2026-12-18)

Checked with our parser and `fli_sav_pattern.txt` on the 204,928-byte file.

| Region | Result |
|---|---|
| `Header` | Parses. SaveGameVersion **3**, engine **5.4.4**, class `/Script/DP1Project.SaveData`, **119** custom versions (another sample had 120). Header ends at GVAS offset 2454. |
| `m_HeaderData` | Parses (49 bytes). |
| `m_PlayData` | Parses. `Money` is s32 **205173**. `playTime` u32 present. |
| `m_FlagStatus` | Parses (ends at offset 166510). |
| `m_InventoryStatus` | **Parses** on the Steam `*gamedata.bin` with a local layout: consume starts with `00 00 None\0` plus a u16 (63 on this file), then stack records with no array count. Later pockets use a u32 count. `InventoryInfoCore` has no `creatorItemShapeId`. Equip add-status is `u8 Type` + `s32 Value`. The slice 166510–958461 re-encodes byte-exact. Full SaveData still does not, because later groups may differ. |
| Life levels | `Map<Name,u16>` of `life0000`–`life0014` is still present later in the body (Brand New level 3). Located by scanning, not by walking inventory. |

Edits on this file patch scalars in the unpacked GVAS, then recompress. Inventory stack counts patch the `stockNum` u16 in place. Do not rewrite the whole SaveData tree.

Empty slots store ItemId as the 4-character name `None` (9 bytes). Typical item ids are longer, so filling an empty slot without inserting bytes only works when the new id encodes to the same size. `add_item` refuses when no empty slot has that stored length.

`FlagStatus_P` walks on this layout (ends at GVAS offset 166510). `skillPanelBitFlag` and `skillPanelUnlockBitFlag` are 2048 u8 values each. `skilllist.txt` has 1112 names, which is not that length and 2048 is not an even split across 14 lives, so panel bits stay numbered.

`AvatarStatusBodyParam` in the 2.2.0 pattern names hair, face, voice, and color ids. That struct lives on `m_AvatarStatus` after inventory, so it is not walked on this file. The Appearance page is withheld until those names are scanned in the GVAS or the tree parses past inventory.

`HugeMapStatusP` and `WeatherStatusP` sit after inventory. Area ranks are already patched by scanning `map200000_area001`–`015`. Active map events and weather are not located that way. The Events page is withheld.

`RecipeStatusP.recipeInfoMap` sits after inventory. `FlagStatus_P` already has `GlobalLibraryFlag` / `GlobalLibraryNewFlag`, but those bits are not mapped to recipes, encyclopedia rows, or gifts. The Collection page is withheld.

Workshop crafts need a parsed inventory slot plus `InventoryInfoEquip` grade, quality, bonus, and skills. Those sit in `m_InventoryStatus`. The Workshop page is withheld until inventory round-trips.

`PLAY_DATA_P.playCountData` (`PLAY_DATA_COUNT`) parses with play data. Integer counters there are editable. `startDateTime` and `saveDateTime` are s64 ticks shown read-only. Maps and the `islandPurchaseNums` array are left alone.

Island name stays on the Player page. Placed buildings, houses, terrain, and buddies live in `CraftAreaStatusP` / `GDDNpcStatusP` after inventory. The Island layout page is withheld. Ginormosia area ranks stay on their own page.

## Known field paths

| What | Path |
|---|---|
| Dosh | `saveData.m_PlayData.Money` (s32) |
| Character name | `m_CharaStatus.m_stAvatarP[0].m_name` |
| Island name | `m_PlayData.islandName` |
| Play time | `m_PlayData.playTime` (u32 seconds) |
| Life level | `m_stAvatarP[0].m_lv` Map Name→u16, ids `life0000`–`life0014` |
| Life exp | `m_stAvatarP[0].m_exp` Map Name→u32 |
| License rank | `m_stAvatarP[0].m_lifeStatus[].licenseRank` |
| Ginormosia area | `m_HugeMapStatusP.areaStatus` Map Name→`HugeMapAreaStatusP`: u8 `nowAreaRank`, u8 `releaseAreaRank`, u32 `AreaPoint`. Keys `map200000_area001`–`015`. One map on the local save; full parse still stops at inventory, so the editor scans this map. |
| Stacks | `m_InventoryStatus.inv*` `stockNum` u16 |

## Out of scope here

Live edit, UE4SS, skipping EAC, live map. Writes stay file-based with the game closed.
