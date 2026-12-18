# Decisions

| Decision | Choice | Why |
|---|---|---|
| Live edit | Not built | User rule: game closed, binary only. |
| GUI | customtkinter | Native Python window. |
| GUI chrome | Tabs Player / Lives / Ginormosia, CTkScrollableFrame, PIL glyphs | Lives overflowed a packed frame with no scrollbar. Icons are drawn, not ripped from the game. |
| Ginormosia ranks | Scan `map200000_area001`–`015`, patch the 6-byte area record in place | `m_HugeMapStatusP` sits after the inventory parse failure. |
| First GUI screen | Read-only, show save-file version | `SaveGameVersion` plus engine version before any edit control. |
| Python | 3.15.2 already on PATH | This PC already runs 3.15.2. Do not install another interpreter. |
| Crypto | pycryptodome | AES-256-ECB + PKCS#7. |
| Parser | Our modules + gitignored schema | Pattern file may live in `reference/pattern/`. |
| Edit order | Gold, then level, then one field per commit | User rule. |
| Exe | PyInstaller onedir, GitHub Actions `python-version: '3.15'` | Match this machine. Fail the job if `*.bin` / `*.hex` / `*.usmap` appear in the artifact. |
| Real save in CI | No | Tests use a synthetic container. Local tests may use `FLI_SAVE` and the game exe. |
| Product name | FL-i Save Editor | Window title and exe `FLiSaveEditor`. |
| Backups | `%LOCALAPPDATA%\FLiSaveEditor\backups\` | SHA-256 next to each copy. |
