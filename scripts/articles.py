"""Turns content/文章/*.md into guide pages: header fields, a small Markdown subset, and the defaults a new article gets."""
import html
import re

import content
import photos
from content import LANGS, LANG_NAME, report

FOLDER = "文章"
PAGE_NAMES = {  # names an editor can use in “相关页面”
    "成型机": "/equipment/forming-machines/", "裹涂设备": "/equipment/coating-machines/", "油炸机": "/equipment/frying-cooking/",
    "鸡块线": "/lines/chicken-nugget-line/", "肉饼线": "/lines/burger-patty-line/", "海鲜线": "/lines/breaded-shrimp-seafood-line/",
    "参数总表": "/equipment/", "产线总览": "/lines/", "常见问题": "/faq/", "公司信息": "/company/", "联系试机": "/contact/",
}
COMMON = ("状态", "顺序", "阅读分钟", "相关页面", "页脚顺序")
REQUIRED = ("标题", "搜索描述", "导语", "直接结论")
OPTIONAL = (
    "网页标题", "简称", "栏目", "卡片标签", "卡片标题", "卡片简介", "延伸标题", "延伸说明", "页脚名称", "结构化标题",
    "行动标题", "行动说明", "链接词", "AI 标题", "AI 说明", "AI 要点标题", "AI 要点",
)
TEXT = {
    "zh": {"answer": "<strong>直接结论：</strong>", "read": "阅读约 {} 分钟", "updated": "更新：", "kicker": "选型指南 {:02d}",
           "tag": "选型", "suffix": " — BKT 博康机械", "toc": "本页目录"},
    "en": {"answer": "<strong>Direct answer:</strong> ", "read": "Reading Time: {} min", "updated": "Updated ", "kicker": "Selection Guide {:02d}",
           "tag": "Selection", "suffix": " — BKT Guide", "toc": "On this page"},
}
TITLE_MAX, DESC_MIN, DESC_MAX = 65, 25, 158


def plain(text):
    """Text without the *accent* and **bold** marks."""
    return re.sub(r"\*+", "", text).strip()


def accent(text):
    return re.sub(r"\*([^*]+)\*", r"<em>\1</em>", html.escape(text, quote=False))


def url(path, lang):
    return ("/zh" if lang == "zh" else "") + path


