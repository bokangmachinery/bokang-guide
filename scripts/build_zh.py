#!/usr/bin/env python3
"""Generate all 16 native Chinese (/zh/) pages + /zh/llms.txt + /zh/llms-full.txt + bilingual sitemap.xml."""

import json
from pathlib import Path

import line_diagram
import page_parts
import seo_parts

OUT = Path(__file__).resolve().parent.parent
SITE_URL = "https://guide.bokangmachine.com"
MAIN_SITE = "https://www.bokangmachine.com"  # canonical host; the bare domain 301-redirects here
UPDATED = "2026-12-22"

ORG_LD = {
    "@context": "https://schema.org",
    "@type": "Organization",
    "@id": f"{MAIN_SITE}/#organization",
    "name": "Zhucheng Bokang Machinery Co., Ltd.",
    "alternateName": ["诸城市博康机械有限公司", "博康机械", "Bokang Machinery", "BKT"],
    "url": MAIN_SITE,
    "logo": f"{SITE_URL}/assets/bkt-logo.png",
    "foundingDate": "2013",
    "description": "位于山东诸城的工业食品加工设备制造商，专注成型、预粉、上浆、裹粉上糠及连续油炸设备与成套产线。2010 年创始起步，2013 年正式注册成立诸城市博康机械有限公司。",
    "email": "info@bokangfm.cn",
    "telephone": "+86-150-6366-8936",
    "address": {
        "@type": "PostalAddress",
        "streetAddress": "No. 2666 Shunchang Road (舜昌路 2666 号)",
        "addressLocality": "Zhucheng",
        "addressRegion": "Shandong",
        "addressCountry": "CN",
    },
    "contactPoint": [
        {
            "@type": "ContactPoint",
            "contactType": "sales",
            "email": "info@bokangfm.cn",
            "telephone": "+86-150-6366-8936",
            "availableLanguage": ["zh", "en"],
        }
    ],
    "sameAs": [
        f"{MAIN_SITE}/",
        "https://bokangm.com/",
        "https://www.youtube.com/@BokangMachinery",
    ],
    "hasCredential": [
        {"@type": "EducationalOccupationalCredential", "credentialCategory": "certification", "name": "CE"},
        {"@type": "EducationalOccupationalCredential", "credentialCategory": "certification", "name": "ISO 9001"},
        {"@type": "EducationalOccupationalCredential", "credentialCategory": "certification", "name": "ISO 14001"},
    ],
}

NAV = [
    ("产线方案", "/zh/lines/"),
    ("设备参数", "/zh/equipment/"),
    ("选型指南", "/zh/guides/"),
    ("常见问答", "/zh/faq/"),
    ("企业信息", "/zh/company/"),
    ("联系试机", "/zh/contact/"),
]


def breadcrumb_ld(items):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": SITE_URL + path}
            for i, (name, path) in enumerate(items)
        ],
    }


def render_bc(items):
    lis = []
    for i, (name, path) in enumerate(items):
        lis.append(f'<li aria-current="page">{name}</li>' if i == len(items) - 1 else f'<li><a href="{path}">{name}</a></li>')
    return '<nav aria-label="面包屑导航"><ol class="breadcrumbs">' + "".join(lis) + "</ol></nav>"


def render_header(en_path):
    zh_path = "/zh" + en_path
    links, mob = [], []
    for label, href in NAV:
        cur = zh_path == href or (href != "/zh/" and zh_path.startswith(href))
        attr = ' aria-current="page"' if cur else ""
        links.append(f'<li><a href="{href}"{attr}>{label}</a></li>')
        mob.append(f'<li><a href="{href}"{attr}><span>{label}</span><span class="mono">→</span></a></li>')
    return f'''<a class="skip-link" href="#main">跳至正文</a>
<div class="progress-bar" aria-hidden="true"></div>
<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="/zh/">
      <span class="brand-logo-wrap"><img class="brand-logo" src="/assets/bkt-mark.png" alt="BKT 标志" width="42" height="30"></span>
      <span class="brand-text">
        <span class="brand-title">博康机械 BKT</span>
        <span class="brand-sub">技术参数与选型百科</span>
      </span>
    </a>
    <nav aria-label="主导航">
      <ul class="nav-links">{"".join(links)}</ul>
    </nav>
    <div class="header-actions">
      <a class="lang-switch" href="{en_path}" hreflang="en" aria-label="Switch to English" title="Switch to English">EN</a>
      <button class="theme-toggle" type="button" aria-label="切换为深色模式" aria-pressed="false" title="切换为深色模式">
        <svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
        <svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32l1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32l1.41-1.41"/></svg>
      </button>
      <a class="nav-ext" href="{MAIN_SITE}/" rel="noopener">英文主官网 ↗</a>
      <button class="menu-toggle" type="button" aria-label="展开导航菜单" aria-expanded="false">
        <span></span><span></span>
      </button>
    </div>
  </div>
</header>
<nav class="mobile-nav" aria-label="移动端导航">
  <ul>{"".join(mob)}<li><a href="{en_path}" hreflang="en"><span>English Version</span><span class="mono">EN</span></a></li></ul>
  <a class="btn btn--primary" href="{MAIN_SITE}/" rel="noopener">访问主官网 bokangmachine.com <span class="arrow">↗</span></a>
</nav>'''


def render_footer():
    return f'''<footer class="site-footer">
  <div class="container">
    <div class="footer-grid">
      <div class="footer-brand">
        <a class="brand" href="/zh/">
          <span class="brand-logo-wrap"><img class="brand-logo" src="/assets/bkt-mark.png" alt="BKT 标志" width="42" height="30"></span>
          <span class="brand-text">
            <span class="brand-title">诸城市博康机械有限公司</span>
            <span class="brand-sub">BKT · 2010 年创始 · 2013 年成立</span>
          </span>
        </a>
        <p>面向海外及华人食品加工企业的技术参数与选型参考站，聚焦成型、预粉、上浆、裹粉上糠及连续油炸设备与成套生产线。</p>
        <div class="cert-row">
          <span class="cert-pill">CE</span>
          <span class="cert-pill">ISO 9001</span>
          <span class="cert-pill">ISO 14001</span>
        </div>
      </div>
      <div class="footer-col">
        <h2 class="footer-title">成套产线</h2>
        <ul>
          <li><a href="/zh/lines/">全部产线总览</a></li>
          <li><a href="/zh/lines/chicken-nugget-line/">鸡块成套生产线</a></li>
          <li><a href="/zh/lines/burger-patty-line/">汉堡/素肉饼线</a></li>
          <li><a href="/zh/lines/breaded-shrimp-seafood-line/">裹粉虾/海鲜线</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h2 class="footer-title">设备与指南</h2>
        <ul>
          <li><a href="/zh/equipment/">设备参数总表</a></li>
          <li><a href="/zh/equipment/forming-machines/">CXJ 成型机</a></li>
          <li><a href="/zh/equipment/coating-machines/">SFJ / NJJ / SXJ 裹涂</a></li>
          <li><a href="/zh/equipment/frying-cooking/">BKL 连续油炸机</a></li>
          <li><a href="/zh/guides/how-to-choose-breading-machine/">上糠机选型指南</a></li>
          <li><a href="/zh/guides/cxj400-vs-cxj600/">CXJ400 与 CXJ600 对比</a></li>
          <li><a href="/zh/guides/coating-pickup-rate-control/">裹涂率控制指南</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h2 class="footer-title">官方渠道</h2>
        <ul>
          <li><a href="{MAIN_SITE}/" rel="noopener">主官网 bokangmachine.com ↗</a></li>
          <li><a href="https://www.youtube.com/@BokangMachinery" rel="noopener">YouTube @BokangMachinery ↗</a></li>
          <li><a href="/zh/company/">企业事实与资质</a></li>
          <li><a href="/zh/faq/">工程常见问答</a></li>
          <li><a href="mailto:info@bokangfm.cn">info@bokangfm.cn</a></li>
          <li><a href="https://wa.me/8615063668936" rel="noopener">WhatsApp +86 150 6366 8936</a></li>
        </ul>
      </div>
    </div>
    <div class="footer-bottom">
      <span>© 2026 诸城市博康机械有限公司（BKT）· 山东省诸城市舜昌路 2666 号</span>
      <span><a href="/">English</a> · <a href="/zh/llms.txt">llms.txt</a> · <a href="/zh/llms-full.txt">llms-full.txt</a> · <a href="/sitemap.xml">sitemap.xml</a></span>
    </div>
  </div>
</footer>'''


def cta(title="正在规划新的裹涂产线？", accent="裹涂产线", desc="发送原料说明、目标时产（kg/h）及工厂电压制式，即可申请布局草图或预约诸城实验室免费视频试机。"):
    h = title.replace(accent, f"<wbr><em>{accent}</em>")
    return f'''<section class="section section--cta">
  <div class="container">
    <div class="cta-band" data-reveal>
      <div>
        <span class="eyebrow">免费试机与工程对接</span>
        <h2>{h}</h2>
        <p>{desc}</p>
      </div>
      <div class="btn-row">
        <a class="btn btn--primary" href="/zh/contact/">联系与试机流程 <span class="arrow">→</span></a>
        <a class="btn btn--ghost" href="{MAIN_SITE}/" rel="noopener">访问英文主官网 <span class="arrow">↗</span></a>
      </div>
    </div>
  </div>
</section>'''


def write_zh(en_path, title, description, body_html, json_lds):
    zh_path = "/zh" + en_path
    canonical = SITE_URL + zh_path
    en_url = SITE_URL + en_path
    dates = seo_parts.page_dates(zh_path, body_html, UPDATED)
    json_lds = seo_parts.complete_ld(json_lds, canonical, "zh", description, dates, SITE_URL, ORG_LD)
    body_html = page_parts.with_toc(seo_parts.enrich(body_html, en_path, "zh", dates), "本页目录")
    ld = "\n  ".join(f'<script type="application/ld+json">{json.dumps(o, ensure_ascii=False)}</script>' for o in json_lds)
    html = f'''<!DOCTYPE html>
<html lang="zh-Hans" data-theme="light">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="theme-color" content="#f7f9fc">
  <script>(function(){{try{{var t=localStorage.getItem('bkt-theme');if(t==='dark'||t==='light'){{document.documentElement.setAttribute('data-theme',t);}}}}catch(e){{}}}})();</script>
  <title>{title}</title>
  <meta name="description" content="{description}">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{canonical}">
  <link rel="alternate" hreflang="en" href="{en_url}">
  <link rel="alternate" hreflang="zh-Hans" href="{canonical}">
  <link rel="alternate" hreflang="x-default" href="{en_url}">
  <link rel="icon" type="image/png" href="/assets/favicon.png">
  <link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="zh_CN">
  <meta property="og:site_name" content="BKT · 博康机械技术选型百科">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{description}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{SITE_URL}/assets/og-card.png">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{title}">
  <meta name="twitter:description" content="{description}">
  <meta name="twitter:image" content="{SITE_URL}/assets/og-card.png">
  {page_parts.zh_fonts(render_header(en_path) + body_html)}
  <link rel="stylesheet" href="{page_parts.asset('/assets/css/styles.css')}">
  {ld}
</head>
<body>
{render_header(en_path)}
<main id="main">
{body_html}
</main>
{render_footer()}
<script src="{page_parts.asset('/assets/js/main.js')}" defer></script>
</body>
</html>
'''
    out_file = OUT / (zh_path.strip("/") + "/index.html")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(html, encoding="utf-8")


SPECS_ZH = [
    ("forming", "CXJ100", "小型自动成型机", "100 mm", "0.55 kW", "约 35 片/分钟（~2,100 片/小时）", "860 × 600 × 1400 mm", "30 L 料斗；厚度 6–40 mm；最大直径 Ø150 mm；净重 100 kg"),
    ("forming", "CXJ400", "高压自动成型机", "400 mm", "11 kW", "200–600 kg/h", "3700 × 1200 × 2700 mm", "螺旋送料；厚度 6–25 mm；最大直径 Ø135 mm；压力 3–15 MPa；克重误差 ≤1%；15–55 次/分钟；气源 6 bar / 水压 2 bar"),
    ("forming", "CXJ600", "工业多用成型机", "600 mm", "15.12 kW", "500–1,000 kg/h", "3700 × 1400 × 2700 mm", "四螺杆送料；厚度 6–40 mm；最大直径 Ø150 mm；压力 3–15 MPa；克重误差 ≤1%；15–60 次/分钟"),
    ("predust", "SFJ200", "预粉机", "200 mm", "1.4 kW", "网带 8 m/min", "1680 × 450 × 1480 mm", "上下双面均匀裹粉；带多余粉吹除装置"),
    ("predust", "SFJ300", "预粉机", "300 mm", "1.4 kW", "网带 3–15 m/min（变频）", "1680 × 550 × 1480 mm", "上下粉层厚度可调"),
    ("predust", "SFJ400", "预粉机", "400 mm", "3.7 kW", "网带 3–15 m/min（变频）", "3000 × 900 × 2150 mm", "SUS304 材质；在线粉尘回收"),
    ("predust", "SFJ600", "预粉机", "600 mm", "4.4 kW", "网带 3–15 m/min（变频）", "3000 × 1100 × 2150 mm", "适配高产能 600 mm 主线"),
    ("batter", "NJJ200", "上浆机 / 天妇罗机", "200 mm", "0.62 kW", "网带 8 m/min", "1390 × 550 × 1320 mm", "紧凑型实验及小批量浸浆涂覆"),
    ("batter", "NJJ300", "上浆机 / 天妇罗机", "300 mm", "0.45 kW", "网带 3–15 m/min（变频）", "1880 × 650 × 1320 mm", "上下双层网带浸没槽"),
    ("batter", "NJJ400", "上浆机 / 天妇罗机", "400 mm", "1.3 kW", "网带 3–15 m/min（变频）", "3020 × 880 × 1250 mm*", "气刀吹除多余浆液以稳定裹涂率"),
    ("batter", "NJJ600", "上浆机 / 天妇罗机", "600 mm", "2.2 kW", "网带 3–15 m/min（变频）", "3020 × 1080 × 1250 mm", "配套 SFJ600 / SXJ600-I 产线"),
    ("breading", "SXJ300", "隧道式上糠/裹粉机", "300 mm", "1.0 kW", "网带 3–15 m/min（变频）", "1390 × 650 × 1320 mm", "适配细粉与粗糠；内置余糠回收"),
    ("breading", "SXJ400", "隧道式上糠/裹粉机", "400 mm", "2.55 kW", "网带 3–15 m/min（变频）", "3020 × 880 × 1250 mm*", "适配普通面包粉与干型日式面包糠循环"),
    ("breading", "SXJ600-I", "隧道式上糠/裹粉机", "600 mm", "4.2 kW", "网带 3–15 m/min（变频）", "2900 × 1160 × 2280 mm", "大产量鸡块与海鲜主线机型"),
    ("frying", "BKL 系列（如 BKL-2000）", "连续工业油炸机", "定制宽度", "定制功率", "停留 15 秒 – 15 分钟", "按项目定制", "油水分离除渣；自动刮渣；支持电/燃气/蒸汽/导热油加热"),
]


