"""Search helpers shared by the EN and ZH generators: in-text links, related reading,
per-page dates and structured data."""
import hashlib
import html
import json
import re
from pathlib import Path

import articles
import content

DATES_FILE = Path(__file__).resolve().parent / "page_dates.json"
PAGE_DATE = "@@PAGE_DATE@@"  # replaced with the page's own modified date when it is written

FORMING, COATING, FRYING = "/equipment/forming-machines/", "/equipment/coating-machines/", "/equipment/frying-cooking/"
NUGGET, BURGER, SHRIMP = "/lines/chicken-nugget-line/", "/lines/burger-patty-line/", "/lines/breaded-shrimp-seafood-line/"
BREADING_GUIDE, PICKUP_GUIDE = "/guides/how-to-choose-breading-machine/", "/guides/coating-pickup-rate-control/"
FORMER_GUIDE = "/guides/cxj400-vs-cxj600/"

SERIES_PAGE = {
    "CXJ": FORMING,
    "SFJ": COATING + "#preduster",
    "NJJ": COATING + "#batter",
    "SXJ": COATING + "#breading",
    "BKL": FRYING,
}

# The first mention of each topic in running text becomes a link. Each rule is a target and its patterns, best wording first.
LINK_RULES = {
    "en": [
        (FORMER_GUIDE, r"CXJ400 (?:and|or|vs|/) CXJ600"),
        (NUGGET, r"chicken nugget (?:production )?lines?|nugget lines?|chicken nuggets?"),
        (SHRIMP, r"(?:breaded )?shrimp (?:and|&amp;) seafood lines?|seafood lines?|breaded shrimp|fish fillets?"),
        (BURGER, r"burger patt(?:y|ies)|patty lines?|plant-based patt(?:y|ies)"),
        (PICKUP_GUIDE, r"(?:target |coating )?pick-up rates?"),
        (BREADING_GUIDE, r"Japanese Panko|coarse Panko|Panko crumbs?|Panko"),
        ("/contact/", r"(?:free |live )?sample (?:trials?|testing|tests?)|(?:live |raw-material )trials?"),
    ],
    "zh": [
        (FORMER_GUIDE, r"CXJ400 ?(?:与|和|或|/) ?CXJ600"),
        (NUGGET, r"鸡块(?:(?:成套)?(?:生产|产)?线)?"),
        (SHRIMP, r"(?:裹粉虾[/与])?海鲜(?:调理)?(?:生产|产)?线|裹粉虾|鱼排"),
        (BURGER, r"汉堡肉饼|肉饼(?:生产|产)?线|植物基素?肉饼"),
        (PICKUP_GUIDE, r"裹涂率|挂浆率"),
        (BREADING_GUIDE, r"日式(?:针状)?面包糠|干型 Panko|Panko"),
        ("/contact/", r"免费(?:来料|视频)?试机|来料试机|实机试跑"),
    ],
}
# Series are linked by model name, or by the everyday name of the process step where no model is named.
_SUFFIX = {
    "en": r"(?:-series| Series| series|\d{3}(?:-I)?)?(?![\w/])",
    "zh": r"(?: ?系列|\d{3}(?:-I)?)?(?![A-Za-z0-9/])",
}
_STEP_NAMES = {
    "en": {
        "CXJ": r"forming machines?",
        "SFJ": r"[Pp]redust(?:ing|ers?)?\b(?! →)",
        "NJJ": r"batter(?:ing machines?| applicators?| viscosity| temperature)",
        "SXJ": r"breading machines?|breaders?",
        "BKL": r"continuous fryers?|par-fry(?:ing)?",
    },
    "zh": {
        "CXJ": r"成型机",
        "SFJ": r"预粉机?",
        "NJJ": r"上浆机?|浆液粘度",
        "SXJ": r"上糠机",
        "BKL": r"连续油炸机|预炸",
    },
}
for _lang, _rules in LINK_RULES.items():
    _rules[:] = [(target, [pattern]) for target, pattern in _rules]
    _rules += [(target, [series + _SUFFIX[_lang], _STEP_NAMES[_lang][series]]) for series, target in SERIES_PAGE.items()]