class Body:
    """Markdown subset to HTML. Anything it does not know is reported with its line, never guessed."""

    def __init__(self, name, lang):
        self.name, self.lang = name, lang
        self.out, self.toc, self.questions, self.photos = [], [], [], []

    def fail(self, line, message):
        report(self.name, line, message)

    def inline(self, text, line):
        if "![" in text:
            self.fail(line, "照片要单独占一行，前后不要有别的文字")
        text = html.escape(content.try_fill(self.name, line, text, self.lang), quote=False)

        def link(m):
            label, target = m[1], m[2]
            if target.startswith("/"):
                page = target.split("#")[0]
                if page not in content.published_paths() and not (content.FOLDER / FOLDER / f"{page.strip('/').split('/')[-1]}.md").exists():
                    self.fail(line, f"站内没有“{page}”这个页面。站内链接写英文网址去掉域名的部分，例如 /equipment/")
                return f'<a class="inline-link" href="{url(target, self.lang)}">{label}</a>'
            if not re.match(r"https?://", target):
                self.fail(line, f"链接“{target}”要以 https:// 或 / 开头")
            return f'<a class="inline-link" href="{target}" rel="noopener">{label}</a>'

        text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
        return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)

    def render(self, lines):
        """`lines` is [(number, text)]; returns the article's inner HTML."""
        i = 0
        while i < len(lines):
            number, line = lines[i]
            if not line:
                i += 1
            elif line.startswith(":::"):
                end = next((j for j in range(i + 1, len(lines)) if lines[j][1] == ":::"), None)
                if end is None:
                    self.fail(number, f"“{line}”后面缺少单独一行的 ::: 来结束")
                    return "".join(self.out)
                self.special(line[3:].strip(), number, lines[i + 1:end])
                i = end + 1
            else:
                i = self.block(lines, i)
        return "".join(self.out)

    def special(self, kind, number, lines):
        if kind == "对比表":
            self.table([l for l in lines if l[1]], " spec-table--compare")
        elif kind == "两栏":
            split = [j for j, (_, text) in enumerate(lines) if text == "---"]
            if len(split) != 1:
                self.fail(number, "两栏中间要用单独一行 --- 分开，并且只能有一个")
                return
            for style, half in (("yes", lines[:split[0]]), ("no", lines[split[0] + 1:])):
                self.out.append(('<div class="fit-grid">' if style == "yes" else "") + f'<div class="fit-box fit-box--{style}">')
                self.render(half)
                self.out.append("</div>" + ("</div>" if style == "no" else ""))
        else:
            self.fail(number, f"不认识“:::{kind}”，只有 :::对比表 和 :::两栏")

    def block(self, lines, i):
        """One heading, list, table, question, note or paragraph; returns the index after it."""
        number, line = lines[i]
        run = lambda test: next((j for j in range(i, len(lines)) if not test(lines[j][1])), len(lines))
        question = re.match(r"(?:问[：:]|Q[：:])\s*(.+)", line)
        photo = re.fullmatch(r"!\[([^\]]*)\]\(([^)\s]*)\)", line)
        if line.startswith("## "):
            m = re.fullmatch(r"## (.+?)(?:\s*\{([a-z][a-z0-9-]*)[：:]\s*(.+?)\})?", line)
            text = self.inline(m[1], number)
            self.toc.append((m[2], m[3] and self.inline(m[3], number)))
            self.out.append(f'<h2 id="{m[2]}">{text}</h2>' if m[2] else f"<h2>{text}</h2>")
        elif line.startswith("### "):
            self.out.append(f"<h3>{self.inline(line[4:], number)}</h3>")
        elif line.startswith("#"):
            self.fail(number, "小标题只能用“## ”或“### ”，井号后面要空一格")
        elif line.startswith("- ") or re.match(r"\d+[.、] ?", line):
            pattern, tag = (r"- ", "ul") if line.startswith("- ") else (r"\d+[.、] ?", "ol")
            end = run(lambda t: re.match(pattern, t))
            items = "".join(f"<li>{self.inline(re.sub('^' + pattern, '', t), n)}</li>" for n, t in lines[i:end])
            self.out.append(f"<{tag}>{items}</{tag}>")
            return end
        elif line.startswith("|"):
            end = run(lambda t: t.startswith("|"))
            self.table(lines[i:end])
            return end
        elif line.startswith("> "):
            self.out.append(f'<p class="small">{self.inline(line[2:], number)}</p>')
        elif photo:
            self.photo(content.try_fill(self.name, number, photo[1].strip(), self.lang), photo[2], number)
        elif question:
            answer = re.match(r"(?:答[：:]|A[：:])\s*(.+)", lines[i + 1][1]) if i + 1 < len(lines) else None
            if not answer:
                self.fail(number, "“问：”的下一行必须是“答：”（英文是 Q: 和 A:）")
                return i + 1
            q, a = self.inline(question[1], number), self.inline(answer[1], lines[i + 1][0])
            self.questions.append(tuple(html.unescape(re.sub(r"<[^>]+>", "", t)) for t in (q, a)))
            self.out.append(f"<h3>{q}</h3><p>{a}</p>")
            return i + 2
        else:
            self.out.append(f"<p>{self.inline(line, number)}</p>")
        return i + 1

    def photo(self, text, address, number):
        file = content.ROOT / address.lstrip("/")
        size = photos.size(file) if photos.STORED.fullmatch(address) and file.exists() else None
        if not size:
            self.fail(number, f"找不到照片“{address}”。照片请在表单里上传，会自动缩小并放好")
        elif not text:
            self.fail(number, "照片缺少说明，要写成 ![照片里是什么](照片地址)")
        else:
            text = html.escape(text)
            self.photos.append({"@type": "ImageObject", "url": address, "width": size[0], "height": size[1], "caption": html.unescape(text)})
            self.out.append(
                f'<figure class="photo"><img src="{address}" alt="{text}" width="{size[0]}" height="{size[1]}" loading="lazy" decoding="async">'
                f"<figcaption>{text}</figcaption></figure>"
            )

    def table(self, lines, style=""):
        rows = [(n, [c.strip() for c in t.strip().strip("|").split("|")]) for n, t in lines]
        rows = [(n, cells) for n, cells in rows if not all(re.fullmatch(r":?-+:?", c) for c in cells)]
        if len(rows) < 2:
            self.fail(lines[0][0] if lines else 1, "表格至少要有表头和一行内容，每行以 | 开头")
            return
        width = len(rows[0][1])
        head = "".join(f"<th>{self.inline(c, rows[0][0])}</th>" for c in rows[0][1])
        body = []
        for n, cells in rows[1:]:
            if len(cells) == 1:
                body.append(f'<tr class="group-row"><th colspan="{width}" scope="colgroup">{self.inline(cells[0], n)}</th></tr>')
                continue
            if len(cells) != width:
                self.fail(n, f"这一行有 {len(cells)} 格，表头有 {width} 格，请补齐")
            tds = "".join(('<td class="model-cell">' if j == 0 else "<td>") + self.inline(c, n) + "</td>" for j, c in enumerate(cells))
            body.append(f"<tr>{tds}</tr>")
        self.out.append(f'<div class="table-wrap"><table class="spec-table{style}"><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>')