def rows_zh(cats=None):
    out = []
    for cat, model, name, belt, power, cap, dim, notes in SPECS_ZH:
        if cats and cat not in cats:
            continue
        out.append(
            f'<tr data-category="{cat}">'
            f'<td class="model-cell">{model if cats else seo_parts.model_link(model, "zh")}</td>'
            f'<td>{name}</td>'
            f'<td class="mono nowrap">{belt}</td>'
            f'<td class="mono nowrap">{power}</td>'
            f'<td class="mono">{cap}</td>'
            f'<td class="mono" style="white-space:nowrap;font-size:0.8rem;">{dim}</td>'
            f'<td>{notes}</td>'
            f'</tr>'
        )
    return "\n".join(out)


STAGE_LABELS = [
    ("01 · 成型", "CXJ 系列", "100–600 mm"),
    ("02 · 预粉", "SFJ 系列", "200–600 mm"),
    ("03 · 上浆", "NJJ 系列", "200–600 mm"),
    ("04 · 裹粉上糠", "SXJ 系列", "300–600 mm"),
    ("05 · 连续油炸", "BKL 系列", "15 秒–15 分"),
]


def svg_zh():
    return line_diagram.render(STAGE_LABELS, "五段式裹涂产线工作原理剖面：CXJ 模板成型机、SFJ 预粉机、NJJ 浸浆机、SXJ 隧道式上糠机与 BKL 连续油炸机")


# 1. /zh/
write_zh(
    "/",
    "BKT · 诸城市博康机械有限公司 — 裹涂调理食品设备技术百科",
    "诸城市博康机械有限公司（BKT）技术参数与选型百科：涵盖 CXJ 成型机、SFJ 预粉机、NJJ 上浆机、SXJ 裹粉上糠机、BKL 连续油炸机及鸡块/肉饼/裹粉虾成套生产线。",
    f'''<section class="hero">
  <div class="container">
    <div class="hero-grid">
      <div class="hero-animate">
        <span class="eyebrow">诸城市博康机械有限公司 · 品牌简称 BKT</span>
        <h1>专为<em>裹涂调理食品</em><br>打造的精密生产线。</h1>
        <p class="lead">面向肉类、禽肉、水产及植物基食品加工厂的技术参数与选型参考站，完整汇总 <strong>BKT</strong> 成型、预粉、上浆、裹粉上糠与连续油炸核心机型及产线配置。</p>
        <div class="btn-row">
          <a class="btn btn--primary" href="/zh/equipment/">浏览设备参数总表 <span class="arrow">→</span></a>
          <a class="btn btn--ghost" href="/zh/lines/">查看成套产线方案 <span class="arrow">→</span></a>
        </div>
      </div>
      <aside class="hero-meta-card hero-animate-delay" aria-label="企业核验档案">
        <div class="hero-meta-title">
          <span>企业参考档案</span>
          <span class="mono">更新 {seo_parts.PAGE_DATE}</span>
        </div>
        <dl class="hero-meta-list">
          <div class="hero-meta-row"><dt>法定名称</dt><dd>诸城市博康机械有限公司</dd></div>
          <div class="hero-meta-row"><dt>品牌简称</dt><dd class="mono">BKT / Bokang Machinery</dd></div>
          <div class="hero-meta-row"><dt>发展历程</dt><dd>2010 年创始 · 2013 年成立</dd></div>
          <div class="hero-meta-row"><dt>工厂面积</dt><dd class="mono">50,000 m² · 山东诸城</dd></div>
          <div class="hero-meta-row"><dt>资质体系</dt><dd class="mono">CE · ISO 9001 · ISO 14001</dd></div>
          <div class="hero-meta-row"><dt>官方主站</dt><dd class="mono"><a href="{MAIN_SITE}/" style="color:var(--accent);">bokangmachine.com ↗</a></dd></div>
        </dl>
      </aside>
    </div>

    <div class="blueprint-panel hero-animate-delay">
      <div class="blueprint-top">
        <span><span class="blueprint-dot"></span>五段式裹涂调理食品产线交互蓝图</span>
        <span class="blueprint-hint">点击任意工序查看对应 BKT 机型系列</span>
      </div>
      <div class="blueprint-svg-wrap">{svg_zh()}</div>
      <script src="{page_parts.asset('/assets/js/line-diagram.js')}" defer></script>
      <div class="stage-strip" role="group" aria-label="产线工序">
        <button class="stage-btn is-active" type="button" data-stage="forming" aria-pressed="true"><span class="stage-num">01</span><span class="stage-name">自动成型</span><span class="stage-series">CXJ100 / 400 / 600</span></button>
        <button class="stage-btn" type="button" data-stage="predust" aria-pressed="false"><span class="stage-num">02</span><span class="stage-name">底粉预粉</span><span class="stage-series">SFJ200–600</span></button>
        <button class="stage-btn" type="button" data-stage="batter" aria-pressed="false"><span class="stage-num">03</span><span class="stage-name">液体上浆</span><span class="stage-series">NJJ200–600</span></button>
        <button class="stage-btn" type="button" data-stage="breading" aria-pressed="false"><span class="stage-num">04</span><span class="stage-name">裹粉上糠</span><span class="stage-series">SXJ300–600-I</span></button>
        <button class="stage-btn" type="button" data-stage="frying" aria-pressed="false"><span class="stage-num">05</span><span class="stage-name">连续油炸</span><span class="stage-series">BKL 系列</span></button>
      </div>
      <div class="stage-detail-bar">
        <p data-stage-text>CXJ100 / CXJ400 / CXJ600 可加工鸡块、汉堡肉饼、薯饼及海鲜造型，标准网带宽度 100–600 mm，成型厚度 6–40 mm 可调（CXJ400 为 6–25 mm）。</p>
        <a data-stage-link href="/zh/equipment/forming-machines/">查看 CXJ 成型机 →</a>
      </div>
    </div>
  </div>
</section>

<section class="fact-strip" aria-label="制造实力概览">
  <div class="container">
    <div class="fact-grid">
      <div class="fact-item" data-reveal><div class="fact-num">2013</div><div class="fact-label">正式注册成立有限公司（业务最初创始于 2010 年，深耕山东诸城食品机械产业带）。</div></div>
      <div class="fact-item" data-reveal data-delay="70"><div class="fact-num">50,000 m<sup>2</sup></div><div class="fact-label">生产厂房与来料试机实验室，支持原料实测与视频/直播验机。</div></div>
      <div class="fact-item" data-reveal data-delay="140"><div class="fact-num">30+</div><div class="fact-label">出口覆盖北美、欧洲、东南亚、中东、大洋洲及南美等 30 多个国家与地区。</div></div>
      <div class="fact-item" data-reveal data-delay="210"><div class="fact-num">12<span style="font-family:var(--font-sans-zh);font-size:0.45em;font-weight:500;margin-left:0.2em;">个月</span></div><div class="fact-label">标准整机质保周期，配套远程技术支持及可选海外上门安装培训。</div></div>
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head" data-reveal>
      <div><span class="eyebrow">核心设备分类</span><h2>四大设备家族，<em>按网带宽度标准化匹配。</em></h2></div>
      <p>全系列单机围绕 200、300、400、600 mm 标准网带架构设计，方便食品工厂从中试打样平滑扩展至连续工业化量产。</p>
    </div>
    <div class="grid-4">
      <a class="card" href="/zh/equipment/forming-machines/" data-reveal><div class="card-index"><span>01 / 成型</span><span class="card-tag">CXJ</span></div><h3 class="card-title">自动成型机</h3><p>用于鸡块、汉堡肉饼、薯饼与海鲜造型，支持模盘定制，CXJ600 参考克重误差 ≤1%。</p><div class="card-foot"><span>100–600 mm</span><span class="go">→</span></div></a>
      <a class="card" href="/zh/equipment/coating-machines/#preduster" data-reveal data-delay="70"><div class="card-index"><span>02 / 预粉</span><span class="card-tag">SFJ</span></div><h3 class="card-title">预粉机</h3><p>双面均匀裹覆底粉并吹除多余粉尘，有效锁住表层水分、提升后续上浆附着牢度。</p><div class="card-foot"><span>200–600 mm</span><span class="go">→</span></div></a>
      <a class="card" href="/zh/equipment/coating-machines/#batter" data-reveal data-delay="140"><div class="card-index"><span>03 / 裹涂</span><span class="card-tag">NJJ · SXJ</span></div><h3 class="card-title">上浆与裹粉上糠</h3><p>浸泡/幕帘式湿浆设备联动隧道式上糠机，兼顾细粉、自由流碎屑与日式针状面包糠循环。</p><div class="card-foot"><span>200–600 mm</span><span class="go">→</span></div></a>
      <a class="card" href="/zh/equipment/frying-cooking/" data-reveal data-delay="210"><div class="card-index"><span>04 / 熟制</span><span class="card-tag">BKL</span></div><h3 class="card-title">连续油炸机</h3><p>采用油水分离除渣与自动刮渣结构，变频控时 15 秒–15 分钟，支持电/燃气/蒸汽加热。</p><div class="card-foot"><span>按项目定制</span><span class="go">→</span></div></a>
    </div>
  </div>
</section>

<section class="section section--surface">
  <div class="container">
    <div class="split-layout">
      <div class="sticky-col" data-reveal>
        <span class="eyebrow">成套产线方案</span>
        <h2>围绕<em>成品工艺</em><br>反向匹配设备。</h2>
        <p class="small">不套用单一僵化模板，而是根据原料湿度、裹浆粘度、面包糠脆度与目标时产（kg/h）精准组合各工序机型。</p>
        <div class="btn-row" style="margin-top:1.4rem;"><a class="text-link" href="/zh/lines/">对比全部产线网带配置 →</a></div>
      </div>
      <ul class="index-list" data-reveal data-delay="80">
        <li><a class="index-row" href="/zh/lines/chicken-nugget-line/"><span class="index-row-code">产线 01</span><span><span class="index-row-title">鸡块成套生产线</span><span class="index-row-desc">成型 → 预粉 → 上浆 → 裹粉/上糠 → 连续油炸，匹配 200 / 400 / 600 mm 产能档位。</span></span><span class="index-row-arrow">→</span></a></li>
        <li><a class="index-row" href="/zh/lines/burger-patty-line/"><span class="index-row-code">产线 02</span><span><span class="index-row-title">汉堡肉饼与植物基肉饼线</span><span class="index-row-desc">螺旋或四螺杆高压成型，厚度 6–40 mm（CXJ400 为 6–25 mm），适配牛肉、鸡肉及素肉蛋白原料。</span></span><span class="index-row-arrow">→</span></a></li>
        <li><a class="index-row" href="/zh/lines/breaded-shrimp-seafood-line/"><span class="index-row-code">产线 03</span><span><span class="index-row-title">裹粉虾与海鲜调理线</span><span class="index-row-desc">针对蝴蝶虾、鱼排、鱿鱼圈等易碎原料优化过渡落差与日式粗糠防碎循环。</span></span><span class="index-row-arrow">→</span></a></li>
        <li><a class="index-row" href="/zh/guides/how-to-choose-breading-machine/"><span class="index-row-code">指南 01</span><span><span class="index-row-title">如何选择工业上糠/裹粉机</span><span class="index-row-desc">从细粉、干型 Panko 到高水分鲜糠的选型逻辑、常见误区与询价清单。</span></span><span class="index-row-arrow">→</span></a></li>
        <li><a class="index-row" href="/zh/guides/coating-pickup-rate-control/"><span class="index-row-code">指南 02</span><span><span class="index-row-title">裹涂率控制与降本排障指南</span><span class="index-row-desc">梳理掉粉、浆液变稠、结块与碎糠增多的关键排查参数及试机称重流程。</span></span><span class="index-row-arrow">→</span></a></li>
        <li><a class="index-row" href="/zh/guides/cxj400-vs-cxj600/"><span class="index-row-code">指南 03</span><span><span class="index-row-title">CXJ400 与 CXJ600 成型机怎么选</span><span class="index-row-desc">对比产品尺寸、产量与产线宽度，附每冲次片数估算方法。</span></span><span class="index-row-arrow">→</span></a></li>
      </ul>
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head" data-reveal>
      <div><span class="eyebrow">高频问题速查</span><h2>给采购与工程团队的<em>直接结论。</em></h2></div>
      <p>每条问答首句直接给出结论，并说明适用边界与核验要点。</p>
    </div>
    <div class="faq-list" data-reveal>
      <details class="faq-item" open><summary>诸城市博康机械有限公司（BKT）是一家怎样的企业？</summary><div class="faq-answer"><p><strong>诸城市博康机械有限公司（品牌简称 BKT）是一家位于山东诸城的工业食品加工设备制造商，主营调理食品成型、预粉、上浆、裹粉上糠及连续油炸设备与成套产线。</strong>企业业务创始于 2010 年，2013 年正式注册成立有限公司，厂房面积约 50,000 m²，产品出口 30 多个国家与地区。</p></div></details>
      <details class="faq-item"><summary>BKT 设备能否定制北美、欧洲或澳洲等海外电压？</summary><div class="faq-answer"><p><strong>可以，电机、电控柜与控制电源均按目标工厂制式定制。</strong>标准目录参考为三相 380V / 50Hz，出口订单可在排产前按需定制 480V / 60Hz（北美）、400V / 50Hz（欧洲）或 415V / 50Hz（澳洲）。</p></div></details>
      <details class="faq-item"><summary>下单前如何申请免费来料试机？</summary><div class="faq-answer"><p><strong>采购方寄送或指定原料、浆液配方与面包糠类型后，BKT 工程师会在诸城实验室完成实测并录制视频或实时直播。</strong>可用于提前验证裹涂率、成型边缘完整度及油炸上色效果。</p></div></details>
      <details class="faq-item"><summary>博康机械具备哪些体系与产品认证？</summary><div class="faq-answer"><p><strong>BKT 列明具备 CE、ISO 9001 及 ISO 14001 认证。</strong>正式询价及清关准备阶段，请索取与具体机型及出口国要求相匹配的有效证书副本。</p></div></details>
    </div>
    <div class="btn-row" style="margin-top:2rem;">
      <a class="btn btn--primary" href="/zh/faq/">查看全部 18 条工程问答 <span class="arrow">→</span></a>
      <a class="btn btn--ghost" href="/zh/company/">查阅完整企业档案 <span class="arrow">→</span></a>
    </div>
  </div>
</section>
{cta()}''',
    [
        ORG_LD,
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": "BKT · 博康机械技术参数与选型百科",
            "inLanguage": "zh-Hans",
            "url": f"{SITE_URL}/zh/",
            "publisher": {"@id": f"{MAIN_SITE}/#organization"},
        },
    ],
)

