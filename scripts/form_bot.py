#!/usr/bin/env python3
"""Answers a filled form in its own GitHub issue. Run by .github/workflows/form.yml.

  form_bot.py answer   a form was submitted or someone replied: write a draft, revise it, publish it or close it
  form_bot.py report   after publishing: say how it went and close the form
  form_bot.py test     ask the AI service for one word, to see that the settings work

The issue is the only storage: the draft lives in the bot's comment, and “发布” puts exactly that text online.
Only people who can edit the repository are answered; anyone can open an issue in a public repository.
"""
import json
import os
import re
import subprocess
import sys
import time

import ai_service
import content
import form_draft
import forms
import photos

REPO = os.environ.get("GITHUB_REPOSITORY", "")
BOT = "github-actions[bot]"
MARK = "<!-- bkt-draft -->"
FENCE = "~~~~~~~~"
RUN = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{REPO}/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}"
PUBLISH = {"发布", "确认发布", "可以发布", "上线", "确认上线", "可以上线", "确认"}
CANCEL = {"取消", "不要了", "不用了", "作废"}
RETRY = {"重试", "重新生成", "再试一次"}
HOW = "**满意就回复“发布”**，几分钟后自动上线。{}不要了就回复“取消”。"
ADDED, NOTES = "**这些说法是 AI 自己补充的，你没有写过，请确认是否属实：**", "**请留意：**"
CHANGE_TEXT, CHANGE_FIGURE = "想改就直接回复，例如“第二句短一点”。", "数字不对就直接回复正确的，例如“15.12 kW”。"


