#!/usr/bin/env python3
"""Runs the whole form workflow against a simulated GitHub and a simulated AI service. Nothing leaves this computer.

  python3 scripts/test_forms.py                 every scenario, about half a minute
  python3 scripts/test_forms.py faq_publish     only the named ones

Each scenario gets its own throwaway repository made from the files as they are now. Needs git, nothing else.
Run it after changing any form_*.py, forms.py, photos.py, ai_service.py, form.yml or plugin_prompt.md.
"""
import json
import os
import struct
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import content  # noqa: E402
import form_bot  # noqa: E402
import form_draft  # noqa: E402
import form_edit  # noqa: E402
import forms  # noqa: E402
import photos  # noqa: E402

KEY = "not-a-real-key-1234567890"
READY, BLOCKED = "**满意就回复“发布”**", "还不能发布"
TEXT_FIELD = "说明" + forms.BY_AI
BASE = Path(tempfile.mkdtemp(prefix="bkt-forms-"))

FAKE_GH = '''#!/usr/bin/env python3
import json, os, sys
state = json.load(open(os.environ["FAKE_GH"]))
args = sys.argv[2:]
path, method = args[0], args[args.index("--method") + 1]
data = json.loads(sys.stdin.read()) if "--input" in args else {}
answer = {}
if "/collaborators/" in path:
    answer = {"permission": {"owner": "admin", "editor": "write"}.get(path.split("/")[-2], "read")}
elif path.endswith("/reactions"):
    state["reactions"] += 1
elif "/comments" in path and method == "GET":
    answer = [state["comments"]]
elif path.endswith("/comments"):
    if len(data["body"]) > 65536:
        sys.exit("comment is too long")
    state["clock"] += 1
    state["comments"].append({"id": state["clock"], "user": {"login": "github-actions[bot]", "type": "Bot"},
                              "body": data["body"], "created_at": "2026-01-01T10:%02d:%02dZ" % divmod(state["clock"], 60)})
elif method == "PATCH":
    state["issue"].update(data)
else:
    answer = state["issue"]
json.dump(state, open(os.environ["FAKE_GH"], "w"))
print(json.dumps(answer))
'''

FAKE_MAGICK = '''#!/usr/bin/env python3
import sys
picture = b"RIFF" + (22).to_bytes(4, "little") + b"WEBPVP8X" + (10).to_bytes(4, "little") + bytes(4) + (1199).to_bytes(3, "little") + (899).to_bytes(3, "little")
open(sys.argv[-1].split(":", 1)[1], "wb").write(picture)
'''
PHOTO, SECOND_PHOTO, VIDEO = (f"https://github.com/user-attachments/assets/{start}-6113-4992-aef5-5022b3a13d82" for start in ("aaaaaaa1", "bbbbbbb2", "eeeeeee5"))

RUN_BOT = """
import sys
sys.path.insert(0, "scripts")
import ai_service, form_bot, photos
ai_service.WAITS = (0, 0)
photos.download = lambda address: b"ftypmp42" if "eeeeeee5" in address else b"\\xff\\xd8\\xff photo"
form_bot.answer()
"""


def sh(*command, cwd=None, env=None, check=True):
    done = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8")
    if check and done.returncode:
        raise RuntimeError(f"{command}: {(done.stdout + done.stderr)[-1500:]}")
    return done


def commit(folder, message):
    sh("git", "add", "-A", cwd=folder)
    sh("git", "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", message, cwd=folder)