# ---------------------------------------------------------------- one file, two languages

def read_article(path):
    """Header fields plus {zh, en} sections, each a dict of fields with "正文" as [(line, text)]."""
    name = f"{FOLDER}/{path.name}"
    common, parts, current, in_body, last = {}, {}, None, False, None
    for number, raw in enumerate(content.read_text(name).splitlines(), 1):
        line = raw.strip()
        section = re.fullmatch(r"【(中文|英文)】", line)
        if section:
            current = parts.setdefault("zh" if section[1] == "中文" else "en", {"正文": [], "_line": number, "_lines": {}})
            in_body, last = False, None
        elif in_body:
            current["正文"].append((number, line))
        elif not line or line.startswith("# "):
            continue
        elif current is not None and re.fullmatch(r"正文\s*[：:]", line):
            in_body = True
        else:
            m = content.FIELD.match(raw)
            allowed = COMMON if current is None else (*REQUIRED, *OPTIONAL)
            if m and m[1] in allowed:
                target, last = (common if current is None else current), m[1]
                target[last] = m[2]
                if current is not None:
                    current["_lines"][last] = number
            elif last == "AI 要点" and line.startswith("- "):
                current[last] = (current[last] + "\n" + line).strip()
            else:
                report(name, number, f"看不懂这一行：{line[:30]}。正文要写在“正文：”这一行的下面")
    return name, common, parts


def positive(name, common, key, default):
    value = common.get(key) or default
    if not re.fullmatch(r"\d+", str(value)):
        report(name, 1, f"“{key}”要写数字")
        return int(default)
    return int(value)


def finish_language(article, lang, fields):
    """Resolve references, fill in defaults and check lengths for one language."""
    name, words, lines = article["file"], TEXT[lang], fields["_lines"]
    f = {k: content.try_fill(name, lines.get(k, 1), v, lang) for k, v in fields.items() if isinstance(v, str)}
    for key in ("标题", "行动标题"):  # no gap between Chinese characters around the *accent*
        if key in f:
            f[key] = re.sub(r"(?<=[\u4e00-\u9fff]) *(\*?) *(?=[\u4e00-\u9fff])", r"\1", f[key])
    title = plain(f["标题"])
    page_title = f.get("网页标题") or (title + words["suffix"] if len(title + words["suffix"]) <= TITLE_MAX else title)
    label = LANG_NAME[lang]
    if len(page_title) > TITLE_MAX:
        report(name, lines["标题"], f"{label}标题有 {len(page_title)} 个字符，最多 {TITLE_MAX} 个。请缩短，或另加一行较短的“网页标题：”")
    if not DESC_MIN <= len(f["搜索描述"]) <= DESC_MAX:
        report(name, lines["搜索描述"], f"{label}搜索描述有 {len(f['搜索描述'])} 个字符，要在 {DESC_MIN} 到 {DESC_MAX} 个之间")
    body = Body(name, lang)
    f.update(
        page_title=page_title, title=title, body=body.render(fields["正文"]), toc=body.toc, questions=body.questions, photos=body.photos,
        answer=body.inline(f["直接结论"], lines["直接结论"]),
        short=f.get("简称") or title, kicker=f.get("栏目") or words["kicker"].format(article["order"]),
        tag=f.get("卡片标签") or words["tag"], card=(f.get("卡片标题") or title, f.get("卡片简介") or f["搜索描述"]),
        related=(f.get("延伸标题") or f.get("简称") or title, f.get("延伸说明") or f["搜索描述"]),
        headline=f.get("结构化标题") or title,
        phrases=[p.strip() for p in re.split(r"[、;；]", f.get("链接词", "")) if p.strip()],
    )
    if not body.toc:
        report(name, fields["_line"], f"{label}正文至少要有一个“## ”小标题，目录靠它生成")
    ids = [anchor for anchor, _ in body.toc]
    if any(ids) and (not all(ids) or len(set(ids)) != len(ids)):
        report(name, fields["_line"], f"{label}小标题的 {{编号: 目录文字}} 要么都写，要么都不写，而且不能重复")
    f["digest"] = digest(f, article["path"], lang)
    return f


