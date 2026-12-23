"""Loads everything under content/ (machines, company facts, FAQ, articles) and checks it.

The people who edit those files do not read code, so every message here is in Chinese and names the file and line.
Text anywhere on the site can quote a value with [[CXJ600.功率]] or [[公司.邮箱]]; `fill` replaces it.
"""
import datetime
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "content"
MACHINES_FILE, COMPANY_FILE, FAQ_FILE = "机型参数.txt", "公司信息.txt", "常见问题.txt"
TODAY = os.environ.get("BUILD_DATE") or datetime.datetime.now(datetime.timezone.utc).date().isoformat()

LANGS = ("zh", "en")
UNCONFIRMED = ("45001", "HACCP")  # certifications the company said it does not hold
LANG_NAME = {"zh": "中文", "en": "英文"}
errors, notices = [], []  # (file, line, message); errors stop publishing, notices do not
broken = set()  # models and company fields with a reported error, so that quoting them does not add more errors


class ContentError(Exception):
    """A [[...]] reference that cannot be resolved."""


def report(where, line, message, blocking=True):
    entry = (where, line, message)
    target = errors if blocking else notices
    if entry not in target:
        target.append(entry)


# ---------------------------------------------------------------- reading "字段：内容" files

FIELD = re.compile(r"\s*([^：:]{1,14}?)\s*[：:]\s*(.*?)\s*$")


class Entry(dict):
    """One block of fields; `line` is where it starts and `lines` where each field is."""
    def __init__(self, line):
        super().__init__()
        self.line, self.lines = line, {}

    def put(self, key, value, line):
        self[key], self.lines[key] = value, line


def read_text(name):
    path = FOLDER / name
    if not path.exists():
        report(name, 1, "这个文件不见了，请恢复")
        return ""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        report(name, 1, "文件编码不对，请直接在 GitHub 网页上编辑，或另存为 UTF-8")
        return ""
    for number, line in enumerate(text.splitlines(), 1):
        if re.search(r"</?[a-zA-Z][^>]*>", line):
            report(name, number, "这里不能写网页代码（尖括号）")
        for word in UNCONFIRMED:
            if word in line:
                report(name, number, f"公司确认过没有 {word} 证书，所以不能上线。如果已经拿到证书，请让 Claude 更新这条规则")
    return text