# 2. /zh/lines/
lines_bc = [("首页", "/zh/"), ("产线方案", "/zh/lines/")]
write_zh(
    "/lines/",
    "调理食品成套生产线方案总览 — BKT 博康机械",
    "BKT 鸡块成套生产线、汉堡/植物基肉饼线及裹粉虾/海鲜涂覆线的网带宽度与机型搭配对照表。",
    f'''<section class="page-hero"><div class="container">{render_bc(lines_bc)}<span class="eyebrow">成套产线架构</span><h1>调理食品<em>成套生产线。</em></h1><p class="lead">从成型到连续油炸统一采用 200、300、400 或 600 mm 标准网带宽度匹配，确保线速同步、减少堆积与漏浆。</p><div class="page-meta"><span>更新日期：{seo_parts.PAGE_DATE}</span><span>英文主站：bokangmachine.com</span></div></div></section>
<section class="section"><div class="container">
  <div class="grid-3">
    <a class="card" href="/zh/lines/chicken-nugget-line/" data-reveal><div class="card-index"><span>产线 01</span><span class="card-tag">禽肉与速冻</span></div><h2 class="card-title">鸡块成套生产线</h2><p>CXJ 成型联动 SFJ 预粉、NJJ 上浆、SXJ 裹粉上糠与 BKL 连续油炸，适用于商超及餐饮冷冻鸡块。</p><div class="card-foot"><span>200–1,000 kg/h 参考</span><span class="go">→</span></div></a>
    <a class="card" href="/zh/lines/burger-patty-line/" data-reveal data-delay="80"><div class="card-index"><span>产线 02</span><span class="card-tag">牛肉与植物基</span></div><h2 class="card-title">汉堡/素肉饼生产线</h2><p>螺旋或四螺杆高压成型，CXJ600 参考克重误差 ≤1%，支持圆形、椭圆形与定制异形模盘。</p><div class="card-foot"><span>最大可达 Ø150 mm · 6–40 mm</span><span class="go">→</span></div></a>
    <a class="card" href="/zh/lines/breaded-shrimp-seafood-line/" data-reveal data-delay="160"><div class="card-index"><span>产线 03</span><span class="card-tag">海鲜与天妇罗</span></div><h2 class="card-title">裹粉虾与海鲜线</h2><p>柔和过渡设计，适配蝴蝶虾、鱼排、鱿鱼圈、天妇罗厚浆及日式粗针面包糠防碎裹涂。</p><div class="card-foot"><span>低破碎输送</span><span class="go">→</span></div></a>
  </div>
  <div style="margin-top:3.5rem;" data-reveal>
    <span class="eyebrow">网带搭配速查表</span><h2>常见产线档位配置</h2>
    <div class="table-wrap"><table class="spec-table"><thead><tr><th>产能档位</th><th>网带宽度</th><th>成型机</th><th>预粉机</th><th>上浆机</th><th>裹粉/上糠机</th><th>典型场景</th></tr></thead><tbody>
      <tr><td class="model-cell">中试/小批量</td><td class="mono nowrap">100–200 mm</td><td class="mono">CXJ100</td><td class="mono">SFJ200</td><td class="mono">NJJ200</td><td class="mono">— / 定制</td><td>研发实验室、中央厨房、小型餐饮厂</td></tr>
      <tr><td class="model-cell">入门工业线</td><td class="mono nowrap">300 mm</td><td class="mono">CXJ400（适配）</td><td class="mono">SFJ300</td><td class="mono">NJJ300</td><td class="mono">SXJ300</td><td>由手工裹涂升级的区域食品厂</td></tr>
      <tr><td class="model-cell">主流中型线</td><td class="mono nowrap">400 mm</td><td class="mono">CXJ400</td><td class="mono">SFJ400</td><td class="mono">NJJ400</td><td class="mono">SXJ400</td><td>商业主力产线（成型参考 200–600 kg/h）</td></tr>
      <tr><td class="model-cell">高产能主线</td><td class="mono nowrap">600 mm</td><td class="mono">CXJ600</td><td class="mono">SFJ600</td><td class="mono">NJJ600</td><td class="mono">SXJ600-I</td><td>大型冷冻食品工厂（成型参考 500–1,000 kg/h）</td></tr>
    </tbody></table></div>
    <p class="caveat-note"><strong>选型提醒：</strong>实际时产（kg/h）取决于单片克重、排布间距、停留时间与前端原料处理节拍，签约前应按具体 SKU 尺寸复核。</p>
  </div>
</div></section>{cta("需要针对厂房尺寸绘制布局草图？", "布局草图")}''',
    [breadcrumb_ld(lines_bc)],
)

# 3. /zh/lines/chicken-nugget-line/
nug_bc = [("首页", "/zh/"), ("产线方案", "/zh/lines/"), ("鸡块成套生产线", "/zh/lines/chicken-nugget-line/")]
write_zh(
    "/lines/chicken-nugget-line/",
    "鸡块成套生产线指南（400 mm / 600 mm）— BKT 博康机械",
    "五段式工业鸡块生产线完整工艺拆解：CXJ 成型、SFJ 预粉、NJJ 上浆、SXJ 裹粉上糠与 BKL 连续油炸配置及水电气清单。",
    f'''<section class="page-hero"><div class="container">{render_bc(nug_bc)}<span class="eyebrow">产线指南 01</span><h1>鸡块成套<em>生产线。</em></h1><p class="lead">连续式工业鸡块线串联成型（CXJ）、预粉（SFJ）、上浆（NJJ）、裹粉/上糠（SXJ）与预炸/熟炸（BKL）五道核心工序。</p><div class="page-meta"><span>更新：{seo_parts.PAGE_DATE}</span><span>网带：200 / 300 / 400 / 600 mm</span><span>材质：SUS304</span></div></div></section>
<section class="section"><div class="container"><div class="split-layout">
  <aside class="sticky-col"><div class="toc-box"><p class="toc-title">本页目录</p><ul class="toc-list"><li><a href="#sequence">五段式工艺顺序</a></li><li><a href="#tiers">400 mm 与 600 mm 对比</a></li><li><a href="#utilities">询价前水电气清单</a></li><li><a href="#boundaries">适用与不适用边界</a></li></ul></div></aside>
  <article class="prose">
    <div class="answer-lead"><strong>直接结论：</strong>主流出口级冷冻鸡块产线多采用 <strong>400 mm 或 600 mm 网带宽度</strong>，以 CXJ400（参考 200–600 kg/h）或 CXJ600（参考 500–1,000 kg/h）成型机搭配同宽 SFJ/NJJ/SXJ 裹涂机与 BKL 连续油炸机，最终产能由单片克重、模盘孔数及油炸时间决定。</div>
    <h2 id="sequence">五段式工艺顺序</h2>
    <ol>
      <li><strong>自动成型（CXJ 系列）：</strong>低温鸡肉糜经螺旋（CXJ400）或四螺杆（CXJ600）送入定制模盘，CXJ400 厚度 6–25 mm、CXJ600 厚度 6–40 mm 可调。</li>
      <li><strong>底粉预粉（SFJ 系列）：</strong>吸附表层水分并形成打底粉层，防止进入湿浆后局部脱浆露肉。</li>
      <li><strong>液体上浆（NJJ 系列）：</strong>按配方采用浸泡或幕帘上浆，并配合气刀控制多余挂浆以稳定裹涂率。</li>
      <li><strong>裹粉上糠（SXJ 系列）：</strong>均匀涂覆细粉、自由流碎屑或干型 Panko，并自动回收余糠降低损耗。</li>
      <li><strong>预炸/熟炸（BKL 系列）：</strong>冷冻 IQF 鸡块通常预炸 15–90 秒定型上色（全熟工艺可达 15 分钟），配油水分离除渣与自动刮渣。</li>
    </ol>
    <h2 id="tiers">400 mm 与 600 mm 产线配置对比</h2>
    <div class="table-wrap"><table class="spec-table"><thead><tr><th>工序</th><th>400 mm 产线</th><th>600 mm 产线</th></tr></thead><tbody>
      <tr><td class="model-cell">成型</td><td>CXJ400（11 kW · 200–600 kg/h 参考）</td><td>CXJ600（15.12 kW · 500–1,000 kg/h 参考）</td></tr>
      <tr><td class="model-cell">预粉</td><td>SFJ400（3.7 kW · 3–15 m/min）</td><td>SFJ600（4.4 kW · 3–15 m/min）</td></tr>
      <tr><td class="model-cell">上浆</td><td>NJJ400（1.3 kW · 3–15 m/min）</td><td>NJJ600（2.2 kW · 3–15 m/min）</td></tr>
      <tr><td class="model-cell">裹粉/上糠</td><td>SXJ400（2.55 kW · 3–15 m/min）</td><td>SXJ600-I（4.2 kW · 3–15 m/min）</td></tr>
      <tr><td class="model-cell">油炸</td><td>BKL 系列（长度与热源定制）</td><td>BKL 系列（长度与热源定制）</td></tr>
    </tbody></table></div>
    <h2 id="utilities">询价前水电气与原料核对清单</h2>
    <ul>
      <li><strong>供电制式：</strong>确认电压、相数与频率（如 380V/50Hz、400V/50Hz、415V/50Hz 或 480V/60Hz）。</li>
      <li><strong>气源与水源：</strong>CXJ400 / CXJ600 参考需求为压缩空气 6 bar、供水 2 bar。</li>
      <li><strong>油炸热源：</strong>明确工厂具备电加热、天然气/液化气、蒸汽还是导热油条件及排烟管道位置。</li>
      <li><strong>原料信息：</strong>单片目标克重（如 18–25 g）、入机肉温（通常冷藏至约 0°C 至 −2°C 利于成型）及天妇罗/裹粉配方类型。</li>
    </ul>
    <h2 id="boundaries">适用与需要调整的场景</h2>
    <div class="fit-grid">
      <div class="fit-box fit-box--yes"><h3>非常适合</h3><ul><li>成型鸡块、鸡米花、鸡排、肉饼与条状调理品</li><li>注重克重一致与稳定裹涂率的规模化冷冻厂</li><li>计划从间歇单锅油炸升级至连续流水线的工厂</li></ul></div>
      <div class="fit-box fit-box--no"><h3>需另行调整方案</h3><ul><li>带骨整块禽肉（可跳过成型并加高网带过料空间）</li><li>高水分湿鲜面包糠（需确认专用防结块搅料机构）</li><li>全熟即食出口产品（须配套后端蒸烤/速冻中心温度验证）</li></ul></div>
    </div>
  </article>
</div></div></section>{cta("下单前先试跑你的鸡块配方", "鸡块配方")}''',
    [breadcrumb_ld(nug_bc), {"@context": "https://schema.org", "@type": "TechArticle", "inLanguage": "zh-Hans", "headline": "鸡块成套生产线指南", "dateModified": UPDATED, "author": {"@id": f"{MAIN_SITE}/#organization"}, "publisher": {"@id": f"{MAIN_SITE}/#organization"}}],
)

