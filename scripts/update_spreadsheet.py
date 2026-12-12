"""Download the live spells_us.txt and refresh Splash Spells.xlsx when the five lines change."""

import os
import re
import sys
import tempfile
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

import live_spells

ROOT = Path(__file__).resolve().parents[1]
GROUP_FILE = ROOT / "Spell Groups" / "Spell Group.txt"
WORKBOOK = ROOT / "Spell Groups" / "Splash Spells.xlsx"

CLASS_NAMES = [
    "Warrior",
    "Cleric",
    "Paladin",
    "Ranger",
    "Shadow Knight",
    "Druid",
    "Monk",
    "Bard",
    "Rogue",
    "Shaman",
    "Necromancer",
    "Wizard",
    "Magician",
    "Enchanter",
    "Beastlord",
    "Berserker",
]
CLASS_ORDER = {"Cleric": 0, "Paladin": 1, "Shaman": 2, "": 3}
TAB_COLORS = {"Cleric": "2E75B6", "Paladin": "C00000", "Shaman": "548235"}
SHEETS = ("Cleric", "Paladin", "Shaman", "All")
HEADERS = ("Spell Name", "Class", "Level", "Spell ID", "Group ID")

HEADER_FILL = PatternFill("solid", fgColor="2F2F2F")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
DATA_FONT = Font(name="Calibri", size=11)
LINK_FONT = Font(name="Calibri", size=11, color="0563C1", underline="single")
ZEBRA_FILL = PatternFill("solid", fgColor="F2F2F2")
WHITE_FILL = PatternFill("solid", fgColor="FFFFFF")
HEADER_BORDER = Border(bottom=Side(style="thin", color="BFBFBF"))
LEFT = Alignment(horizontal="left", vertical="center")
RIGHT = Alignment(horizontal="right", vertical="center")


def group_ids():
    text = GROUP_FILE.read_text(encoding="utf-8")
    found = [int(value) for value in re.findall(r"\d{9}", text)]
    if len(found) != 5:
        raise RuntimeError(f"{GROUP_FILE} should name five group ids, found {found}")
    return set(found)


def class_and_level(levels):
    names = []
    levels_out = []
    for index, level in enumerate(levels):
        if level != "255":
            names.append(CLASS_NAMES[index])
            levels_out.append(int(level))
    if not names:
        return "", None
    if len(levels_out) == 1:
        return names[0], levels_out[0]
    return ", ".join(names), ", ".join(str(level) for level in levels_out)


def load_spells(path, groups):
    spells = []
    with path.open(encoding="cp1252", errors="replace") as handle:
        for line in handle:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("^")
            group_index = next((i - 1 for i, part in enumerate(parts) if "|" in part), None)
            if group_index is None or not parts[0].isdigit():
                continue
            group = parts[group_index]
            if not group.lstrip("-").isdigit() or int(group) not in groups:
                continue
            class_name, level = class_and_level(parts[36:52])
            spells.append(
                {
                    "name": parts[1],
                    "class": class_name,
                    "level": level,
                    "spell_id": int(parts[0]),
                    "group_id": int(group),
                }
            )
    healing = next((spell for spell in spells if spell["spell_id"] == 25222), None)
    if healing is None or healing["name"] != "Healing Splash" or healing["group_id"] != 100020550:
        raise RuntimeError("Healing Splash (25222) was not in group 100020550. The spell file layout may have changed.")
    if healing["class"] != "Cleric" or healing["level"] != 90:
        raise RuntimeError(f"Healing Splash class/level was {healing['class']} {healing['level']}, expected Cleric 90.")
    return spells


def sort_class(spell):
    return (spell["group_id"], spell["spell_id"])


def sort_all(spell):
    return (CLASS_ORDER.get(spell["class"], 99), spell["group_id"], spell["spell_id"])


def signature(spell):
    return (spell["name"], spell["class"], spell["level"], spell["spell_id"], spell["group_id"])


def blank_level(value):
    if value is None or value == "":
        return None
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, int):
        return int(value)
    text = str(value)
    return int(text) if text.isdigit() else text


def existing_rows(path):
    if not path.is_file():
        return None
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        if "All" not in workbook.sheetnames:
            return None
        sheet = workbook["All"]
        rows = []
        for name, class_name, level, spell_id, group_id in sheet.iter_rows(min_row=2, max_col=5, values_only=True):
            if spell_id is None:
                continue
            rows.append(
                {
                    "name": name or "",
                    "class": class_name or "",
                    "level": blank_level(level),
                    "spell_id": int(spell_id),
                    "group_id": int(group_id),
                }
            )
        return rows
    finally:
        workbook.close()


