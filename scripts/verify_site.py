#!/usr/bin/env python3
"""Verify all static HTML pages, canonical URLs, JSON-LD, sitemap.xml, robots.txt, README, links, and meta lengths."""

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

from page_parts import asset

ROOT = Path(__file__).resolve().parent.parent
SECTIONS = {"lines", "equipment", "guides", "faq", "company", "contact", "zh"}  # folders with pages, besides index.html and 404.html


def check_seo(rel, txt, errors, titles, descs, canonicals):
    """Title, description, canonical, hreflang and JSON-LD rules for indexable pages."""
    tm = re.search(r"<title>(.*?)</title>", txt, re.S)
    dm = re.search(r'<meta name="description" content="(.*?)"', txt, re.S)
    cm = re.search(r'<link rel="canonical" href="(.*?)"', txt, re.S)
    if not (tm and dm and cm):
        errors.append(f"{rel}: missing title, description, or canonical")
        return

    t, d, c = tm.group(1), dm.group(1), cm.group(1)
    if len(t) > 65:
        errors.append(f"{rel}: title too long ({len(t)} > 65): {t}")
    if not (25 <= len(d) <= 158):
        errors.append(f"{rel}: meta description length out of range ({len(d)} not in 25..158)")
    if t in titles:
        errors.append(f"{rel}: duplicate title with {titles[t]}")
    titles[t] = rel
    if d in descs:
        errors.append(f"{rel}: duplicate description with {descs[d]}")
    descs[d] = rel
    canonicals.add(c)

    expected = "https://guide.bokangmachine.com/" + rel.removesuffix("index.html")
    if c != expected:
        errors.append(f"{rel}: expected canonical {expected}")

    ld_blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', txt, re.S)
    if not ld_blocks:
        errors.append(f"{rel}: missing JSON-LD")
    for i, block in enumerate(ld_blocks):
        try:
            json.loads(block)
        except Exception as exc:
            errors.append(f"{rel}: invalid JSON-LD #{i}: {exc}")


