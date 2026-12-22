"""The five forms at github.com/<repo>/issues/new/choose: their fields, the template files, and reading a filled one.

The template files under .github/ISSUE_TEMPLATE/ are written by the build, so a new machine or FAQ group shows up
in the drop-down lists by itself. Never edit them by hand.
"""
import json
import re

import articles
import content

FOLDER = content.ROOT / ".github/ISSUE_TEMPLATE"
ANY_GROUP = "让 AI 判断"
UNKNOWN = "不清楚或不适用"
BY_AI = "（只写中文，英文由 AI 写）"
NOTICE = "> **填写的内容所有人都能看到。** 不要写报价、客户资料或其他内部信息。只有公司账号提交的表单会被处理。"
SITE_NOTE = "提交后等{}，预览会出现在同一个页面，GitHub 也会发邮件提醒。**回复“发布”才会上线。**"


class DraftError(Exception):
    """What was asked for cannot be used as it is; the message is a Chinese list of reasons."""

    def __init__(self, problems, draft=""):
        super().__init__("\n".join(f"- {p}" for p in problems))
        self.problems, self.draft = problems, draft


def editable():
    """(kind, line in the drop-down list, entry) of everything “修改现有内容” can change."""
    return [
        *(("faq", f"问答：{item['zh'][0]}", item) for _, items in content.FAQ for item in items),
        *(("article", f"文章：{article['zh']['title'].rstrip('。')}", article) for article in articles.ARTICLES),
    ]


def spec_choices():
    """Figures that at least one machine has, then the two texts."""
    used = {key for machine in content.MACHINES.values() for key in machine}
    figures = [k for k in ("网带宽度", "功率", "外形尺寸", "产能", *content.UNITS, *content.PLAIN) if k in used]
    return [*dict.fromkeys(figures), *(field + BY_AI for field in content.MACHINE_TEXT)]


def definitions():
    """(kind, file, name, summary, title, intro, fields); a field is (type, id, label, help, example or choices, required)."""
    groups = [names["zh"] for names, _ in content.FAQ]
    return [
        ("faq", "1-faq.yml", "新增问答", "加一条常见问题，只写中文要点", "[问答] ", "写要点就行，AI 会写成正式的中文和英文。", [
            ("input", "question", "客户会怎么问", "", "设备多久可以交货？", True),
            ("textarea", "answer", "回答要点", "数字、条件都写上。AI 只会用你写的内容，不会自己补数字。", "定金到账后 45 天。定制机型要另外确认。", True),
            ("dropdown", "group", "放在哪一类", "", [ANY_GROUP, *groups], True),
        ]),
        ("spec", "2-spec.yml", "改机型参数", "改一个机型的一项参数，全站一起更新", "[参数] ", "请以铭牌或图纸为准。一张表单改一项。", [
            ("dropdown", "model", "机型", "", list(content.MACHINES), True),
            ("dropdown", "field", "要改的参数", "", spec_choices(), True),
            ("textarea", "value", "新的内容", "", "15.12 kW", True),
        ]),
        ("machine", "3-machine.yml", "新增机型", "在参数总表里加一个机型", "[机型] ", "请以铭牌或图纸为准。英文由 AI 写。", [
            ("input", "model", "型号", f"以 {'、'.join(content.SERIES)} 开头。全新的系列请找 Claude。", "SXJ500", True),
            ("dropdown", "category", "类别", "", list(content.CATEGORIES), True),
            ("input", "name", "中文名称", "", "隧道式上糠/裹粉机", True),
            ("input", "belt", "网带宽度", "", "500 mm", True),
            ("input", "power", "功率", "", "3.2 kW", True),
            ("input", "size", "外形尺寸", "长 × 宽 × 高", "2900 × 1060 × 2280 mm", True),
            ("input", "output", "产能或网带速度", "", "500–1,000 kg/h 或 3–15 m/min", True),
            ("dropdown", "vfd", "能否变频调速", "", [UNKNOWN, "是", "否"], True),
            ("textarea", "points", "特点", "一两句话，写客户最关心的。", "适配细粉与粗糠，内置余糠回收。", True),
            ("textarea", "extra", "其他参数", f"每行一项，写成“参数：数值”。可以写：{'、'.join(k for k in (*content.UNITS, *content.PLAIN) if k not in content.MACHINE_REQUIRED and k not in ('产能', '网带速度'))}。", "净重：800 kg", False),
        ]),
        ("article", "4-article.yml", "写新文章", "给出要点，由 AI 写成中英文选型文章", "[文章] ", "要点越具体，文章越有用。写你们自己的经验和数据，不要粘贴官网或别人的文章。", [
            ("input", "topic", "文章主题", "一个客户会搜索的问题最好。", "连续油炸机怎样清洗", True),
            ("textarea", "points", "内容要点", "步骤、数据、常见错误，想到什么写什么。AI 只会用这里的数字和参数表里的参数。照片可以直接拖进来，旁边写一句拍的是什么。", "1. 停机后先排油，油温降到 60 度以下\n2. 用碱水循环 30 分钟\n3. 常见错误：没有拆网带就冲洗", True),
            ("textarea", "reader", "写给谁看", "", "工厂的设备主管", False),
            ("pages", "related", "相关页面", "可以多选，也可以不选。", list(articles.PAGE_NAMES), False),
        ]),
        ("edit", "5-edit.yml", "修改现有内容", "改一条已有的问答或一篇已有的文章", "[修改] ", "只写要改的地方，中英文会一起改，其他内容保持原样。机型的数字请用“改机型参数”。", [
            ("dropdown", "target", "要改哪一条", "", [label for _, label, _ in editable()], True),
            ("textarea", "change", "怎么改", "说清楚哪里改成什么。改文章时，照片可以直接拖进来，旁边写一句拍的是什么。", "把 45 天改成 60 天，最后加一句：节假日顺延。", True),
        ]),
    ]