def make_seed():
    """A repository with the files as they are now."""
    seed = BASE / "seed"
    shutil.copytree(content.ROOT, seed, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    sh("git", "init", "-q", "-b", "main", cwd=seed)
    commit(seed, "seed")
    tools = BASE / "bin"
    tools.mkdir()
    for name, text in (("gh", FAKE_GH), ("magick", FAKE_MAGICK)):
        (tools / name).write_text(text, encoding="utf-8")
        (tools / name).chmod(0o755)


class Case:
    """One issue with its own repository, GitHub state and AI service.

    `answers` are the drafts the AI gives, in order. A tuple is an HTTP error; “<<drop>>”, “<<length>>” and “<<json>>”
    in front of an answer simulate a lost connection, the length limit and an answer that is not streamed.
    """
    count = 0

    def __init__(self, answers=(), key=KEY, settings=None):
        Case.count += 1
        self.folder = BASE / f"case{Case.count}"
        self.folder.mkdir()
        self.answers, self.key, self.audit = list(answers), key, "无"
        self.asked, self.audits = [], []  # requests for drafts and for the check of added claims
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self.handler())
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.origin = self.folder / "origin.git"
        sh("git", "clone", "-q", "--bare", str(BASE / "seed"), str(self.origin))
        address = f"服务：测试\n模型：m1\n地址：http://127.0.0.1:{self.server.server_port}\n"
        self.edit("AI设置.txt", lambda text: address if settings is None else settings)

    def handler(case):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def head(self, status, kind):
                self.send_response(status)
                self.send_header("Content-Type", kind)
                self.end_headers()

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                assert self.path == "/chat/completions" and self.headers["Authorization"] == f"Bearer {KEY}"
                if body["messages"][0]["content"] == form_draft.AUDIT:
                    case.audits.append(body)
                    answer = case.audit
                else:
                    case.asked.append(body)
                    answer = case.answers.pop(0) if case.answers else (500, "no more answers")
                if isinstance(answer, tuple):
                    self.head(answer[0], "application/json")
                    self.wfile.write(json.dumps({"error": {"message": answer[1]}}).encode())
                    return
                special = re.match(r"<<(\w+)>>", answer)
                answer, mode = (answer[special.end():], special[1]) if special else (answer, "")
                if mode == "json":
                    self.head(200, "application/json")
                    self.wfile.write(json.dumps({"choices": [{"message": {"content": answer}, "finish_reason": "stop"}]}).encode())
                    return
                self.head(200, "text/event-stream")
                event = lambda delta, reason=None: self.wfile.write(
                    f"data: {json.dumps({'choices': [{'delta': delta, 'finish_reason': reason}]})}\n\n".encode())
                self.wfile.write(b": keep-alive\n\n")
                event({"reasoning_content": "thinking"})
                for i in range(0, len(answer), 40):
                    event({"content": answer[i:i + 40]})
                if mode != "drop":
                    event({}, "length" if mode == "length" else "stop")
                    self.wfile.write(b"data: [DONE]\n\n")
        return Handler

    # -- the repository

    def checkout(self):
        folder = Path(tempfile.mkdtemp(dir=self.folder))
        sh("git", "clone", "-q", str(self.origin), str(folder))
        return folder

    def edit(self, name, change):
        """Someone changes a content file on github.com."""
        folder = self.checkout()
        path = folder / "content" / name
        path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8")
        commit(folder, "edit")
        sh("git", "push", "-q", "origin", "HEAD:main", cwd=folder)

    def file(self, name):
        return sh("git", "show", f"main:content/{name}", cwd=self.origin).stdout

    def site(self):
        """What the publishing job does afterwards: a full build in a fresh checkout."""
        folder = self.checkout()
        sh(sys.executable, "scripts/publish.py", cwd=folder)
        return folder

    # -- the issue

    state = property(lambda self: json.loads((self.folder / "gh.json").read_text()))
    comments = property(lambda self: self.state["comments"])
    last = property(lambda self: self.comments[-1]["body"] if self.comments else "")

    def save(self, state):
        (self.folder / "gh.json").write_text(json.dumps(state))

    def submit(self, kind, user="owner", **values):
        fields = next(d[6] for d in forms.definitions() if d[0] == kind)
        return self.issue("\n\n".join(f"### {label}\n\n{values.get(key) or '_No response_'}" for _, key, label, *_ in fields), user)

    def issue(self, body, user="owner"):
        issue = {"number": 7, "state": "open", "body": body.replace("\n", "\r\n"), "user": {"login": user, "type": "User"}}
        self.save({"clock": 0, "reactions": 0, "comments": [], "issue": issue})
        return self.run({"issue": {"number": 7}, "sender": {"login": user}})

    def comment(self, text, user="owner"):
        state = self.state
        state["clock"] += 1
        state["comments"].append({"id": state["clock"], "user": {"login": user, "type": "User"}, "body": text,
                                  "created_at": "2026-01-01T10:%02d:%02dZ" % divmod(state["clock"], 60)})
        self.save(state)
        return state["comments"][-1]

    def reply(self, text="", user="owner", comment=None, before=None):
        event = {"issue": {"number": 7}, "comment": comment or self.comment(text, user), "sender": {"login": user}}
        return self.run(event, before)

    def run(self, event, before=None):
        """The `answer` job of form.yml. `before` runs after the checkout, to simulate an edit at the same time."""
        folder = self.checkout()
        if before:
            before()
        (self.folder / "event.json").write_text(json.dumps(event))
        output = self.folder / "output"
        output.write_text("")
        env = {**os.environ, "PATH": f"{BASE / 'bin'}{os.pathsep}{os.environ['PATH']}", "FAKE_GH": str(self.folder / "gh.json"),
               "GITHUB_EVENT_PATH": str(self.folder / "event.json"), "GITHUB_OUTPUT": str(output), "GITHUB_REPOSITORY": "o/r",
               "AI_API_KEY": self.key, "PYTHONDONTWRITEBYTECODE": "1"}
        done = sh(sys.executable, "-c", RUN_BOT, cwd=folder, env=env)
        self.output = output.read_text()
        for text in (done.stdout, done.stderr, self.output, json.dumps(self.state)):
            assert KEY not in text, "the AI key was printed"
        return self


def has(text, *parts):
    for part in parts:
        assert part in text, f"missing {part!r} in:\n{text[:2500]}"


def lacks(text, *parts):
    for part in parts:
        assert part not in text, f"unexpected {part!r} in:\n{text[:2500]}"


# ---------------------------------------------------------------- sample forms and answers

