"""Build data/spells.json and cache EQResource icons for the splash spell site."""

from __future__ import annotations

import json
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))

import live_spells
from update_spreadsheet import group_ids, load_spells

ROOT = Path(__file__).resolve().parents[1]
OUT_JSON = ROOT / "data" / "spells.json"
ICON_DIR = ROOT / "icons"
LIVE_SPELL_DIR = ROOT / "Spell Data" / "Live Spell Data"

CLASSES = (
    {"id": "cleric", "label": "Cleric"},
    {"id": "paladin", "label": "Paladin"},
    {"id": "shaman", "label": "Shaman"},
)
FALLBACK_GROUP_NAMES = {
    100020550: "Healing Splash",
    100020590: "Issuance of Holiness",
    100030300: "Splash of Sanctification",
    100100470: "Spiritual Surge",
    100100530: "Ancient Alliance",
}

SLOT_RE = re.compile(r"Slot\s+\d+:\s*</b>\s*</td>\s*<td>(.*?)</td>", re.I | re.S)
ROW_RE = re.compile(r"<b>\s*([^<]+?)\s*</b>\s*</td>\s*<td[^>]*>(.*?)</td>", re.I | re.S)
ICON_RE = re.compile(r"""src=["'](spellicons/[^"']+)["']""", re.I)
DETAIL_ORDER = [
    "In Game Description",
    "Cast by You",
    "Cast by Other",
    "Land on You",
    "Land on Other",
    "Wear off",
    "Mana",
    "Endurance",
    "Casting Time",
    "Recast Time",
    "Duration",
    "Skill",
    "Target",
    "Range",
    "AE Range",
    "Max Targets",
    "Spell Type",
    "Dispellable",
    "Focusable",
    "Interruptible",
    "Restriction",
    "Push Back",
    "Push Up",
    "Viral",
    "Hate Override",
    "Spell Bar Lockout",
    "Stacking",
    "Spell Line",
    "Timer ID",
    "Category",
]
USER_AGENT = "Mozilla/5.0 (compatible; SplashSpellGroups/1.0)"


def flatten(raw):
    return "\n".join(line.strip() for line in raw.splitlines() if not re.fullmatch(r"\s*\d+\s*", line))


def clean(text):
    return re.sub(r"\s+", " ", text).strip()