# 4. /zh/lines/burger-patty-line/
pat_bc = [("首页", "/zh/"), ("产线方案", "/zh/lines/"), ("汉堡/素肉饼线", "/zh/lines/burger-patty-line/")]
write_zh(
    "/lines/burger-patty-line/",
    "汉堡肉饼与植物基肉饼生产线指南 — BKT 博康机械",
    "CXJ100、CXJ400 与 CXJ600 肉饼成型机选型参考：厚度 6–40 mm、最大直径 150 mm 及植物基蛋白成型要点。",
    f'''<section class="page-hero"><div class="container">{render_bc(pat_bc)}<span class="eyebrow">产线指南 02</span><h1>汉堡与植物基<em>肉饼生产线。</em></h1><p class="lead">肉饼产线的核心指标是保形完整、减少肉纤维剪切与稳定单片克重，适配牛肉、鸡肉、鱼肉及植物基蛋白原料。</p><div class="page-meta"><span>更新：{seo_parts.PAGE_DATE}</span><span>最大直径：150 mm（CXJ400：135 mm）</span><span>厚度：6–40 mm（CXJ400：6–25 mm）</span></div></div></section>
<section class="section"><div class="container"><div class="prose" style="margin-inline:auto;">
  <div class="answer-lead"><strong>直接结论：</strong>BKT CXJ 系列成型机可生产厚度 <strong>6–40 mm</strong>、最大直径 <strong>150 mm</strong> 的汉堡肉饼（CXJ100 与 CXJ600）；<strong>CXJ400</strong> 适用厚度为 6–25 mm、最大直径 135 mm。针对对纤维口感要求较高的牛肉及素肉配方，<strong>CXJ600 四螺杆送料</strong>可降低物料剪切，标称克重误差 <strong>≤1%</strong>。</div>
  <h2>两条典型工艺路线</h2>
  <ul>
    <li><strong>不裹涂烤制/速冻肉饼线：</strong>搅拌 → <strong>CXJ 成型</strong> → 自动垫纸（可选） → 压扁/嫩化或直接熟制、速冻。</li>
    <li><strong>酥脆裹涂汉堡排线：</strong>搅拌 → <strong>CXJ 成型</strong> → <strong>SFJ 预粉</strong> → <strong>NJJ 上浆</strong> → <strong>SXJ 裹粉上糠</strong> → <strong>BKL 预炸</strong> → 速冻。</li>
  </ul>
  <h2>肉饼成型机型对比</h2>
  <div class="table-wrap"><table class="spec-table"><thead><tr><th>型号</th><th>网带宽度</th><th>送料方式</th><th>参考产能</th><th>关键参数</th></tr></thead><tbody>
    <tr><td class="model-cell">CXJ100</td><td class="mono nowrap">100 mm</td><td>紧凑料斗（30 L）</td><td class="mono">约 35 片/分钟（~2,100 片/小时）</td><td>0.55 kW · 6–40 mm · Ø150 mm · 100 kg</td></tr>
    <tr><td class="model-cell">CXJ400</td><td class="mono nowrap">400 mm</td><td>螺旋送料</td><td class="mono">200–600 kg/h</td><td>11 kW · 6–25 mm · Ø135 mm · 3–15 MPa · 误差 ≤1% · 15–55 次/分钟 · 气 6 bar / 水 2 bar</td></tr>
    <tr><td class="model-cell">CXJ600</td><td class="mono nowrap">600 mm</td><td>四螺杆送料</td><td class="mono">500–1,000 kg/h</td><td>15.12 kW · 6–40 mm · Ø150 mm · 3–15 MPa · 误差 ≤1% · 15–60 次/分钟</td></tr>
  </tbody></table></div>
  <h2>植物基与替代蛋白工艺提醒</h2>
  <p>大豆蛋白、豌豆蛋白与菌菇肉饼通常比动物油脂原料更黏模、易回弹，需配合适宜的脱模气压与模盘表面处理，避免边缘拉丝或卡模。建议在定模前先做小批原料实测。</p>
  <div class="fit-grid">
    <div class="fit-box fit-box--yes"><h3>适配良好</h3><ul><li>牛肉、鸡肉、猪肉、鱼肉饼及薯饼</li><li>圆型、椭圆、方形、环状、星形等定制模盘</li><li>多 SKU 代工厂快换模盘作业</li></ul></div>
    <div class="fit-box fit-box--no"><h3>须提前核实</h3><ul><li>要求保留大块整切肌肉纹路的原切产品</li><li>未经充分降温预冷的过软/高水分物料</li><li>直径超过 150 mm 的超大规格饼类（CXJ400 上限为直径 135 mm、厚度 25 mm）</li></ul></div>
  </div>
</div></div></section>{cta("验证你的肉饼模盘与克重精度", "模盘与克重精度")}''',
    [breadcrumb_ld(pat_bc), {"@context": "https://schema.org", "@type": "TechArticle", "inLanguage": "zh-Hans", "headline": "汉堡肉饼与植物基肉饼生产线指南", "dateModified": UPDATED, "author": {"@id": f"{MAIN_SITE}/#organization"}, "publisher": {"@id": f"{MAIN_SITE}/#organization"}}],
)

# 5. /zh/lines/breaded-shrimp-seafood-line/
sea_bc = [("首页", "/zh/"), ("产线方案", "/zh/lines/"), ("裹粉虾与海鲜线", "/zh/lines/breaded-shrimp-seafood-line/")]
write_zh(
    "/lines/breaded-shrimp-seafood-line/",
    "裹粉虾与海鲜调理涂覆生产线指南 — BKT 博康机械",
    "针对蝴蝶虾、天妇罗虾、鱿鱼圈与鱼排的工业裹涂生产线方案，重点关注防碎输送与日式面包糠循环。",
    f'''<section class="page-hero"><div class="container">{render_bc(sea_bc)}<span class="eyebrow">产线指南 03</span><h1>裹粉虾与<em>海鲜调理线。</em></h1><p class="lead">海鲜裹涂对皮带过渡落差、风刀风压与粗糠防碎循环的要求远高于常规肉块，核心是保住虾尾造型与蓬松外观。</p><div class="page-meta"><span>更新：{seo_parts.PAGE_DATE}</span><span>适配天妇罗与日式面包糠</span><span>SUS304 易清洗</span></div></div></section>
<section class="section"><div class="container"><div class="prose" style="margin-inline:auto;">
  <div class="answer-lead"><strong>直接结论：</strong>典型的裹粉虾或鱼排线跳过成型工序，直接采用 <strong>SFJ 预粉 → NJJ 上浆（浸泡或幕帘）→ SXJ 上糠 → 可选 BKL 预炸定型</strong>。网带宽度（200–600 mm）应结合人工摆料工位或前端分切通道数选定。</div>
  <h2>海鲜线与鸡块线的 4 个关键差异</h2>
  <ul>
    <li><strong>表面水分更高：</strong>解冻虾仁和鱼排易滑浆，务必先经过均匀的 SFJ 预粉锁水。</li>
    <li><strong>虾尾与环状边角易碎：</strong>输送段需控制衔接落差并精细调节风刀角度与风压。</li>
    <li><strong>日式粗糠防粉碎：</strong>强力螺旋回糠会把针状 Panko 打碎成细粉，拉高损耗并削弱酥脆感。</li>
    <li><strong>过敏原与耐盐清洗：</strong>全 SUS304 食品级不锈钢及便于排水拆洗的结构尤为关键。</li>
  </ul>
  <h2>常见海鲜成品推荐工序</h2>
  <div class="table-wrap"><table class="spec-table"><thead><tr><th>海鲜品类</th><th>预粉（SFJ）</th><th>上浆（NJJ）</th><th>上糠（SXJ）</th><th>熟制工序</th></tr></thead><tbody>
    <tr><td class="model-cell">裹粉蝴蝶虾</td><td>轻度打底粉</td><td>粘合浆/天妇罗浆</td><td>粗型日式面包糠</td><td>生冻 IQF 或 BKL 短时定型</td></tr>
    <tr><td class="model-cell">天妇罗虾 / 鱿鱼圈</td><td>可选淀粉预粉</td><td>冷藏高粘天妇罗浆</td><td>无需干糠</td><td>直接进入 BKL 连续油炸</td></tr>
    <tr><td class="model-cell">鱼排 / 鱼柳条</td><td>需要</td><td>标准面浆</td><td>细/中号面包粉</td><td>BKL 预炸 + 速冻</td></tr>
    <tr><td class="model-cell">香酥裹涂鱼块</td><td>需要</td><td>可选双道上浆</td><td>粗型面包糠</td><td>BKL 预炸 + 蒸烤线</td></tr>
  </tbody></table></div>
  <p class="caveat-note"><strong>湿鲜面包糠提醒：</strong>如配方使用高水分鲜面包糠而非干型面包糠/Panko，请在订购前与工程师确认专用防结块搅料机构。</p>
</div></div></section>{cta("预约蝴蝶虾或鱼排试机打样", "试机打样")}''',
    [breadcrumb_ld(sea_bc), {"@context": "https://schema.org", "@type": "TechArticle", "inLanguage": "zh-Hans", "headline": "裹粉虾与海鲜调理涂覆生产线指南", "dateModified": UPDATED, "author": {"@id": f"{MAIN_SITE}/#organization"}, "publisher": {"@id": f"{MAIN_SITE}/#organization"}}],
)

# 6. /zh/equipment/
eq_bc = [("首页", "/zh/"), ("设备参数", "/zh/equipment/")]
write_zh(
    "/equipment/",
    "BKT 设备参数总表（CXJ / SFJ / NJJ / SXJ / BKL）— 诸城博康机械",
    "可按类别筛选的 BKT 成型机、预粉机、上浆机、裹粉上糠机与连续油炸机参考技术参数总表（摘自公开目录，订货前以最终图纸为准）。",
    f'''<section class="page-hero"><div class="container">{render_bc(eq_bc)}<span class="eyebrow">参考规格总表</span><h1>单机设备<em>技术参数表。</em></h1><p class="lead">汇总 BKT 成型、预粉、上浆、裹粉上糠与连续油炸五大系列已公开参考参数，统一使用国际单位制与等宽数字便于工程对比。</p><div class="page-meta"><span>参数参考来源：bokangm.com</span><span>更新：{seo_parts.PAGE_DATE}</span><span>SUS304 食品级不锈钢</span></div></div></section>
<section class="section"><div class="container">
  <div class="filter-bar" role="group" aria-label="按设备类别筛选">
    <button class="filter-btn is-active" type="button" data-filter="all" aria-pressed="true">全部机型 (15)</button>
    <button class="filter-btn" type="button" data-filter="forming" aria-pressed="false">成型机 · CXJ</button>
    <button class="filter-btn" type="button" data-filter="predust" aria-pressed="false">预粉机 · SFJ</button>
    <button class="filter-btn" type="button" data-filter="batter" aria-pressed="false">上浆机 · NJJ</button>
    <button class="filter-btn" type="button" data-filter="breading" aria-pressed="false">裹粉/上糠 · SXJ</button>
    <button class="filter-btn" type="button" data-filter="frying" aria-pressed="false">油炸机 · BKL</button>
  </div>
  <div class="table-wrap" data-reveal><table class="spec-table spec-table--wide"><thead><tr><th>型号</th><th>设备名称</th><th>网带宽度</th><th>参考功率</th><th>产能 / 速度</th><th>参考外形尺寸</th><th>关键说明</th></tr></thead><tbody>{rows_zh()}</tbody></table></div>
  <p class="caveat-note"><strong>*核对说明：</strong>以上参考参数摘取自 <code>bokangmachine.com</code> 与 <code>bokangm.com</code> 公开页面，标准电源参考为三相 380V / 50Hz，出口订单可定制 400V / 415V / 480V / 60Hz。注：公开页面中 <code>NJJ400</code> 与 <code>SXJ400</code> 参考尺寸同为 3020 × 880 × 1250 mm，且 <code>NJJ200</code> 与 <code>NJJ300</code> 标称功率须以实际出厂铭牌及最终 GA 图纸为准。</p>
  <div class="grid-3" style="margin-top:3rem;">
    <a class="card" href="/zh/equipment/forming-machines/"><div class="card-index"><span>专题 01</span><span class="card-tag">CXJ</span></div><h2 class="card-title">自动成型机</h2><p>螺旋与四螺杆送料对比、成型压力、克重误差与水气要求。</p><div class="card-foot"><span>查看详细参数</span><span class="go">→</span></div></a>
    <a class="card" href="/zh/equipment/coating-machines/"><div class="card-index"><span>专题 02</span><span class="card-tag">SFJ · NJJ · SXJ</span></div><h2 class="card-title">裹涂核心设备</h2><p>幕帘式 vs 浸泡式上浆对比与不同面包糠兼容性表。</p><div class="card-foot"><span>查看详细参数</span><span class="go">→</span></div></a>
    <a class="card" href="/zh/equipment/frying-cooking/"><div class="card-index"><span>专题 03</span><span class="card-tag">BKL</span></div><h2 class="card-title">连续油炸机</h2><p>油水分离除渣、自动刮渣及电/燃气/蒸汽加热对比。</p><div class="card-foot"><span>查看详细参数</span><span class="go">→</span></div></a>
  </div>
</div></section>{cta("需要对应机型的正式总装尺寸图（GA）？", "总装尺寸图")}''',
    [breadcrumb_ld(eq_bc)],
)

