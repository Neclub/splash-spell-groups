# Splash Spell Groups

This project is a catalog of five EverQuest player spell lines. Each line is a ground-targeted or target-centered heal, cure, or heal-trigger spell, and later expansions keep adding ranks under the same group id while often changing the spell’s name.

The project keeps the five group ids, the workbook built from them, and a static website that lists the castable Cleric, Paladin, and Shaman spells with cached EQResource details. The public site is https://neclub.github.io/splash-spell-groups/ once GitHub Pages is enabled for this repo (Settings → Pages → Deploy from `main` / `/`).

## What the project keeps

`Spell Groups/Spell Group.txt` names the five lines. The workbook `Spell Groups/Splash Spells.xlsx` lists every spell whose group id is one of those five, including later ranks and the classless companion spells that share the group.

The text file is a spell-parser filter:

```
(group != 100100470 && group != 100020550 && group != 100020590 && group != 100030300 && group != 100100530)
```

Read as a parser filter, that expression matches spells whose group id is outside the five. This project uses the five ids the other way: they are the lines to include. The workbook is the include list.

## The five lines

Group names come from string type `27` in the `dbstr_us` files. The name on the group is the original line name. Later ranks often use a new name and keep the same group id.

Descriptions below are string type `6` on the first spell of each line. `@1`, `%i`, `#5`, and similar tokens are placeholders the game fills in from the spell’s effect numbers.

| Group ID | Group name | Class | First spell | Level | Spells in the workbook | What the first spell does |
| --- | --- | --- | --- | --- | --- | --- |
| 100020550 | Healing Splash | Cleric | Healing Splash (25222) | 90 | 27 | Heals allies around a point you select. |
| 100020590 | Issuance of Holiness | Cleric | Issuance of Faith (28185) | 93 | 45 | Places a healing ward at a point you choose. An enemy must be targeted. |
| 100030300 | Splash of Sanctification | Paladin | Splash of Sanctification (19853) | 83 | 27 | Cures most detrimental effects and does a light heal on targets in the area. |
| 100100470 | Spiritual Surge | Shaman | Spiritual Surge (40333) | 100 | 15 | Heals allies around your target over time. |
| 100100530 | Ancient Alliance | Shaman | Ancient Alliance (50247) | 103 | 27 | When Cleric, Druid, or Shaman heals land on the target, it drops a healing rain. Enough heals in the window trigger a larger rain. |

Workbook total: **141 spells**, rebuilt from the live client files downloaded on 2026-12-12.

- Cleric tab: 51 castable spells (27 Healing Splash + 24 Issuance).
- Paladin tab: 27 castable spells.
- Shaman tab: 24 castable spells (15 Spiritual Surge + 9 Ancient Alliance).
- All tab: all 141, including 39 companion spells that no class can cast.

Castable level ranges in the workbook:

- Healing Splash: 90 through 130. The newest name in this data is Flourishing Splash.
- Issuance of Holiness: 93 through 130. The newest name in this data is Issuance of Eminence. The group name stays “Issuance of Holiness” even though no spell is named that.
- Splash of Sanctification: 83 through 128. The newest name in this data is Splash of Eminence.
- Spiritual Surge: 100 through 128. The newest name in the live file is Spiritual Surge V.
- Ancient Alliance: 103 through 123. The newest castable name in this data is Ancient Covariance.

### Companion spells

Two lines contain extra spell rows that share the group id and have no class level. On the sheet their Class and Level cells are blank, and they appear only on the All tab.

**Issuance of Holiness (21 companions).** Issuance of Faith is three castable ranks and nothing else. Starting with Issuance of Grace, each newer name has three castable ranks plus three companion spells whose names end in `Effect`, `Effect II`, and `Effect III`.

**Ancient Alliance (18 companions).** Besides the castable ranks, the group contains the triggered pieces of the line. In this data those names look like Blessing of the Ancients II Azia / Beza / Caza, Blessed Resolution, and Blessed Convergence. They have no class level.

Ranks are usually `Rk. II` and `Rk. III`. Some Ancient Alliance names use `II` and `III` without `Rk.`.

### Live file versus the 2026-10-19 snapshot

The workbook matches the live client downloaded on 2026-12-12: **141** spells. Compared with `spells_us-2026-10-19.txt` (138 spells), the live client now also has these three Shaman ranks:

