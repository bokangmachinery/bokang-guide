"""The form “修改现有内容”: which question or guide is meant, how the AI writes the change, and how it is shown.

The AI only writes what changes: the lines of a question it rewrites, or the lines of a guide to replace, insert or
delete. Everything else stays exactly as it was. A draft of a guide holds the whole new file and the version it was made from: if someone
edits the file before “发布”, the draft is refused instead of undoing that edit.
"""
import difflib
import hashlib
import re

import articles
import content
import forms
from forms import DraftError

OLD_QUESTION, VERSION = "原来的问题：", "原文版本："
HUNK = re.compile(r"(?m)^[ \t*]*【\s*(替换|插入|删除)\s*第?\s*(\d+)\s*(?:[-–—~～至到]\s*(\d+)\s*)?行?\s*】[ \t*]*$")
WHOLE = re.compile(r"\s*(请|麻烦)?(把|将)?(这条|整条|这篇|整篇|这个)?(问答|问题|文章)?(都|全部|整个)?(删除|删掉|去掉|撤下|下线|不要了)(这条|整条|这篇|整篇|这个)?(问答|问题|文章)?[吧了。.！!\s]*")

FAQ_FORMAT = """表单要求修改网站上现有的一条问答。现在的内容是：

{old}

只输出要改的行，每行以“问：”“答：”“Q:”或“A:”开头，写出这一行改好后的全部内容，中间不要换行。没有输出的行会原样保留。

- 只改“怎么改”要求的地方，同一行里的其他句子照抄，包括 [[ ]] 引用。不要顺手润色，不要换说法，原文不合上面的写法规则也不用管。
- 意思变了，中文和英文都要改。只换一个中文叫法、改中文错字这类修改，英文不用动；只改英文时，中文也不用动。
- 原文里已有的数字和事实可以保留。问答只能写文字，不能放照片。"""

GUIDE_FORMAT = """表单要求修改网站上现有的一篇文章。下面是它现在的内容，每行前面的“数字｜”是行号，不是正文：

{old}

只输出要改的地方，没有要求改的一律不动。写法：

【替换 12】
（第 12 行的新内容，可以是几行）

【替换 12-14】
（代替第 12 到 14 行的新内容）

【插入 20】
（加在第 20 行后面的内容）

【删除 30-31】

- 行号一律用上面给出的行号，不要自己重新编号。新内容里不要写行号。
- 中文和英文两部分都要改，意思和数字保持一致。改动影响到搜索描述、导语、直接结论、AI 说明或 AI 要点时，也要一起改。
- 表格要改哪一行就替换哪一行，格数不变。原文里已有的数字和事实可以保留，[[ ]] 引用照抄。
- 不要改“顺序”“阅读分钟”“页脚顺序”这几行。"""


def target(form):
    """(“faq”, question entry) or (“article”, article) for the chosen line of the drop-down list."""
    chosen = " ".join(form["target"].split())
    for kind, label, entry in forms.editable():
        if " ".join(label.split()) == chosen:
            return kind, entry
    raise DraftError([f"找不到“{chosen}”，它可能刚被改过。请重新填一张表单"])


def refuse_deletion(form):
    if WHOLE.fullmatch(form["change"]):
        if target(form)[0] == "faq":
            raise DraftError([f"表单不能删除整条问答。请打开 content/{content.FAQ_FILE}，删掉这一条的几行再保存"])
        raise DraftError(["已经上线的文章不能删除，否则搜索引擎会丢掉这个页面。可以说明要把哪些内容改成什么"])


# ---------------------------------------------------------------- the text as it is now

def question_block(lines, question):
    """(start, end) of the entry whose “问：” line says exactly this."""
    opens = [i for i, line in enumerate(lines) if re.match(r"\s*(问|分类)\s*[：:]", line)]
    for i, following in zip(opens, [*opens[1:], len(lines)]):
        field = content.FIELD.match(lines[i])
        if field[1] == "问" and field[2] == question:
            while not lines[following - 1].strip() or lines[following - 1].lstrip().startswith("#"):
                following -= 1
            return i, following
    raise DraftError([f"《{content.FAQ_FILE}》里找不到“{question}”，它可能刚被改过。请重新填一张表单"])


def current(form):
    """What is on the site now, with its [[...]] references."""
    kind, entry = target(form)
    if kind == "article":
        return (content.FOLDER / entry["file"]).read_text(encoding="utf-8-sig").strip()
    lines = (content.FOLDER / content.FAQ_FILE).read_text(encoding="utf-8-sig").splitlines()
    start, end = question_block(lines, content.FIELD.match(lines[entry["_line"] - 1])[2])
    return "\n".join(line.strip() for line in lines[start:end])


def numbered(text):
    return "\n".join(f"{i}｜{line}" for i, line in enumerate(text.splitlines(), 1))


def version(text):
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()[:12]


# ---------------------------------------------------------------- from the AI's answer to a draft

