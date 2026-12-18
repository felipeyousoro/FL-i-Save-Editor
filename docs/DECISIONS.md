# Decisions

| Decision | Choice | Why |
|---|---|---|
| Live edit | Not built | User rule: game closed, binary only. |
| GUI | customtkinter | Native Python window. |
| GUI chrome | Navy-slate CustomTkinter sidebar, header pills, collapsible files card | Version pills still read `SaveGameVersion` from the file. The window never displays the save key. Edits stay in memory until Write save. |
| Editor icons | Wiki HUD PNGs in `assets/icons/`, then drawn glyphs | Life hex icons, Ginormosia region icons, Dosh, EXP, and rank come from fantasylife.wiki.gg (CC-BY-SA). Missing files still fall back to glyphs. |
| Icon images | Pillow | `icons.py` imports `PIL` for PNG load and drawn glyphs. CustomTkinter does not install it. |
| Save & launch | `steam://rungameid/2993780` after apply | Direct shipping-exe start writes a different save folder. Agent rules forbid EAC launch changes. |
| Ginormosia ranks | Scan `map200000_area001`–`015`, patch the 6-byte area record in place | `m_HugeMapStatusP` sits after the inventory parse failure. |
| First GUI screen | Read-only, show save-file version | `SaveGameVersion` plus engine version before any edit control. |
| Python | 3.15.2 already on PATH | This PC already runs 3.15.2. Do not install another interpreter. |
| Crypto | pycryptodome | AES-256-ECB + PKCS#7. |
| Parser | Our modules + gitignored schema | Pattern file may live in `reference/pattern/` or `reference/fli_save_editor/`. |
| Inventory | Local pocket parser, in-place `stockNum` | Consume has no u32 count on this save; later pockets do. |
| Edit order | Gold, then level, then one field per commit | User rule. |
| Exe | PyInstaller onedir, GitHub Actions `python-version: '3.15'` | Match this machine. Fail the job if `*.bin` / `*.hex` / `*.usmap` appear in the artifact. |
| Real save in CI | No | Tests use a synthetic container. Local tests may use `FLI_SAVE` and the game exe. |
| Product name | FL-i Save Editor | Window title and exe `FLiSaveEditor`. |
| Backups | `%LOCALAPPDATA%\FLiSaveEditor\backups\` | SHA-256 next to each copy. |
| README banner | Steam library hero 2x plus library logo PNG, text “Save Editor” | Official LEVEL-5 store art, not generated. Rebuild with `python editor/scripts/make_banner.py`. |
| Play records | Patch `playCountData` ints in place | Nested in parsed `m_PlayData`; maps and arrays stay untouched. |
