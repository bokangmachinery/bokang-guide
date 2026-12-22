请帮我写一个 Chrome / Edge 浏览器插件（Manifest V3），名字叫“博康内容助手”。我不懂编程，请直接给出每个文件的完整代码，不要省略，不要写“其余同上”。

# 它做什么

我在插件里填中文要点，插件把它提交为 GitHub 仓库 bokangmachinery/bokang-guide 的一个 issue。仓库里已有的自动程序会在 issue 下面回复中英文预览，我点“发布”，它就自动上线到网站。
插件只负责提交、显示预览、发送回复。不要在插件里调用任何 AI 接口，也不要要求我填 AI 密钥。

# 技术要求

- 只用原生 HTML、CSS、JavaScript。不用框架、不用打包工具、不引用任何外部脚本、字体或图片。
- 文件只有这些：manifest.json、background.js、panel.html、panel.css、panel.js。
- 用侧边栏（sidePanel）显示。点插件图标直接打开侧边栏：在 background.js 里调用 chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true })。
- manifest 里 minimum_chrome_version 写 "114"，permissions 只写 ["storage", "sidePanel"]，host_permissions 只写 ["https://api.github.com/*", "https://raw.githubusercontent.com/*"]。不要写 icons，因为我没有图标文件。
- 不能写内联脚本和内联事件（如 onclick="..."），这会被 MV3 拦截。
- 界面全部用简体中文，简洁清楚，主色 #0B56A3，支持系统深色模式，窄到 320px 宽也不错位。

# 设置页

- 第一次打开先显示设置页，让我粘贴 GitHub 令牌，输入框用 password 类型。
- 令牌只存在 chrome.storage.local，只发给 https://api.github.com。不要写进代码、日志或报错信息。
- 保存前先请求 GET https://api.github.com/repos/bokangmachinery/bokang-guide/issues?per_page=1 检查令牌能不能用，能用才保存。
- 设置页有“删除令牌”按钮。以后可以从右上角的齿轮回到设置页。
- 在令牌输入框上方固定显示一句提醒：“填写的内容所有人都能看到，不要写报价、客户资料或其他内部信息。”这句话在填表页顶部也要显示。

# 五种表单

顶部五个标签页切换。下面写的是：issue 标题前缀；每一项的名称（必须一字不差）、类型、是否必填。

1. 新增问答，标题“[问答] ” + 客户会怎么问
   - 客户会怎么问：单行，必填，示例“设备多久可以交货？”
   - 回答要点：多行，必填
   - 放在哪一类：下拉，必填，默认“让 AI 判断”，后面是动态读取的分类

2. 改机型参数，标题“[参数] ” + 机型 + 空格 + 要改的参数
   - 机型：下拉，必填，动态读取
   - 要改的参数：下拉，必填，选项依次为：网带宽度、功率、外形尺寸、产能、网带速度、厚度、最大直径、填充压力、气源、水压、料斗、净重、克重误差上限、冲次、每分钟片数、每小时片数、最短停留秒数、最长停留分钟、名称（只写中文，英文由 AI 写）、说明（只写中文，英文由 AI 写）
   - 新的内容：多行，必填，示例“15.12 kW”

3. 新增机型，标题“[机型] ” + 型号
   - 型号：单行，必填，示例“SXJ500”，要以 CXJ、SFJ、NJJ、SXJ 或 BKL 开头
   - 类别：下拉，必填，选项：成型、预粉、上浆、上糠、油炸
   - 中文名称：单行，必填
   - 网带宽度：单行，必填，示例“500 mm”
   - 功率：单行，必填，示例“3.2 kW”
   - 外形尺寸：单行，必填，示例“2900 × 1060 × 2280 mm”
   - 产能或网带速度：单行，必填，示例“500–1,000 kg/h 或 3–15 m/min”
   - 能否变频调速：下拉，必填，选项：不清楚或不适用、是、否
   - 特点：多行，必填
   - 其他参数：多行，选填，示例“净重：800 kg”，每行一项

4. 写新文章，标题“[文章] ” + 文章主题
   - 文章主题：单行，必填
   - 内容要点：多行，必填
   - 写给谁看：多行，选填
   - 相关页面：多选，选填，选项：成型机、裹涂设备、油炸机、鸡块线、肉饼线、海鲜线、参数总表、产线总览、常见问题、公司信息、联系试机

5. 修改现有内容，标题“[修改] ” + 要改哪一条
   - 要改哪一条：下拉，必填，动态读取
   - 怎么改：多行，必填，示例“把 45 天改成 60 天，最后加一句：节假日顺延。”