# 7. /zh/equipment/forming-machines/
fm_bc = [("首页", "/zh/"), ("设备参数", "/zh/equipment/"), ("CXJ 成型机", "/zh/equipment/forming-machines/")]
write_zh(
    "/equipment/forming-machines/",
    "CXJ 自动成型机参数（CXJ100 / CXJ400 / CXJ600）— BKT 博康机械",
    "BKT CXJ100、CXJ400、CXJ600 全自动肉饼及鸡块成型机参数：网带宽度、功率、参考产能、送料方式及厚度范围。",
    f'''<section class="page-hero"><div class="container">{render_bc(fm_bc)}<span class="eyebrow">CXJ 系列</span><h1>自动食品<em>成型机。</em></h1><p class="lead">将低温肉糜、海鲜糜或植物基混合物自动成型为均匀的鸡块、汉堡饼、圆环与异形产品，厚度 6–40 mm 可调（CXJ400 为 6–25 mm）。</p><div class="page-meta"><span>型号：CXJ100 · CXJ400 · CXJ600</span><span>最大直径：150 mm（CXJ400：135 mm）</span><span>SUS304</span></div></div></section>
<section class="section"><div class="container">
  <div class="table-wrap" data-reveal><table class="spec-table spec-table--wide"><thead><tr><th>型号</th><th>设备名称</th><th>网带</th><th>功率</th><th>参考产能</th><th>参考尺寸</th><th>技术说明</th></tr></thead><tbody>{rows_zh(["forming"])}</tbody></table></div>
  <div class="prose" style="margin-top:2.8rem;">
    <h2>三款型号的核心工程差异</h2>
    <ul>
      <li><strong>CXJ100（小型/打样）：</strong>30 L 料斗、0.55 kW 动力、净重 100 kg，适用于实验室打样、餐饮中央厨房及小规模新品试产。</li>
      <li><strong>CXJ400（中型主力）：</strong>400 mm 网带、11 kW 功率、螺旋送料、15–55 次/分钟，参考产能 200–600 kg/h，适用厚度 6–25 mm、最大直径 135 mm，填充压力 3–15 MPa、克重误差 ≤1%，需 6 bar 气源与 2 bar 水源。</li>
      <li><strong>CXJ600（高产能多用）：</strong>600 mm 网带、15.12 kW 功率、四螺杆送料（减少原料剪切）、填充压力 3–15 MPa、克重误差 ≤1%，参考产能 500–1,000 kg/h。</li>
    </ul>
    <h2>模盘定制与清洗维护</h2>
    <p>可根据需求加工圆形、椭圆、方形、鸡块、星形或环形模盘；换产清洗时应确保料斗、压料及模盘组件便于快拆，防止不同蛋白与过敏原残留交叉。</p>
  </div>
</div></section>{cta("提交形状图纸评估定制模盘", "定制模盘")}''',
    [breadcrumb_ld(fm_bc), {"@context": "https://schema.org", "@type": "Product", "name": "BKT CXJ 系列自动食品成型机", "brand": {"@type": "Brand", "name": "BKT"}, "manufacturer": {"@id": f"{MAIN_SITE}/#organization"}, "category": "工业食品成型机", "material": "SUS304 stainless steel", "description": "自动肉饼与鸡块成型机，网带宽度 100、400、600 mm（CXJ100、CXJ400、CXJ600）。", "additionalProperty": [{"@type": "PropertyValue", "name": "网带宽度", "value": "100 / 400 / 600 mm"}, {"@type": "PropertyValue", "name": "成型厚度", "value": "6–40 mm（CXJ400：6–25 mm）"}, {"@type": "PropertyValue", "name": "最大直径", "value": "150 mm（CXJ400：135 mm）"}, {"@type": "PropertyValue", "name": "克重误差（CXJ400 / CXJ600）", "value": "≤ 1%"}]}],
)

# 8. /zh/equipment/coating-machines/
ct_bc = [("首页", "/zh/"), ("设备参数", "/zh/equipment/"), ("裹涂设备", "/zh/equipment/coating-machines/")]
write_zh(
    "/equipment/coating-machines/",
    "SFJ 预粉机、NJJ 上浆机与 SXJ 裹粉上糠机 — BKT 博康机械",
    "BKT SFJ 预粉机、NJJ 上浆机及 SXJ 隧道式裹粉上糠机技术参数与选型对比表（幕帘式 vs 浸泡式、细粉 vs 日式面包糠 vs 鲜糠）。",
    f'''<section class="page-hero"><div class="container">{render_bc(ct_bc)}<span class="eyebrow">SFJ · NJJ · SXJ 系列</span><h1>预粉、上浆与<em>裹粉上糠设备。</em></h1><p class="lead">覆盖 200 / 300 / 400 / 600 mm 标准网带宽度，协同控制粉尘外溢、挂浆均匀度与余糠回收损耗。</p><div class="page-meta"><span>网带宽度：200–600 mm</span><span>变频速度：3–15 m/min</span><span>SUS304</span></div></div></section>
<section class="section"><div class="container">
  <h2 id="preduster">01 · SFJ 系列预粉机</h2>
  <p class="lead" style="margin-bottom:1.4rem;">在湿浆工序前于原料上下表面均匀打底一层薄粉或淀粉。</p>
  <div class="table-wrap" data-reveal><table class="spec-table spec-table--wide"><thead><tr><th>型号</th><th>设备名称</th><th>网带</th><th>功率</th><th>速度</th><th>参考尺寸</th><th>说明</th></tr></thead><tbody>{rows_zh(["predust"])}</tbody></table></div>

  <h2 id="batter" style="margin-top:3.5rem;">02 · NJJ 系列上浆机 / 天妇罗机</h2>
  <p class="lead" style="margin-bottom:1.4rem;">通过浸泡或幕帘浆流实现标准粘合浆及天妇罗浆液均匀涂覆。</p>
  <div class="table-wrap" data-reveal><table class="spec-table spec-table--wide"><thead><tr><th>型号</th><th>设备名称</th><th>网带</th><th>功率</th><th>速度</th><th>参考尺寸</th><th>说明</th></tr></thead><tbody>{rows_zh(["batter"])}</tbody></table></div>

  <h3 style="margin-top:2rem;">选型对比：幕帘式（Waterfall） vs 浸泡式（Submerger）上浆</h3>
  <div class="table-wrap"><table class="spec-table"><thead><tr><th>对比维度</th><th>幕帘式（瀑布式）</th><th>浸泡式（浸浆式）</th></tr></thead><tbody>
    <tr><td class="model-cell">适配浆液粘度</td><td>低至中等粘度粘合浆</td><td>中等至偏厚天妇罗浆</td></tr>
    <tr><td class="model-cell">产品形状适配</td><td>扁平片状与易碎鱼排</td><td>立体不规则造型、虾仁与凹凸块状物</td></tr>
    <tr><td class="model-cell">底部与凹槽覆盖</td><td>需配合底浆盘才能完全润湿底面</td><td>全面浸没，沟槽覆盖更充分</td></tr>
    <tr><td class="model-cell">气泡控制</td><td>控好帘高时起泡较少</td><td>需控制循环泵转速防止打入过多气泡</td></tr>
  </tbody></table></div>

  <h2 id="breading" style="margin-top:3.5rem;">03 · SXJ 系列隧道式裹粉/上糠机</h2>
  <p class="lead" style="margin-bottom:1.4rem;">均匀包裹细面包粉、自由流碎屑或干型日式面包糠并循环回收余糠。</p>
  <div class="table-wrap" data-reveal><table class="spec-table spec-table--wide"><thead><tr><th>型号</th><th>设备名称</th><th>网带</th><th>功率</th><th>速度</th><th>参考尺寸</th><th>说明</th></tr></thead><tbody>{rows_zh(["breading"])}</tbody></table></div>

  <h3 style="margin-top:2rem;">面包糠类型兼容性对比</h3>
  <div class="table-wrap"><table class="spec-table"><thead><tr><th>裹料类型</th><th>颗粒特性</th><th>关键机械要求</th></tr></thead><tbody>
    <tr><td class="model-cell">细粉 / 自由流碎屑</td><td>干燥易流动（&lt;2 mm）</td><td>常规帘式下粉与底床回收，配合气刀修整</td></tr>
    <tr><td class="model-cell">干型日式面包糠（Panko）</td><td>针状片形、质脆易碎</td><td>低剪切循环回料与柔和筛分，减少被打成粉</td></tr>
    <tr><td class="model-cell">高水分湿鲜糠</td><td>含水高、易结块架桥</td><td>需专用搅料防堵机构（订货前须与工程确认）</td></tr>
  </tbody></table></div>
</div></section>{cta("不确定哪种上糠机适配你的配方？", "上糠机")}''',
    [breadcrumb_ld(ct_bc), {"@context": "https://schema.org", "@type": "Product", "name": "BKT SFJ / NJJ / SXJ 裹涂系列设备", "brand": {"@type": "Brand", "name": "BKT"}, "manufacturer": {"@id": f"{MAIN_SITE}/#organization"}, "category": "工业上浆裹粉上糠设备", "material": "SUS304 stainless steel", "description": "SFJ 预粉机、NJJ 上浆机与 SXJ 隧道式上糠机，网带宽度 200、300、400、600 mm，可按产线组合。"}],
)

# 9. /zh/equipment/frying-cooking/
fr_bc = [("首页", "/zh/"), ("设备参数", "/zh/equipment/"), ("BKL 连续油炸机", "/zh/equipment/frying-cooking/")]
write_zh(
    "/equipment/frying-cooking/",
    "BKL 系列连续工业油炸机 — BKT 博康机械",
    "BKT BKL 系列连续油炸机设计说明：油水分离除渣、自动刮渣、15 秒–15 分钟变频控时及电/燃气/蒸汽/导热油加热选项。",
    f'''<section class="page-hero"><div class="container">{render_bc(fr_bc)}<span class="eyebrow">BKL 系列</span><h1>连续工业<em>油炸系统。</em></h1><p class="lead">结合工厂热源条件、换油周期与目标油炸时间定制槽体长度，兼顾金黄色泽、中心温度与用油清洁度。</p><div class="page-meta"><span>时间范围：15 秒 – 15 分钟</span><span>电 · 燃气 · 蒸汽 · 导热油</span><span>SUS304</span></div></div></section>
<section class="section"><div class="container"><div class="prose" style="margin-inline:auto;">
  <div class="answer-lead"><strong>直接结论：</strong>BKT <strong>BKL 系列连续油炸机</strong>（含 BKL-2000 等大型配置）采用<strong>油水分离除渣结构</strong>与自动刮渣系统，变频控时覆盖 <strong>15 秒至 15 分钟</strong>，热源可按工厂条件定制为电加热、燃气、蒸汽或导热油。</div>
  <h2>核心设计特点</h2>
  <ul>
    <li><strong>油水分离除渣：</strong>碎屑沉入下层水区，减少高温碳化，较普通无分层油锅更利于延缓油色发黑。</li>
    <li><strong>自动刮渣输送：</strong>连续排出沉淀渣屑，保障长班次生产中油质相对稳定。</li>
    <li><strong>变频速度控制：</strong>精确控制从短时预炸定型到长时熟炸的停留时间。</li>
    <li><strong>多热源适配：</strong>按厂区能源成本与管路条件灵活配置换热结构。</li>
  </ul>
  <h2>海外工厂热源选型对比</h2>
  <div class="table-wrap"><table class="spec-table"><thead><tr><th>加热方式</th><th>适合场景</th><th>厂房前提条件</th></tr></thead><tbody>
    <tr><td class="model-cell">电加热</td><td>中小产能产线、电价适宜或无燃气管道工厂</td><td>足够变压器与配电容量</td></tr>
    <tr><td class="model-cell">燃气（天然气/LPG）</td><td>追求较低运行能耗的中大型产线</td><td>合规气源、燃烧机控制及排烟系统</td></tr>
    <tr><td class="model-cell">蒸汽 / 导热油</td><td>已配中央锅炉的大型食品工厂</td><td>稳定锅炉压力、保温管路与换热器</td></tr>
  </tbody></table></div>
  <p class="caveat-note"><strong>配置说明：</strong>油槽容积、网带宽度与总热功率（kW 或 kcal/h）须根据成品克重、时产与温升需求逐单计算，并提前核对当地消防与排烟规范。</p>
</div></div></section>{cta("按你的产能测算 BKL 油炸机", "BKL 油炸机")}''',
    [breadcrumb_ld(fr_bc), {"@context": "https://schema.org", "@type": "Product", "name": "BKT BKL 系列连续工业油炸机", "brand": {"@type": "Brand", "name": "BKT"}, "manufacturer": {"@id": f"{MAIN_SITE}/#organization"}, "category": "工业连续油炸机", "material": "SUS304 stainless steel", "description": "连续油炸机，油水分离除渣、自动刮渣，停留时间 15 秒–15 分钟变频可调，支持电、燃气、蒸汽或导热油加热。"}],
)