| Spell | Spell ID | Level |
| --- | --- | --- |
| Spiritual Surge V | 74383 | 128 |
| Spiritual Surge V Rk. II | 74384 | 128 |
| Spiritual Surge V Rk. III | 74385 | 128 |

No other spell in the five lines was added, removed, or renamed. The other four lines are the same in both files.

## Website

`index.html` is three columns, modeled on the Favors of Fortune Raids site:

1. **Sidebar.** Brand, a link to the spreadsheet release, and class tabs for Cleric, Paladin, and Shaman.
2. **Spell table.** One flat Name / Level table for the selected class, sorted highest level to lowest, then by spell ID. Companion spells are omitted. When a class has more than one splash line, a filter above the table can show All lines or one line (for example Healing Splash or Issuance of Holiness).
3. **Spell panel.** Icon, name, live ID, effect slots, and detail rows from the cached EQResource page. Selecting or hovering a row fills the panel. Spell name links open EQResource in a new tab; icons and detail text are served from this repo.

`js/app.js` loads `data/spells.json` once. There is no visitor-side build step. Open the site through GitHub Pages or a local web server; a plain `file://` open can fail because browsers block `fetch` of a local JSON file.

`scripts/build_site.py` rebuilds the site catalog:

1. Read the five group ids and collect castable Cleric / Paladin / Shaman rows from the newest local `Spell Data/Live Spell Data/spells_us-*.txt`, or download live `spells_us.txt` when no local file is present.
2. Fetch each spell’s EQResource live page and parse slots, detail rows, and the icon path the same way the FoF Raids site does.
3. Download each distinct icon into `icons/` (`.jpe` is saved as `.jpg`).
4. Write `data/spells.json` with relative icon paths such as `icons/99Target_Ring_AE0.jpg`, plus `group_id`, `group` (line name), and a `lines` list on each class.

```text
py -3 scripts/build_site.py
py -3 scripts/build_site.py --enrich-only
```

`--enrich-only` refreshes group/line fields from the local spell files without re-fetching EQResource pages.

## Files

| Path | Role |
| --- | --- |
| `index.html` | Page shell: class sidebar, spell table, spell panel. |
| `css/site.css` | Dark layout for the website. |
| `js/app.js` | Loads `data/spells.json` and renders the site. |
| `data/spells.json` | Cached castable spell catalog for the website. |
| `icons/` | Cached EQResource spell icons committed for GitHub Pages. |
| `scripts/build_site.py` | Rebuilds `data/spells.json` and `icons/`. |
| `Spell Groups/Spell Group.txt` | The five group ids. |
| `Spell Groups/Splash Spells.xlsx` | The catalog. One row per spell in those groups. |
| `Spell Data/Live Spell Data/spells_us-2026-12-12.txt` | Current live spell definitions, downloaded 2026-12-12. 72,116 lines, 166 fields each. |
| `Spell Data/Live Spell Data/dbstr_us-2026-12-12.txt` | Matching live strings: spell descriptions and group names. |
| `Spell Data/Live Spell Data/spells_us-2026-10-19.txt` | Earlier live snapshot. 71,014 lines. |
| `Spell Data/Live Spell Data/dbstr_us-2026-10-19.txt` | Strings from that earlier snapshot. |
| `Spell Data/dbstr_us-2026-10-22-beta.txt` | Beta strings from 2026-10-22. |
| `Spell Data/SpellStackingGroups-2026-10-22-beta.txt` | A different grouping system. See below. |

The current live files were downloaded with the Favors of Fortune Raids patcher (`scripts/compare_spells.py`, server `live`). That script reads the Daybreak live manifest at `http://manifest.patch.daybreakgames.com/patch/sha/manifest/eq/eq-en/live/eq-en.sha.soe` and saves `spells_us.txt`, `spells_us_str.txt`, `dbstr_us.txt`, and `SpellStackingGroups.txt`. The 2026-10-22 beta spell file that an earlier workbook used is not here. It was:

`C:\Users\120ch\Downloads\parser\spells_us-2026-10-22-beta.txt`

The beta `dbstr` and stacking files in `Spell Data` share that date. When you refresh the workbook, download a new live pair with the patcher above and keep the spell file and string file from the same client build.

## How a spell row is read