FAQ = {"question": "设备多久可以交货？", "answer": "定金到账后 45 天。定制机型要另外确认。", "group": forms.ANY_GROUP}
FAQ_ANSWER = """分类：质保、出口与联系
问：BKT 设备的交货期是多久？
答：标准机型在定金到账后 45 天交货。定制机型的交期需要另外确认。
Q: What is the lead time for BKT machines?
A: Standard machines ship 45 days after the deposit is received. Lead times for custom machines are confirmed separately."""
MACHINE = {"model": "SXJ500", "category": "上糠", "name": "隧道式上糠/裹粉机", "belt": "500mm", "power": "3.2 kW", "size": "2900x1060x2280",
           "output": "3-15 m/min", "vfd": "是", "points": "适配细粉与粗糠，内置余糠回收。", "extra": "净重：800kg"}
MACHINE_ANSWER = """英文名称：Tunnel Crumb Breading Machine
中文说明：适配细粉与粗糠；内置余糠回收；净重 [[净重]]
英文说明：Fine or coarse crumbs; integrated recycling; [[净重]]"""
ARTICLE = {"topic": "连续油炸机怎样清洗", "points": "1. 停机后先排油，油温降到 60 度以下\n2. 用碱水循环 30 分钟\n3. 常见错误：没有拆网带就冲洗", "related": "油炸机, 参数总表"}
ARTICLE_ANSWER = """文件名：how-to-clean-a-test-fryer

【中文】
标题：如何清洗*连续油炸机*
搜索描述：连续油炸机清洗分三步：降温排油、碱水循环、拆网带冲洗，并说明最常见的错误做法。
导语：油炸机清洗不彻底会缩短用油寿命。
直接结论：**先降温排油，再用碱水循环，最后拆网带冲洗。**油温降到 60 度以下才能排油，碱水循环 30 分钟。

正文：

## 停机与排油

油温降到 60 度以下再排油。参数见[设备参数总表](/equipment/)，不要误提醒 @someone 。

## 清洗步骤

1. 排空热油。
2. 用碱水循环 30 分钟。

| 步骤 | 时间 |
| --- | --- |
| 碱水循环 | 30 分钟 |

问：可以不拆网带直接冲洗吗？
答：不建议。

【英文】
标题：How to clean a *continuous fryer*
搜索描述：Clean a continuous industrial fryer in three stages: cool and drain the oil, circulate caustic solution, then remove and rinse the belt.
导语：Residue left in a fryer shortens oil life.
直接结论：**Cool and drain the oil, circulate caustic solution, then rinse the belt.** Drain below 60 degrees and circulate for 30 minutes.

正文：

## Shut down and drain

Wait until the oil is below 60 degrees. See the [specification matrix](/equipment/).

## Cleaning steps

1. Drain the oil.
2. Circulate caustic solution for 30 minutes.

| Step | Time |
| --- | --- |
| Caustic circulation | 30 minutes |

Q: Can the belt stay in place during rinsing?
A: Not recommended.

提醒：请确认碱水浓度是否需要写明。"""


# ---------------------------------------------------------------- scenarios

def faq_publish():
    case = Case([f"```\n{FAQ_ANSWER}\n```\n提醒：请确认是否包含周末。", FAQ_ANSWER.replace("标准机型在", "")]).submit("faq", **FAQ)
    has(case.last, form_bot.MARK, "放在“质保、出口与联系”", "45 days", "AI 提醒：请确认", READY)
    has(case.asked[0]["messages"][0]["content"], "《机型参数》", "《常见问题》")
    case.reply("去掉“标准机型”")
    has(case.asked[1]["messages"][-1]["content"], "去掉“标准机型”")
    assert not case.output and "交货期" not in case.file(content.FAQ_FILE), "published without being asked to"
    case.reply("发布。")
    has(case.output, "publish=yes", "https://guide.bokangmachine.com/zh/faq/")
    has(case.file(content.FAQ_FILE), "问：BKT 设备的交货期是多久？\n答：定金到账后 45 天交货。")
    site = case.site()
    has((site / "zh/faq/index.html").read_text(encoding="utf-8"), "定金到账后 45 天交货")
    has((site / "faq/index.html").read_text(encoding="utf-8"), "45 days after the deposit")


def invented_facts_are_sent_back():
    bad = FAQ_ANSWER.replace("另外确认。", "另外确认，质保两年，出口 80 个国家，通过 FDA 和 IP65 认证。").replace("separately.", "separately, with a two-year warranty.")
    case = Case([bad, FAQ_ANSWER]).submit("faq", **FAQ)
    has(case.asked[1]["messages"][-1]["content"], "FDA", "IP65", "两年", "80", "two-year")
    lacks(case.last, "FDA", "两年")
    has(case.last, READY)


def invented_facts_block_publishing():
    bad = FAQ_ANSWER.replace("另外确认。", "另外确认，一般 90 天。").replace("separately.", "separately, usually 90 days.")
    case = Case([bad] * 4).submit("faq", **FAQ)
    has(case.last, BLOCKED, "90")
    case.reply("发布")
    has(case.last, BLOCKED)
    assert not case.output
    case.reply("90 天是对的")
    lacks(case.last, BLOCKED)
    case.reply("发布")
    has(case.output, "publish=yes")