def change_lines(old, answer):
    """The old text with the 【替换】, 【插入】 and 【删除】 parts of the answer carried out."""
    lines, problems, taken, steps = old.splitlines(), [], set(), []
    parts = HUNK.split(re.sub(r"(?m)^\s*(```|~~~).*$", "", answer))
    if len(parts) == 1:
        raise DraftError(["没有看到修改。每处修改前面要有单独一行，例如【替换 12】"])
    for order, first, last, text in zip(parts[1::4], parts[2::4], parts[3::4], parts[4::4]):
        first, last = int(first), int(last or first)
        name = f"【{order} {first}{f'-{last}' if last > first else ''}】"
        new = re.sub(r"(?m)^\d+｜", "", text.strip("\n").rstrip()).splitlines()
        if not 1 <= first <= last <= len(lines):
            problems.append(f"{name}的行号不对，原文一共 {len(lines)} 行")
        elif order == "删除" and any(new):
            problems.append(f"{name}下面不能有内容。要换成新内容，请用【替换】")
        elif order != "删除" and not any(new):
            problems.append(f"{name}下面缺少新内容")
        elif order != "插入" and taken & set(range(first, last + 1)):
            problems.append(f"{name}和另一处修改改了同一行，请合并")
        elif order == "插入":
            steps.append((last, 0, last, new))
        else:
            taken |= set(range(first, last + 1))
            steps.append((last, 1, first - 1, new))
    if problems:
        raise DraftError(problems)
    for end, _, start, new in sorted(steps, key=lambda step: (-step[0], step[1])):  # from the end, so that line numbers stay valid
        lines[start:end] = new
    return "\n".join(lines)


def compose(form, answer, base, read_fields):
    kind, entry = target(form)
    if kind == "article":
        return f"文件名：{entry['slug']}\n{VERSION}{version(current(form))}\n\n{change_lines(base, answer)}"
    names = ("问", "答", "Q", "A")
    old, new = read_fields(base, names), {name: text for name, text in read_fields(answer, names).items() if text}
    fields = {**old, **new}
    if all(fields[name] == old[name] for name in names):
        raise DraftError(["没有看到修改。要改的行要以“问：”“答：”“Q:”或“A:”开头，写出改好后的内容"])
    question = content.FIELD.match(current(form).splitlines()[0])[2]
    return "\n".join([OLD_QUESTION + question, f"问：{fields['问']}", f"答：{fields['答']}", f"Q: {fields['Q']}", f"A: {fields['A']}"])


def guide_text(draft):
    """The whole new file inside a draft of a guide, or an empty string."""
    match = re.match(rf"文件名：\S+\n{VERSION}\S+\n\n", draft or "")
    return draft[match.end():] if match else ""


def apply(draft, folder):
    """Write an approved change into the content folder; returns the changed file."""
    if draft.startswith(OLD_QUESTION):
        path = folder / content.FAQ_FILE
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        first, *new = draft.splitlines()
        start, end = question_block(lines, first[len(OLD_QUESTION):])
        keep = [line for line in lines[start:end] if re.match(r"\s*(数字已核对\s*[：:]|#)", line)]
        lines[start:end] = new + keep
        path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        return path
    slug, made_from = re.match(rf"文件名：(\S+)\n{VERSION}(\S+)", draft).groups()
    path = folder / articles.FOLDER / f"{slug}.md"
    if not path.exists() or version(path.read_text(encoding="utf-8-sig")) != made_from:
        raise DraftError(["这篇文章在预览之后又被改过。请回复“重试”，按最新的内容重新生成预览"])
    path.write_text(guide_text(draft).strip() + "\n", encoding="utf-8")
    return path


# ---------------------------------------------------------------- what changed, for people

def shown(line, lang):
    """One line of a content file as readable Markdown inside a quote."""
    line = content.fill(line, lang).strip()
    if line.startswith("|"):
        line = line.strip("|").replace("|", "｜").strip()
    line = re.sub(r"\s*\{[a-z][^}]*\}$", "", re.sub(r"^#+ (.*)$", r"<strong>\1</strong>", line))
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", line)  # ** next to Chinese punctuation stays visible on GitHub


def before_and_after(draft):
    """The text on the site and the text of a draft, for `differences`."""
    if draft.startswith(OLD_QUESTION):
        first, _, new = draft.partition("\n")
        lines = (content.FOLDER / content.FAQ_FILE).read_text(encoding="utf-8-sig").splitlines()
        start, end = question_block(lines, first[len(OLD_QUESTION):])
        return "\n".join(line for line in lines[start:end] if re.match(r"\s*(问|答|Q|A)\s*[：:]", line)), new
    slug = re.match(r"文件名：(\S+)", draft)[1]
    return (content.FOLDER / articles.FOLDER / f"{slug}.md").read_text(encoding="utf-8-sig"), guide_text(draft)


def differences(old, new):
    """Markdown list of all changed places; both texts are whole content files or question entries."""
    old, new = ([line for line in text.splitlines() if line.strip()] for text in (old, new))
    quote = lambda lines, lang: "\n".join(f"> {shown(line, lang)}\n>" for line in lines)[:-2]
    out = []
    steps = difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes()
    if len(old) == len(new) and re.match(r"\s*问\s*[：:]", new[0]):  # a question: compare 问 with 问, Q with Q
        steps = [("replace" if a != b else "equal", i, i + 1, i, i + 1) for i, (a, b) in enumerate(zip(old, new))]
    for step, a, b, c, d in steps:
        if step == "equal":
            continue
        before = new[:c]
        lang = "en" if any(line.strip() == "【英文】" for line in before) or re.match(r"\s*[QA]:", (new[c:d] or old[a:b])[0]) else "zh"
        section = len(before) - next((i for i, line in enumerate(reversed(before)) if re.fullmatch(r"【(中文|英文)】", line.strip())), len(before))
        heading = next((line for line in reversed(before[section:]) if line.startswith("## ")), "")
        where = content.LANG_NAME[lang] + (f" · {re.sub(r'^## |<.*?>', '', shown(heading[3:], lang))}" if heading else "")
        words = ("原来：", "改成：") if step == "replace" else ("删掉：", "新增：")
        parts = [f"**{where}**"] + [f"{word}\n\n{quote(lines, lang)}" for word, lines in zip(words, (old[a:b], new[c:d])) if lines]
        out.append("\n\n".join(parts))
    return "\n\n".join(out)