def read_entries(name, starters, fields, wrap=False):
    """Split a file into entries. A line whose field is in `starters` opens a new one; `#` lines are notes."""
    entries, last = [], None
    for number, raw in enumerate(read_text(name).splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            last = last if raw.strip() else None
            continue
        match = FIELD.match(raw)
        key = match.group(1) if match else None
        if key in starters or key in fields:
            if key in starters:
                entries.append(Entry(number))
            elif not entries:
                report(name, number, f"“{key}”前面还缺一行“{'”或“'.join(starters)}”")
                continue
            if key in entries[-1]:
                report(name, number, f"“{key}”写了两次，第一次在第 {entries[-1].lines[key]} 行")
            entries[-1].put(key, match.group(2), number)
            last = key
        elif wrap and last:
            entries[-1][last] += raw.strip() if entries[-1][last][-1:] > "\u2e80" else " " + raw.strip()
        else:
            report(name, number, f"看不懂这一行：{raw.strip()[:30]}。每行要写成“字段：内容”，字段名请照抄已有的条目")
    return entries


def need(name, entry, keys, title):
    missing = [k for k in keys if not entry.get(k)]
    if missing:
        report(name, entry.line, f"{title} 缺少：{'、'.join(missing)}")
    return not missing


def numbers(text):
    return sorted(set(re.findall(r"\d[\d,.]*\d|\d", text)))


def check_same_numbers(name, line, title, zh, en, allowed=""):
    """A figure changed in one language and forgotten in the other is the most likely slip."""
    a, b = ([n for n in numbers(text) if n not in numbers(allowed)] for text in (zh, en))
    if a != b:
        only_zh, only_en = [n for n in a if n not in b], [n for n in b if n not in a]
        detail = "；".join(filter(None, [only_zh and f"只在中文里有 {'、'.join(only_zh)}", only_en and f"只在英文里有 {'、'.join(only_en)}"]))
        report(name, line, f"{title} 的中英文数字不一致：{detail}。请改成一致；如果本来就该不同，在这一条里加一行“数字已核对：{'、'.join(only_zh + only_en)}”")


# ---------------------------------------------------------------- machines

CATEGORIES = {"成型": "forming", "预粉": "predust", "上浆": "batter", "上糠": "breading", "油炸": "frying"}
SERIES = ("CXJ", "SFJ", "NJJ", "SXJ", "BKL")
MACHINE_REQUIRED = ("类别", "网带宽度", "功率", "外形尺寸")
MACHINE_TEXT = ("名称", "说明")
UNITS = {
    "网带宽度": "mm", "功率": "kW", "产能": "kg/h", "网带速度": "m/min", "厚度": "mm", "最大直径": "mm",
    "填充压力": "MPa", "气源": "bar", "水压": "bar", "料斗": "L", "净重": "kg",
}
PLAIN = ("克重误差上限", "冲次", "每分钟片数", "每小时片数", "最短停留秒数", "最长停留分钟")
MACHINE_FIELDS = (
    *MACHINE_REQUIRED, *UNITS, *PLAIN, "变频", "数字已核对",
    *(f"{lang}{field}" for field in ("名称", "说明", "产能", "型号") for lang in ("中文", "英文")),
)
NUMBER = r"\d[\d,]*(?:\.\d+)?"


def tidy_value(key, value):
    """Accept the ways people type a figure and return the one way it is shown, or None if it is not a figure."""
    if key == "外形尺寸":
        m = re.fullmatch(rf"({NUMBER})\s*[x×X*＊]\s*({NUMBER})\s*[x×X*＊]\s*({NUMBER})\s*(?:mm)?\s*([*＊]?)", value)
        return f"{m[1]} × {m[2]} × {m[3]} mm{'*' if m[4] else ''}" if m else None
    if key == "克重误差上限":
        m = re.fullmatch(rf"[≤<]?\s*({NUMBER})\s*[%％]", value)
        return f"{m[1]}%" if m else None
    unit = UNITS.get(key, "")
    m = re.fullmatch(rf"({NUMBER})(?:\s*[-–—~～至]\s*({NUMBER}))?\s*({re.escape(unit)})?", value, re.I)
    if not m:
        return None
    return m[1] + (f"–{m[2]}" if m[2] else "") + (f" {unit}" if unit else "")


def load_machines():
    machines = {}
    entries = read_entries(MACHINES_FILE, ("型号",), MACHINE_FIELDS)
    broken.update(e["型号"] for e in entries)  # cleared below for each machine that turns out fine
    for entry in entries:
        model, before = entry["型号"], len(errors)
        where = lambda key: entry.lines.get(key, entry.line)
        if model in machines:
            report(MACHINES_FILE, entry.line, f"型号 {model} 重复了")
            continue
        if not model.startswith(SERIES):
            report(MACHINES_FILE, entry.line, f"型号“{model}”不属于 {' / '.join(SERIES)} 系列，新系列要先请人增加介绍页面")
            continue
        if not need(MACHINES_FILE, entry, [*MACHINE_REQUIRED, "中文名称", "中文说明"], model):
            continue
        if not (entry.get("英文名称") and entry.get("英文说明")):
            report(MACHINES_FILE, entry.line, f"{model} 还没有英文名称或英文说明，暂不上线，补齐后会自动上线", blocking=False)
            broken.discard(model)
            continue
        if entry["类别"] not in CATEGORIES:
            report(MACHINES_FILE, where("类别"), f"类别只能是：{'、'.join(CATEGORIES)}")
            continue
        machine = dict(entry)
        for key in ("外形尺寸", *UNITS, *PLAIN):
            value = entry.get(key)
            if not value:
                continue
            if " / " in value:  # words instead of a figure, as "中文 / English"
                machine[key] = dict(zip(LANGS, (part.strip() for part in value.split(" / ", 1))))
                continue
            tidy = tidy_value(key, value)
            if tidy is None:
                example = {"外形尺寸": "3700 × 1400 × 2700 mm", "克重误差上限": "1%"}.get(key, f"15 {UNITS.get(key, '')}".strip())
                report(MACHINES_FILE, where(key), f"{model} 的{key}“{value}”写法不对，应类似：{example}")
            else:
                machine[key] = tidy
        machine["_line"] = entry.line
        if len(errors) == before:
            broken.discard(model)
        machines[model] = machine
    return machines


def machine_text(model, field, lang):
    """`名称`, `说明`, `型号` or the output column of a machine, in one language."""
    machine = MACHINES[model]
    value = machine.get(LANG_NAME[lang] + field)
    if value is None and field == "型号":
        value = model
    if value is None and field == "产能":
        if "产能" in machine:
            value = machine["产能"]
        elif "网带速度" in machine:
            vfd = machine.get("变频") == "是"
            value = f"网带 [[网带速度]]{'（变频）' if vfd else ''}" if lang == "zh" else f"Belt [[网带速度]]{' (VFD)' if vfd else ''}"
        else:
            raise ContentError(f"{model} 要写“产能”“网带速度”或“中文产能 / 英文产能”中的一种")
    return fill(value, lang, model)


def spec_rows(lang, categories=None):
    """(category, model, name, belt, power, output, dimensions, notes) for each machine, in file order."""
    return [
        (
            CATEGORIES[m["类别"]], machine_text(model, "型号", lang), machine_text(model, "名称", lang),
            *(lookup(f"{model}.{key}", lang) for key in ("网带宽度", "功率")),
            machine_text(model, "产能", lang), lookup(f"{model}.外形尺寸", lang), machine_text(model, "说明", lang),
        )
        for model, m in MACHINES.items() if not categories or CATEGORIES[m["类别"]] in categories
    ]


# ---------------------------------------------------------------- company facts

COMPANY_KEYS = ("邮箱", "电话", "固定电话", "中文街道", "英文街道", "厂房面积", "出口国家数", "质保月数", "YouTube 账号")
CERT_KEYS = ("中文类别", "英文类别", "中文核验建议", "英文核验建议")
COMPANY_RULES = {
    "邮箱": (r"[\w.+-]+@[\w-]+(\.[\w-]+)+", "info@example.com"),
    "电话": (r"\+\d[\d ]{7,}\d", "+86 150 0000 0000"),
    "固定电话": (r"\+\d[\d -]{7,}\d", "+86-536-0000000"),
    "厂房面积": (NUMBER, "50,000（只写数字，单位是平方米）"),
    "出口国家数": (r"\d+", "30（只写数字）"),
    "质保月数": (r"\d+", "12（只写数字）"),
    "YouTube 账号": (r"[\w.-]+", "BokangMachinery（不带 @）"),
}


def load_company():
    entries = read_entries(COMPANY_FILE, ("邮箱", "认证"), (*COMPANY_KEYS, *CERT_KEYS))
    facts = {"认证": []}
    for entry in entries:
        if "认证" in entry:
            if need(COMPANY_FILE, entry, CERT_KEYS, f"认证 {entry['认证']}"):
                facts["认证"].append(entry)
            continue
        need(COMPANY_FILE, entry, COMPANY_KEYS, "公司信息")
        for key, value in entry.items():
            pattern, example = COMPANY_RULES.get(key, (r".+", ""))
            if value and not re.fullmatch(pattern, value):
                report(COMPANY_FILE, entry.lines[key], f"{key}“{value}”写法不对，应类似：{example}")
            facts[key] = value
    if not facts["认证"]:
        report(COMPANY_FILE, 1, "至少要保留一项认证")
    broken.update(key for key in COMPANY_KEYS if not facts.get(key))
    digits = re.sub(r"\D", "", facts.get("电话", ""))
    facts["电话数字"], facts["电话连字符"] = digits, facts.get("电话", "").replace(" ", "-")
    return facts


def cert_names(style, lang):
    names = [c["认证"] for c in COMPANY["认证"]]
    if style == "点":
        return " · ".join(names)
    if style == "和" and len(names) > 1:
        return ("、".join(names[:-1]) + " 及 " if lang == "zh" else ", ".join(names[:-1]) + " and ") + names[-1]
    return ("、" if lang == "zh" else ", ").join(names)


# ---------------------------------------------------------------- [[...]] references

TOKEN = re.compile(r"\[\[([^\[\]\d][^\[\]]*)\]\]")  # not the [[130,148], ...] coordinates of the line diagram


def lookup(expression, lang, own=None):
    """Value of `CXJ600.功率`, `CXJ600.产能.上限`, `CXJ600.外形尺寸.长`, `公司.邮箱` or `数量.机型`.

    `CXJ400=CXJ600.厚度` gives the value only while both are equal, for sentences that say so.
    `CXJ400+SFJ400.功率` adds the figures up.
    """
    head, _, rest = expression.partition(".")
    if own and head in MACHINE_FIELDS:  # [[厚度]] inside a machine's own text
        head, rest = own, expression
    field, _, part = rest.partition(".")
    if broken & set(re.split(r"[=+]", head)) or head == "公司" and field in broken:
        return "0"  # never shown: the error already reported stops the build
    if head == "数量":
        counts = {"机型": len(MACHINES), "问答": sum(len(items) for _, items in FAQ)}
        if field not in counts:
            raise ContentError(f"[[{expression}]] 不存在，数量只有：{'、'.join(counts)}")
        return str(counts[field])
    if head == "公司":
        if field == "认证":
            return cert_names(part, lang)
        if not COMPANY.get(field):
            raise ContentError(f"[[{expression}]] 不存在，请核对《{COMPANY_FILE}》里的字段名")
        return COMPANY[field]
    if "=" in head:
        values = {lookup(f"{model}.{rest}", lang) for model in head.split("=")}
        if len(values) > 1:
            raise ContentError(f"这里写的是几款机型相同，但现在{field}分别是 {'、'.join(sorted(values))}，请改写这句话；不确定怎么改，就把这条提示发给 Claude")
        return values.pop()
    if "+" in head:
        parts = [re.fullmatch(rf"({NUMBER}) ?(.*)", lookup(f"{model}.{rest}", lang)) for model in head.split("+")]
        if not all(parts):
            raise ContentError(f"[[{expression}]] 里有不是数字的参数，无法相加")
        total = sum(round(float(p[1].replace(",", "")) * 100) for p in parts) / 100
        return f"{total:g} {parts[0][2]}".strip()
    if head not in MACHINES:
        raise ContentError(f"[[{expression}]] 里的“{head}”找不到，请核对型号")
    value = MACHINES[head].get(field)
    if value is None:
        raise ContentError(f"《{MACHINES_FILE}》里 {head} 没有“{field}”")
    if isinstance(value, dict):
        value = value[lang]
    if not part:
        return value
    if part in ("下限", "上限"):
        ends = re.match(rf"({NUMBER})(?:–({NUMBER}))?", value)
        return (ends[1] if part == "下限" else ends[2] or ends[1]) if ends else value
    if part in ("长", "宽", "高") and field == "外形尺寸":
        size = float(value.split(" × ")["长宽高".index(part)].split()[0].replace(",", "")) / 1000
        return f"{size:g} m"
    raise ContentError(f"[[{expression}]] 里的“{part}”不存在")


def fill(value, lang, own=None):
    """Replace every [[...]] in a string, or in all strings inside lists and dicts."""
    if isinstance(value, str):
        return TOKEN.sub(lambda m: lookup(m[1].strip(), lang, own), value)
    if isinstance(value, dict):
        return {k: fill(v, lang, own) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return type(value)(fill(v, lang, own) for v in value)
    return value


def try_fill(name, line, text, lang, own=None):
    """`fill` for hand-edited text: a wrong reference is reported instead of raised."""
    try:
        return fill(text, lang, own)
    except ContentError as problem:
        report(name, line, str(problem))
        return text


# ---------------------------------------------------------------- FAQ

FAQ_KEYS = {"zh": ("问", "答"), "en": ("Q", "A")}


def load_faq():
    """[({zh, en} group name, [{zh: (question, answer), en: (question, answer)}])]"""
    groups = []
    for entry in read_entries(FAQ_FILE, ("分类", "问"), ("答", "Q", "A", "数字已核对"), wrap=True):
        if "分类" in entry:
            names = [part.strip() for part in entry["分类"].split(" / ", 1)]
            if len(names) != 2:
                report(FAQ_FILE, entry.line, "分类要写成“中文名 / English name”")
                names *= 2
            groups.append((dict(zip(LANGS, names)), []))
            continue
        title = f"问答“{entry['问'][:18]}”"
        if not groups:
            report(FAQ_FILE, entry.line, "第一条问答前面还缺一行“分类：中文名 / English name”")
            break
        if not need(FAQ_FILE, entry, ("问", "答"), title):
            continue
        if not (entry.get("Q") and entry.get("A")):
            report(FAQ_FILE, entry.line, f"{title} 还没有英文（Q 和 A），暂不上线，补齐后会自动上线", blocking=False)
            continue
        if any("![" in entry[k] for keys in FAQ_KEYS.values() for k in keys):
            report(FAQ_FILE, entry.line, f"{title} 里有照片，问答只能写文字。照片请放进文章")
        item = {lang: tuple(entry[k] for k in keys) for lang, keys in FAQ_KEYS.items()}
        item["_line"], item["_allowed"] = entry.line, entry.get("数字已核对", "")
        groups[-1][1].append(item)
    return [(names, items) for names, items in groups if items]


def finish_faq():
    seen = {}
    for _, items in FAQ:
        for item in items:
            title = f"问答“{item['zh'][0][:18]}”"
            for lang in LANGS:
                item[lang] = tuple(try_fill(FAQ_FILE, item["_line"], text, lang) for text in item[lang])
                if seen.setdefault((lang, item[lang][0]), item["_line"]) != item["_line"]:
                    report(FAQ_FILE, item["_line"], f"{title} 与第 {seen[lang, item[lang][0]]} 行的问题重复")
            check_same_numbers(FAQ_FILE, item["_line"], title, " ".join(item["zh"]), " ".join(item["en"]), item["_allowed"])


def faq(lang):
    return [(names[lang], [item[lang] for item in items]) for names, items in FAQ]


def finish_machines():
    for model, machine in MACHINES.items():
        texts = {}
        for lang in LANGS:
            try:
                texts[lang] = " ".join(machine_text(model, field, lang) for field in ("产能", "说明"))
            except ContentError as problem:
                report(MACHINES_FILE, machine["_line"], str(problem))
        if len(texts) == 2:
            check_same_numbers(MACHINES_FILE, machine["_line"], model, texts["zh"], texts["en"], machine.get("数字已核对", ""))


def published_paths():
    """English paths that are already online, from the committed date list."""
    dates = ROOT / "scripts/page_dates.json"
    known = json.loads(dates.read_text(encoding="utf-8")) if dates.exists() else {}
    return {path for path in known if not path.startswith("/zh/")}


MACHINES, COMPANY, FAQ = {}, {}, []
MACHINES.update(load_machines())
COMPANY.update(load_company())
FAQ += load_faq()
finish_machines()
finish_faq()