def added_claims_are_listed():
    case = Case([FAQ_ANSWER] * 2)
    case.audit = "- “标准机型”：素材没有区分"
    case.submit("faq", **FAQ)
    has(case.last, form_bot.ADDED, "素材没有区分", READY)
    case.audit = "无"
    case.reply("把补充的都删掉")
    has(case.asked[1]["messages"][-1]["content"], "把补充的都删掉", "素材没有区分")
    lacks(case.last, form_bot.ADDED)
    case = Case([FAQ_ANSWER])
    case.audit = (402, "no credit")
    has(case.submit("faq", **FAQ).last, "没能自动核对", READY)


def languages_must_agree():
    case = Case([FAQ_ANSWER.replace("ship 45 days", "ship six weeks"), FAQ_ANSWER]).submit("faq", **FAQ)
    has(case.asked[1]["messages"][-1]["content"], "中英文数字不一致")
    has(case.last, READY)


def repeated_question():
    known = content.FAQ[0][1][0]["zh"][0]
    case = Case([re.sub("问：.*", f"问：{known}", FAQ_ANSWER)] * 3).submit("faq", **FAQ)
    has(case.last, "没有通过检查", "重复")


def figure_publish():
    now = content.MACHINES["CXJ600"]["功率"]
    case = Case().submit("spec", model="CXJ600", field="功率", value="十六千瓦")
    has(case.last, "没有通过检查", "写法不对")
    case.reply("16.5kw")
    has(case.last, f"| 功率 | {now} | **16.5 kW** |", READY)
    case.reply("发布")
    has(case.file(content.MACHINES_FILE), "功率：16.5 kW")
    has((case.site() / "equipment/index.html").read_text(encoding="utf-8"), "16.5 kW")
    assert not case.asked, "a figure needs no AI"


def figure_problems():
    now = content.MACHINES["CXJ600"]["功率"]
    has(Case().submit("spec", model="CXJ600", field="功率", value="1512 kW").last, "差得比较多", READY)
    has(Case().submit("spec", model="CXJ600", field="功率", value=now).last, "和网站上现在的内容一样")
    has(Case().submit("spec", model="CXJ600", field="克重误差上限", value="2%").last, "几款机型相同", content.FAQ_FILE)
    has(Case().submit("spec", model="CXJ100", field="产能", value="100 kg/h").last, "没有“产能”", "每分钟片数")


def machine_text():
    answer = "中文说明：四螺杆送料；厚度 [[厚度]]；带自动润滑\n英文说明：4-screw feeding; [[厚度]] thick; automatic lubrication"
    case = Case([answer]).submit("spec", model="CXJ600", field=TEXT_FIELD, value="四螺杆送料；厚度 6-40 mm；带自动润滑")
    has(case.last, "厚度 6–40 mm；带自动润滑", READY)
    case.reply("发布")
    has(case.file(content.MACHINES_FILE), "中文说明：四螺杆送料；厚度 [[厚度]]；带自动润滑")


def machine_publish():
    case = Case([MACHINE_ANSWER]).submit("machine", **MACHINE)
    has(case.last, "2900 × 1060 × 2280 mm", "3–15 m/min", "净重 800 kg", READY)
    case.reply("发布")
    text = case.file(content.MACHINES_FILE)
    assert text.index("型号：SXJ600-I") < text.index("型号：SXJ500") < text.index("型号：BKL"), "not placed with its category"
    site = case.site()
    has((site / "zh/equipment/index.html").read_text(encoding="utf-8"), "SXJ500")
    has((site / ".github/ISSUE_TEMPLATE/2-spec.yml").read_text(encoding="utf-8"), '"SXJ500"')


def machine_problems():
    has(Case([MACHINE_ANSWER] * 3).submit("machine", **{**MACHINE, "model": "SXJ400"}).last, "已经有了")
    has(Case([MACHINE_ANSWER] * 3).submit("machine", **{**MACHINE, "model": "ABC100"}).last, "不属于")


def article_publish():
    renamed = ARTICLE_ANSWER.replace("不建议。", "不可以。").replace("how-to-clean-a-test-fryer", "other-name")
    case = Case([ARTICLE_ANSWER.replace("搜索描述：Clean", "搜索描述：" + "Long " * 20 + "Clean"), ARTICLE_ANSWER, renamed]).submit("article", **ARTICLE)
    has(case.asked[1]["messages"][-1]["content"], "搜索描述有")
    has(case.last, "/zh/guides/how-to-clean-a-test-fryer/", "## 如何清洗连续油炸机", "AI 提醒", READY, "(https://guide.bokangmachine.com/zh/equipment/)")
    lacks(case.last.split("<details>")[0], "@someone", "没有写进去")
    case.reply("回答改成“不可以”")
    lacks(case.last, "other-name")
    case.reply("可以上线")
    text = case.file("文章/how-to-clean-a-test-fryer.md")
    has(text, "相关页面：油炸机、参数总表", "不可以。")
    lacks(text, "提醒：", "文件名：")
    has((case.site() / "sitemap.xml").read_text(encoding="utf-8"), "/zh/guides/how-to-clean-a-test-fryer/")


