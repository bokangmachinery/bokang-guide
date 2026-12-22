"""Markup helpers shared by the EN and ZH page generators."""
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CENTERED_PROSE = '<div class="prose" style="margin-inline:auto;">'


def asset(path):
    """Root-relative asset URL with a content hash, so returning visitors never mix old CSS/JS with new HTML."""
    digest = hashlib.sha256((ROOT / path.lstrip("/")).read_bytes()).hexdigest()[:8]
    return f"{path}?v={digest}"


def tidy_headings(body):
    """Glue figures to their unit inside headings, so a line never ends on "600" with "mm" on the next."""
    return re.sub(
        r"<h[1-3]\b.*?</h[1-3]>",
        lambda m: re.sub(r"(?<=\d) (?=(?:mm|kW|kg/h|bar)\b)", "\u00a0", m.group(0)),
        body,
        flags=re.S,
    )


def split_layout(toc_title, links, main_html):
    """Two-column reading layout: sticky contents list on the left, `main_html` on the right."""
    items = "".join(f'<li><a href="#{anchor}">{label}</a></li>' for anchor, label in links)
    return (
        '<div class="split-layout"><aside class="sticky-col"><div class="toc-box">'
        f'<p class="toc-title">{toc_title}</p><ul class="toc-list">{items}</ul>'
        f"</div></aside>{main_html}</div>"
    )


def with_toc(body, toc_title):
    """Give a centered prose page the same contents list + article layout as the other long pages."""
    body = tidy_headings(body)
    start = body.find(CENTERED_PROSE)
    if start < 0:
        return body
    inner_start = start + len(CENTERED_PROSE)
    depth, end = 1, None
    for tag in re.finditer(r"<(/?)div\b[^>]*>", body[inner_start:]):
        depth += -1 if tag.group(1) else 1
        if depth == 0:
            end = inner_start + tag.start()
            break
    if end is None:
        raise ValueError("unbalanced <div> inside prose block")
    links = []

    def add_id(match):
        anchor = f"section-{len(links) + 1}"
        links.append((anchor, re.sub(r"<[^>]+>", "", match.group(1))))
        return f'<h2 id="{anchor}">{match.group(1)}</h2>'

    article = re.sub(r"<h2>(.*?)</h2>", add_id, body[inner_start:end], flags=re.S)
    layout = split_layout(toc_title, links, f'<article class="prose">{article}</article>')
    return body[:start] + layout + body[end + len("</div>"):]