# Product pages on the official site, so that readers and crawlers can match each series with its main entry there.
OFFICIAL = "https://www.bokangmachine.com/products/"
OFFICIAL_PAGES = {
    "CXJ100": "forming-machines/cxj100-burger-patty-machine/",
    "CXJ400": "forming-machines/cxj400-forming-machine/",
    "CXJ600": "forming-machines/cxj600-forming-machine/",
    "SFJ": "batter-breading-machines/preduster-machine/",
    "NJJ": "batter-breading-machines/tempura-batter-applicator/",
    "SXJ": "batter-breading-machines/breading-machine/",
    "XXJ": "batter-breading-machines/panko-breading-machine/",
    "BKL": "frying-cooking-machines/continuous-fryer/",
}

# The official site presents the lines and takes inquiries; this hub has the figures and calculations.
OFFICIAL_LINES = {
    NUGGET: (("chicken-nugget-production-line/", "chicken nugget production line", "鸡块生产线"),),
    BURGER: (("burger-patty-production-line/", "burger patty production line", "汉堡肉饼生产线"),),
    SHRIMP: (
        ("breaded-shrimp-production-line/", "breaded shrimp production line", "裹粉虾生产线"),
        ("breaded-fish-seafood-production-line/", "breaded fish and seafood production line", "裹粉鱼与海鲜生产线"),
    ),
}

MAX_LINKS_PER_PAGE = 10
MAX_LINKS_PER_BLOCK = 3

RELATED = {
    NUGGET: [FORMER_GUIDE, COATING, PICKUP_GUIDE],
    BURGER: [FORMER_GUIDE, FRYING, NUGGET],
    SHRIMP: [COATING, BREADING_GUIDE, FRYING],
    FORMING: [FORMER_GUIDE, NUGGET, BURGER],
    COATING: [BREADING_GUIDE, PICKUP_GUIDE, SHRIMP],
    FRYING: [NUGGET, SHRIMP, "/equipment/"],
    "/faq/": ["/equipment/", "/lines/", "/company/"],
    "/company/": ["/equipment/", "/faq/", "/contact/"],
}

SUMMARIES = {
    "en": {
        "_title": "Related reading",
        FORMING: ("CXJ forming machines", "CXJ100, CXJ400 and CXJ600 compared by belt width, output, thickness and utilities."),
        COATING: ("Predusting, battering and breading", "SFJ, NJJ and SXJ specification tables with crumb compatibility."),
        FRYING: ("BKL continuous fryers", "Oil-water separation, slag scraping and heating modes compared."),
        NUGGET: ("Chicken nugget line", "Nuggets per hour, line power, frying length and utilities on 400 and 600 mm."),
        BURGER: ("Burger and plant-based patty line", "Patty weight by size, and which forming machine fits."),
        SHRIMP: ("Breaded shrimp and seafood line", "Belt loading, hourly output and the machine sequence for each product."),
        "/equipment/": ("Equipment specification matrix", "All [[数量.机型]] published models in one filterable table."),
        "/lines/": ("Complete production lines", "Which former, preduster, batter and breading models pair by belt width."),
        "/faq/": ("Engineering and buyer FAQ", "[[数量.问答]] direct answers on models, voltage, certification and trials."),
        "/company/": ("Company facts", "Legal name, address, certifications and official channels."),
        "/contact/": ("Contact and sample trial", "What to send, and the four steps of a factory trial."),
    },
    "zh": {
        "_title": "延伸阅读",
        FORMING: ("CXJ 成型机", "按网带宽度、产能、厚度与水电气需求对比 CXJ100、CXJ400、CXJ600。"),
        COATING: ("预粉、上浆与裹粉上糠设备", "SFJ、NJJ、SXJ 参数表与面包糠兼容性对照。"),
        FRYING: ("BKL 连续油炸机", "油水分离、自动刮渣与加热方式对比。"),
        NUGGET: ("鸡块成套生产线", "每小时片数、整线功率、油炸段长度和水电气清单。"),
        BURGER: ("汉堡与植物基肉饼线", "按尺寸估算克重，并对照可用的成型机。"),
        SHRIMP: ("裹粉虾与海鲜线", "网带排布、每小时产量和各产品的推荐工序。"),
        "/equipment/": ("设备参数总表", "[[数量.机型]] 个已公开机型，可按类别筛选。"),
        "/lines/": ("成套产线总览", "按网带宽度查看成型、预粉、上浆、上糠机型搭配。"),
        "/faq/": ("工程与采购问答", "[[数量.问答]] 条直接答案：机型、电压、认证与试机。"),
        "/company/": ("企业信息", "法定名称、地址、认证与官方渠道。"),
        "/contact/": ("联系与试机", "需要准备的资料，以及来料试机的四个步骤。"),
    },
}