def report_changes(old_rows, new_rows):
    old = {spell["spell_id"]: spell for spell in old_rows or []}
    new = {spell["spell_id"]: spell for spell in new_rows}
    added = [new[spell_id] for spell_id in sorted(set(new) - set(old))]
    removed = [old[spell_id] for spell_id in sorted(set(old) - set(new))]
    changed = [
        spell_id
        for spell_id in sorted(set(old) & set(new))
        if signature(old[spell_id]) != signature(new[spell_id])
    ]
    for spell in added:
        print(f"+ {spell['spell_id']} {spell['name']} {spell['class']} {spell['level'] or ''}")
    for spell in removed:
        print(f"- {spell['spell_id']} {spell['name']} {spell['class']} {spell['level'] or ''}")
    for spell_id in changed:
        before = old[spell_id]
        after = new[spell_id]
        print(f"~ {spell_id} {before['name']} -> {after['name']} {after['class']} {after['level'] or ''}")
    print(f"{len(added)} added, {len(removed)} removed, {len(changed)} changed, {len(new_rows)} total")


def write_sheet(workbook, title, rows, tab_color=None):
    sheet = workbook.create_sheet(title)
    if tab_color:
        sheet.sheet_properties.tabColor = tab_color
    sheet.append(list(HEADERS))
    sheet.row_dimensions[1].height = 22
    for column in range(1, 6):
        cell = sheet.cell(1, column)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = LEFT if column <= 2 else RIGHT
        cell.border = HEADER_BORDER
    for row in rows:
        sheet.append([row["name"], row["class"], row["level"], row["spell_id"], row["group_id"]])
        row_number = sheet.max_row
        fill = ZEBRA_FILL if row_number % 2 == 0 else WHITE_FILL
        name_cell = sheet.cell(row_number, 1)
        name_cell.hyperlink = f"https://spells.eqresource.com/spells.php?id={row['spell_id']}"
        name_cell.font = LINK_FONT
        name_cell.alignment = LEFT
        name_cell.fill = fill
        for column in range(2, 6):
            cell = sheet.cell(row_number, column)
            cell.font = DATA_FONT
            cell.fill = fill
            cell.alignment = LEFT if column == 2 else RIGHT
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:E{sheet.max_row}"
    longest = max((len(row["name"]) for row in rows), default=10)
    sheet.column_dimensions["A"].width = min(max(longest + 2, 28), 55)
    sheet.column_dimensions["B"].width = 14
    sheet.column_dimensions["C"].width = 10
    sheet.column_dimensions["D"].width = 12
    sheet.column_dimensions["E"].width = 14


def write_workbook(spells):
    workbook = Workbook()
    workbook.remove(workbook.active)
    by_class = {
        "Cleric": sorted((spell for spell in spells if spell["class"] == "Cleric"), key=sort_class),
        "Paladin": sorted((spell for spell in spells if spell["class"] == "Paladin"), key=sort_class),
        "Shaman": sorted((spell for spell in spells if spell["class"] == "Shaman"), key=sort_class),
    }
    everyone = sorted(spells, key=sort_all)
    for title in ("Cleric", "Paladin", "Shaman"):
        write_sheet(workbook, title, by_class[title], TAB_COLORS[title])
    write_sheet(workbook, "All", everyone)
    WORKBOOK.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(WORKBOOK)


def write_github_output(changed):
    target = os.environ.get("GITHUB_OUTPUT")
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(f"spreadsheet_changed={'true' if changed else 'false'}\n")


def main():
    groups = group_ids()
    with tempfile.TemporaryDirectory() as folder:
        spell_file = Path(folder) / "spells_us.txt"
        print("Downloading the live spells_us.txt")
        try:
            path = live_spells.download_spells_us(spell_file)
        except Exception as exc:
            print(f"Could not download the live spell file: {exc}")
            return 1
        print(f"Live spells_us path {path}")
        spells = load_spells(spell_file, groups)

    previous = existing_rows(WORKBOOK)
    report_changes(previous, spells)
    same = previous is not None and [signature(spell) for spell in sorted(previous, key=sort_all)] == [
        signature(spell) for spell in sorted(spells, key=sort_all)
    ]
    if same:
        print("The five spell lines are unchanged. The spreadsheet was left as it is.")
        write_github_output(False)
        return 0
    write_workbook(spells)
    print(f"Wrote {WORKBOOK}")
    write_github_output(True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
