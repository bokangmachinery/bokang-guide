"""Photos for guides: found in a filled form, made small enough for the web, and measured for the page.

A picture dropped into a form is stored by GitHub at github.com/user-attachments/assets/<id>. A draft keeps that address,
so the preview shows the picture. When the draft is written into content/, a smaller copy goes to assets/photos/,
without the camera data, which may include the place where it was taken.
"""
import os
import re
import shutil
import string
import subprocess
import tempfile
import urllib.request
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "assets/photos"
ADDRESS = r"https://github\.com/user-attachments/assets/([0-9a-f]{8})[0-9a-f-]{28}"
UPLOADED = re.compile(rf"<img\b[^>]*\bsrc=\"({ADDRESS})\"[^>]*>|!\[[^\]]*\]\(({ADDRESS})\)")
STORED = re.compile(r"/assets/photos/[a-z0-9-]+\.webp")
KINDS = {b"\xff\xd8\xff": "jpeg", b"\x89PNG": "png", b"GIF8": "gif", b"RIFF": "webp"}
LONGEST, LARGEST = 1600, 400_000  # pixels, twice the width of the article column; bytes
MOST = 10  # per form
ready = {}  # address -> the converted picture


class PhotoError(Exception):
    """A picture that cannot be used; the message is Chinese and complete."""


# ---------------------------------------------------------------- names for the AI: it sees “图片A”, never an address

def title(tag):
    """The file name GitHub puts into the tag, if someone gave the file a real name: “CXJ600出料端”, not “IMG_2041”."""
    found = re.search(r'\balt="([^"]*)"|!\[([^\]]*)\]', tag)
    words = (found[1] or found[2] or "").strip() if found else ""
    plain = re.sub(r"\b[A-Z]{2,4}\d{3}(?!\d)", "", words)  # model names are the only figures a name may bring in
    generic = re.match(r"(?i)(微信|qq|mm|wechat|屏幕|截屏|截图|screen|未命名|图片|照片|image|img|photo|pic)", words)
    return "" if generic or re.search(r"\d", plain) or not re.search("[\u4e00-\u9fff]", plain) else words[:40]


def mark(text, known):
    """Replace every uploaded picture with ［图片A］ or ［图片A：文件名］; `known` collects the addresses in order."""
    def name(match):
        address = match[1] or match[3]
        if address not in known:
            known.append(address)
        words = title(match[0])
        return f"［图片{string.ascii_uppercase[min(known.index(address), 25)]}{'：' + words if words else ''}］"  # more than MOST are refused later

    return UPLOADED.sub(name, text)


def unmark(text):
    """Without the marks, for texts that cannot hold a photo."""
    return re.sub(r"［图片[A-Z][^］]*］", "", text)


def attach(text, known):
    """The other way round for an answer of the AI. Names it made up stay as they are and fail the check of the page."""
    names = dict(zip(string.ascii_uppercase, known))
    return re.sub(r"(!\[[^\]]*\]\()图片([A-Z])(?=\))", lambda m: m[1] + names.get(m[2], f"图片{m[2]}"), text)


def detach(text, known):
    """A draft as the AI wrote it."""
    for letter, address in zip(string.ascii_uppercase, known):
        text = text.replace(f"({address})", f"(图片{letter})")
    return text


# ---------------------------------------------------------------- the smaller copy

def tool():
    """ImageMagick; GitHub's machines do not have it, so it is installed there when a form brings photos."""
    find = lambda: shutil.which("magick") or shutil.which("convert")
    if not find() and os.environ.get("GITHUB_ACTIONS"):
        env = {k: v for k, v in os.environ.items() if k not in ("AI_API_KEY", "GH_TOKEN")}
        for command in (["update"], ["install", "-y", "imagemagick"]):
            subprocess.run(["sudo", "apt-get", "-qq", *command], env=env, capture_output=True)
    if not find():
        raise PhotoError("处理照片的工具没有装好，请把这条提示发给 Claude")
    return find()


def check():
    """One conversion from start to end, for the connection test."""
    done = subprocess.run([tool(), "-size", "40x30", "xc:gray", "webp:-"], capture_output=True)
    if done.returncode or not done.stdout.startswith(b"RIFF"):
        raise PhotoError("处理照片的工具不能生成 WebP，请把这条提示发给 Claude")
    return "正常"


def download(address):
    with urllib.request.urlopen(urllib.request.Request(address, headers={"User-Agent": "form-photos"}), timeout=60) as answer:
        return answer.read(30_000_000)


def fetch(address):
    """The picture as WebP, upright, at most LONGEST pixels wide or high. The color profile stays, everything else goes."""
    if address in ready:
        return ready[address]
    try:
        original = download(address)
    except OSError as problem:
        raise PhotoError("有一张照片从 GitHub 读不出来，请重新拖进来再试") from problem
    kind = next((name for start, name in KINDS.items() if original.startswith(start)), None)
    if not kind:
        raise PhotoError("有一个附件不是照片。请用 JPG 或 PNG；视频请传到 YouTube，把链接写在要点里")
    with tempfile.TemporaryDirectory() as folder:
        source, target = Path(folder) / "in", Path(folder) / "out.webp"
        source.write_bytes(original)
        for quality in (82, 72, 62, 50):
            done = subprocess.run(
                [tool(), f"{kind}:{source}[0]", "-auto-orient", "-resize", f"{LONGEST}x{LONGEST}>", "+profile", "!icc,*", "-quality", str(quality), f"webp:{target}"],
                capture_output=True, text=True)
            if done.returncode or not target.exists():
                raise PhotoError("有一张照片打不开，请换一张 JPG 或 PNG")
            if target.stat().st_size <= LARGEST:
                break
        ready[address] = target.read_bytes()
    return ready[address]


def place(text, root, slug):
    """Store the pictures of a draft under `root`. Returns (text with their final addresses, the new files)."""
    files = []

    def store(match):
        file = Path(root) / "assets/photos" / f"{slug}-{match[1]}.webp"
        if not file.exists():
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(fetch(match[0]))
        files.append(file.relative_to(root).as_posix())
        return f"/assets/photos/{file.name}"

    return re.sub(ADDRESS, store, text), list(dict.fromkeys(files))


def size(path):
    """(width, height) of a WebP file, or None."""
    head = Path(path).read_bytes()[:30]
    if head[:4] != b"RIFF" or head[8:12] != b"WEBP":
        return None
    number = lambda at, count: int.from_bytes(head[at:at + count], "little")
    if head[12:16] == b"VP8X":
        return number(24, 3) + 1, number(27, 3) + 1
    if head[12:16] == b"VP8L":
        return (number(21, 4) & 0x3FFF) + 1, (number(21, 4) >> 14 & 0x3FFF) + 1
    return number(26, 2) & 0x3FFF, number(28, 2) & 0x3FFF