def digest(f, path, lang):
    """Title, one-line note and key points for the AI digests. “无” leaves a part out."""
    note, points = f.get("AI 说明") or f["搜索描述"], f.get("AI 要点") or "- " + plain(f["直接结论"])
    return {
        "title": f.get("AI 标题") or f["headline"], "note": "" if note == "无" else note,
        "heading": f.get("AI 要点标题") or f["headline"], "points": "" if points == "无" else points,
    }


def load():
    articles, folder = [], content.FOLDER / FOLDER
    for path in sorted(folder.glob("*.md")) if folder.exists() else []:
        if path.name.startswith("_"):
            continue
        name, common, parts = read_article(path)
        slug, page = path.stem, f"/guides/{path.stem}/"
        online = page in content.published_paths()
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
            report(name, 1, "文件名会成为网址，只能用小写英文、数字和短横线，例如 how-to-clean-a-fryer.md")
            continue
        incomplete = [
            f"{LANG_NAME[lang]}的{'、'.join(missing)}" for lang in LANGS
            if (missing := [k for k in (*REQUIRED, "正文") if not parts.get(lang, {}).get(k)])
        ]
        if common.get("状态") == "草稿" or incomplete:
            why = "标记为草稿" if common.get("状态") == "草稿" else "还缺少" + "；".join(incomplete)
            report(name, 1, f"{why}，" + ("但这篇文章已经上线，不能撤下" if online else "暂不上线，补齐后会自动上线"), blocking=online)
            continue
        article = {
            "file": name, "slug": slug, "path": page, "order": positive(name, common, "顺序", 99),
            "minutes": positive(name, common, "阅读分钟", 5), "footer": positive(name, common, "页脚顺序", 0),
            "related": [],
        }
        for item in filter(None, re.split(r"[、,，]\s*", common.get("相关页面") or "参数总表、产线总览、常见问题")):
            target = PAGE_NAMES.get(item, f"/guides/{item}/")
            if item not in PAGE_NAMES and not (folder / f"{item}.md").exists():
                report(name, 1, f"相关页面“{item}”不存在，可以写：{'、'.join(PAGE_NAMES)}，或另一篇文章的文件名")
            elif target != page:
                article["related"].append(target)
        for lang in LANGS:
            article[lang] = finish_language(article, lang, parts[lang])
        articles.append(article)
    articles.sort(key=lambda a: (a["order"], a["slug"]))
    for kind, label in (("page_title", "网页标题"), ("搜索描述", "搜索描述")):
        seen = {}
        for a in articles:
            for lang in LANGS:
                if seen.setdefault(a[lang][kind], a["file"]) != a["file"]:
                    report(a["file"], 1, f"{label}与 {seen[a[lang][kind]]} 重复")
    ready = {a["path"] for a in articles}
    for a in articles:  # a related article may itself still be waiting for its translation
        a["related"] = [p for p in a["related"] if not p.startswith("/guides/") or p in ready]
    for page in sorted(content.published_paths()):
        if re.fullmatch(r"/guides/.+", page) and page not in ready and not any(where.endswith(f"/{page.split('/')[2]}.md") for where, *_ in content.errors):
            report(FOLDER, 0, f"网址 {page} 已经上线，但找不到对应的文章 {page.split('/')[2]}.md。请恢复文件或改回原来的文件名，否则搜索引擎会丢掉这个页面")
    return articles


