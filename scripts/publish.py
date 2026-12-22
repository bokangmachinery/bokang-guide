#!/usr/bin/env python3
"""Check content/, rebuild the whole site and verify it. Exits with 1 when anything must be fixed first.

  python3 scripts/publish.py            check, build, verify
  python3 scripts/publish.py --check    only check the content files

On GitHub the result also appears on the run's summary page, and each problem is attached to its line.
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ON_GITHUB = bool(os.environ.get("GITHUB_ACTIONS"))


def show(lines):
    print("\n".join(lines))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as out:
            out.write("\n".join(lines) + "\n")


def listing(entries, level):
    """One line per problem; the same problem on several lines of a file is listed once."""
    places = {}
    for where, line, message in entries:
        places.setdefault((where, message), []).append(line)
    for (where, message), lines in places.items():
        spot = f" 第 {'、'.join(map(str, lines))} 行" if lines[0] else " 文件夹"
        if ON_GITHUB:
            print(f"::{level} file=content/{where},line={max(lines[0], 1)},title={where}{spot}::{message}")
        yield f"- **{where}{spot}**：{message}"


def run(script):
    """Returns the output of one build step, or stops with an explanation."""
    done = subprocess.run([sys.executable, str(HERE / script)], capture_output=True, text=True, encoding="utf-8")
    if done.returncode == 0:
        return done.stdout.strip()
    reason = (done.stdout + done.stderr).strip()
    problem = next((l.split(":", 1)[1].strip() for l in reversed(reason.splitlines()) if l.startswith("content.ContentError:")), None)
    if problem:
        show(["## ❌ 没有上线，网站保持原样", "", f"- {problem}", "",
              "这句话写在页面代码里，不在 content 文件夹里。请把这条提示发给 Claude 处理，或先把参数改回去。"])
    else:
        show(["## ❌ 没有上线，网站保持原样", "", "生成网页时出错。请把下面的内容发给 Claude 处理：", "", "```", reason[-3000:], "```"])
    sys.exit(1)


def main():
    import articles  # noqa: F401  loading it checks the articles as well
    import content
    import forms

    if content.errors:
        show(["## ❌ 没有上线，网站保持原样", "", "请改好下面的地方，保存后会自动重新检查：", "", *listing(content.errors, "error")])
        sys.exit(1)
    waiting = list(listing(content.notices, "notice"))
    if "--check" not in sys.argv:
        for script in ("build_site.py", "build_zh.py", "verify_site.py"):
            print(run(script))
        forms.write_templates()  # drop-down lists follow the content files
    show(["## ✅ 检查通过", "", f"机型 {len(content.MACHINES)} 个，问答 {content.lookup('数量.问答', 'zh')} 条，文章 {len(articles.ARTICLES)} 篇。"])
    if waiting:
        show(["", "这些内容暂不上线：", "", *waiting])


if __name__ == "__main__":
    main()