`spells_us` is caret-separated (`^`). In the 2026-10-19 live file and the 2026-10-22 beta file, every data row has 166 fields, numbered here from 0.

| Index | Meaning in this project |
| --- | --- |
| 0 | Spell ID. This is the id EQ Resource uses. |
| 1 | Spell name, shown in the workbook. |
| 2 | Usually `0`. Sometimes another spell id. |
| 3 | Internal name. Often blank. Issuance of Faith uses values such as `PCSwmClrS19L093FreeHealRk1`. |
| 36–51 | Level required for each class, in this order: Warrior, Cleric, Paladin, Ranger, Shadow Knight, Druid, Monk, Bard, Rogue, Shaman, Necromancer, Wizard, Magician, Enchanter, Beastlord, Berserker. `255` means that class cannot cast the spell. |
| 164 | Spell group id. For this project it is one of the five ids above. |
| 165 | Effect list. One effect is six numbers separated by `\|`. Several effects are separated by `$`. Example from Healing Splash: `1\|0\|2837\|0\|100\|2837`. |

Finding the group id by “the field immediately before the first field that contains `|`” matches index 164 on these files. Prefer that rule if a newer export adds columns before the effect list. Check the field count before assuming 164.

Class and level for the workbook:

- Collect every class whose field is not `255`.
- These five lines are each a single class. If a future rank is usable by more than one class, join the class names with commas in the file’s class order, and put that spell on each of those class tabs as well as once on All.
- Level is that class’s number. Leave Level blank when every class field is `255`.

Healing Splash (id 25222) is the check row: name `Healing Splash`, Cleric level field is `90`, every other class is `255`, group field is `100020550`.

## How a string row is read

`dbstr_us` rows look like:

```
id^type^text^flag
```

Use the type. The same id can appear on more than one type with unrelated text. Spell id 40333 has a type `0` guild-banner string and a type `6` spell description; the description is the type `6` row.

| Type | Id means | Used for |
| --- | --- | --- |
| 6 | Spell ID | Spell description. |
| 27 | Spell group id | The line name, such as `100020550^27^Healing Splash^0^`. |
| 40 | Stacking-group id | Names of stacking groups. Those ids are small integers (1, 2, 3, …) and are a different id space from the five spell groups. |

## Spell stacking groups are separate

`Spell Data/SpellStackingGroups-2026-10-22-beta.txt` starts with:

```
#SPELL_ID^SPELL_STACKING_GROUP^STACKING_RANK^SPELL_STACKING_TYPE^
```

That file says which spells block each other inside a stacking group. Its group ids are not the ids in `Spell Group.txt`. The five splash group ids do not appear in that file. A spell can still have a stacking row of its own. Ancient Alliance (spell 50247) is stacking group 79, rank 1, type 4, and that row does not decide whether the spell belongs in the workbook.

Membership in the workbook comes only from field 164 of `spells_us`.

## Workbook layout

`Spell Groups/Splash Spells.xlsx` has four sheets, left to right: **Cleric**, **Paladin**, **Shaman**, **All**.

Same columns on every sheet:

1. **Spell Name** — hyperlink to `https://spells.eqresource.com/spells.php?id={Spell ID}`. Newer ids may not have a public page yet. The link still uses the spell id from the spell file. Spell id 13 is Complete Heal on EQ Resource, which is the check that these ids match that site.
2. **Class** — the class that can cast it, or blank for a companion spell.
3. **Level** — the level that class learns it, or blank for a companion spell.
4. **Spell ID**
5. **Group ID**

Sort:

- On a class tab, sort by Group ID, then Spell ID, so a line stays together from oldest rank to newest.
- On All, sort by class in the order Cleric, Paladin, Shaman, then blank, and within that by Group ID, then Spell ID.

Reading layout, already applied on every sheet:

- Calibri 11. Header row is bold white text on fill `2F2F2F`, row height 22, frozen at `A2`, with AutoFilter on the used range.
- Spell Name is left aligned and is a blue underlined link (font color `0563C1`). Class is left aligned. Level, Spell ID, and Group ID are right aligned.
- Data rows alternate fill `F2F2F2` and white, starting with gray on row 2.
- Tab colors: Cleric `2E75B6`, Paladin `C00000`, Shaman `548235`. All keeps the default tab color.
- Column widths are about 28–35 for Spell Name, 14 for Class, 10 for Level, 12 for Spell ID, and 14 for Group ID. Widen Spell Name if a new rank has a longer name.