# ---------------------------------------------------------------- page markup

def main_html(article, lang, page_date, split_layout, centered):
    """Hero facts and article body, up to the closing call to action."""
    f, words = article[lang], TEXT[lang]
    answer = f'<div class="answer-lead">{words["answer"]}{f["answer"]}</div>'
    if f["toc"][0][0]:  # headings with their own ids and shorter contents labels
        inner = split_layout(words["toc"], f["toc"], f'<article class="prose">{answer}{f["body"]}</article>')
    else:  # page_parts.with_toc numbers the headings and adds the contents list
        inner = f'{centered}{answer}{f["body"]}</div>'
    return (
        f'<span class="eyebrow">{html.escape(f["kicker"], quote=False)}</span><h1>{accent(f["标题"])}</h1>'
        f'<p class="lead">{html.escape(f["导语"], quote=False)}</p>'
        f'<div class="page-meta"><span>{words["updated"]}{page_date}</span><span>{words["read"].format(article["minutes"])}</span></div>'
        f'</div></section>\n<section class="section"><div class="container">{inner}</div></section>'
    )


def structured_data(article, lang, organization_id):
    f = article[lang]
    ref = {"@id": organization_id}
    blocks = [{"@context": "https://schema.org", "@type": "TechArticle", "headline": f["headline"], "author": ref, "publisher": ref, "image": f["photos"]}]
    if f["questions"]:
        blocks.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in f["questions"]
        ]})
    return blocks


def cards(lang, minutes_text):
    """Cards for the guides index, in article order."""
    out = []
    for i, a in enumerate(ARTICLES):
        f = a[lang]
        delay = f' data-delay="{i % 3 * 80}"' if i % 3 else ""
        out.append(
            f'<a class="card" href="{url(a["path"], lang)}" data-reveal{delay}>'
            f'<div class="card-index"><span>{"指南" if lang == "zh" else "GUIDE"} {i + 1:02d}</span><span class="card-tag">{html.escape(f["tag"], quote=False)}</span></div>'
            f'<h2 class="card-title">{html.escape(f["card"][0], quote=False)}</h2><p>{html.escape(f["card"][1], quote=False)}</p>'
            f'<div class="card-foot"><span>{minutes_text.format(a["minutes"])}</span><span class="go">→</span></div></a>'
        )
    return "\n".join(out)


def call_to_action(f):
    """Arguments for the closing band; without its own title an article uses the site's standard one."""
    title = f.get("行动标题")
    if not title:
        return {}
    marked = re.search(r"\*([^*]+)\*", title)
    words = {"desc": html.escape(f["行动说明"], quote=False)} if f.get("行动说明") else {}
    return {"title": html.escape(plain(title), quote=False), "accent": html.escape(marked[1] if marked else plain(title), quote=False), **words}


def digest_links(lang, site):
    """One line per article for llms.txt."""
    colon = "：" if lang == "zh" else ": "
    return "\n".join(
        f"- [{d['title']}]({site}{url(a['path'], lang)})" + (colon + d["note"] if d["note"] else "")
        for a in ARTICLES for d in [a[lang]["digest"]]
    )


def digest_sections(lang, site):
    """Key points per article for llms-full.txt."""
    out = []
    for a in ARTICLES:
        d, link = a[lang]["digest"], site + url(a["path"], lang)
        if d["points"]:
            more = "" if link in d["points"] else f"\n- {'完整文章：' if lang == 'zh' else 'Full guide: '}{link}"
            out.append(f"## {d['heading']}\n{d['points']}{more}")
    return "\n\n".join(out)


def footer_links(lang):
    chosen = sorted((a for a in ARTICLES if a["footer"]), key=lambda a: a["footer"])
    return "".join(f'<li><a href="{url(a["path"], lang)}">{html.escape(a[lang].get("页脚名称") or a[lang]["short"], quote=False)}</a></li>' for a in chosen)


ARTICLES = load()