def gh(path, method="GET", **fields):
    """One GitHub API call; lists are read to the last page."""
    command = ["gh", "api", path, "--method", method] + (["--input", "-"] if fields else []) + (["--paginate", "--slurp"] if method == "GET" and "per_page" in path else [])
    done = subprocess.run(command, input=json.dumps(fields) if fields else None, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        raise RuntimeError(f"GitHub {method} {path}: {done.stderr.strip()[:300]}")
    answer = json.loads(done.stdout or "null")
    return [item for page in answer for item in page] if "--slurp" in command else answer


class Form:
    """The issue a form was submitted as."""

    def __init__(self, number):
        self.path = f"repos/{REPO}/issues/{number}"
        self.issue = gh(self.path)
        self.pictures = []  # addresses of the photos; the texts say ［图片A］ instead
        self.kind, form = forms.parse(self.issue["body"])
        self.form = {key: photos.mark(text, self.pictures) for key, text in form.items()}
        self.trusted = {}

    def trusts(self, login):
        if login not in self.trusted:
            self.trusted[login] = gh(f"repos/{REPO}/collaborators/{login}/permission")["permission"] in ("admin", "write")
        return self.trusted[login]

    def read_comments(self):
        """Fill in the drafts so far and what trusted people wrote below the form."""
        comments = gh(f"{self.path}/comments?per_page=100")
        self.drafts = [c for c in comments if c["user"]["login"] == BOT and c["body"].startswith(MARK)]
        self.replies = [c for c in comments if c["user"]["type"] == "User" and self.trusts(c["user"]["login"]) and not command(c["body"])]
        for reply in self.replies:
            reply["body"] = photos.mark(reply["body"], self.pictures)

    def say(self, text):
        gh(f"{self.path}/comments", "POST", body=text)

    def close(self, reason):
        gh(self.path, "PATCH", state="closed", state_reason=reason)


def command(text):
    """The reply as one of the fixed commands, or an empty string."""
    word = re.sub(r"[\s“”\"'「」。．.！!，,、*]", "", text)
    return next((name for name, words in (("publish", PUBLISH), ("cancel", CANCEL), ("retry", RETRY)) if word in words), "")


def bullets(problems):
    return "\n".join(f"- {form_draft.quiet(p)}" for p in problems)


def draft_text(comment):
    match = re.search(rf"(?ms)^{FENCE}\w*\n(.*?)\n{FENCE}$", comment["body"].replace("\r\n", "\n"))
    return match[1] if match else ""


def remarks_in(comment):
    """The lists of things to check in a preview, so that “删掉补充的” can be understood."""
    lists = re.findall(rf"(?s)(?:{re.escape(ADDED)}|{re.escape(NOTES)})\n\n((?:- [^\n]*\n?)+)", comment["body"].replace("\r\n", "\n"))
    return "\n".join(part.strip() for part in lists)


def draft_comment(draft, by_ai):
    name = next(d[2] for d in forms.definitions() if d[0] == draft.kind)
    parts = [MARK, f"### 预览：{name}（还没上线）", form_draft.preview(draft), "---"]
    if draft.added:
        parts.append(f"{ADDED}\n\n{bullets(draft.added)}\n\n不属实或不想要，就回复“把补充的都删掉”，或者说明删哪一句。")
    if draft.notes:
        parts.append(f"{NOTES}\n\n{bullets(draft.notes)}")
    if draft.changed:
        parts.append(f"上线后会更新 {len(draft.changed)} 个页面（中英文合计）。")
    if draft.blocked:
        parts.append(f"⚠️ **这份还不能发布：**\n\n{bullets(draft.blocked)}\n\n如果内容属实，请回复确认并把它写出来，例如“45 天是对的”；不属实就回复“删掉这句”。")
    else:
        parts.append(HOW.format(CHANGE_TEXT if by_ai else CHANGE_FIGURE))
    raw = draft.text.replace(FENCE, "")
    parts.append(f"<details><summary>发布时使用的原文（请不要修改）</summary>\n\n{FENCE}text\n{raw}\n{FENCE}\n\n</details>")
    return "\n\n".join(parts)


# ---------------------------------------------------------------- one event

def answer():
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as file:
        event = json.load(file)
    comment = event.get("comment")
    form = Form(event["issue"]["number"])
    people = {form.issue["user"]["login"], event["sender"]["login"]}
    if not form.kind or not all(form.trusts(login) for login in people):
        print("Not a form from someone who can edit this repository; nothing to do.")
        return
    target = f"repos/{REPO}/issues/comments/{comment['id']}" if comment else form.path
    order = command(comment["body"]) if comment else ""
    if form.issue["state"] == "closed":
        if comment and not order:
            form.say("这张表单已经处理完了。还要改的话，请新填一张。")
        return
    gh(f"{target}/reactions", "POST", content="eyes")  # shows at once that the reply was seen
    try:
        form.read_comments()
        if order == "cancel":
            form.say("好的，已取消，网站没有变化。")
            form.close("not_planned")
        elif order == "publish":
            publish(form, comment)
        else:
            write(form, fresh=order == "retry")
    except ai_service.AIError as problem:
        form.say(f"⚠️ {problem}。\n\n处理好以后回复“重试”，不用重新填表。")
    except photos.PhotoError as problem:
        form.say(f"⚠️ {problem}。\n\n可以在回复里重新放照片，或者回复“重试”。")
    except form_draft.DraftError as problem:
        ask = "请回复怎么改，或回复“重试”让 AI 重写。" if form_draft.needs_ai(form.kind, form.form) else "请直接回复正确的内容，例如“15.12 kW”。"
        form.say(f"⚠️ 没有通过检查，网站保持原样：\n\n{bullets(problem.problems)}\n\n{ask}")
    except Exception:
        form.say(f"❌ 程序出错了，网站保持原样。请回复“重试”；还是不行，就把[这次运行的记录]({RUN})发给 Claude。")
        raise


def write(form, fresh=False):
    if content.errors:
        form.say("⚠️ 内容文件里有别的错误，要先改好才能继续：\n\n" + bullets(f"{where} 第 {line} 行：{message}" for where, line, message in content.errors[:10]) + "\n\n改好以后回复“重试”。")
        return
    last = form.drafts[-1] if form.drafts and not fresh else None
    said = "\n".join(c["body"] for c in form.replies)
    wishes = "\n".join(c["body"] for c in form.replies if not last or c["created_at"] > last["created_at"])
    if not form_draft.needs_ai(form.kind, form.form):  # a figure: the newest reply is the new value
        wishes = form.replies[-1]["body"] if form.replies else ""
    elif fresh:
        wishes = ""
    draft = form_draft.write(form.kind, form.form, draft_text(last) if last else "", said, wishes, remarks_in(last) if last else "", form.pictures)
    form.say(draft_comment(draft, form_draft.needs_ai(form.kind, form.form)))


def git(*arguments, check=True):
    return subprocess.run(["git", *arguments], cwd=content.ROOT, check=check, capture_output=True, text=True, encoding="utf-8")


def publish(form, comment):
    """Put the approved draft into content/ and push it; the workflow then runs the usual publishing job."""
    if not form.drafts:
        form.say("还没有可以发布的预览。请回复“重试”生成一份。")
        return
    if form.drafts[-1]["created_at"] > comment["created_at"]:
        form.say("你回复以后又出了一份新的预览。请看过最下面最新的那份，再回复一次“发布”。")
        return
    text = draft_text(form.drafts[-1])
    if not text:
        form.say("预览里的原文被改动过，读不出来了。请回复“重试”重新生成。")
        return
    if form_draft.needs_ai(form.kind, form.form):
        given = forms.as_text(form.kind, form.form) + "\n" + "\n".join(c["body"] for c in form.replies)
        if form.kind == "edit":
            given += "\n" + form_draft.form_edit.current(form.form)
        claims = form_draft.unsupported(text, given)
        if claims:
            form.say(f"⚠️ 这份还不能发布：\n\n{bullets(claims)}\n\n如果内容属实，请回复确认并把它写出来，例如“45 天是对的”；不属实就回复“删掉这句”。")
            return
    git("config", "user.name", BOT)
    git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    for _ in range(3):
        form_draft.inspect(form.kind, text, build=True)
        git("add", "--", *form_draft.apply(form.kind, text, content.ROOT))
        git("commit", "--quiet", "-m", f"Add content from form {form.issue['number']}")
        if git("push", "origin", "HEAD:main", check=False).returncode == 0:
            break
        git("fetch", "--quiet", "origin", "main")  # someone saved another edit meanwhile: start again from it
        git("reset", "--quiet", "--hard", "origin/main")
    else:
        raise RuntimeError("could not push after three tries")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        out.write(f"publish=yes\nlinks={' '.join(form_draft.links(form.kind, text))}\n")


def report():
    form = Form(os.environ["ISSUE"])
    result = os.environ["RESULT"]
    if result == "success":
        form.say("✅ 已上线：\n\n" + "\n".join(f"- {link}" for link in os.environ["LINKS"].split()) + "\n\n如果看到的还是旧内容，刷新一下页面。")
        form.close("completed")
    elif result == "cancelled":
        form.say("✅ 内容已保存，会和同时进行的另一次更新一起上线。")
        form.close("completed")
    else:
        form.say(f"⚠️ 内容已保存，但网站没有更新成功，线上还是原来的样子。请把[这次运行的记录]({RUN})发给 Claude。")


def test():
    try:
        name, _, model = ai_service.settings()
        reply = ai_service.chat([{"role": "user", "content": "请只回复两个字：正常"}])
        lines = ["## ✅ AI 已接通", "", f"服务：{name}，模型：{model}，回复：{reply[:20]}", "", f"照片工具：{photos.check()}"]
    except (ai_service.AIError, photos.PhotoError) as problem:
        lines = ["## ❌ AI 还没接通", "", f"{problem}。"]
    print("\n".join(lines))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write("\n".join(lines) + "\n")
    sys.exit(lines[0].startswith("## ❌"))


if __name__ == "__main__":
    {"answer": answer, "report": report, "test": test}[sys.argv[1]]()