动态读取的三个名单（UTF-8 文本，不需要令牌，不要带 Authorization）：
- 机型：https://raw.githubusercontent.com/bokangmachinery/bokang-guide/main/content/%E6%9C%BA%E5%9E%8B%E5%8F%82%E6%95%B0.txt ，取每一个以“型号：”开头的行，冒号后面的文字就是一个机型。
- 分类：https://raw.githubusercontent.com/bokangmachinery/bokang-guide/main/content/%E5%B8%B8%E8%A7%81%E9%97%AE%E9%A2%98.txt ，取每一个以“分类：”开头的行，只要“ / ”前面的中文。
- 要改哪一条：https://raw.githubusercontent.com/bokangmachinery/bokang-guide/main/.github/ISSUE_TEMPLATE/5-edit.yml ，去掉每行开头的空格后，取以 - "问答： 或 - "文章： 开头的行。去掉前面的“- ”，剩下的是一个带双引号的 JSON 字符串，用 JSON.parse 得到选项，按原来的顺序显示，一个字都不能改。
读取失败时显示“名单读取失败”和重试按钮，不要用猜的名单代替。

在“写新文章”和“修改现有内容”下面显示一句提示：“要放照片的话，提交后点‘在 GitHub 打开’，把照片拖进回复框，写一句拍的是什么。”

没填完必填项不能提交。正在填写的内容自动保存在 chrome.storage.local，关掉侧边栏也不丢，提交成功后清空。

# 提交格式（最重要，必须完全一致）

issue 正文按表单里各项的顺序拼接。每一项是：“### ” + 名称，空一行，内容；项与项之间空一行。所有项都要写，没填的选填项内容写成 _No response_ 。多选的内容用英文逗号加空格连接。例如：

### 客户会怎么问

设备多久可以交货？

### 回答要点

定金到账后 45 天。

### 放在哪一类

让 AI 判断

提交：POST https://api.github.com/repos/bokangmachinery/bokang-guide/issues ，JSON 只有 title 和 body。
所有 api.github.com 请求都带这些请求头：Authorization: Bearer 令牌、Accept: application/vnd.github.full+json、X-GitHub-Api-Version: 2022-11-28，并设置 cache: "no-store"。
提交按钮点一次后立即禁用，直到有结果，防止重复提交。

# 预览页

提交成功后进入这个 issue 的预览页。

- 读取回复：GET https://api.github.com/repos/bokangmachinery/bokang-guide/issues/编号/comments?per_page=100 。如果有下一页（看响应头 Link 里的 rel="next"），继续读到最后一页。
- 同时读取 GET https://api.github.com/repos/bokangmachinery/bokang-guide/issues/编号 ，state 为 closed 表示已经结束。
- 每 8 秒读一次，侧边栏隐藏时停止，重新显示时立即读一次。
- 只看最后一条回复：
  - 没有回复，或最后一条的 user.login 不是 github-actions[bot]：显示“处理中”和已等待的时间。如果最后一条是“发布”，文字改成“正在上线，通常需要几分钟”。等待超过 15 分钟，提示去看 https://github.com/bokangmachinery/bokang-guide/actions 。
  - 最后一条是 github-actions[bot] 写的：显示它的 body_html。
- 机器人回复的种类，按 body 的开头判断：
  - 以 <!-- bkt-draft --> 开头：这是预览。body 里如果有“还不能发布”，“发布”按钮保持禁用，否则可以点。
  - 以 ✅ 开头：已上线，显示成功样式。
  - 以 ⚠️ 或 ❌ 开头：有问题，显示提醒样式，并显示“重试”按钮。
  - 其他：普通文字，照样显示。
- body_html 是 GitHub 过滤过的安全 HTML，可以放进页面。显示前去掉其中的 details 元素。里面的链接都在新标签页打开，并加 rel="noopener"。
- 表格太宽时在自己的区域里横向滚动。

预览页的按钮，都是向这个 issue 发一条评论：POST https://api.github.com/repos/bokangmachinery/bokang-guide/issues/编号/comments ，JSON 只有 body。
- 发布：先弹出确认“发布后网站会更新，确定吗？”，确定后 body 只写“发布”两个字，不能加其他文字。
- 修改：一个输入框加“发送修改意见”按钮，body 就是我写的意见。
- 重试：body 只写“重试”。
- 取消：先确认，body 只写“取消”。
issue 已经 closed 时，隐藏这些按钮，显示“已结束”。

# 最近的表单

首页底部列出最近 10 张表单：GET https://api.github.com/repos/bokangmachinery/bokang-guide/issues?state=all&per_page=10 ，去掉带有 pull_request 字段的。显示标题和“进行中 / 已结束”，点一下进入它的预览页。再放一个“在 GitHub 打开”的链接。

# 出错时的中文提示

- 401：令牌无效或已过期，请到设置里重新填写。
- 403：响应头 x-ratelimit-remaining 是 0 时提示请求太频繁，稍后再试；否则提示令牌权限不够，需要这个仓库的 Issues 读写权限。
- 404：令牌没有这个仓库的权限。
- 断网：连不上 GitHub，填写的内容已保存。
出错后不能丢掉我填的内容，也不能自动重复提交。

# 请按这个顺序输出

1. 五个文件的完整代码，每个文件单独一个代码块，标明文件名。
2. 用中文一步一步说明怎样安装（建文件夹、保存文件、打开 chrome://extensions、开发者模式、加载已解压的扩展程序）。
3. 自己逐条检查上面的要求，特别是“提交格式”和“请求头”，列出没有做到的地方。