## Rebuilding the workbook

Do this when a new `spells_us` / `dbstr_us` pair arrives.

1. Split each spell row on `^`.
2. Take the group id from the field immediately before the first `|` field. Confirm it still lines up with Healing Splash = `100020550`.
3. Keep the row when that id is one of `100020550`, `100020590`, `100030300`, `100100470`, `100100530`.
4. Read class and level from fields 36–51, using `255` as “cannot cast.”
5. Write the four sheets with the columns, sort, and layout above.
6. Diff the new spell ids against `Spell Data/Live Spell Data/spells_us-2026-12-12.txt` (or a newer live file) and call out ids that exist only in the newer file.
7. Look up any new group name with type `27`, and any description you need with type `6`, from the matching `dbstr_us`.

`scripts/update_spreadsheet.py` does this rebuild from the current live `spells_us.txt`. It refuses to write the workbook unless Healing Splash is still spell 25222, Cleric level 90, group `100020550`. `py -3` is the interpreter on this machine; `python` is not installed. After a rebuild, open the workbook and check that Healing Splash row and confirm the All tab’s row count equals the number of matching spell rows.

```text
py -3 scripts/check_patch.py
py -3 scripts/update_spreadsheet.py
```

## Counts to expect from the current files

From the 2026-12-12 live spell file (what the workbook shows):

| Group ID | Rows | Castable | Companions |
| --- | --- | --- | --- |
| 100020550 | 27 | 27 Cleric | 0 |
| 100020590 | 45 | 24 Cleric | 21 |
| 100030300 | 27 | 27 Paladin | 0 |
| 100100470 | 15 | 15 Shaman | 0 |
| 100100530 | 27 | 9 Shaman | 18 |
| **Total** | **141** | **102** | **39** |

The 2026-10-19 live snapshot has 12 Spiritual Surge rows and 138 spells total. It is missing Spiritual Surge V, Rk. II, and Rk. III (ids 74383–74385).

## GitHub Action

`.github/workflows/weekly-spell-update.yml` checks the live client every Wednesday and pushes the spreadsheet and website data when those five lines change. It follows the same shape as the Favors of Fortune raids spell check: fingerprint the Daybreak live manifest, update only when that fingerprint changed, and save the fingerprint only after the update succeeds.

- Cron: `0 18 * * 3`. That is Wednesday at 18:00 UTC, noon US Central Standard Time. During daylight saving time it is 1:00 PM Central. GitHub cron is UTC and may start a few minutes late.
- `workflow_dispatch` runs it immediately from the Actions tab, even when the spell files have not changed.
- `contents: write` so the job can commit.

`scripts/check_patch.py` compares the four live file paths in the manifest to `data/patch_state.json`. When the fingerprint changed, `scripts/update_spreadsheet.py` downloads `spells_us.txt`, compares the five group ids in `Spell Groups/Spell Group.txt` to the workbook, and rewrites `Spell Groups/Splash Spells.xlsx` only when a spell was added, removed, or renamed. The raw client files are not committed. `Spell Data/` stays on this machine. After a successful spreadsheet step, `scripts/build_site.py` refreshes `data/spells.json` and `icons/` from EQResource live pages.

The job commits as `Neclub <18217817+Neclub@users.noreply.github.com>`. Staged paths include the spreadsheet, `data/patch_state.json`, `data/spells.json`, and `icons/`. If the spreadsheet changed, the message is `Update the splash spell spreadsheet from the live spell files.` If only the website data or icons changed, the message is `Update the splash spell website from the live spell pages.` If the live files changed but these five lines did not, the message is `Record the live spell file version after the update.` A failed download leaves `data/patch_state.json` alone, so the next Wednesday tries again.

After a successful check, the job publishes one GitHub release, tag `splash-spells`. The title is `Splash spells — last checked YYYY-MM-DD`, using the UTC date of that run. The asset is `Splash Spells.xlsx`. The next successful check replaces the file and updates the title, including weeks when the five lines did not change. A failed check leaves the previous release in place.

GitHub Pages should deploy from the `main` branch root so `index.html` is the site home. Enable that once under Settings → Pages if it is not already on.