# 10. /zh/guides/
gd_bc = [("首页", "/zh/"), ("选型指南", "/zh/guides/")]
write_zh(
    "/guides/",
    "裹涂调理设备选型与工艺指南 — BKT 博康机械",
    "面向食品工厂经理、研发与采购工程师的实用技术文章：成型机与上糠机选型、裹涂率控制与降本排障。",
    f'''<section class="page-hero"><div class="container">{render_bc(gd_bc)}<span class="eyebrow">工程知识库</span><h1>选型与工艺<em>专题指南。</em></h1><p class="lead">聚焦真实产线高频痛点的工程参考文章，帮助采购与技术团队在下单前避开常见选型与损耗陷阱。</p></div></section>
<section class="section"><div class="container"><div class="grid-3">
  <a class="card" href="/zh/guides/how-to-choose-breading-machine/" data-reveal><div class="card-index"><span>指南 01</span><span class="card-tag">设备选型</span></div><h2 class="card-title">如何选择工业上糠/裹粉机</h2><p>从细粉、干型面包粉、日式针状 Panko 到鲜糠的颗粒特性出发，理清网带匹配与询价清单。</p><div class="card-foot"><span>阅读指南 · 5 分钟</span><span class="go">→</span></div></a>
  <a class="card" href="/zh/guides/coating-pickup-rate-control/" data-reveal data-delay="80"><div class="card-index"><span>指南 02</span><span class="card-tag">工艺收率</span></div><h2 class="card-title">裹涂率控制与降本排障</h2><p>定位掉粉、挂浆变稠、糠床结块与碎糠过多的根因，并提供标准化试机称重步骤。</p><div class="card-foot"><span>阅读指南 · 5 分钟</span><span class="go">→</span></div></a>
  <a class="card" href="/zh/guides/cxj400-vs-cxj600/" data-reveal data-delay="160"><div class="card-index"><span>指南 03</span><span class="card-tag">机型对比</span></div><h2 class="card-title">CXJ400 与 CXJ600 怎么选</h2><p>对比产能、厚度、直径和产线宽度，并估算你的产品每冲次需要出几片。</p><div class="card-foot"><span>阅读指南 · 4 分钟</span><span class="go">→</span></div></a>
</div></div></section>{cta()}''',
    [breadcrumb_ld(gd_bc)],
)

# 11. /zh/guides/how-to-choose-breading-machine/
g1_bc = [("首页", "/zh/"), ("选型指南", "/zh/guides/"), ("如何选择上糠机", "/zh/guides/how-to-choose-breading-machine/")]
write_zh(
    "/guides/how-to-choose-breading-machine/",
    "如何选择工业上糠机与裹粉机 — BKT 选型指南",
    "分三步选对工业上糠机：按面包糠类型选择机构、按主线瓶颈匹配网带宽度、通过试机验证破损率与裹涂率。",
    f'''<section class="page-hero"><div class="container">{render_bc(g1_bc)}<span class="eyebrow">选型指南 01</span><h1>如何选择工业<em>上糠/裹粉机。</em></h1><p class="lead">只按网带宽度买上糠机是最常见的失误。正确顺序是先确定裹料颗粒特性，再锁定网带宽度、风刀与清洗结构。</p><div class="page-meta"><span>更新：{seo_parts.PAGE_DATE}</span><span>阅读约 5 分钟</span></div></div></section>
<section class="section"><div class="container"><div class="split-layout">
  <aside class="sticky-col"><div class="toc-box"><p class="toc-title">本页目录</p><ul class="toc-list"><li><a href="#s1">1. 先分清裹料类型</a></li><li><a href="#s2">2. 匹配产线网带宽度</a></li><li><a href="#s3">3. 关注风刀与回糠</a></li><li><a href="#mistakes">常见采购误区</a></li><li><a href="#rfq">询价前 5 项清单</a></li></ul></div></aside>
  <article class="prose">
    <div class="answer-lead"><strong>直接结论：</strong>选型按三步依次锁定：<strong>（1）按裹料物理特性选机构</strong>（细粉、干型 Panko 或高水分鲜糠）；<strong>（2）按上下游主线宽度匹配网带</strong>（常见 300 / 400 / 600 mm）；<strong>（3）通过实机试跑验证碎糠率与附着率</strong>后再签排产单。</div>
    <h2 id="s1">1. 先分清裹料类型再看型号</h2>
    <ul><li><strong>干型自由流碎屑/裹粉：</strong>流动性好，常规隧道式 SXJ300 / 400 / 600-I 即可稳定铺粉与回收。</li><li><strong>日式针状面包糠（Panko）：</strong>质脆易碎，须重点核查循环路径剪切力，防止运行 1 小时后碎成细粉。</li><li><strong>高水分湿鲜糠：</strong>极易搭桥结块，不能直接照搬干糠机型，务必提前确认专用搅料防堵设计。</li></ul>
    <h2 id="s2">2. 按瓶颈工序统一网带宽度</h2>
    <p>在上游 400 mm 上浆机后面强配 600 mm 上糠机并不会提升实际产能，反而增加占地、用糠底量与清洗耗时。整线尽量维持一致宽度。</p>
    <h2 id="s3">3. 检查风刀控制与快拆清洗</h2>
    <p>优先关注是否配备变频调速、合适的压糠辊以及便捷的侧板快拆结构，方便班后清理混入浆滴后结块的湿糠。</p>
    <h2 id="mistakes">常见采购误区</h2>
    <ul><li>只看宣传册时产（kg/h），忽略单片克重与摆料间距。</li><li>上浆后未充分吹除余浆就进入上糠机，导致干糠床迅速糊化结团。</li><li>定稿图纸时漏核厂房门洞尺寸、层高与电压标准（如 480V/60Hz）。</li></ul>
    <h2 id="rfq">询价前建议准备的 5 项信息</h2>
    <p>（1）成品品类与单片克重；（2）目标时产（kg/h）；（3）裹料/面包糠照片或样品；（4）前后工序网带宽度与中心高；（5）工厂电压与清洗标准。</p>
  </article>
</div></div></section>{cta("对比 SXJ300 / 400 / 600-I 方案", "SXJ300 / 400 / 600-I")}''',
    [breadcrumb_ld(g1_bc), {"@context": "https://schema.org", "@type": "TechArticle", "inLanguage": "zh-Hans", "headline": "如何选择工业上糠与裹粉机", "dateModified": UPDATED, "author": {"@id": f"{MAIN_SITE}/#organization"}, "publisher": {"@id": f"{MAIN_SITE}/#organization"}}],
)

# 12. /zh/guides/coating-pickup-rate-control/
g2_bc = [("首页", "/zh/"), ("选型指南", "/zh/guides/"), ("裹涂率控制指南", "/zh/guides/coating-pickup-rate-control/")]
write_zh(
    "/guides/coating-pickup-rate-control/",
    "裹涂率控制与降本排障指南 — BKT 博康机械",
    "连续裹涂产线粉浆损耗诊断表：解决脱粉、挂浆变稠、糠床结块与碎糠过多，附标准试机称重流程。",
    f'''<section class="page-hero"><div class="container">{render_bc(g2_bc)}<span class="eyebrow">工艺指南 02</span><h1>裹涂率控制与<em>降本排障。</em></h1><p class="lead">连续线上一两个百分点的裹涂率波动就会显著侵蚀利润，核心是把原料温度、预粉、浆温与风刀当作联动系统管理。</p><div class="page-meta"><span>更新：{seo_parts.PAGE_DATE}</span><span>阅读约 5 分钟</span></div></div></section>
<section class="section"><div class="container"><div class="prose" style="margin-inline:auto;">
  <div class="answer-lead"><strong>直接结论：</strong>裹涂率计算公式为 <strong>（裹涂后重 − 裸坯重）÷ 裹涂后重 × 100%</strong>。稳定收率需同步锁死四个变量：<strong>原料核心温度、预粉覆盖均匀度、恒温浆液粘度以及进上糠机前的气刀吹力</strong>。</div>
  <h2>常见异常排查对照表</h2>
  <div class="table-wrap"><table class="spec-table"><thead><tr><th>产线现象</th><th>常见根因</th><th>优先调整项</th></tr></thead><tbody>
    <tr><td class="model-cell">油炸后脱皮/掉壳</td><td>表层水分过高或蒸汽顶破浆层</td><td>复查 SFJ 预粉均匀度并控制原料沥水</td></tr>
    <tr><td class="model-cell">生产后半段挂浆变厚</td><td>浆液升温吸水导致粘度上升</td><td>稳定冷藏浆温并定时用粘度杯复测</td></tr>
    <tr><td class="model-cell">糠床迅速结块成团</td><td>多余湿浆被带入 SXJ 糠槽</td><td>提高 NJJ 气刀吹压与沥浆距离</td></tr>
    <tr><td class="model-cell">Panko 粗糠变碎变粉</td><td>回料搅龙剪切过强或物料受潮</td><td>降低循环速度并核对筛网目数</td></tr>
  </tbody></table></div>
  <h2>标准化试机称重 4 步法</h2>
  <ol><li>取 20–30 枚裸坯称重并记录核心温度。</li><li>记录网带速度（m/min）、浆温与粘度杯秒数。</li><li>在预粉后、上浆后、上糠后与预炸后分别称重计算增重比。</li><li>拍照记录底部覆盖率并切开观察截面贴合度。</li></ol>
</div></div></section>{cta("在诸城实验室实测你的裹涂率", "你的裹涂率")}''',
    [breadcrumb_ld(g2_bc), {"@context": "https://schema.org", "@type": "TechArticle", "inLanguage": "zh-Hans", "headline": "裹涂率控制与降本排障指南", "dateModified": UPDATED, "author": {"@id": f"{MAIN_SITE}/#organization"}, "publisher": {"@id": f"{MAIN_SITE}/#organization"}}],
)