for _article in articles.ARTICLES:  # what content/文章/ adds to the tables above
    RELATED[_article["path"]] = _article["related"]
    for _lang, _summaries in SUMMARIES.items():
        _summaries[_article["path"]] = tuple(html.escape(text, quote=False) for text in _article[_lang]["related"])
        _words = "|".join(re.escape(p) for p in _article[_lang]["phrases"])
        _known = next((patterns for target, patterns in LINK_RULES[_lang] if target == _article["path"]), None)
        if _words and _known:
            _known.append(_words)
        elif _words:
            LINK_RULES[_lang].insert(0, (_article["path"], [_words]))
SUMMARIES = {lang: content.fill(texts, lang) for lang, texts in SUMMARIES.items()}

_TOKEN = re.compile(r"(<[^>]+>)")
ANSWER = "answer-lead"  # class of the opening "direct answer" box, whose text is not wrapped in <p>
_VOID = {"br", "hr", "img", "input", "path", "rect", "circle", "line"}
_NO_LINK = {"a", "h1", "h2", "h3", "h4", "summary", "button", "svg", "script", "table", "label"}
_NO_LINK_CLASSES = ('class="page-hero"', "eyebrow", "section--cta", "sticky-col")


def _url(path, lang):
    return ("/zh" if lang == "zh" else "") + path


def model_link(model, lang):
    """Model name linked to the page that documents its series."""
    return f'<a href="{_url(SERIES_PAGE[model[:3]], lang)}">{model}</a>'


def official_links(lang, *names):
    """One line of links to the matching product pages on the official site, which is in English."""
    label = "官网产品页（英文）：" if lang == "zh" else "Product pages on the official site: "
    links = " · ".join(f'<a class="inline-link" href="{OFFICIAL}{OFFICIAL_PAGES[name]}" rel="noopener">{name}</a>' for name in names)
    return f'<p class="caveat-note">{label}{links}</p>'


def official_lines(lang, path):
    """Send readers who want the product range or a quotation to the matching line page on the official site."""
    links = [
        f'<a class="inline-link" href="https://www.bokangmachine.com/production-lines/{slug}" rel="noopener">{zh if lang == "zh" else en}</a>'
        for slug, en, zh in OFFICIAL_LINES[path]
    ]
    if lang == "zh":
        return f'<p class="caveat-note">产品示例和询价要准备的资料，请看官网的{"和".join(links)}页面（英文）。</p>'
    return f'<p class="caveat-note">For product examples and what to send for a quotation, see the {" and the ".join(links)} on the official site.</p>'


def add_links(body, path, lang):
    """Link each topic once to the page that covers it: body text first, then the opening answer for what is left."""
    rules = [(target, [re.compile(p) for p in patterns]) for target, patterns in LINK_RULES[lang] if target.split("#")[0] != path]
    count = [0]
    for blocks in ({"p", "li", "dd"}, {ANSWER}):
        body = _link_pass(body, rules, blocks, count, lang)
    return body


def _link_pass(body, rules, blocks, count, lang):
    """One walk over the markup; used-up rules are removed from `rules`."""
    out, stack, in_block = [], [], 0
    for tok in _TOKEN.split(body):
        if tok.startswith("<"):
            m = re.match(r"<(/?)([a-zA-Z0-9]+)([^>]*)>", tok)
            name = m.group(2).lower() if m else ""
            if m and m.group(1):
                while stack and stack.pop()[0] != name:
                    pass
            elif m and not tok.endswith("/>") and name not in _VOID:
                kind = ANSWER if ANSWER in tok else name
                blocked = name in _NO_LINK or any(c in tok for c in _NO_LINK_CLASSES)
                stack.append((name, kind, blocked))
                if kind in blocks:
                    in_block = 0
            out.append(tok)
            continue
        linkable = any(kind in blocks for _, kind, _ in stack) and not any(blocked for *_, blocked in stack)
        while linkable and tok and count[0] < MAX_LINKS_PER_PAGE and in_block < MAX_LINKS_PER_BLOCK:
            hits = []
            for i, (_, patterns) in enumerate(rules):
                match = next((found for found in (p.search(tok) for p in patterns) if found), None)
                if match:
                    hits.append((match.start(), i, match))
            if not hits:
                break
            _, i, match = min(hits, key=lambda hit: hit[:2])
            target, _ = rules.pop(i)
            out.append(f'{tok[:match.start()]}<a class="inline-link" href="{_url(target, lang)}">{match.group(0)}</a>')
            tok = tok[match.end():]
            count[0] += 1
            in_block += 1
        out.append(tok)
    return "".join(out)


