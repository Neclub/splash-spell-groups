"""Read the Daybreak live patch manifest and download spells_us.txt."""

import io
import lzma
import urllib.error
import urllib.request

USER_AGENT = "Quicksilver Player/1.0.3.183"
SPELL_FILES = (
    "spells_us.txt",
    "spells_us_str.txt",
    "dbstr_us.txt",
    "SpellStackingGroups.txt",
)
MANIFEST_URL = (
    "http://manifest.patch.daybreakgames.com/patch/sha/manifest/eq/"
    "eq-en/live/eq-en.sha.soe"
)
BLOB_ROOT = "http://eq.patch.daybreakgames.com/patch/sha/eq/eq.sha.zs/"


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=180) as response:
        return response.read()


def decompress_lzma(blob):
    return lzma.decompress(blob, format=lzma.FORMAT_ALONE)


def live_manifest():
    blob = fetch(MANIFEST_URL)
    try:
        return decompress_lzma(blob)
    except lzma.LZMAError:
        return blob


def manifest_files(manifest):
    files = []
    for name in SPELL_FILES:
        info = find_manifest_file(manifest, name)
        if info is None:
            raise RuntimeError(f"{name} is not in the live manifest")
        files.append({"name": name, "path": info["path"]})
    return files


def download_spells_us(dest):
    """Save the current live spells_us.txt to dest. Returns the manifest path."""
    manifest = live_manifest()
    info = find_manifest_file(manifest, "spells_us.txt")
    if info is None:
        raise RuntimeError("spells_us.txt is not in the live manifest")
    blob = fetch(BLOB_ROOT + info["path"])
    dest.write_bytes(decompress_lzma(blob))
    return info["path"]


def find_manifest_file(manifest, name):
    """Read one LaunchPad file record the way the raids patcher does."""
    text = manifest.decode("latin-1")
    pos = text.find(name)
    if pos < 2:
        return None
    stream = io.BytesIO(manifest)
    stream.seek(pos - 2)
    info = {"name": "", "path": ""}
    while True:
        kind = stream.read(1)
        if not kind:
            break
        kind = kind[0]
        if kind == 1:
            info["name"] = read_string(stream)
        elif kind in (2, 3, 4, 8):
            read_int(stream)
        elif kind == 10:
            stream.seek(read_size(stream), io.SEEK_CUR)
        elif kind == 18:
            length = stream.read(1)[0]
            digest = stream.read(length)
            info["path"] = hash_path(digest)
        else:
            break
    if info["name"] != name or not info["path"]:
        return None
    return info


def read_string(stream):
    length = stream.read(1)[0]
    return stream.read(length).decode("utf-8", errors="replace").rstrip("\0")


def read_int(stream):
    length = stream.read(1)[0]
    raw = stream.read(length)
    value = 0
    for byte in raw:
        value = (value << 8) + byte
    return value


def read_size(stream):
    size = stream.read(1)[0]
    if size == 255:
        size = 0
        for _ in range(4):
            size = (size << 8) + stream.read(1)[0]
    elif size >= 128:
        size = ((size & 0x7F) << 8) + stream.read(1)[0]
    return size


def hash_path(digest):
    text = digest.hex()
    text = text[:5] + "/" + text[5:]
    return text[:2] + "/" + text[2:]
