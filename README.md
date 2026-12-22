# BKT · Bokang Machinery Technical Guide Hub

Bilingual (English + `/zh/`) static technical specification and selection hub for **Zhucheng Bokang Machinery Co., Ltd. (诸城市博康机械有限公司 · BKT)**, hosted on GitHub Pages:

- **English Hub:** https://guide.bokangmachine.com/
- **中文百科:** https://guide.bokangmachine.com/zh/
- **Primary Official Website:** https://www.bokangmachine.com/

## Highlights
- **Static pages in two languages** (every EN page has a `/zh/` mirror) with reciprocal `hreflang` (`en`, `zh-Hans`, `x-default`)
- **Light-default + Dark toggle** theme using the official **BKT** emblem (`assets/bkt-mark.png`, `assets/bkt-logo.png`, `assets/og-card.png`)
- **Native CJK typography** on `/zh/` (`Noto Serif SC` upright headings + system Chinese sans body, dedicated Chinese 5-stage SVG blueprint)
- **GEO / Search assets:** `robots.txt`, bilingual `sitemap.xml`, `llms.txt`, `llms-full.txt`, `zh/llms.txt`, `zh/llms-full.txt`, and `JSON-LD` (`Organization`, `WebSite`, `Product`, `TechArticle`, `FAQPage`, `BreadcrumbList`)
- **Zero-dependency deployment:** pure static HTML/CSS/JS with `.nojekyll` and `CNAME`

## Rebuild & Verify

```bash
python3 scripts/publish.py
```

For architecture rules, verified corporate facts, SEO/GEO invariants, and editing instructions, see [`AGENTS.md`](AGENTS.md).

## Maintainer Notes (维护提醒)
- **换其他 AI 接手**：让它先完整读一遍 [`AGENTS.md`](AGENTS.md)，里面有规则、已经定下来的事、当前进度和待办。
- 本仓库为 **`Public` 公开仓库**，请勿提交报价单、客户资料、本地隐私路径或任何密码凭证。
- 新增或修改问答、文章、机型参数：填[表单](https://github.com/bokangmachinery/bokang-guide/issues/new/choose)，AI 写成中英文，回复“发布”后上线（`.github/workflows/form.yml`）。
- 修改机型参数、公司信息、常见问题或文章：直接在 GitHub 网页上编辑 [`content/`](content) 里的文件，保存后自动检查并上线，说明见 [`content/README.md`](content/README.md)。
- 修改页面版式或产线、设备介绍页的文字：改 `scripts/build_site.py` / `scripts/build_zh.py`，运行 `python3 scripts/publish.py` 显示“检查通过”后再推送到 `main`。