def cell_text(fragment):
    text = re.sub(r"<br\s*/?>", " ", fragment, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = (
        text.replace("&nbsp;", " ")
        .replace("&amp;", "&")
        .replace("&#39;", "'")
        .replace("&quot;", '"')
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&deg;", "°")
    )
    return clean(text)


def spell_details(html):
    grouped = {}
    for label, raw in ROW_RE.findall(html):
        label = clean(label).rstrip(":").strip()
        if not label or label.lower() == "neclub" or re.fullmatch(r"Slot\s+\d+", label, re.I):
            continue
        if label.lower().startswith("drop down menu"):
            label = "Category"
        value = cell_text(raw)
        if not value:
            continue
        values = grouped.setdefault(label, [])
        if value not in values:
            values.append(value)
    details = []
    used = set()
    for label in DETAIL_ORDER:
        if label not in grouped:
            continue
        details.extend({"label": label, "value": value} for value in grouped[label])
        used.add(label)
    for label, values in grouped.items():
        if label in used:
            continue
        details.extend({"label": label, "value": value} for value in values)
    return details


def page_fields(html):
    text = flatten(html)
    slots = [cell_text(value) for value in SLOT_RE.findall(text)]
    details = spell_details(text)
    return slots, details


def icon_src_from_html(html):
    match = ICON_RE.search(html)
    return match.group(1) if match else ""


def spell_page_url(spell_id):
    return f"https://spells.eqresource.com/spells.php?id={spell_id}&source=live"


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def fetch_text(url):
    return fetch(url).decode("utf-8", errors="replace")


def spell_blocked(html):
    low = html.lower()
    premium = "premium members" in low or "only available to premium" in low
    login = "log in" in low or "sign in" in low or "must be logged" in low
    if not premium and not login:
        return False
    slots, details = page_fields(html)
    return not slots and not details


def cache_icon(icon_src):
    if not icon_src:
        return ""
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    leaf = icon_src.split("/")[-1].replace(" ", "_")
    if leaf.lower().endswith(".jpe"):
        leaf = leaf[:-4] + ".jpg"
    dest = ICON_DIR / leaf
    if not dest.exists() or dest.stat().st_size < 20:
        url = "https://spells.eqresource.com/" + quote(icon_src, safe="/")
        dest.write_bytes(fetch(url))
    return f"icons/{leaf}"


def newest_local_file(pattern):
    if not LIVE_SPELL_DIR.is_dir():
        return None
    files = sorted(LIVE_SPELL_DIR.glob(pattern), key=lambda path: path.name, reverse=True)
    return files[0] if files else None


def load_group_names():
    names = dict(FALLBACK_GROUP_NAMES)
    dbstr = newest_local_file("dbstr_us-*.txt")
    if dbstr is None:
        return names
    with dbstr.open(encoding="cp1252", errors="replace") as handle:
        for line in handle:
            parts = line.rstrip("\n").split("^")
            if len(parts) < 3 or parts[1] != "27":
                continue
            if not parts[0].isdigit():
                continue
            group_id = int(parts[0])
            if group_id in names or group_id in FALLBACK_GROUP_NAMES:
                names[group_id] = parts[2]
    return names


def group_name(group_id, names):
    return names.get(group_id) or FALLBACK_GROUP_NAMES.get(group_id) or str(group_id)


def load_castable_spells():
    groups = group_ids()
    local = newest_local_file("spells_us-*.txt")
    if local is not None:
        print(f"Using local spell file {local.name}")
        return load_spells(local, groups)

    with tempfile.TemporaryDirectory() as folder:
        spell_file = Path(folder) / "spells_us.txt"
        print("Downloading the live spells_us.txt")
        path = live_spells.download_spells_us(spell_file)
        print(f"Live spells_us path {path}")
        return load_spells(spell_file, groups)


def updated_stamp():
    """Calendar date in US Central time (America/Chicago)."""
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d")
    except Exception:
        # Fallback when tzdata is missing: CST is UTC-6, CDT is UTC-5.
        utc = datetime.now(timezone.utc)
        year = utc.year
        # 2nd Sunday in March 02:00 → 1st Sunday in November 02:00 (US rules).
        dst_start = datetime(year, 3, 8, 2, tzinfo=timezone.utc)
        while dst_start.weekday() != 6:
            dst_start += timedelta(days=1)
        dst_end = datetime(year, 11, 1, 2, tzinfo=timezone.utc)
        while dst_end.weekday() != 6:
            dst_end += timedelta(days=1)
        offset = timedelta(hours=-5) if dst_start <= utc < dst_end else timedelta(hours=-6)
        return (utc + offset).strftime("%Y-%m-%d")


def class_lines(spells, names):
    ordered = []
    seen = set()
    for spell in sorted(spells, key=lambda row: int(row["group_id"])):
        group_id = int(spell["group_id"])
        if group_id in seen:
            continue
        seen.add(group_id)
        ordered.append({"id": str(group_id), "name": group_name(group_id, names)})
    return ordered


def entry_fields(spell, names, previous=None):
    previous = previous or {}
    group_id = int(spell["group_id"])
    return {
        "name": spell["name"],
        "level": int(spell["level"]),
        "id": str(spell["spell_id"]),
        "group_id": str(group_id),
        "group": group_name(group_id, names),
        "icon": previous.get("icon", ""),
        "url": spell_page_url(spell["spell_id"]),
        "slots": previous.get("slots", []),
        "details": previous.get("details", []),
    }


def castable_by_class(spells):
    by_label = {item["label"]: [] for item in CLASSES}
    for spell in spells:
        if spell["class"] not in by_label or spell["level"] is None:
            continue
        by_label[spell["class"]].append(spell)
    for label, rows in by_label.items():
        rows.sort(key=lambda spell: (-int(spell["level"]), int(spell["spell_id"])))
    return by_label


def fetch_spell_page(spell_id, retries=3):
    url = spell_page_url(spell_id)
    last_error = None
    for attempt in range(retries):
        try:
            html = fetch_text(url)
            if spell_blocked(html):
                raise RuntimeError(f"EQResource blocked spell {spell_id}")
            return html
        except (urllib.error.URLError, TimeoutError, RuntimeError) as exc:
            last_error = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Could not fetch spell {spell_id}: {last_error}")


def build_entry(spell, names, previous=None):
    spell_id = str(spell["spell_id"])
    previous = previous or {}
    base = entry_fields(spell, names, previous)
    try:
        html = fetch_spell_page(spell_id)
        slots, details = page_fields(html)
        icon_src = icon_src_from_html(html)
        icon = cache_icon(icon_src) if icon_src else previous.get("icon", "")
        if not slots and not details and previous:
            print(f"  {spell_id}: empty page, keeping previous cached fields")
            base["icon"] = previous.get("icon", icon)
            base["slots"] = previous.get("slots", [])
            base["details"] = previous.get("details", [])
            return base
        base["icon"] = icon
        base["slots"] = slots
        base["details"] = details
        return base
    except Exception as exc:
        if previous:
            print(f"  {spell_id}: {exc}; keeping previous cached fields")
            return base
        raise


def enrich_existing(names=None):
    """Add group fields to data/spells.json without re-fetching EQResource pages."""
    names = names or load_group_names()
    spells = load_castable_spells()
    previous = load_previous()
    if not previous:
        raise RuntimeError(f"{OUT_JSON} is missing. Run a full build first.")
    by_class = castable_by_class(spells)
    classes = []
    total = 0
    for class_info in CLASSES:
        rows = by_class[class_info["label"]]
        built = []
        for spell in rows:
            spell_id = str(spell["spell_id"])
            cached = previous.get(spell_id)
            if cached is None:
                raise RuntimeError(f"Spell {spell_id} is not in {OUT_JSON}. Run a full build.")
            entry = entry_fields(spell, names, cached)
            entry["icon"] = cached.get("icon", "")
            entry["slots"] = cached.get("slots", [])
            entry["details"] = cached.get("details", [])
            built.append(entry)
            total += 1
        classes.append(
            {
                "id": class_info["id"],
                "label": class_info["label"],
                "lines": class_lines(rows, names),
                "spells": built,
            }
        )
    payload = {"title": "Splash Spells", "updated": updated_stamp(), "classes": classes}
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Enriched {OUT_JSON} ({total} castable spells)")
    return 0


def load_previous():
    if not OUT_JSON.is_file():
        return {}
    try:
        payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    previous = {}
    for class_info in payload.get("classes", []):
        for spell in class_info.get("spells", []):
            previous[str(spell.get("id"))] = spell
    return previous


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    names = load_group_names()
    if "--enrich-only" in argv:
        return enrich_existing(names)

    spells = load_castable_spells()
    by_class = castable_by_class(spells)
    previous = load_previous()
    classes = []
    total = 0
    for class_info in CLASSES:
        rows = by_class[class_info["label"]]
        print(f"{class_info['label']}: {len(rows)} spells")
        built = []
        for index, spell in enumerate(rows, start=1):
            print(f"  [{index}/{len(rows)}] {spell['spell_id']} {spell['name']}")
            entry = build_entry(spell, names, previous.get(str(spell["spell_id"])))
            built.append(entry)
            total += 1
            time.sleep(0.35)
        classes.append(
            {
                "id": class_info["id"],
                "label": class_info["label"],
                "lines": class_lines(rows, names),
                "spells": built,
            }
        )

    payload = {"title": "Splash Spells", "updated": updated_stamp(), "classes": classes}
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_JSON} ({total} castable spells)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"build_site failed: {exc}")
        sys.exit(1)