# ---------------------------------------------------------------- template files

def yaml(value, indent=0):
    """Enough YAML for the templates: dicts, lists and JSON-quoted scalars."""
    pad = "  " * indent
    if isinstance(value, dict):
        return "".join(
            f"{pad}{key}:\n{yaml(v, indent + 1)}" if isinstance(v, (dict, list)) else f"{pad}{key}: {json.dumps(v, ensure_ascii=False)}\n"
            for key, v in value.items()
        )
    return "".join(
        f"{pad}- " + yaml(v, indent + 1).lstrip(" ") if isinstance(v, dict) else f"{pad}- {json.dumps(v, ensure_ascii=False)}\n" for v in value
    )


def template(kind, name, summary, title, intro, fields):
    note = SITE_NOTE.format({"article": "五分钟左右", "edit": "几分钟"}.get(kind, "两三分钟"))
    body = [{"type": "markdown", "attributes": {"value": f"{intro}\n\n{note}\n\n{NOTICE}"}}]
    for style, key, label, note, extra, required in fields:
        attributes = {"label": label}
        if note:
            attributes["description"] = note
        if style in ("dropdown", "pages"):
            attributes["options"] = extra
            if style == "pages":
                attributes["multiple"] = True
            elif extra[0] in (ANY_GROUP, UNKNOWN):
                attributes["default"] = 0
        else:
            attributes["placeholder"] = extra
        body.append({"type": "dropdown" if style == "pages" else style, "id": key, "attributes": attributes, "validations": {"required": required}})
    return yaml({"name": name, "description": summary, "title": title, "body": body})


def write_templates():
    FOLDER.mkdir(parents=True, exist_ok=True)
    head = "# Written by scripts/forms.py on every build; do not edit.\n"
    for kind, file, name, summary, title, intro, fields in definitions():
        (FOLDER / file).write_text(head + template(kind, name, summary, title, intro, fields), encoding="utf-8")
    (FOLDER / "config.yml").write_text(head + yaml({"blank_issues_enabled": False}), encoding="utf-8")


# ---------------------------------------------------------------- a filled form

def parse(body):
    """(kind, {id: text}) of a submitted form, or (None, {}) for any other issue."""
    body = (body or "").replace("\r\n", "\n")
    for kind, _, _, _, _, _, fields in definitions():
        labels = {label: key for _, key, label, *_ in fields}
        parts = re.split(rf"(?m)^### ({'|'.join(map(re.escape, labels))})[ \t]*$", body)
        found = {labels[label]: text.strip() for label, text in zip(parts[1::2], parts[2::2])}
        if len(found) == len(labels):
            return kind, {key: "" if text == "_No response_" else text for key, text in found.items()}
    return None, {}


def as_text(kind, form):
    """The filled form as plain lines, for the AI and for looking up what the person wrote."""
    fields = next(d[6] for d in definitions() if d[0] == kind)
    return "\n".join(f"{label}：{form[key]}" for _, key, label, *_ in fields if form.get(key))