def article_problems():
    taken = next((content.FOLDER / "文章").glob("[a-z]*.md")).stem
    case = Case([ARTICLE_ANSWER.replace("how-to-clean-a-test-fryer", taken), ARTICLE_ANSWER.split("【英文】")[0], ARTICLE_ANSWER.replace("1. 排空", "<b>x</b>\n1. 排空")])
    case.submit("article", **ARTICLE)
    has(case.asked[1]["messages"][-1]["content"], "已经有一篇")
    has(case.asked[2]["messages"][-1]["content"], "【英文】")
    has(case.last, "没有通过检查", "尖括号")


def edited_question():
    entry = next(item for _, items in content.FAQ for item in items if item["_allowed"])  # has a “数字已核对” line to keep
    label = next(label for _, label, item in forms.editable() if item is entry)
    old = form_edit.current({"target": label, "change": ""}).splitlines()
    answer = "\n".join([old[0], old[1] + "节假日顺延 3 天。", old[2], old[3] + " Add 3 days for holidays."])
    case = Case([answer.replace(" Add 3 days for holidays.", ""), answer, answer.replace("顺延 3 天", "另加 3 天")]).submit("edit", target=label, change="最后加一句：节假日顺延 3 天")
    has(case.asked[0]["messages"][-1]["content"], old[1], old[3], "节假日顺延 3 天")
    has(case.asked[1]["messages"][-1]["content"], "中英文数字不一致")
    has(case.last, READY, "**中文**", "**英文**", "原来：", "改成：", "节假日顺延 3 天")
    before = case.file(content.FAQ_FILE).splitlines()
    case.reply("“顺延”改成“另加”")
    case.reply("发布")
    after = case.file(content.FAQ_FILE).splitlines()
    assert len(after) == len(before) and sum(a != b for a, b in zip(before, after)) == 2, "other lines changed as well"
    has("\n".join(after), "节假日另加 3 天。", f"数字已核对：{entry['_allowed']}")
    has(case.output, "/zh/faq/")
    has((case.site() / "faq/index.html").read_text(encoding="utf-8"), "Add 3 days for holidays.")


def one_line_of_a_question():
    """As in the first real use: a word in the Chinese question, and a picture that a question cannot hold."""
    entry = next(item for _, items in content.FAQ for item in items if "[[" in "".join(item["zh"]) or len(item["zh"][1]) > 40)
    label = next(label for _, label, item in forms.editable() if item is entry)
    picture = f'<img width="3128" height="1822" alt="CXJ300模具尺寸" src="{PHOTO}" />'
    old = form_edit.current({"target": label, "change": ""}).splitlines()
    case = Case(["问：换了一个叫法？ ![照片](图片A)", "问：换了一个叫法？\n提醒：请确认叫法。", old[3] + " Only this line."]).submit("edit", target=label, change=f"中文换一个叫法。\n{picture}")
    asked = case.asked[0]["messages"][-1]["content"]
    lacks(asked, "图片A", PHOTO, "CXJ300")
    has(case.asked[1]["messages"][-1]["content"], "问答只能写文字", "所有要改的行")
    has(case.last, READY, "**中文**", "> 问：换了一个叫法？", "目前只有文章能放照片", "请确认叫法")
    lacks(case.last, "**英文**", "![", PHOTO, "> 答：")
    has(case.audits[-1]["messages"][-1]["content"], "改成：\n\n> 问：换了一个叫法？", "原来就有的中英文差别")
    case.reply("英文回答也短一点")
    has(case.last, "换了一个叫法", "**英文**", "Only this line.")
    case.reply("发布")
    new = case.file(content.FAQ_FILE).splitlines()
    assert ["问：换了一个叫法？", old[1], old[2], old[3] + " Only this line."] == new[new.index("问：换了一个叫法？"):][:4]
    case = Case([old[0], "没有什么要改的。", "\n".join(old)]).submit("edit", target=label, change="改一下")
    has(case.last, "没有看到修改")
    assert photos.mark(picture, []) == "［图片A：CXJ300模具尺寸］" and photos.mark(f"![IMG_2041]({PHOTO})![产量3000公斤]({SECOND_PHOTO})", []) == "［图片A］［图片B］"
    case = Case()
    case.edit(content.FAQ_FILE, lambda text: text.replace(old[1], f"{old[1]} ![x](/assets/photos/x.webp)"))
    has(sh(sys.executable, "scripts/publish.py", "--check", cwd=case.checkout(), check=False).stdout, "问答只能写文字")


def guide_lines(name="coating-pickup-rate-control"):
    """(label in the list, file name, numbers of a paragraph in both languages, the text)"""
    article = next(a for a in form_edit.articles.ARTICLES if a["slug"] == name)
    label = next(label for _, label, entry in forms.editable() if entry is article)
    lines = (content.FOLDER / article["file"]).read_text(encoding="utf-8").strip().splitlines()
    english = lines.index("【英文】")
    zh, en = (next(i for i in range(start, len(lines)) if lines[i].startswith("## ")) + 1 for start in (0, english))
    return label, article["file"], zh, en, lines