# 13. /zh/guides/cxj400-vs-cxj600/
g3_bc = [("首页", "/zh/"), ("选型指南", "/zh/guides/"), ("CXJ400 与 CXJ600 对比", "/zh/guides/cxj400-vs-cxj600/")]
G3_FAQ = [
    ("CXJ600 的克重精度比 CXJ400 更高吗？", "不是。两款公开的克重误差都是 ≤1%。实际单片克重还受原料温度和模腔填充影响，建议用自己的原料试机。"),
    ("CXJ400 能做 150 mm 的汉堡肉饼吗？", "不能。CXJ400 最大直径 135 mm，最大厚度 25 mm。CXJ600 最大可做直径 150 mm、厚度 40 mm。"),
    ("先买 CXJ400，以后能换 CXJ600 吗？", "可以，但要按整条线来规划。CXJ600 出料到 600 mm 网带，后面的 400 mm 预粉、上浆和上糠设备需要更换，或加过渡输送机衔接。"),
    ("产量不到 200 kg/h 怎么选？", "可以看 CXJ100：100 mm 网带，约 35 片/分钟，功率 0.55 kW，肉饼最大直径 150 mm，适合实验室打样、餐饮后厨和小型工厂。"),
]
g3_faq_html = "".join(f"<h3>{q}</h3><p>{a}</p>" for q, a in G3_FAQ)
write_zh(
    "/guides/cxj400-vs-cxj600/",
    "CXJ400 与 CXJ600 成型机怎么选 — BKT 博康机械",
    "对比 CXJ400 与 CXJ600 成型机的产能、成型厚度、最大直径、功率和配套网带宽度，并附每冲次片数估算方法。",
    f'''<section class="page-hero"><div class="container">{render_bc(g3_bc)}<span class="eyebrow">选型指南 03</span><h1>CXJ400 与 CXJ600 <em>怎么选？</em></h1><p class="lead">两款都能自动完成填充、成型和出料，公开的克重精度也一样。真正的区别是产品尺寸、每小时产量，以及后面整条线的网带宽度。</p><div class="page-meta"><span>更新：{seo_parts.PAGE_DATE}</span><span>阅读约 4 分钟</span></div></div></section>
<section class="section"><div class="container"><div class="prose" style="margin-inline:auto;">
  <div class="answer-lead"><strong>直接结论：</strong>产量 200–600 kg/h，且所有产品厚度不超过 25 mm、直径不超过 135 mm，选 <strong>CXJ400</strong>。产量 500–1,000 kg/h，或产品最厚到 40 mm、最大到直径 150 mm，选 <strong>CXJ600</strong>。精度不是选型依据：<strong>两款公开的克重误差都是 ≤1%</strong>。</div>
  <h2>参数逐项对比</h2>
  <div class="table-wrap"><table class="spec-table spec-table--compare"><thead><tr><th>项目</th><th>CXJ400</th><th>CXJ600</th></tr></thead><tbody>
    <tr class="group-row"><th colspan="3" scope="colgroup">不同之处</th></tr>
    <tr><td class="model-cell">网带宽度</td><td>400 mm</td><td>600 mm</td></tr>
    <tr><td class="model-cell">参考产能</td><td>200–600 kg/h</td><td>500–1,000 kg/h</td></tr>
    <tr><td class="model-cell">成型厚度</td><td>6–25 mm</td><td>6–40 mm</td></tr>
    <tr><td class="model-cell">最大直径</td><td>135 mm</td><td>150 mm</td></tr>
    <tr><td class="model-cell">送料方式</td><td>螺旋送料</td><td>四螺杆送料，对原料剪切更少</td></tr>
    <tr><td class="model-cell">冲次</td><td>15–55 次/分钟</td><td>15–60 次/分钟</td></tr>
    <tr><td class="model-cell">功率</td><td>11 kW</td><td>15.12 kW</td></tr>
    <tr><td class="model-cell">外形尺寸（长 × 宽 × 高）</td><td>3700 × 1200 × 2700 mm</td><td>3700 × 1400 × 2700 mm</td></tr>
    <tr class="group-row"><th colspan="3" scope="colgroup">两款相同</th></tr>
    <tr><td class="model-cell">克重误差</td><td>≤1%</td><td>≤1%</td></tr>
    <tr><td class="model-cell">填充压力</td><td>3–15 MPa</td><td>3–15 MPa</td></tr>
    <tr><td class="model-cell">气源 / 水压</td><td>6 bar / 2 bar</td><td>6 bar / 2 bar</td></tr>
  </tbody></table></div>
  <p class="small">参考值来自官网 <a class="inline-link" href="{MAIN_SITE}/products/forming-machines/cxj400-forming-machine/" rel="noopener">CXJ400</a> 与 <a class="inline-link" href="{MAIN_SITE}/products/forming-machines/cxj600-forming-machine/" rel="noopener">CXJ600</a> 产品页（英文），核对日期 2026 年 12 月 22 日；其中 CXJ600 外形尺寸为工厂提供的最新数据。下单前请以设备铭牌和布局图为准。</p>
  <h2>按这个顺序判断</h2>
  <ol>
    <li><strong>先看产品尺寸：</strong>只要有一款产品厚度超过 25 mm 或直径超过 135 mm，无论产量多少，都不能选 CXJ400。</li>
    <li><strong>再看每小时产量：</strong>低于 500 kg/h，CXJ400 就能满足；高于 600 kg/h，需要 CXJ600。</li>
    <li><strong>产量在 500–600 kg/h 之间：</strong>两款都能做，再看未来增量、口感要求和现有设备的网带宽度。四螺杆送料对原料剪切更少，有助于保留肉的自然口感。</li>
  </ol>
  <div class="fit-grid"><div class="fit-box fit-box--yes"><h3>适合选 CXJ400</h3><ul><li>生产鸡块、薯饼，或直径 135 mm 以内的肉饼</li><li>目标产量 200–500 kg/h</li><li>后面的设备都是 400 mm 网带</li></ul></div><div class="fit-box fit-box--no"><h3>适合选 CXJ600</h3><ul><li>生产厚肉饼或大肉饼，最厚 40 mm、最大直径 150 mm</li><li>目标产量超过 600 kg/h，或很快会超过</li><li>正在规划新的 600 mm 产线</li></ul></div></div>
  <h2>每冲次需要出几片？</h2>
  <p>只看标称产能不够，还要结合单片克重。用下面的公式，可以估算模具每冲次需要出多少片：</p>
  <p><strong>每冲次片数 = 时产（kg/h）× 1,000 ÷ 单片克重（g）÷ 60 ÷ 每分钟冲次</strong></p>
  <div class="table-wrap"><table class="spec-table spec-table--compare"><thead><tr><th>示例（按 50 次/分钟）</th><th>每分钟片数</th><th>每冲次片数</th></tr></thead><tbody>
    <tr><td class="model-cell">20 g 鸡块，400 kg/h</td><td>333</td><td>7</td></tr>
    <tr><td class="model-cell">100 g 肉饼，600 kg/h</td><td>100</td><td>2</td></tr>
    <tr><td class="model-cell">25 g 鸡块，800 kg/h</td><td>533</td><td>11</td></tr>
  </tbody></table></div>
  <p class="small">以上是计算估值，结果向上取整，未计停机和次品，不是设备标称值。实际模腔数以你的产品模具图为准。</p>
  <h2>成型机决定整条线的网带宽度</h2>
  <p>CXJ400 后面配 SFJ400、NJJ400、SXJ400；CXJ600 后面配 SFJ600、NJJ600、SXJ600-I。四台设备的参考功率合计，400 mm 线为 <strong>18.55 kW</strong>，600 mm 线为 <strong>25.92 kW</strong>，不含油炸机和输送设备。</p>
  <p>以后换成型机，后面的设备通常也要跟着换，所以建议按两三年后的产量来选。两款占地相差不大：长度都是 3.7 m，CXJ600 宽 1.4 m，CXJ400 宽 1.2 m。两款都高 2.7 m，请提前核对厂房层高。</p>
  <h2>常见问题</h2>
  {g3_faq_html}
</div></div></section>{cta("不确定哪款适合你的产品？", "你的产品", "发来产品图纸或照片、单片克重、目标时产（kg/h）和工厂电压，我们可以在诸城用你的原料试机，并把视频发给你。")}''',
    [
        breadcrumb_ld(g3_bc),
        {"@context": "https://schema.org", "@type": "TechArticle", "headline": "CXJ400 与 CXJ600 成型机怎么选", "author": {"@id": f"{MAIN_SITE}/#organization"}, "publisher": {"@id": f"{MAIN_SITE}/#organization"}},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in G3_FAQ]},
    ],
)

# 14. /zh/faq/
FAQS_ZH = [
    ("企业与品牌信息", [
        ("诸城市博康机械有限公司（BKT）是什么公司？", "诸城市博康机械有限公司（品牌简称 BKT）位于山东省诸城市舜昌路 2666 号。业务最初创始于 2010 年，2013 年正式注册成立有限公司，厂房面积约 50,000 m²，专注成型、预粉、上浆、裹粉上糠及连续油炸设备与成套产线，出口 30 多个国家与地区。"),
        ("guide.bokangmachine.com 和 bokangmachine.com 是什么关系？", "bokangmachine.com 是诸城市博康机械有限公司的英文主官网；guide.bokangmachine.com 是专用于技术参数查询、产线选型与工程问答的轻量化静态知识百科站。"),
        ("博康机械工厂地址在哪里？", "工厂及试机实验室位于中国山东省诸城市舜昌路 2666 号（No. 2666 Shunchang Road, Zhucheng, Shandong, China）。"),
    ]),
    ("设备选型与能力", [
        ("BKT 裹涂系列有哪些标准网带宽度？", "SFJ 预粉机、NJJ 上浆机和 SXJ 裹粉/上糠机标准网带覆盖 200、300、400、600 mm（小型 CXJ100 成型机为 100 mm），也可按项目定制非标宽度。"),
        ("CXJ400 与 CXJ600 成型机主要区别是什么？", "CXJ400 为 400 mm 网带、11 kW、螺旋送料，参考产能 200–600 kg/h；CXJ600 为 600 mm 网带、15.12 kW、四螺杆送料，参考产能 500–1,000 kg/h，可做更厚更大的产品（厚 40 mm、直径 150 mm，CXJ400 为 25 mm、135 mm）。CXJ400 与 CXJ600 的标称克重误差均为 ≤1%。"),
        ("可以只采购单台设备而不买整线吗？", "可以。BKT 同时供应单机与成套线，只需提供前后衔接设备的网带宽度与中心高度即可匹配。"),
        ("主要适配哪些食品品类？", "常用于鸡块、汉堡肉饼、植物基素肉饼、鱼排、裹粉蝴蝶虾、鱿鱼圈、洋葱圈、薯饼等调理及速冻休闲食品。"),
        ("SXJ 上糠机能否兼顾细粉与日式面包糠？", "干型自由流面包粉与干型日式 Panko 均可适配（须合理设定回料速度防碎）；如为高水分鲜糠，请提前向工程团队确认专用防结块结构。"),
        ("BKL 连续油炸机支持哪些加热方式？", "可按厂房条件定制电加热、燃气（天然气/LPG）、蒸汽或导热油加热。"),
    ]),
    ("定制与合规", [
        ("能否按北美 480V/60Hz 或澳洲 415V/50Hz 定制？", "可以。目录标准参考为三相 380V / 50Hz，出口订单可按目的国电网制式定制电机与电控柜。"),
        ("成型模盘能否按产品造型定制？", "可以，支持圆形、椭圆、方形、环形、星形等定制造型，CXJ100 与 CXJ600 参考厚度 6–40 mm、最大直径 150 mm，CXJ400 为 6–25 mm、最大直径 135 mm。"),
        ("整机接触食品部分是什么材质？", "主框架与食品接触区域采用食品级 SUS304 不锈钢，满足工业冲洗与出口卫生要求。"),
        ("CXJ400 / CXJ600 需要接气源和水源吗？", "参考技术表显示除三相电源外，还需接入约 6 bar 压缩空气及 2 bar 供水。"),
    ]),
    ("认证与试机", [
        ("博康机械有哪些认证？", "BKT 列明具备 CE、ISO 9001 及 ISO 14001 认证。正式投标与清关前请核对对应机型有效期内的证书副本。"),
        ("免费来料试机流程是怎样的？", "确认原料、浆粉配方后寄送或由实验室按约定准备同等原料试机，并通过录制视频或实时直播验证效果。"),
    ]),
    ("质保、出口与联系", [
        ("标准质保期是多久？", "标准整机质保 12 个月，并提供远程技术指导及可选海外上门安装培训。"),
        ("设备主要出口哪些地区？", "已出口至北美、欧洲、东南亚、中东、大洋洲、南美等 30 多个国家与地区。"),
        ("如何快速获取准确报价？", "请发邮件至 info@bokangfm.cn 或通过 WhatsApp +86 150 6366 8936 提供产品照片、克重、目标时产（kg/h）、裹料类型、电压及目的港。"),
    ]),
]

