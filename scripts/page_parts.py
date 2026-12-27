"""Markup helpers shared by the EN and ZH page generators."""
import hashlib
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent

CENTERED_PROSE = '<div class="prose" style="margin-inline:auto;">'


def asset(path):
    """Root-relative asset URL with a content hash, so returning visitors never mix old CSS/JS with new HTML."""
    digest = hashlib.sha256((ROOT / path.lstrip("/")).read_bytes()).hexdigest()[:8]
    return f"{path}?v={digest}"


def name_the_page(markup, path, lang):
    """Let WhatsApp and email links say which page the inquiry comes from; the reader can still change the text."""
    page = f"guide.bokangmachine.com{'/zh' if lang == 'zh' else ''}{path}"
    if lang == "zh":
        message, subject = f"您好，我在看 BKT 技术指南（{page}），想咨询：", f"来自技术指南的咨询（{page}）"
    else:
        message, subject = f"Hello BKT, I am reading your technical guide ({page}). My question: ", f"Inquiry from the technical guide ({page})"
    markup = re.sub(r'href="(https://wa\.me/\d+)"', lambda m: f'href="{m[1]}?text={quote(message, safe="")}"', markup)
    return re.sub(r'href="(mailto:[^"?]+)"', lambda m: f'href="{m[1]}?subject={quote(subject, safe="")}"', markup)


def tidy_headings(body):
    """Glue figures to their unit inside headings, so a line never ends on "600" with "mm" on the next."""
    return re.sub(
        r"<h[1-3]\b.*?</h[1-3]>",
        lambda m: re.sub(r"(?<=\d) (?=(?:mm|kW|kg/h|bar)\b)", "\u00a0", m.group(0)),
        body,
        flags=re.S,
    )


class _SerifText(HTMLParser):
    """Collects the characters shown in the ZH display serif: h1-h3 plus the classes below."""
    CLASSES = {"card-title", "index-row-title", "mobile-nav"}
    VOID = {"br", "img", "input", "path", "rect", "circle", "line", "hr", "use", "ellipse", "polygon", "polyline"}

    def __init__(self):
        super().__init__()
        self.stack, self.chars = [], set()

    def handle_starttag(self, tag, attrs):
        if tag not in self.VOID:
            classes = set((dict(attrs).get("class") or "").split())
            self.stack.append((tag, tag in ("h1", "h2", "h3") or bool(classes & self.CLASSES)))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        while self.stack and self.stack.pop()[0] != tag:
            pass

    def handle_data(self, data):
        if any(serif for _, serif in self.stack):
            self.chars |= set(data)


def zh_fonts(markup):
    """Fonts for a ZH page. Body text uses the reader's own Chinese font, so nothing blocks the first paint;
    the serif headings load a file holding only the characters this page needs."""
    parser = _SerifText()
    parser.feed(markup)
    chars = "".join(sorted(c for c in parser.chars if not c.isspace()))
    base = "https://fonts.googleapis.com/css2?"
    sheets = [
        base + "family=Instrument+Serif:ital@0;1&amp;family=JetBrains+Mono:wght@400;500;600&amp;display=swap",
        base + "family=Noto+Serif+SC:wght@600&amp;display=swap&amp;text=" + quote(chars),
    ]
    late = "\n  ".join(f'<link rel="stylesheet" href="{s}" media="print" onload="this.media=\'all\'">' for s in sheets)
    plain = "".join(f'<link rel="stylesheet" href="{s}">' for s in sheets)
    return (
        '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
        '  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        f"  {late}\n  <noscript>{plain}</noscript>"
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
