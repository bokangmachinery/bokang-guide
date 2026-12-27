#!/usr/bin/env python3
"""Submit changed pages to IndexNow (Bing, Yandex, Naver, Seznam and others share submissions).

  python3 scripts/indexnow.py --dry-run          list all Chinese pages, send nothing
  python3 scripts/indexnow.py --since <commit>   pages whose text changed since that commit
"""
import argparse
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = "guide.bokangmachine.com"
ENDPOINT = "https://api.indexnow.org/indexnow"
DATES = "scripts/page_dates.json"
AGENT = {"User-Agent": "indexnow-notifier"}


def find_key():
    """The key is public by design: it only proves that the sender controls the site it is served from."""
    keys = [p for p in ROOT.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem)]
    if len(keys) != 1 or keys[0].read_text(encoding="utf-8").strip() != keys[0].stem:
        sys.exit("Expected exactly one IndexNow key file at the repo root, named after its content")
    return keys[0].stem


def changed_pages(since):
    now = json.loads((ROOT / DATES).read_text(encoding="utf-8"))
    before = {}
    if since:
        old = subprocess.run(["git", "show", f"{since}:{DATES}"], cwd=ROOT, capture_output=True, text=True)
        before = json.loads(old.stdout) if old.returncode == 0 else {}
    # The English paths now redirect to the main website.
    return [path for path, page in now.items()
            if path.startswith("/zh/") and before.get(path, {}).get("text") != page["text"]]


def is_live(path):
    """True once the site serves exactly the file in this checkout."""
    request = urllib.request.Request(f"https://{HOST}{path}?check={int(time.time())}", headers=AGENT)
    local = ROOT / (path.strip("/") or ".")
    try:
        with urllib.request.urlopen(request, timeout=15) as reply:
            return reply.read() == (local if local.is_file() else local / "index.html").read_bytes()
    except (urllib.error.URLError, TimeoutError):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--since", default="", help="commit to compare with; empty means all Chinese pages")
    parser.add_argument("--wait", type=int, default=600, help="seconds to wait for the new version to go live")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    key = find_key()
    pages = changed_pages(args.since)
    print(f"{len(pages)} changed page(s)", *pages, sep="\n  ")
    if not pages or args.dry_run:
        return

    deadline = time.time() + args.wait
    waiting = [f"/{key}.txt", *pages]
    while waiting := [path for path in waiting if not is_live(path)]:
        if time.time() > deadline:
            sys.exit(f"Not live after {args.wait} s, nothing sent: {waiting}")
        time.sleep(15)

    body = json.dumps({
        "host": HOST,
        "key": key,
        "keyLocation": f"https://{HOST}/{key}.txt",
        "urlList": [f"https://{HOST}{path}" for path in pages],
    }).encode("utf-8")
    request = urllib.request.Request(ENDPOINT, data=body, headers={**AGENT, "Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(request, timeout=30) as reply:
            print(f"IndexNow accepted {len(pages)} URL(s): HTTP {reply.status}")
    except urllib.error.HTTPError as error:
        sys.exit(f"IndexNow refused the submission: HTTP {error.code} {error.read()[:300]!r}")


if __name__ == "__main__":
    main()