def edited_guide():
    label, file, zh, en, lines = guide_lines()
    change = lambda more="": (f"【替换 {zh}】\n## 换了标题{more}\n\n【插入 {zh}】\n新加一段，等 25 分钟。\n![换料现场](图片A)\n"
                              f"【替换 {en}】\n## New heading\n【插入 {en}】\nA new paragraph, wait 25 minutes.\n![Changing crumbs](图片A)")
    case = Case([change(), f"【替换 {zh + 1}】\n新加一段，等 26 分钟。\n【替换 {en + 3}】\nA new paragraph, wait 26 minutes."])
    case.submit("edit", target=label, change=f"改第一个小标题，加一段等 25 分钟。换料现场的照片：\n<img width=\"10\" alt=\"IMG\" src=\"{PHOTO}\" />")
    asked = case.asked[0]["messages"][-1]["content"]
    has(asked, f"{zh}｜{lines[zh - 1]}", "换料现场的照片：\n［图片A］", "![照片说明](图片A)")
    lacks(asked, PHOTO)
    has(case.last, READY, "只改下面这些地方", "换了标题", "New heading", f'<img src="{PHOTO}" alt="换料现场" width="320">', "图片说明：Changing crumbs")
    lacks(case.last.split("<details>")[0], "![")
    lacks(case.last.split("<details>")[0], lines[-1][:60])
    case.reply("改成 26 分钟")
    has(case.asked[1]["messages"][-1]["content"], f"{zh + 1}｜新加一段，等 25 分钟。", "改成 26 分钟", "![换料现场](图片A)")
    has(case.last, "26 分钟", "换了标题")
    case.reply("发布")
    expected = list(lines)
    name = f"/assets/photos/coating-pickup-rate-control-{PHOTO.rsplit('/', 1)[1][:8]}.webp"
    expected[en - 1:en] = ["## New heading", "A new paragraph, wait 26 minutes.", f"![Changing crumbs]({name})"]
    expected[zh - 1:zh] = ["## 换了标题", "新加一段，等 26 分钟。", f"![换料现场]({name})"]
    assert case.file(file).splitlines() == expected, "not exactly the approved change"
    site = case.site()
    page = (site / "zh/guides/coating-pickup-rate-control/index.html").read_text(encoding="utf-8")
    has(page, f'<img src="{name}" alt="换料现场" width="1200" height="900"', "<figcaption>换料现场</figcaption>", f'"url": "https://guide.bokangmachine.com{name}"')
    assert (site / name.lstrip("/")).exists()


def edit_problems():
    label, file, zh, en, lines = guide_lines()
    case = Case([f"【替换 {len(lines) + 5}】\nx", f"【替换 {zh}-{zh + 1}】\nx\n【删除 {zh}】", "改好了"]).submit("edit", target=label, change="改一下")
    for asked, words in zip([*case.asked[1:], None], ("行号不对", "改了同一行")):
        has(asked["messages"][-1]["content"], words)
    has(case.last, "没有看到修改")
    has(Case().submit("edit", target=label, change="把这篇文章删掉。").last, "不能删除")
    has(Case().submit("edit", target=forms.editable()[0][1], change="删除").last, content.FAQ_FILE)
    has(Case().submit("edit", target="问答：没有这一条？", change="改").last, "重新填一张")
    case = Case([f"【替换 {zh}】\n## 甲\n【替换 {en}】\n## A"]).submit("edit", target=label, change="改第一个小标题")
    case.edit(file, lambda text: text.replace("阅读分钟：", "阅读分钟：1"))
    case.reply("发布")
    has(case.last, "又被改过", "重试")
    assert not case.output
    has(case.file(file), "阅读分钟：1")


def photos_in_a_new_guide():
    with_photo = ARTICLE_ANSWER.replace("1. 排空热油。", "![排油阀](图片A)\n1. 排空热油。").replace("1. Drain the oil.", "![Drain valve](图片A)\n1. Drain the oil.")
    form = {**ARTICLE, "points": f"{ARTICLE['points']}\n排油阀：![IMG_1]({PHOTO})\n网带：![IMG_2]({SECOND_PHOTO})"}
    case = Case([with_photo.replace("![Drain valve](图片A)", ""), with_photo, with_photo.replace("(图片A)", "(图片B)")]).submit("article", **form)
    has(case.asked[1]["messages"][-1]["content"], "同样的照片")
    has(case.last, READY, f'<img src="{PHOTO}" alt="排油阀" width="320">', "没有放进去：图片B")
    case.reply(f"换成这张 ![IMG_3]({SECOND_PHOTO})\nhttps://github.com/user-attachments/assets/{'c' * 8}-6113-4992-aef5-5022b3a13d82")
    has(case.asked[2]["messages"][-1]["content"], "换成这张 ［图片B］")
    has(case.last, f"![排油阀]({SECOND_PHOTO})", "YouTube")
    case.reply("发布")
    has(case.file("文章/how-to-clean-a-test-fryer.md"), "![排油阀](/assets/photos/how-to-clean-a-test-fryer-bbbbbbb2.webp)")
    has((case.site() / "guides/how-to-clean-a-test-fryer/index.html").read_text(encoding="utf-8"), 'alt="Drain valve" width="1200"')
    case = Case([ARTICLE_ANSWER]).submit("article", **{**ARTICLE, "points": f"要点 ![x]({VIDEO})"})
    has(case.last, "不是照片")
    assert not case.asked
    many = "\n".join(f"![x]({PHOTO.replace('aaaaaaa1', f'{i:08x}')})" for i in range(30))
    has(Case([ARTICLE_ANSWER]).submit("article", **{**ARTICLE, "points": many}).last, "最多放 10 张", "30 张")
    has(Case([FAQ_ANSWER]).submit("faq", **{**FAQ, "answer": f"{FAQ['answer']} ![x]({PHOTO})"}).last, READY, "目前只有文章能放照片")


