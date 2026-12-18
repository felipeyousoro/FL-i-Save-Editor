# Step-by-step plan

Each phase ends with one Conventional Commit.

| Phase | Work | Commit |
|---|---|---|
| 0 | Docs, agent rules, gitignore | `docs: add rebuild plan and agent rules` |
| 1 | Package skeleton, requirements | `chore: scaffold the editor package` |
| 2 | AES/zlib container, key from game exe | `feat: unpack and repack gamedata.bin` |
| 3 | Native SaveData parse and reserialize | `feat: parse and reserialize the save body` |
| 4 | GUI opens a save and shows version | `feat: show the save file version` |
| 5 | Game-closed write guard and backups | `feat: guard closed-game saves before writing` |
| 6 | Dosh only | `feat: edit gold on a closed save` |
| 7 | Life level only | `feat: edit life level` |
| 8 | Windows exe on GitHub Actions | `ci: build the Windows exe` |
| 9 | Life exp | `feat: edit life exp` |
| 10 | Life rank | `feat: edit life rank` |
| 11 | Character name | `feat: edit character name` |
| 12 | Island name | `feat: edit island name` |
| 13 | Play time | `feat: edit play time` |
| 14 | Stack counts | `feat: edit item stack counts` |
| 15 | Ginormosia area rank, unlock, points | `feat: edit ginormosia area ranks` |

| 16 | Window never shows or accepts the save key | `refactor: drop the save key from the window` |
| 17 | Sidebar shell, in-memory edits, save list | `feat: open saves from a sidebar shell` |
| 18 | Player page with hours and minutes | `feat: group player fields on one page` |
| 19 | Lives as grouped cards | `feat: show lives as cards` |
| 20 | Restore backups from the editor | `feat: restore backups from the editor` |
| 21 | Inventory stacks (parse gate) | `feat: edit inventory stacks` |
| 30 | Inventory pockets and stack counts | `fix: parse inventory pockets and edit stacks` |
| 31 | Add item into an empty same-size slot | `feat: add an item into a pocket` |
| 32 | Skill panel bits | `feat: edit skill boards` |
| 33 | Appearance BodyParam names | `feat: edit appearance` |
| 34 | Weather and ActiveEventInfo | `feat: edit map events` |
| 35 | Collection recipe map | `feat: edit the collection` |
| 36 | Workshop grade, quality, skills | `feat: craft an item into the inventory` |
| 37 | Island areas and buddies | `feat: edit the island layout` |
| 22 | Add item (blocked on inventory parse) | `feat: add an item into a pocket` |
| 23 | Skill boards (bit map unconfirmed) | `feat: edit skill boards` |
| 24 | Appearance (blocked past inventory) | `feat: edit appearance` |
| 25 | Map events (blocked past inventory) | `feat: edit map events` |
| 26 | Collection (recipe map unconfirmed) | `feat: edit the collection` |
| 27 | Workshop (blocked on inventory) | `feat: craft an item into the inventory` |
| 28 | Play records from playCountData | `feat: edit play records` |
| 29 | Island layout (blocked past inventory) | `feat: edit the island layout` |

Later UI work is one phase per Conventional Commit. Live editing is not a phase.