def add_related(body, path, lang):
    """Put three curated next steps between the article and the closing call to action."""
    if path not in RELATED:
        return body
    texts = SUMMARIES[lang]
    items = "".join(
        f'<li><a href="{_url(p, lang)}"><span class="related-title">{texts[p][0]}</span>'
        f'<span class="related-desc">{texts[p][1]}</span></a></li>'
        for p in RELATED[path]
    )
    block = (
        f'<section class="section section--related"><div class="container"><h2 class="related-head">{texts["_title"]}</h2>'
        f'<ul class="related-list">{items}</ul></div></section>\n'
    )
    at = body.find('<section class="section section--cta">')
    return body[:at] + block + body[at:] if at >= 0 else body + block


def enrich(body, path, lang, dates):
    """Everything added to a page body on top of its hand-written text."""
    if path not in ("/", "/contact/"):  # the home page is a link hub, the contact page should keep its reader
        body = add_links(body, path, lang)
    return add_related(body, path, lang).replace(PAGE_DATE, dates["modified"])


def page_dates(url_path, body, updated):
    """Return {published, modified}. `modified` only moves to `updated` when the page's own text changed."""
    known = json.loads(DATES_FILE.read_text(encoding="utf-8")) if DATES_FILE.exists() else {}
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<svg.*?</svg>", " ", body, flags=re.S))))
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    entry = known.get(url_path)
    if entry is None:
        entry = {"published": updated, "modified": updated, "text": digest}
    elif entry["text"] != digest:
        entry = {**entry, "modified": updated, "text": digest}
    if known.get(url_path) != entry:
        known[url_path] = entry
        DATES_FILE.write_text(json.dumps(dict(sorted(known.items())), indent=1) + "\n", encoding="utf-8")
    return entry


def listing_line(path, lang, site):
    """One line for the list of pages in README.md: the page's name, address and summary."""
    title, note = (html.unescape(text) for text in SUMMARIES[lang][path])
    return f"- [{title}]({site}{_url(path, lang)}){'：' if lang == 'zh' else ': '}{note}"


def modified(url_path):
    return json.loads(DATES_FILE.read_text(encoding="utf-8"))[url_path]["modified"]


def complete_ld(blocks, canonical, lang, description, dates, site_url, org):
    """Fill in the fields a crawler needs to use each block without fetching another page."""
    language = "zh-Hans" if lang == "zh" else "en"
    ref = {"@type": "Organization", "@id": org["@id"], "name": org["name"], "url": org["url"]}
    done = []
    for block in blocks:
        b = {k: (ref if isinstance(v, dict) and set(v) == {"@id"} and v["@id"] == org["@id"] else v) for k, v in block.items()}
        kind = b.get("@type")
        if kind == "TechArticle":
            b.update({
                "description": html.unescape(description),
                "inLanguage": language,
                "datePublished": dates["published"],
                "dateModified": dates["modified"],
                "image": [{**photo, "url": site_url + photo["url"]} for photo in b.get("image") or []]
                or {"@type": "ImageObject", "url": f"{site_url}/assets/og-card.png", "width": 1200, "height": 630},
                "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
                "url": canonical,
            })
        elif kind == "FAQPage":
            b.update({"inLanguage": language, "url": canonical, "dateModified": dates["modified"]})
        elif kind == "Product":
            b.setdefault("url", canonical)
        elif kind == "WebSite":
            b.setdefault("inLanguage", language)
        done.append(b)
    return done