def photo_mistakes_in_files():
    label, file, zh, *_ = guide_lines()
    for line, words in ((f"![说明](/assets/photos/none.webp)", "找不到照片"), ("文字 ![说明](/assets/a.webp)", "单独占一行")):
        case = Case()
        case.edit(file, lambda text: text.replace("正文：\n", f"正文：\n\n{line}\n", 1))
        done = sh(sys.executable, "scripts/publish.py", "--check", cwd=case.checkout(), check=False)
        assert done.returncode == 1
        has(done.stdout, words, "第")


def real_photo():
    """The real ImageMagick, where it is installed: upright, smaller, without the camera data."""
    if not (shutil.which("magick") or shutil.which("convert")):
        return
    source = BASE / "photo.jpg"
    sh(photos.tool(), "-size", "2400x1800", "gradient:navy-white", str(source))
    exif = b"Exif\0\0II*\0" + struct.pack("<IHHHIHHI", 8, 1, 0x112, 3, 1, 6, 0, 0)  # “turn this picture by 90 degrees”
    data = source.read_bytes()
    photos.download = lambda address: data[:2] + b"\xff\xe1" + struct.pack(">H", len(exif) + 2) + exif + data[2:]
    (BASE / "small.webp").write_bytes(photos.fetch(PHOTO))
    assert photos.size(BASE / "small.webp") == (1200, 1600)
    assert b"EXIF" not in photos.ready[PHOTO] and len(photos.ready[PHOTO]) <= photos.LARGEST


def inquiries_name_their_page():
    page = (content.ROOT / "zh/equipment/index.html").read_text(encoding="utf-8")
    links = re.findall(r'href="((?:https://wa\.me|mailto:)[^"]*)"', page)
    assert links and all("guide.bokangmachine.com%2Fzh%2Fequipment%2F" in link for link in links), links


def strangers_are_ignored():
    case = Case([FAQ_ANSWER]).submit("faq", user="stranger", **FAQ)
    case.reply("重试")
    assert not case.asked and len(case.comments) == 1 and not case.state["reactions"]
    case = Case([FAQ_ANSWER] * 2).submit("faq", user="editor", **FAQ)
    has(case.last, READY)
    count = len(case.comments)
    case.reply("发布", user="stranger")
    assert not case.output and len(case.comments) == count + 1
    case.reply("改成 999 天", user="stranger")
    case.reply("短一点")
    lacks(json.dumps(case.asked[-1], ensure_ascii=False), "999 天")
    assert not Case().issue("just a question").comments


def ai_problems():
    case = Case([FAQ_ANSWER], key="").submit("faq", **FAQ)
    has(case.last, "还没有填 AI 密钥", "重试")
    case.key = KEY
    has(case.reply("重试").last, READY)
    for code, words in ((401, "不接受这个密钥"), (402, "余额不足"), (404, "找不到模型"), (400, "返回错误 400")):
        case = Case([(code, f"Incorrect key {KEY} or not-a-re****4567890 given")]).submit("faq", **FAQ)
        has(case.last, words)
        lacks(case.last, "not-a-re")
        assert len(case.asked) == 1
    has(Case([(429, "busy")] * 3).submit("faq", **FAQ).last, "欠费")
    has(Case([(503, "x"), "<<drop>>分类", f"<<json>>{FAQ_ANSWER}"]).submit("faq", **FAQ).last, READY)
    has(Case(["<<length>>分类"]).submit("faq", **FAQ).last, "长度上限")
    has(Case(["<<drop>>分类"] * 3).submit("faq", **FAQ).last, "连不上")
    has(Case(settings="服务：\n").submit("faq", **FAQ).last, "还没有选择 AI 服务")
    has(Case(settings="服务：某某\n").submit("faq", **FAQ).last, "不在预设名单")


def cancel_and_closed():
    case = Case([FAQ_ANSWER]).submit("faq", **FAQ).reply("取消")
    has(case.last, "已取消")
    assert (case.state["issue"]["state"], case.state["issue"]["state_reason"]) == ("closed", "not_planned")
    count = len(case.comments)
    case.reply("发布")
    assert len(case.comments) == count + 1 and not case.output
    has(case.reply("再改改").last, "已经处理完")


def approval_of_an_older_draft():
    case = Case([FAQ_ANSWER] * 2).submit("faq", **FAQ)
    early = case.comment("发布")
    case.reply("短一点")
    case.reply(comment=early)
    has(case.last, "又出了一份新的预览")
    assert not case.output


