"""Talks to the AI service chosen in content/AI设置.txt through the "chat completions" format they all share.

The key comes from the AI_API_KEY secret only. Logs and comments of this repository are public, so nothing here
prints the key or an unfiltered answer of the service about it.
"""
import json
import os
import re
import time
import urllib.error
import urllib.request

import content

FILE = "AI设置.txt"
SERVICES = {  # name: (address, model, where to create a key)
    "DeepSeek": ("https://api.deepseek.com", "deepseek-v4-pro", "https://platform.deepseek.com/api_keys"),
    "通义千问": ("https://dashscope.aliyuncs.com/compatible-mode/v1", "qwen4-max", "https://bailian.console.aliyun.com/model/settings/api-key"),
    "Kimi": ("https://api.moonshot.cn/v1", "kimi-k3.1-pro", "https://platform.kimi.com/console/api-keys"),
    "智谱": ("https://open.bigmodel.cn/api/paas/v4", "glm-5.4", "https://bigmodel.cn/usercenter/proj-mgmt/apikeys"),
    "OpenAI": ("https://api.openai.com/v1", "gpt-6.2-sol", "https://platform.openai.com/api-keys"),
}
WAITS = (10, 40)  # seconds before the second and third try
IDLE = 300  # seconds without any data before giving up


class AIError(Exception):
    """Something the person has to fix or wait for; the message is Chinese and safe to publish."""


def settings():
    """(service name, address, model). Address and model may be left empty for the services above."""
    chosen = {}
    path = content.FOLDER / FILE
    for line in path.read_text(encoding="utf-8-sig").splitlines() if path.exists() else []:
        match = content.FIELD.match(line)
        if match and not line.startswith("#"):
            chosen[match[1]] = match[2]
    name = chosen.get("服务", "")
    known = next((s for s in SERVICES if s.lower() == name.lower()), None)
    address, model, _ = SERVICES.get(known, ("", "", ""))
    address, model = chosen.get("地址") or address, chosen.get("模型") or model
    if not name:
        raise AIError(f"还没有选择 AI 服务。请打开 content 文件夹里的《{FILE}》，在“服务：”后面写上名字")
    if not (address and model):
        raise AIError(f"《{FILE}》里的“{name}”不在预设名单（{'、'.join(SERVICES)}）里，请再写上“地址：”和“模型：”")
    if not address.startswith("https://") and not re.match(r"http://(127\.0\.0\.1|localhost)[:/]", address):
        raise AIError(f"《{FILE}》里的地址要以 https:// 开头")
    return name, address.rstrip("/"), model


def key():
    value = os.environ.get("AI_API_KEY", "").strip()
    if not value:
        raise AIError("还没有填 AI 密钥。请在仓库的 Settings → Secrets and variables → Actions 里新建一个名为 AI_API_KEY 的 secret")
    return value


def detail(error):
    """The service's own explanation, without anything that looks like a key."""
    try:
        answer = json.loads(error.read().decode("utf-8", "replace"))
        text = str((answer.get("error") or answer).get("message", ""))
    except (ValueError, AttributeError, OSError):
        return ""
    text = re.sub(r"[A-Za-z0-9_\-*.]{16,}", "***", text.replace(key(), "***"))
    return f"（对方提示：{text[:160]}）" if text else ""


def explain(error, name, model):
    if error.code in (401, 403):
        return f"{name} 不接受这个密钥。请检查 AI_API_KEY 有没有复制完整、是不是 {name} 的密钥"
    if error.code == 402:
        return f"{name} 账户余额不足，请充值"
    if error.code == 404:
        return f"{name} 找不到模型“{model}”，可能已经改名或下线。请在《{FILE}》的“模型：”后面写上新的名字" + detail(error)
    if error.code == 429:
        return f"{name} 暂时不处理请求：请求太多，或者账户欠费、额度用完" + detail(error)
    return f"{name} 返回错误 {error.code}" + detail(error)


def read_answer(response):
    """Text and finish reason, from a stream of events or from one JSON answer."""
    text, reason = [], None
    if "json" in response.headers.get("Content-Type", ""):
        choice = json.loads(response.read().decode("utf-8"))["choices"][0]
        return choice["message"]["content"] or "", choice.get("finish_reason")
    for raw in response:
        line = raw.decode("utf-8", "replace").strip()
        if not line.startswith("data:") or line == "data: [DONE]":
            continue
        for choice in json.loads(line[5:]).get("choices") or []:
            text.append((choice.get("delta") or {}).get("content") or "")
            reason = choice.get("finish_reason") or reason
    if reason is None:
        raise ConnectionError("the stream ended early")
    return "".join(text), reason


def chat(messages):
    """The assistant's reply to `messages`. Retries when the service is busy or the connection drops."""
    name, address, model = settings()
    request = urllib.request.Request(
        f"{address}/chat/completions",
        data=json.dumps({"model": model, "messages": messages, "stream": True}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key()}"},
    )
    started = time.time()
    for wait in (*WAITS, None):
        try:
            with urllib.request.urlopen(request, timeout=IDLE) as response:
                text, reason = read_answer(response)
            break
        except urllib.error.HTTPError as error:
            if wait is None or error.code not in (408, 429, 500, 502, 503, 504):
                raise AIError(explain(error, name, model)) from None
        except (OSError, ValueError, KeyError, IndexError):  # dropped connection or an answer in another format
            if wait is None:
                raise AIError(f"连不上 {name}，或者它的回答不完整。请过几分钟回复“重试”") from None
        time.sleep(wait)
    print(f"{model} wrote {len(text)} characters in {time.time() - started:.0f} s")
    if reason == "length":
        raise AIError(f"{name} 写到一半就到了长度上限。请把要点减少一些，或在《{FILE}》里换一个模型")
    if reason == "content_filter":
        raise AIError(f"{name} 拒绝写这段内容，请换个说法")
    text = re.sub(r"(?s)^\s*<think>.*?</think>", "", text).strip()
    if not text:
        raise AIError(f"{name} 没有写出内容。请回复“重试”")
    return text