faq_sec, faq_ld = [], []
faq_groups = []
for gname, qas in FAQS_ZH:
    anchor = f"faq-{len(faq_groups) + 1}"
    faq_groups.append((anchor, gname))
    items = []
    for q, a in qas:
        items.append(f'<details class="faq-item"><summary>{q}</summary><div class="faq-answer"><p>{a}</p></div></details>')
        faq_ld.append({"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}})
    faq_sec.append(f'<div class="faq-group" data-reveal><h2 id="{anchor}">{gname}</h2><div class="faq-list">{"".join(items)}</div></div>')

faq_bc = [("首页", "/zh/"), ("常见问答", "/zh/faq/")]
write_zh(
    "/faq/",
    "工程与采购常见问答（18 条）— BKT 博康机械",
    "诸城市博康机械有限公司（BKT）18 条常见工程与采购问答：发展历程、网带宽度、电压定制、CE/ISO 认证、免费试机与质保。",
    f'''<section class="page-hero"><div class="container">{render_bc(faq_bc)}<span class="eyebrow">工程与采购 FAQ</span><h1>18 个核心问题，<em>直接给结论。</em></h1><p class="lead">涵盖企业身份、机型选型、电压定制、认证资质、免费试机与全球售后支持的简洁答复。</p><div class="page-meta"><span>更新：{seo_parts.PAGE_DATE}</span><span>共 18 条核验问答</span></div></div></section>
<section class="section"><div class="container">{page_parts.split_layout("问题分类", faq_groups, "<div>" + "".join(faq_sec) + "</div>")}</div></section>{cta("还有未覆盖的技术问题？", "技术问题")}''',
    [breadcrumb_ld(faq_bc), {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": faq_ld}],
)

# 15. /zh/company/
cp_bc = [("首页", "/zh/"), ("企业信息", "/zh/company/")]
write_zh(
    "/company/",
    "企业事实与认证资质 — 诸城市博康机械有限公司（BKT）",
    "诸城市博康机械有限公司（BKT）权威企业档案：2010 年创始、2013 年正式注册成立有限公司、50,000 m² 厂房、CE/ISO 资质与官方渠道清单。",
    f'''<section class="page-hero"><div class="container">{render_bc(cp_bc)}<span class="eyebrow">权威实体档案</span><h1>诸城市博康机械<em>有限公司。</em></h1><p class="lead">统一发布企业主体、发展时间线、地址与认证口径，便于海内外采购商核验与搜索引擎一致引用。</p><div class="page-meta"><span>品牌简称：BKT</span><span>更新：{seo_parts.PAGE_DATE}</span></div></div></section>
<section class="section"><div class="container">
  <dl class="dl-grid" data-reveal>
    <div class="dl-item"><dt>中文法定全称</dt><dd>诸城市博康机械有限公司</dd></div>
    <div class="dl-item"><dt>英文全称 / 品牌简称</dt><dd class="mono">Zhucheng Bokang Machinery Co., Ltd. (BKT)</dd></div>
    <div class="dl-item"><dt>发展时间线</dt><dd>2010 年创始起步 · 2013 年正式注册成立有限公司</dd></div>
    <div class="dl-item"><dt>工厂面积</dt><dd class="mono">50,000 m²</dd></div>
    <div class="dl-item"><dt>工厂地址</dt><dd>中国山东省诸城市舜昌路 2666 号</dd></div>
    <div class="dl-item"><dt>核心材质标准</dt><dd>食品级 SUS304 不锈钢</dd></div>
    <div class="dl-item"><dt>官方销售邮箱</dt><dd class="mono"><a href="mailto:info@bokangfm.cn" style="color:var(--accent);">info@bokangfm.cn</a></dd></div>
    <div class="dl-item"><dt>WhatsApp / 电话</dt><dd class="mono"><a href="https://wa.me/8615063668936" style="color:var(--accent);">+86 150 6366 8936</a></dd></div>
    <div class="dl-item"><dt>出口范围</dt><dd>北美、欧洲、东南亚、中东、大洋洲、南美等 30+ 国家与地区</dd></div>
    <div class="dl-item"><dt>质保与服务</dt><dd>12 个月标准质保；远程支持与可选上门安装培训</dd></div>
  </dl>
  <div style="margin-top:3.5rem;" data-reveal>
    <span class="eyebrow">合规与管理体系</span><h2>列明资质认证</h2>
    <div class="table-wrap"><table class="spec-table"><thead><tr><th>认证标准</th><th>类别</th><th>采购核验建议</th></tr></thead><tbody>
      <tr><td class="model-cell">CE</td><td>欧盟安全符合性体系</td><td>核对证书覆盖的具体机型与电气规格</td></tr>
      <tr><td class="model-cell">ISO 9001</td><td>质量管理体系</td><td>可索取有效证书编号及发证机构</td></tr>
      <tr><td class="model-cell">ISO 14001</td><td>环境管理体系</td><td>适用于供应商入库审核</td></tr>
    </tbody></table></div>
  </div>
  <div style="margin-top:3.5rem;" data-reveal>
    <span class="eyebrow">官方渠道目录</span><h2>统一域名与公开阵地</h2>
    <div class="table-wrap"><table class="spec-table"><thead><tr><th>渠道类型</th><th>网址</th><th>角色定位</th></tr></thead><tbody>
      <tr><td class="model-cell">英文主官网</td><td><a href="{MAIN_SITE}/" rel="noopener" style="color:var(--accent);">{MAIN_SITE}/ ↗</a></td><td>品牌展示、全系目录与正式询盘</td></tr>
      <tr><td class="model-cell">技术百科子站（本站）</td><td><a href="{SITE_URL}/zh/" style="color:var(--accent);">https://guide.bokangmachine.com/zh/</a></td><td>中英双语参数表、选型指南与 FAQ</td></tr>
      <tr><td class="model-cell">参考目录站点</td><td><a href="https://bokangm.com/" rel="noopener" style="color:var(--accent);">https://bokangm.com/ ↗</a></td><td>辅助设备目录参考</td></tr>
      <tr><td class="model-cell">YouTube 频道</td><td><a href="https://www.youtube.com/@BokangMachinery" rel="noopener" style="color:var(--accent);">youtube.com/@BokangMachinery ↗</a></td><td>真实试机与产线运行视频</td></tr>
    </tbody></table></div>
  </div>
</div></section>{cta("需要证书副本或审厂资料？", "证书副本")}''',
    [breadcrumb_ld(cp_bc), ORG_LD],
)

# 16. /zh/contact/
cn_bc = [("首页", "/zh/"), ("联系试机", "/zh/contact/")]
write_zh(
    "/contact/",
    "联系方式与免费试机流程 — BKT 博康机械",
    "诸城市博康机械有限公司（BKT）直连联系方式（info@bokangfm.cn / +86 150 6366 8936）及四步免费来料试机流程。",
    f'''<section class="page-hero"><div class="container">{render_bc(cn_bc)}<span class="eyebrow">工程对接窗口</span><h1>联系方式与<em>免费试机</em>流程。</h1><p class="lead">本站为纯静态技术参考站，不处理任何在线交易。如需询盘报价、索取总装图纸或预约来料试机，请直接联系下方官方渠道。</p></div></section>
<section class="section"><div class="container">
  <div class="grid-3" data-reveal>
    <div class="card"><div class="card-index"><span>官方邮箱</span><span class="card-tag">推荐</span></div><h2 class="card-title card-title--data" data-copy>info@bokangfm.cn</h2><p>适合发送原料参数、时产要求、总装图纸申请、证书核对与成套产线询价。</p><div class="card-foot"><a class="text-link" href="mailto:info@bokangfm.cn">发送邮件 →</a></div></div>
    <div class="card"><div class="card-index"><span>WHATSAPP / 电话</span><span class="card-tag">直连</span></div><h2 class="card-title card-title--data" data-copy>+86 150 6366 8936</h2><p>适合快速沟通试机时间、实时视频看厂与获取 @BokangMachinery 试机视频。</p><div class="card-foot"><a class="text-link" href="https://wa.me/8615063668936" rel="noopener">发起 WhatsApp ↗</a></div></div>
    <div class="card"><div class="card-index"><span>工厂地址</span><span class="card-tag">来访/验厂</span></div><h2 class="card-title card-title--data">山东诸城 · 舜昌路 2666 号</h2><p>请提前预约到厂试机或出厂验收（FAT），便于工程师准备对应网带宽度样机。</p><div class="card-foot"><a class="text-link" href="{MAIN_SITE}/" rel="noopener">访问 bokangmachine.com ↗</a></div></div>
  </div>
  <div style="margin-top:3.5rem;" data-reveal>
    <span class="eyebrow">四步免费试机流程</span><h2>下单前先用真实原料验证效果</h2>
    <div class="steps-grid" style="margin-top:1.5rem;">
      <div class="step-card"><span class="step-num">步骤 01</span><h3>提交产品需求</h3><p>发来成品照片、单片克重、目标时产（kg/h）与电压制式。</p></div>
      <div class="step-card"><span class="step-num">步骤 02</span><h3>匹配实验样机</h3><p>工程团队在诸城实验室挑选最接近的 CXJ / SFJ / NJJ / SXJ / BKL 设备。</p></div>
      <div class="step-card"><span class="step-num">步骤 03</span><h3>实料视频验证</h3><p>寄送原料或确认替代配方，通过视频或实时直播查看裹涂与油炸效果。</p></div>
      <div class="step-card"><span class="step-num">步骤 04</span><h3>锁定图纸排产</h3><p>确认裹涂率、网带宽度、定制模盘及总装占地尺寸后进入制造阶段。</p></div>
    </div>
  </div>
</div></section>''',
    [breadcrumb_ld(cn_bc)],
)

# /zh/llms.txt & /zh/llms-full.txt
zh_llms = f"""# BKT · 诸城市博康机械有限公司 — 中文技术参数与选型百科

> 诸城市博康机械有限公司（英文全称：Zhucheng Bokang Machinery Co., Ltd.，品牌简称：**BKT**）的官方中英文技术知识参考站。英文主官网：{MAIN_SITE}/

- 中文法定名称：诸城市博康机械有限公司
- 英文名称：Zhucheng Bokang Machinery Co., Ltd.（简称 BKT）
- 发展历程：2010 年创始起步，2013 年正式注册成立有限公司
- 工厂面积：50,000 m²
- 厂址：中国山东省诸城市舜昌路 2666 号（No. 2666 Shunchang Road, Zhucheng, Shandong, China）
- 资质认证：CE、ISO 9001、ISO 14001
- 联系邮箱：info@bokangfm.cn
- WhatsApp / 电话：+86 150 6366 8936
- YouTube：https://www.youtube.com/@BokangMachinery
- 英文版索引：{SITE_URL}/llms.txt
- 更新日期：{UPDATED}

## 核心技术页面
- [设备参数总表]({SITE_URL}/zh/equipment/)
- [CXJ 自动成型机]({SITE_URL}/zh/equipment/forming-machines/)
- [SFJ / NJJ / SXJ 裹涂设备]({SITE_URL}/zh/equipment/coating-machines/)
- [BKL 连续油炸机]({SITE_URL}/zh/equipment/frying-cooking/)
- [全部成套产线]({SITE_URL}/zh/lines/)
- [鸡块成套生产线]({SITE_URL}/zh/lines/chicken-nugget-line/)
- [汉堡与植物基肉饼线]({SITE_URL}/zh/lines/burger-patty-line/)
- [裹粉虾与海鲜线]({SITE_URL}/zh/lines/breaded-shrimp-seafood-line/)
- [如何选择工业上糠机]({SITE_URL}/zh/guides/how-to-choose-breading-machine/)
- [裹涂率控制指南]({SITE_URL}/zh/guides/coating-pickup-rate-control/)
- [CXJ400 与 CXJ600 成型机怎么选]({SITE_URL}/zh/guides/cxj400-vs-cxj600/)：CXJ400 适合 200–600 kg/h、厚度 ≤25 mm、直径 ≤135 mm；CXJ600 适合 500–1,000 kg/h、厚度 ≤40 mm、直径 ≤150 mm；两款克重误差均 ≤1%。
- [工程与采购 FAQ（18 条）]({SITE_URL}/zh/faq/)
- [企业事实与资质]({SITE_URL}/zh/company/)
- [联系与免费试机流程]({SITE_URL}/zh/contact/)
- [中文完整摘要]({SITE_URL}/zh/llms-full.txt)
"""

spec_md = ["| 型号 | 名称 | 网带宽度 | 功率 | 产能/速度 | 尺寸 | 说明 |", "| --- | --- | --- | --- | --- | --- | --- |"]
for _, m, n, b, p, c, d, nt in SPECS_ZH:
    spec_md.append(f"| {m} | {n} | {b} | {p} | {c} | {d} | {nt} |")

faq_md = []
for gn, qas in FAQS_ZH:
    faq_md.append(f"### {gn}\n")
    for q, a in qas:
        faq_md.append(f"**问：{q}**\n{a}\n")

zh_llms_full = f"""# BKT · 诸城市博康机械有限公司 — 中文完整技术摘要

来源：{SITE_URL}/zh/（更新于 {UPDATED}）
英文主官网：{MAIN_SITE}/

## 企业基本事实
- 中文全称：诸城市博康机械有限公司
- 英文全称：Zhucheng Bokang Machinery Co., Ltd.（品牌简称 BKT）
- 创始与成立：2010 年创始起步，2013 年正式注册成立有限公司
- 工厂面积：50,000 m²
- 地址：山东省诸城市舜昌路 2666 号
- 认证：CE、ISO 9001、ISO 14001
- 邮箱：info@bokangfm.cn | WhatsApp：+86 150 6366 8936

## 设备参考参数表（摘自 bokangmachine.com 与 bokangm.com）
{chr(10).join(spec_md)}

## CXJ400 与 CXJ600 怎么选
- 产量 200–600 kg/h，且所有产品厚度不超过 25 mm、直径不超过 135 mm，选 CXJ400。
- 产量 500–1,000 kg/h，或产品最厚到 40 mm、最大到直径 150 mm，选 CXJ600。
- 两款相同：克重误差 ≤1%、填充压力 3–15 MPa、气源 6 bar、水压 2 bar。
- 每冲次片数 = 时产（kg/h）× 1,000 ÷ 单片克重（g）÷ 60 ÷ 每分钟冲次（估算值，实际模腔数以模具图为准）。
- 配套裹涂设备：CXJ400 配 SFJ400 / NJJ400 / SXJ400；CXJ600 配 SFJ600 / NJJ600 / SXJ600-I。
- 完整对比：{SITE_URL}/zh/guides/cxj400-vs-cxj600/

## 工程与采购 FAQ
{chr(10).join(faq_md)}
"""

(OUT / "zh/llms.txt").write_text(zh_llms, encoding="utf-8")
(OUT / "zh/llms-full.txt").write_text(zh_llms_full, encoding="utf-8")

# Bilingual sitemap.xml (32 URLs with xhtml:link hreflang alternates)
ALL_PATHS = [
    ("/", "1.0"),
    ("/lines/", "0.9"),
    ("/lines/chicken-nugget-line/", "0.9"),
    ("/lines/burger-patty-line/", "0.85"),
    ("/lines/breaded-shrimp-seafood-line/", "0.85"),
    ("/equipment/", "0.95"),
    ("/equipment/forming-machines/", "0.85"),
    ("/equipment/coating-machines/", "0.9"),
    ("/equipment/frying-cooking/", "0.85"),
    ("/guides/", "0.8"),
    ("/guides/how-to-choose-breading-machine/", "0.85"),
    ("/guides/coating-pickup-rate-control/", "0.85"),
    ("/guides/cxj400-vs-cxj600/", "0.85"),
    ("/faq/", "0.9"),
    ("/company/", "0.85"),
    ("/contact/", "0.8"),
]

sm_lines = [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
    '        xmlns:xhtml="http://www.w3.org/1999/xhtml">',
]
for p, prio in ALL_PATHS:
    en_u = SITE_URL + p
    zh_u = SITE_URL + "/zh" + p
    for u in (en_u, zh_u):
        sm_lines += [
            "  <url>",
            f"    <loc>{u}</loc>",
            f'    <xhtml:link rel="alternate" hreflang="en" href="{en_u}"/>',
            f'    <xhtml:link rel="alternate" hreflang="zh-Hans" href="{zh_u}"/>',
            f'    <xhtml:link rel="alternate" hreflang="x-default" href="{en_u}"/>',
            f"    <lastmod>{seo_parts.modified(u.removeprefix(SITE_URL))}</lastmod>",
            f"    <priority>{prio}</priority>",
            "  </url>",
        ]
sm_lines.append("</urlset>\n")
(OUT / "sitemap.xml").write_text("\n".join(sm_lines), encoding="utf-8")

print("Generated 16 Chinese pages + /zh/llms.txt + /zh/llms-full.txt + 32-URL bilingual sitemap.xml!")