def edit_at_the_same_time():
    case = Case([FAQ_ANSWER]).submit("faq", **FAQ)
    case.reply("发布", before=lambda: case.edit(content.COMPANY_FILE, lambda text: re.sub("质保月数：.*", "质保月数：13", text)))
    has(case.output, "publish=yes")
    has(case.file(content.COMPANY_FILE), "质保月数：13")
    has(case.file(content.FAQ_FILE), "交货期")


def broken_files():
    case = Case([FAQ_ANSWER])
    case.edit(content.COMPANY_FILE, lambda text: re.sub("邮箱：.*", "邮箱：xx", text))
    has(case.submit("faq", **FAQ).last, "别的错误", content.COMPANY_FILE)
    assert not case.asked
    case = Case([FAQ_ANSWER]).submit("faq", **FAQ)
    state = case.state
    state["comments"][0]["body"] = state["comments"][0]["body"].replace(form_bot.FENCE, "~~")
    case.save(state)
    has(case.reply("发布").last, "读不出来")


def fact_rules():
    given = "四十五天 1.2万片"
    assert form_draft.unsupported("答：第二天用 [[CXJ600.功率]] 的 CXJ600，SUS304 材质，ISO 9001，45 天，即 12,000 片。", given) == []
    found = " ".join(form_draft.unsupported("一年质保，CXJ900，HACCP，one-year warranty, ISO 22000, 三个月", "没有"))
    has(found, "一年", "CXJ900", "HACCP", "ISO 22000", "三个月", "one-year")
    notes = " ".join(form_draft.reminders("", {"zh": "1. 三步 30 分钟 60 度", "en": "1. 30 minutes"}, "2. 用 30 分钟 90 度"))
    has(notes, "只出现在一种语言里：60", "没有写进去：90")


def plugin_prompt_matches():
    """The browser plugin is written by another AI from plugin_prompt.md, so the prompt must describe the current forms."""
    prompt = (HERE / "plugin_prompt.md").read_text(encoding="utf-8")
    listed = prompt.split("# 五种表单")[1].split("动态读取的三个名单")[0]
    parts = re.split(r"(?m)^(?=\d\. \S+，标题)", listed)[1:]
    styles = {"单行": "input", "多行": "textarea", "下拉": "dropdown", "多选": "pages"}
    assert len(parts) == len(forms.definitions())
    for part, (kind, _, name, _, title, _, fields) in zip(parts, forms.definitions()):
        has(part, name, f"标题“{title}”")
        found = re.findall(r"(?m)^   - ([^：]+)：(单行|多行|下拉|多选)，(必填|选填)(.*)$", part)
        assert [(f[0], styles[f[1]], f[2] == "必填") for f in found] == [(f[2], f[0], f[5]) for f in fields], f"fields of {name} differ"
        for (label, _, _, rest), field in zip(found, fields):
            options = re.search(r"选项(?:依次为)?：(.+)$", rest)
            assert not options or options[1] == "、".join(field[4]), f"options of {label} differ: {'、'.join(field[4])}"
    template = (content.ROOT / ".github/ISSUE_TEMPLATE/5-edit.yml").read_text(encoding="utf-8")
    listed = [json.loads(line.strip()[2:]) for line in template.splitlines() if line.strip().startswith(('- "问答：', '- "文章：'))]
    assert listed == [label for _, label, _ in forms.editable()], "the plugin cannot read the list of what can be changed"
    bot = (HERE / "form_bot.py").read_text(encoding="utf-8")
    has(prompt, form_bot.MARK, BLOCKED)
    has(bot, BLOCKED, 'form.say("✅', 'form.say(f"⚠️', 'form.say(f"❌')
    assert [form_bot.command(word) for word in ("发布", "重试", "取消")] == ["publish", "retry", "cancel"]


SCENARIOS = [
    faq_publish, invented_facts_are_sent_back, invented_facts_block_publishing, added_claims_are_listed, languages_must_agree,
    repeated_question, figure_publish, figure_problems, machine_text, machine_publish, machine_problems, article_publish, article_problems,
    edited_question, one_line_of_a_question, edited_guide, edit_problems, photos_in_a_new_guide, photo_mistakes_in_files, real_photo, inquiries_name_their_page,
    strangers_are_ignored, ai_problems, cancel_and_closed, approval_of_an_older_draft, edit_at_the_same_time, broken_files, fact_rules,
    plugin_prompt_matches,
]


def attempt(scenario):
    try:
        scenario()
        return f"ok    {scenario.__name__}"
    except Exception:
        return f"FAIL  {scenario.__name__}\n{traceback.format_exc()[-3000:]}"


def main():
    chosen = [s for s in SCENARIOS if s.__name__ in sys.argv[1:] or len(sys.argv) == 1]
    if len(chosen) < len(sys.argv[1:]):
        sys.exit(f"Unknown scenario. Available: {', '.join(s.__name__ for s in SCENARIOS)}")
    try:
        make_seed()
        with ThreadPoolExecutor(min(len(chosen), os.cpu_count() or 4)) as pool:
            results = list(pool.map(attempt, chosen))
    finally:
        shutil.rmtree(BASE)
    failed = [r for r in results if r.startswith("FAIL")]
    print("\n".join(results), f"{len(chosen) - len(failed)} of {len(chosen)} scenarios passed", sep="\n")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