def main() -> int:
    htmls = sorted([*ROOT.glob("*.html"), *(p for section in SECTIONS for p in (ROOT / section).rglob("*.html"))])
    sm_path = ROOT / "sitemap.xml"
    sm = ET.parse(sm_path)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    sm_urls = {loc.text.strip() for loc in sm.findall(".//sm:loc", ns)}

    errors = []
    if len(sm_urls) != len(sm.findall("sm:url", ns)):
        errors.append("sitemap.xml: duplicate or missing URL")
    if any("hreflang" in e.attrib or e.get("rel") == "alternate" for e in sm.iter()):
        errors.append("sitemap.xml: unexpected language alternatives")
    error_page = ROOT / "404.html"  # noindex, so exempt from canonical/JSON-LD/sitemap rules
    titles, descs, canonicals = {}, {}, set()

    for required in (".nojekyll", "404.html", "CNAME", "robots.txt", "sitemap.xml", "README.md"):
        if not (ROOT / required).exists():
            errors.append(f"Missing required file: {required}")

    if (ROOT / "CNAME").exists() and (ROOT / "CNAME").read_text(encoding="utf-8").strip() != "guide.bokangmachine.com":
        errors.append("CNAME does not match guide.bokangmachine.com")

    readme = ROOT / "README.md"
    for f in [*htmls, readme]:
        content = f.read_text(encoding="utf-8")
        if re.search(r"\[\[[^\[\]\d]", content):
            errors.append(f"{f.relative_to(ROOT)}: a [[...]] reference was not replaced")
        if "45001" in content or "HACCP" in content:
            errors.append(f"{f.relative_to(ROOT)}: mentions a certification outside the confirmed list (CE, ISO 9001, ISO 14001)")
        if "3170 × 1176" in content:
            errors.append(f"{f.relative_to(ROOT)}: outdated CXJ600 dimensions (3700 × 1400 × 2700 mm is right)")
        if "https://bokangmachine.com" in content:
            errors.append(f"{f.relative_to(ROOT)}: use the canonical host https://www.bokangmachine.com (bare domain redirects)")

    for f in htmls:
        txt = f.read_text(encoding="utf-8")
        rel = str(f.relative_to(ROOT))
        if re.search(r"<(?:link|a)\b[^>]*\bhreflang\s*=", txt, re.I):
            errors.append(f"{rel}: language alternatives have been retired")
        levels = [int(n) for n in re.findall(r"<h([1-6])\b", txt)]
        if levels.count(1) != 1 or any(b > a + 1 for a, b in zip(levels, levels[1:])):
            errors.append(f"{rel}: heading levels must start from one h1 and not skip: {levels}")
        if "machienry" in txt.lower():
            errors.append(f"{rel}: typo 'machienry'")

        if f == error_page:
            if 'content="noindex"' not in txt or 'rel="canonical"' in txt:
                errors.append(f"{rel}: error page must be noindex without a canonical")
        else:
            check_seo(rel, txt, errors, titles, descs, canonicals)

        for img in re.findall(r"<img\b[^>]*>", txt):
            if not all(re.search(rf'\b{name}="[^"]+"', img) for name in ("alt", "width", "height")):
                errors.append(f"{rel}: image without alt, width or height: {img[:90]}")

        for attr, val in re.findall(r'(href|src)="([^"]+)"', txt):
            if val.startswith(("http://", "https://", "mailto:", "tel:")):
                continue
            if val.startswith("#"):
                if f'id="{val[1:]}"' not in txt:
                    errors.append(f"{rel}: missing anchor {val}")
                continue
            parsed = urlparse(val)
            target = ROOT / parsed.path.lstrip("/")
            tf = target / "index.html" if parsed.path.endswith("/") or target.is_dir() else target
            if not tf.exists():
                errors.append(f"{rel}: broken {attr}={val}")
            elif parsed.path.endswith((".css", ".js")) and val != asset(parsed.path):
                errors.append(f"{rel}: stale or missing version on {val} (rebuild both languages after editing assets)")
            elif parsed.fragment and tf.suffix == ".html":
                if f'id="{parsed.fragment}"' not in tf.read_text(encoding="utf-8"):
                    errors.append(f"{rel}: missing target anchor {val}")

    # What search engines read besides the pages
    for path in re.findall(r"https://guide\.bokangmachine\.com(/[\w./-]*)", readme.read_text(encoding="utf-8")):
        target = ROOT / path.strip("/")
        if not (target / "index.html" if path.endswith("/") else target).is_file():
            errors.append(f"README.md: link to a page that does not exist: {path}")
    robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
    rules = RobotFileParser()
    rules.parse(robots.splitlines())
    if "Sitemap: https://guide.bokangmachine.com/sitemap.xml" not in robots:
        errors.append("robots.txt: does not name the sitemap")
    for agent in ("*", *re.findall(r"(?mi)^user-agent:\s*(.+?)\s*$", robots)):
        blocked = sorted(url for url in sm_urls if not rules.can_fetch(agent, url))
        if blocked:
            errors.append(f"robots.txt: {agent} may not read {blocked}")

    # Search signals: every page has a dated entry, articles and sitemap show that date, the IndexNow key is intact
    dates = json.loads((ROOT / "scripts/page_dates.json").read_text(encoding="utf-8"))
    lastmod = {u.find("sm:loc", ns).text: u.find("sm:lastmod", ns).text for u in sm.findall("sm:url", ns)}
    for url in sorted(canonicals):
        path = urlparse(url).path
        page = (ROOT / path.strip("/") / "index.html").read_text(encoding="utf-8")
        modified = dates.get(path, {}).get("modified")
        if not modified or (path.startswith("/zh/") and lastmod.get(url) != modified):
            errors.append(f"{path}: sitemap lastmod {lastmod.get(url)} differs from page_dates.json {modified}")
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
            data = json.loads(block)
            if data["@type"] == "TechArticle":
                missing = [k for k in ("description", "image", "inLanguage", "datePublished", "dateModified", "mainEntityOfPage") if not data.get(k)]
                if missing:
                    errors.append(f"{path}: TechArticle lacks {missing}")
                if data.get("dateModified") != modified or modified not in re.sub(r"<script.*?</script>", "", page, flags=re.S):
                    errors.append(f"{path}: dateModified is not the date shown on the page")
        if "@@" in page:
            errors.append(f"{path}: unreplaced placeholder")
    keys = [p for p in ROOT.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem)]
    if len(keys) != 1 or keys[0].read_text(encoding="utf-8").strip() != keys[0].stem:
        errors.append("IndexNow key file is missing or does not match its name")

    lost = {path for path in dates if f"https://guide.bokangmachine.com{path}" not in canonicals}
    if lost:
        errors.append(f"missing source pages: {sorted(lost)}")

    zh_urls = {url for url in canonicals if urlparse(url).path.startswith("/zh/")}
    if not zh_urls or zh_urls != sm_urls:
        errors.append(f"sitemap.xml mismatch vs Chinese canonicals: {zh_urls ^ sm_urls}")

    print(f"HTML pages: {len(canonicals)} + 404 | Sitemap URLs: {len(sm_urls)} | Errors: {len(errors)}")
    for err in errors:
        print(f" - {err}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
