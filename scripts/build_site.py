#!/usr/bin/env python3
"""Generate the English pages, 404.html, llms.txt and llms-full.txt for guide.bokangmachine.com."""

import html
import json
from pathlib import Path

import articles
import content
import line_diagram
import page_parts
import seo_parts

OUT = Path(__file__).resolve().parent.parent
SITE_URL = "https://guide.bokangmachine.com"
MAIN_SITE = "https://www.bokangmachine.com"  # canonical host; the bare domain 301-redirects here
ORG_JSONLD = {
    "@context": "https://schema.org",
    "@type": "Organization",
    "@id": f"{MAIN_SITE}/#organization",
    "name": "Zhucheng Bokang Machinery Co., Ltd.",
    "alternateName": ["Bokang Machinery", "BKT"],
    "url": MAIN_SITE,
    "logo": f"{SITE_URL}/assets/bkt-logo.png",
    "foundingDate": "2013",
    "description": "Industrial food processing machinery manufacturer in Zhucheng, Shandong, China. Established in 2013.",
    "email": "[[公司.邮箱]]",
    "telephone": "[[公司.电话连字符]]",
    "address": {
        "@type": "PostalAddress",
        "streetAddress": "[[公司.英文街道]]",
        "addressLocality": "Zhucheng",
        "addressRegion": "Shandong",
        "addressCountry": "CN",
    },
    "contactPoint": [
        {
            "@type": "ContactPoint",
            "contactType": "sales",
            "email": "[[公司.邮箱]]",
            "telephone": "[[公司.电话连字符]]",
            "availableLanguage": ["en", "zh"],
        }
    ],
    "sameAs": [
        f"{MAIN_SITE}/",
        "https://www.youtube.com/@[[公司.YouTube 账号]]",
    ],
    "hasCredential": [
        {"@type": "EducationalOccupationalCredential", "credentialCategory": "certification", "name": cert["认证"]}
        for cert in content.COMPANY["认证"]
    ],
    "knowsAbout": [
        "Industrial food forming machines",
        "Battering and breading lines",
        "Flour preduster equipment",
        "Tempura battering machines",
        "Continuous industrial frying systems",
        "Chicken nugget production lines",
    ],
}

NAV = [
    ("Lines", "/lines/"),
    ("Equipment", "/equipment/"),
    ("Guides", "/guides/"),
    ("FAQ", "/faq/"),
    ("Company", "/company/"),
    ("Contact", "/contact/"),
]

GOOGLE_FONTS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
    '  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
    '  <link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">'
)


def breadcrumb_ld(items):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "name": name,
                "item": SITE_URL + path,
            }
            for i, (name, path) in enumerate(items)
        ],
    }


def render_breadcrumbs(items):
    lis = []
    for i, (name, path) in enumerate(items):
        if i == len(items) - 1:
            lis.append(f'<li aria-current="page">{name}</li>')
        else:
            lis.append(f'<li><a href="{path}">{name}</a></li>')
    return '<nav aria-label="Breadcrumb"><ol class="breadcrumbs">' + "".join(lis) + "</ol></nav>"


def render_header(active_path, dark=False):
    links_html = []
    mobile_html = []
    zh_path = "/zh" + active_path
    for label, href in NAV:
        is_current = active_path == href or (href != "/" and active_path.startswith(href))
        attr = ' aria-current="page"' if is_current else ""
        links_html.append(f'<li><a href="{href}"{attr}>{label}</a></li>')
        mobile_html.append(f'<li><a href="{href}"{attr}><span>{label}</span><span class="mono">→</span></a></li>')
    return f'''<a class="skip-link" href="#main">Skip to content</a>
<div class="progress-bar" aria-hidden="true"></div>
<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="/">
      <span class="brand-logo-wrap"><img class="brand-logo" src="/assets/bkt-mark.png" alt="BKT logo" width="42" height="30"></span>
      <span class="brand-text">
        <span class="brand-title">Bokang Machinery</span>
        <span class="brand-sub">Technical Guide Hub</span>
      </span>
    </a>
    <nav aria-label="Primary navigation">
      <ul class="nav-links">{"".join(links_html)}</ul>
    </nav>
    <div class="header-actions">
      <a class="lang-switch" href="{zh_path}" hreflang="zh-Hans" aria-label="切换至中文版" title="切换至中文版">中文</a>
      <button class="theme-toggle" type="button" aria-label="Switch to dark mode" aria-pressed="false" title="Switch to dark mode">
        <svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
        <svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32l1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32l1.41-1.41"/></svg>
      </button>
      <a class="nav-ext" href="{MAIN_SITE}/" rel="noopener">Main Site ↗</a>
      <button class="menu-toggle" type="button" aria-label="Toggle navigation" aria-expanded="false">
        <span></span><span></span>
      </button>
    </div>
  </div>
</header>
<nav class="mobile-nav" aria-label="Mobile navigation">
  <ul>{"".join(mobile_html)}<li><a href="{zh_path}" hreflang="zh-Hans"><span>中文版</span><span class="mono">中</span></a></li></ul>
  <a class="btn btn--primary" href="{MAIN_SITE}/" rel="noopener">Visit bokangmachine.com <span class="arrow">↗</span></a>
</nav>'''


def render_footer():
    return f'''<footer class="site-footer">
  <div class="container">
    <div class="footer-grid">
      <div class="footer-brand">
        <a class="brand" href="/">
          <span class="brand-logo-wrap"><img class="brand-logo" src="/assets/bkt-mark.png" alt="BKT logo" width="42" height="30"></span>
          <span class="brand-text">
            <span class="brand-title">Zhucheng Bokang Machinery</span>
            <span class="brand-sub">Co., Ltd. · Since 2013</span>
          </span>
        </a>
        <p>BKT's technical specification and selection reference hub for coated food processing machinery — forming, predusting, battering, breading and continuous frying lines.</p>
        <div class="cert-row">
          {" ".join(f'<span class="cert-pill">{cert["认证"]}</span>' for cert in content.COMPANY["认证"])}
        </div>
      </div>
      <div class="footer-col">
        <h2 class="footer-title">Production Lines</h2>
        <ul>
          <li><a href="/lines/">All Complete Lines</a></li>
          <li><a href="/lines/chicken-nugget-line/">Chicken Nugget Line</a></li>
          <li><a href="/lines/burger-patty-line/">Burger &amp; Patty Line</a></li>
          <li><a href="/lines/breaded-shrimp-seafood-line/">Breaded Shrimp &amp; Seafood</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h2 class="footer-title">Equipment &amp; Guides</h2>
        <ul>
          <li><a href="/equipment/">Specification Matrix</a></li>
          <li><a href="/equipment/forming-machines/">CXJ Forming Machines</a></li>
          <li><a href="/equipment/coating-machines/">SFJ / NJJ / SXJ Coating</a></li>
          <li><a href="/equipment/frying-cooking/">BKL Continuous Fryers</a></li>
          {articles.footer_links("en")}
        </ul>
      </div>
      <div class="footer-col">
        <h2 class="footer-title">Official Channels</h2>
        <ul>
          <li><a href="{MAIN_SITE}/" rel="noopener">bokangmachine.com ↗</a></li>
          <li><a href="https://www.youtube.com/@[[公司.YouTube 账号]]" rel="noopener">YouTube @[[公司.YouTube 账号]] ↗</a></li>
          <li><a href="/company/">Company Facts &amp; Audit</a></li>
          <li><a href="/faq/">Engineering FAQ</a></li>
          <li><a href="mailto:[[公司.邮箱]]">[[公司.邮箱]]</a></li>
          <li><a href="https://wa.me/[[公司.电话数字]]" rel="noopener">WhatsApp [[公司.电话]]</a></li>
        </ul>
      </div>
    </div>
    <div class="footer-bottom">
      <span>© 2026 Zhucheng Bokang Machinery Co., Ltd. (BKT) · [[公司.英文街道]], Zhucheng, Shandong, China</span>
      <span><a href="/zh/">中文版</a> · <a href="/llms.txt">llms.txt</a> · <a href="/llms-full.txt">llms-full.txt</a> · <a href="/sitemap.xml">sitemap.xml</a></span>
    </div>
  </div>
</footer>'''


def cta_band(title="Planning a new coating line?", accent="coating line", desc="Send your raw material, target hourly output (kg/h), and plant voltage to request a layout sketch or book a free video sample trial in Zhucheng."):
    h_html = title.replace(accent, f"<em>{accent}</em>")
    return f'''<section class="section section--cta">
  <div class="container">
    <div class="cta-band" data-reveal>
      <div>
        <span class="eyebrow">Sample Testing &amp; Engineering</span>
        <h2>{h_html}</h2>
        <p>{desc}</p>
      </div>
      <div class="btn-row">
        <a class="btn btn--primary" href="/contact/">Contact &amp; Trial Protocol <span class="arrow">→</span></a>
        <a class="btn btn--ghost" href="{MAIN_SITE}/" rel="noopener">Visit bokangmachine.com <span class="arrow">↗</span></a>
      </div>
    </div>
  </div>
</section>'''


def write_page(rel_path, title, description, body_html, json_lds, dark_header=False, error_file=None):
    """Write a canonical page, or a noindex error page to `error_file` (rel_path then only drives the nav)."""
    title, description, body_html, json_lds = content.fill([title, description, body_html, json_lds], "en")
    canonical = SITE_URL + rel_path
    if error_file:
        index_tags = '<meta name="robots" content="noindex">'
        og_url = ""
    else:
        index_tags = f'''<meta name="robots" content="index, follow">
  <link rel="canonical" href="{canonical}">
  <link rel="alternate" hreflang="en" href="{canonical}">
  <link rel="alternate" hreflang="zh-Hans" href="{SITE_URL}/zh{rel_path}">
  <link rel="alternate" hreflang="x-default" href="{canonical}">'''
        og_url = f'\n  <meta property="og:url" content="{canonical}">'
        dates = seo_parts.page_dates(rel_path, body_html, content.TODAY)
        json_lds = seo_parts.complete_ld(json_lds, canonical, "en", description, dates, SITE_URL, ORG_JSONLD)
        body_html = seo_parts.enrich(body_html, rel_path, "en", dates)
    ld_scripts = "\n  ".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in json_lds
    )
    page = f'''<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="theme-color" content="#f7f9fc">
  <script>(function(){{try{{var t=localStorage.getItem('bkt-theme');if(t==='dark'||t==='light'){{document.documentElement.setAttribute('data-theme',t);}}}}catch(e){{}}}})();</script>
  <title>{title}</title>
  <meta name="description" content="{description}">
  {index_tags}
  <link rel="icon" type="image/png" href="/assets/favicon.png">
  <link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="BKT · Bokang Machinery Technical Guide">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{description}">{og_url}
  <meta property="og:image" content="{SITE_URL}/assets/og-card.png">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{title}">
  <meta name="twitter:description" content="{description}">
  <meta name="twitter:image" content="{SITE_URL}/assets/og-card.png">
  {GOOGLE_FONTS}
  <link rel="stylesheet" href="{page_parts.asset('/assets/css/styles.css')}">
  {ld_scripts}
</head>
<body>
{render_header(rel_path, dark=dark_header)}
<main id="main">
{page_parts.with_toc(body_html, "On this page")}
</main>
{content.fill(render_footer(), "en")}
<script src="{page_parts.asset('/assets/js/main.js')}" defer></script>
</body>
</html>
'''
    out_file = OUT / error_file if error_file else OUT / ("index.html" if rel_path == "/" else rel_path.strip("/") + "/index.html")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(page_parts.name_the_page(page, "/" if error_file else rel_path, "en"), encoding="utf-8")


# =====================================================================
# Shared Technical Data (Extracted from bokangmachine.com; confirm before order)
# =====================================================================
SPECS = content.spec_rows("en")

def spec_rows_html(filter_cats=None):
    rows = []
    for cat, model, name, belt, power, cap, dim, notes in SPECS:
        if filter_cats and cat not in filter_cats:
            continue
        rows.append(
            f'<tr data-category="{cat}">'
            f'<td class="model-cell">{model if filter_cats else seo_parts.model_link(model, "en")}</td>'
            f'<td>{html.escape(name, quote=False)}</td>'
            f'<td class="mono nowrap">{belt}</td>'
            f'<td class="mono nowrap">{power}</td>'
            f'<td class="mono">{cap}</td>'
            f'<td class="mono" style="white-space:nowrap;font-size:0.8rem;">{dim}</td>'
            f'<td>{html.escape(notes, quote=False)}</td>'
            f'</tr>'
        )
    return "\n".join(rows)


STAGE_LABELS = [
    ("01 · FORM", "CXJ Series", "140–600 mm"),
    ("02 · PREDUST", "SFJ Series", "200–600 mm"),
    ("03 · BATTER", "NJJ Series", "200–600 mm"),
    ("04 · BREAD", "SXJ Series", "300–600 mm"),
    ("05 · FRY", "BKL Series", "[[BKL.最短停留秒数]] s–[[BKL.最长停留分钟]] min"),
]


def svg_line_diagram():
    return line_diagram.render(STAGE_LABELS, "Working cross-section of a five-stage coated food line: CXJ plate former, SFJ flour preduster, NJJ batter immersion applicator, SXJ tunnel breading machine and BKL continuous fryer")


# =====================================================================
# PAGE 1: HOME /
# =====================================================================
home_body = f'''<section class="hero">
  <div class="container">
    <div class="hero-grid">
      <div class="hero-animate">
        <span class="eyebrow">Zhucheng Bokang Machinery Co., Ltd. · BKT</span>
        <h1>Precision lines for <em>coated food</em> manufacturing.</h1>
        <p class="lead">The technical specification and buyer selection hub for <strong>BKT</strong> industrial forming, predusting, battering, breading and continuous frying systems — engineered in Zhucheng, Shandong for global meat, poultry, seafood and plant-based processors.</p>
        <div class="btn-row">
          <a class="btn btn--primary" href="/equipment/">Browse Spec Matrix <span class="arrow">→</span></a>
          <a class="btn btn--ghost" href="/lines/">Complete Line Guides <span class="arrow">→</span></a>
        </div>
      </div>
      <aside class="hero-meta-card hero-animate-delay" aria-label="Company facts">
        <div class="hero-meta-title">
          <span>Reference Dossier</span>
          <span>Updated {seo_parts.PAGE_DATE}</span>
        </div>
        <dl class="hero-meta-list">
          <div class="hero-meta-row"><dt>Legal Entity</dt><dd>Zhucheng Bokang Machinery Co., Ltd.</dd></div>
          <div class="hero-meta-row"><dt>Brand Mark</dt><dd>BKT / Bokang Machinery</dd></div>
          <div class="hero-meta-row"><dt>Plant Location</dt><dd>Zhucheng, Shandong, China</dd></div>
          <div class="hero-meta-row"><dt>Primary Material</dt><dd>Food-Grade SUS304 Stainless</dd></div>
          <div class="hero-meta-row"><dt>Certifications</dt><dd>[[公司.认证.点]]</dd></div>
          <div class="hero-meta-row"><dt>Official Site</dt><dd><a href="{MAIN_SITE}/" style="color:var(--accent);">bokangmachine.com ↗</a></dd></div>
        </dl>
      </aside>
    </div>

    <div class="blueprint-panel hero-animate-delay">
      <div class="blueprint-top">
        <span><span class="blueprint-dot"></span>Interactive 5-Stage Coated Line Architecture</span>
        <span class="blueprint-hint">Select a stage to inspect BKT series</span>
      </div>
      <div class="blueprint-svg-wrap">
        {svg_line_diagram()}
      </div>
      <script src="{page_parts.asset('/assets/js/line-diagram.js')}" defer></script>
      <div class="stage-strip" role="group" aria-label="Line stages">
        <button class="stage-btn is-active" type="button" data-stage="forming" aria-pressed="true">
          <span class="stage-num">01</span><span class="stage-name">Forming</span><span class="stage-series">CXJ100 / 400 / 600</span>
        </button>
        <button class="stage-btn" type="button" data-stage="predust" aria-pressed="false">
          <span class="stage-num">02</span><span class="stage-name">Predusting</span><span class="stage-series">SFJ200–600</span>
        </button>
        <button class="stage-btn" type="button" data-stage="batter" aria-pressed="false">
          <span class="stage-num">03</span><span class="stage-name">Battering</span><span class="stage-series">NJJ200–600</span>
        </button>
        <button class="stage-btn" type="button" data-stage="breading" aria-pressed="false">
          <span class="stage-num">04</span><span class="stage-name">Breading</span><span class="stage-series">SXJ300–600</span>
        </button>
        <button class="stage-btn" type="button" data-stage="frying" aria-pressed="false">
          <span class="stage-num">05</span><span class="stage-name">Frying</span><span class="stage-series">BKL Series</span>
        </button>
      </div>
      <div class="stage-detail-bar">
        <p data-stage-text>CXJ100 / CXJ400 / CXJ600 form nuggets, burger patties, hash browns and seafood shapes with 140–600 mm belt widths and product thickness up to [[CXJ600.厚度.上限]] mm on CXJ600 and [[CXJ100.厚度]] on CXJ100 and CXJ400.</p>
        <a data-stage-link href="/equipment/forming-machines/">Explore CXJ Forming →</a>
      </div>
    </div>
  </div>
</section>

<section class="fact-strip" aria-label="Manufacturing scale">
  <div class="container">
    <div class="fact-grid">
      <div class="fact-item" data-reveal>
        <div class="fact-num">2013</div>
        <div class="fact-label">Company established in Zhucheng, Shandong.</div>
      </div>
      <div class="fact-item" data-reveal data-delay="70">
        <div class="fact-num">[[公司.厂房面积]] m<sup>2</sup></div>
        <div class="fact-label">Factory floor space with fabrication, assembly and raw-material sample testing lab.</div>
      </div>
      <div class="fact-item" data-reveal data-delay="140">
        <div class="fact-num">[[公司.出口国家数]]+</div>
        <div class="fact-label">Export markets across North America, Europe, Southeast Asia, Middle East, Oceania &amp; South America.</div>
      </div>
      <div class="fact-item" data-reveal data-delay="210">
        <div class="fact-num">[[公司.质保月数]] mo</div>
        <div class="fact-label">Warranty from the date of shipment, with remote engineering support. On-site commissioning is at the buyer's cost.</div>
      </div>
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head" data-reveal>
      <div>
        <span class="eyebrow">Equipment Taxonomy</span>
        <h2>Four core machinery families, <em>matched by belt width.</em></h2>
      </div>
      <p>Every standalone BKT unit shares standard 200, 300, 400 or 600 mm mesh-belt architecture so lines can scale smoothly from pilot testing to industrial production.</p>
    </div>

    <div class="grid-4">
      <a class="card" href="/equipment/forming-machines/" data-reveal>
        <div class="card-index"><span>01 / FORM</span><span class="card-tag">CXJ</span></div>
        <h3 class="card-title">Forming Machines</h3>
        <p>Automatic shaping for chicken nuggets, burger patties, hash browns and seafood with custom mold plates and a reference weight error of ≤[[CXJ600.克重误差上限]] on CXJ600, depending on raw material.</p>
        <div class="card-foot"><span>140–600 mm</span><span class="go">→</span></div>
      </a>
      <a class="card" href="/equipment/coating-machines/#preduster" data-reveal data-delay="70">
        <div class="card-index"><span>02 / DUST</span><span class="card-tag">SFJ</span></div>
        <h3 class="card-title">Flour Predusters</h3>
        <p>Even base-flour application on both faces with excess powder blow-off to lock moisture and boost downstream batter adhesion.</p>
        <div class="card-foot"><span>200–600 mm</span><span class="go">→</span></div>
      </a>
      <a class="card" href="/equipment/coating-machines/#batter" data-reveal data-delay="140">
        <div class="card-index"><span>03 / COAT</span><span class="card-tag">NJJ · SXJ</span></div>
        <h3 class="card-title">Battering &amp; Breading</h3>
        <p>Wet dipping/curtain battering paired with SXJ tunnel breaders for free-flowing dry crumbs. For Panko, we recommend the XXJ belt type breader.</p>
        <div class="card-foot"><span>200–600 mm</span><span class="go">→</span></div>
      </a>
      <a class="card" href="/equipment/frying-cooking/" data-reveal data-delay="210">
        <div class="card-index"><span>04 / THERMAL</span><span class="card-tag">BKL</span></div>
        <h3 class="card-title">Continuous Fryers</h3>
        <p>Oil-water mixture structure, automated slag scraping, VFD dwell control ([[BKL.最短停留秒数]] s–[[BKL.最长停留分钟]] min) and electric or thermal-oil heating.</p>
        <div class="card-foot"><span>Custom width</span><span class="go">→</span></div>
      </a>
    </div>
  </div>
</section>

<section class="section section--surface">
  <div class="container">
    <div class="split-layout">
      <div class="sticky-col" data-reveal>
        <span class="eyebrow">Turnkey Architecture</span>
        <h2>Complete lines built around the <em>finished food.</em></h2>
        <p class="small">Rather than forcing every processor into one rigid layout, BKT matches feeding, coating viscosity, crumb handling and frying dwell time to the actual product geometry and target output.</p>
        <div class="btn-row" style="margin-top:1.4rem;">
          <a class="text-link" href="/lines/">Compare all line configurations →</a>
        </div>
      </div>
      <ul class="index-list" data-reveal data-delay="80">
        <li>
          <a class="index-row" href="/lines/chicken-nugget-line/">
            <span class="index-row-code">LINE 01</span>
            <span>
              <span class="index-row-title">Chicken Nugget Production Line</span>
              <span class="index-row-desc">Forming → Predusting → Battering → Breading → Continuous Frying. 200 / 400 / 600 mm matched capacities.</span>
            </span>
            <span class="index-row-arrow">→</span>
          </a>
        </li>
        <li>
          <a class="index-row" href="/lines/burger-patty-line/">
            <span class="index-row-code">LINE 02</span>
            <span>
              <span class="index-row-title">Burger &amp; Plant-Based Patty Line</span>
              <span class="index-row-desc">High-pressure spiral or 4-screw forming for beef, chicken and textured vegetable protein patties, [[CXJ600.厚度]] thick on CXJ600 and [[CXJ400.厚度]] on CXJ400.</span>
            </span>
            <span class="index-row-arrow">→</span>
          </a>
        </li>
        <li>
          <a class="index-row" href="/lines/breaded-shrimp-seafood-line/">
            <span class="index-row-code">LINE 03</span>
            <span>
              <span class="index-row-title">Breaded Shrimp &amp; Seafood Line</span>
              <span class="index-row-desc">Gentle transfer coating tailored for fragile shrimp, fish fillets, squid rings, tempura batter and Panko crumbs.</span>
            </span>
            <span class="index-row-arrow">→</span>
          </a>
        </li>
        <li>
          <a class="index-row" href="/guides/how-to-choose-breading-machine/">
            <span class="index-row-code">GUIDE 01</span>
            <span>
              <span class="index-row-title">How to Choose an Industrial Breading Machine</span>
              <span class="index-row-desc">Decision matrix covering free-flowing crumbs, Japanese Panko, fresh moist crumbs and belt sizing rules.</span>
            </span>
            <span class="index-row-arrow">→</span>
          </a>
        </li>
        <li>
          <a class="index-row" href="/guides/coating-pickup-rate-control/">
            <span class="index-row-code">GUIDE 02</span>
            <span>
              <span class="index-row-title">Coating Pick-Up Rate &amp; Yield Control</span>
              <span class="index-row-desc">How viscosity, air-knife pressure and recycling geometry govern flour, batter and oil consumption per ton.</span>
            </span>
            <span class="index-row-arrow">→</span>
          </a>
        </li>
        <li>
          <a class="index-row" href="/guides/cxj400-vs-cxj600/">
            <span class="index-row-code">GUIDE 03</span>
            <span>
              <span class="index-row-title">CXJ400 vs CXJ600 Forming Machines</span>
              <span class="index-row-desc">Product size, output and line width compared, with a pieces-per-stroke estimate.</span>
            </span>
            <span class="index-row-arrow">→</span>
          </a>
        </li>
      </ul>
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head" data-reveal>
      <div>
        <span class="eyebrow">Key Questions</span>
        <h2>Direct answers for <em>plant buyers.</em></h2>
      </div>
      <p>Concise technical summaries drawn from our engineering FAQ. Every entry states the conclusion first, followed by operating boundaries.</p>
    </div>

    <div class="faq-list" data-reveal>
      <details class="faq-item" open>
        <summary>Who is Zhucheng Bokang Machinery Co., Ltd. (BKT)?</summary>
        <div class="faq-answer">
          <p><strong>Zhucheng Bokang Machinery Co., Ltd. (brand: BKT) is an industrial food processing machinery manufacturer based in Zhucheng, Shandong, China, specializing in forming, coating (predusting, battering, breading) and continuous frying lines.</strong> Established in 2013, the company operates a [[公司.厂房面积]] m² facility supplying standalone SUS304 machines and complete turnkey lines to meat, poultry, seafood and convenience food processors in more than [[公司.出口国家数]] countries.</p>
        </div>
      </details>
      <details class="faq-item">
        <summary>Can BKT machines be customized for North American, European or Australian voltage standards?</summary>
        <div class="faq-answer">
          <p><strong>Yes — electrical cabinets, motors and control voltages are customized per destination plant.</strong> Standard catalog reference is 380V / 50Hz three-phase, while export orders are routinely adapted for 480V / 60Hz (North America), 400V / 50Hz (Europe) or 415V / 50Hz (Australia) once plant utility specs are confirmed before production.</p>
        </div>
      </details>
      <details class="faq-item">
        <summary>How does free sample testing work before placing an equipment order?</summary>
        <div class="faq-answer">
          <p><strong>Buyers send or specify their raw material, batter formula and crumb type for live trial runs in BKT's Zhucheng testing lab.</strong> Engineers record coating pick-up rate, shape retention and frying appearance on video or live stream so teams can verify compatibility before approving factory acceptance.</p>
        </div>
      </details>
      <details class="faq-item">
        <summary>Which certifications does Zhucheng Bokang Machinery hold?</summary>
        <div class="faq-answer">
          <p><strong>BKT lists [[公司.认证.和]] certification.</strong> Always request current certificate copies covering your specific machine model and destination country customs requirements during the formal quotation stage.</p>
        </div>
      </details>
    </div>

      <div class="btn-row" style="margin-top:2rem;">
      <a class="btn btn--primary" href="/faq/">Read All [[数量.问答]] Engineering FAQs <span class="arrow">→</span></a>
      <a class="btn btn--ghost" href="/company/">Inspect Full Company Dossier <span class="arrow">→</span></a>
    </div>
  </div>
</section>

{cta_band()}'''

write_page(
    "/",
    "BKT Bokang Machinery — Coated Food Equipment Spec Hub",
    "Specs, line guides and FAQs for Zhucheng Bokang Machinery (BKT): CXJ forming, SFJ predusters, NJJ battering, SXJ breading and BKL fryers.",
    home_body,
    [
        ORG_JSONLD,
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": "BKT · Bokang Machinery Technical Guide Hub",
            "url": f"{SITE_URL}/",
            "publisher": {"@id": f"{MAIN_SITE}/#organization"},
        },
    ],
    dark_header=True,
)


# =====================================================================
# PAGE 2: /lines/
# =====================================================================
lines_bc = [("Home", "/"), ("Production Lines", "/lines/")]
lines_body = f'''<section class="page-hero">
  <div class="container">
    {render_breadcrumbs(lines_bc)}
    <span class="eyebrow">Turnkey Line Architecture</span>
    <h1>Complete coated food <em>production lines.</em></h1>
    <p class="lead">Every BKT line pairs matching mesh-belt widths (200, 300, 400 or 600 mm) from forming through continuous frying so line speed stays synchronized without product piling or batter pooling.</p>
    <div class="page-meta">
      <span>Reference Hub · Updated {seo_parts.PAGE_DATE}</span>
      <span>Main Catalog: bokangmachine.com</span>
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="grid-3">
      <a class="card" href="/lines/chicken-nugget-line/" data-reveal>
        <div class="card-index"><span>LINE 01</span><span class="card-tag">Poultry &amp; Snacks</span></div>
        <h2 class="card-title">Chicken Nugget Production Line</h2>
        <p>CXJ forming into SFJ preduster, NJJ batter applicator, SXJ breading and BKL continuous fryer for retail or QSR frozen nuggets.</p>
        <div class="card-foot"><span>[[CXJ400.产能.下限]]–[[CXJ600.产能.上限]] kg/h class</span><span class="go">→</span></div>
      </a>
      <a class="card" href="/lines/burger-patty-line/" data-reveal data-delay="80">
        <div class="card-index"><span>LINE 02</span><span class="card-tag">Beef &amp; Plant-Based</span></div>
        <h2 class="card-title">Burger &amp; Patty Line</h2>
        <p>High-pressure forming with spiral or 4-screw feeding, ≤[[CXJ600.克重误差上限]] reference weight error on CXJ600 (varies with raw material), custom round/oval/specialty molds.</p>
        <div class="card-foot"><span>Up to Ø[[CXJ600.最大直径]] · [[CXJ600.厚度]]</span><span class="go">→</span></div>
      </a>
      <a class="card" href="/lines/breaded-shrimp-seafood-line/" data-reveal data-delay="160">
        <div class="card-index"><span>LINE 03</span><span class="card-tag">Seafood &amp; Tempura</span></div>
        <h2 class="card-title">Breaded Shrimp &amp; Seafood Line</h2>
        <p>Gentle wet-and-dry coating sequences configured for butterfly shrimp, fish fillets, squid rings and crisp Japanese Panko crumbs.</p>
        <div class="card-foot"><span>Low-breakage transfer</span><span class="go">→</span></div>
      </a>
    </div>

    <div style="margin-top:3.5rem;" data-reveal>
      <span class="eyebrow">Line Sizing Matrix</span>
      <h2>Typical belt-width pairing guide</h2>
      <div class="table-wrap">
        <table class="spec-table">
          <thead>
            <tr>
              <th>Line Tier</th>
              <th>Belt Width</th>
              <th>Forming Unit</th>
              <th>Preduster</th>
              <th>Batter Unit</th>
              <th>Breader</th>
              <th>Typical Fit</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td class="model-cell">Pilot / Small Batch</td>
              <td class="mono">140–200 mm</td>
              <td class="mono">CXJ100</td>
              <td class="mono">SFJ200</td>
              <td class="mono">NJJ200</td>
              <td class="mono">— / Custom</td>
              <td>R&amp;D labs, central kitchens, small catering plants</td>
            </tr>
            <tr>
              <td class="model-cell">Entry Industrial</td>
              <td class="mono">300 mm</td>
              <td class="mono">CXJ400 (adapted)</td>
              <td class="mono">SFJ300</td>
              <td class="mono">NJJ300</td>
              <td class="mono">SXJ300</td>
              <td>Regional processors expanding from manual dipping</td>
            </tr>
            <tr>
              <td class="model-cell">Mid-Scale Continuous</td>
              <td class="mono">400 mm</td>
              <td class="mono">CXJ400</td>
              <td class="mono">SFJ400</td>
              <td class="mono">NJJ400</td>
              <td class="mono">SXJ400</td>
              <td>Core commercial output (approx. [[CXJ400.产能]] forming ref.)</td>
            </tr>
            <tr>
              <td class="model-cell">High-Output Plant</td>
              <td class="mono">600 mm</td>
              <td class="mono">CXJ600</td>
              <td class="mono">SFJ600</td>
              <td class="mono">NJJ600</td>
              <td class="mono">SXJ600</td>
              <td>Industrial frozen food lines (approx. [[CXJ600.产能]] forming ref.)</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="caveat-note"><strong>Sizing note:</strong> Actual hourly throughput (kg/h) depends on piece weight, product spacing, dwell time and upstream meat preparation speed. Always validate final line layout against your specific SKU dimensions.</p>
    </div>
  </div>
</section>
{cta_band("Need a custom floor-plan sketch?", "floor-plan sketch")}'''

write_page(
    "/lines/",
    "Complete Coated Food Production Lines — BKT Bokang Machinery",
    "Overview and belt-width sizing matrix for BKT chicken nugget, burger patty and breaded shrimp/seafood production lines.",
    lines_body,
    [breadcrumb_ld(lines_bc)],
)


# =====================================================================
# PAGE 3: /lines/chicken-nugget-line/
# =====================================================================
nugget_bc = [("Home", "/"), ("Production Lines", "/lines/"), ("Chicken Nugget Line", "/lines/chicken-nugget-line/")]
nugget_body = f'''<section class="page-hero">
  <div class="container">
    {render_breadcrumbs(nugget_bc)}
    <span class="eyebrow">Line Guide 01</span>
    <h1>Chicken nugget <em>production line.</em></h1>
    <p class="lead">A continuous industrial chicken nugget line links five core thermal and coating stages: automatic forming (CXJ), flour predusting (SFJ), liquid battering (NJJ), crumb breading (SXJ) and pre-frying or full frying (BKL).</p>
    <div class="page-meta"><span>Updated {seo_parts.PAGE_DATE}</span><span>Belt Widths: 200 / 300 / 400 / 600 mm</span><span>Material: SUS304</span></div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="split-layout">
      <aside class="sticky-col">
        <div class="toc-box">
          <p class="toc-title">On this page</p>
          <ul class="toc-list">
            <li><a href="#sequence">5-stage process sequence</a></li>
            <li><a href="#tiers">Capacity tier comparison</a></li>
            <li><a href="#utilities">Utility &amp; site checklist</a></li>
            <li><a href="#boundaries">Best fit &amp; limitations</a></li>
          </ul>
        </div>
      </aside>
      <article class="prose">
        <div class="answer-lead">
          <strong>Direct answer:</strong> Most export-scale frozen chicken nugget lines use a <strong>400 mm or 600 mm belt width</strong>, combining a CXJ400 ([[CXJ400.产能]] ref.) or CXJ600 ([[CXJ600.产能]] ref.) former with matched SFJ/NJJ/SXJ coaters and a continuous BKL fryer. Final capacity is governed by piece weight, mold cavities and frying residence time.
        </div>

        <h2 id="sequence">5-stage process sequence</h2>
        <ol>
          <li><strong>Forming (CXJ Series):</strong> Chilled minced poultry is fed via spiral (CXJ400) or 4-screw (CXJ600) system into interchangeable mold plates (round, oval, dinosaur or custom). Thickness adjusts between [[CXJ400.厚度]] on CXJ400 and [[CXJ600.厚度]] on CXJ600.</li>
          <li><strong>Predusting (SFJ Series):</strong> Applies a light dry flour or starch layer to dry surface moisture and prevent bare spots when the piece enters wet batter.</li>
          <li><strong>Battering (NJJ Series):</strong> Wet-coats formed nuggets in standard or tempura batter via dipping bath or curtain flow. Integrated air blow-off controls excess dripping and target pick-up rate.</li>
          <li><strong>Breading (SXJ Series):</strong> Coats battered nuggets evenly with fine breading or other free-flowing dry crumbs while recycling excess crumbs back to the hopper to reduce breakage and scrap. For Panko, we recommend the XXJ belt type breading machine instead.</li>
          <li><strong>Pre-frying / Full Frying (BKL Series):</strong> Locks the coating onto the nugget (typically 15–90 seconds for par-fried IQF retail nuggets, up to [[BKL.最长停留分钟]] min adjustable for fully cooked profiles) using oil-water separation and automatic slag scraping.</li>
        </ol>
        <p class="small">Upstream equipment (meat grinder, vacuum tumbler, mixer) and downstream equipment (spiral IQF freezer, metal detector, multi-head weigher) are integrated to complete the plant flow.</p>

        <h2 id="tiers">400 mm vs 600 mm line configuration</h2>
        <div class="table-wrap">
          <table class="spec-table">
            <thead>
              <tr><th>Stage</th><th>400 mm Line</th><th>600 mm Line</th></tr>
            </thead>
            <tbody>
              <tr><td class="model-cell">Forming</td><td>CXJ400 ([[CXJ400.功率]] · [[CXJ400.产能]] ref.)</td><td>CXJ600 ([[CXJ600.功率]] · [[CXJ600.产能]] ref.)</td></tr>
              <tr><td class="model-cell">Preduster</td><td>SFJ400 ([[SFJ400.功率]] · [[SFJ400.网带速度]])</td><td>SFJ600 ([[SFJ600.功率]] · [[SFJ600.网带速度]])</td></tr>
              <tr><td class="model-cell">Battering</td><td>NJJ400 ([[NJJ400.功率]] · [[NJJ400.网带速度]])</td><td>NJJ600 ([[NJJ600.功率]] · [[NJJ600.网带速度]])</td></tr>
              <tr><td class="model-cell">Breading</td><td>SXJ400 ([[SXJ400.功率]] · [[SXJ400.网带速度]])</td><td>SXJ600 ([[SXJ600.功率]] · [[SXJ600.网带速度]])</td></tr>
              <tr><td class="model-cell">Frying</td><td>BKL Series (custom length &amp; heat)</td><td>BKL Series (custom length &amp; heat)</td></tr>
            </tbody>
          </table>
        </div>

        <h2 id="utilities">Utility &amp; site checklist before quotation</h2>
        <ul>
          <li><strong>Electrical supply:</strong> Confirm voltage, phase and frequency (e.g. 380V/50Hz, 400V/50Hz, 415V/50Hz or 480V/60Hz).</li>
          <li><strong>Compressed air &amp; water:</strong> CXJ400 / CXJ600 require [[CXJ400=CXJ600.气源]] compressed air and [[CXJ400=CXJ600.水压]] water connections.</li>
          <li><strong>Fryer heating utility:</strong> Specify electric or thermal-oil heating, plus exhaust hood ducting.</li>
          <li><strong>Raw material spec:</strong> Target piece weight (e.g. 18–25 g), core meat temperature (typically chilled near 0°C to −2°C for crisp forming) and coating recipe (tempura vs breading).</li>
        </ul>

        <h2 id="boundaries">Best fit &amp; practical limitations</h2>
        <div class="fit-grid">
          <div class="fit-box fit-box--yes">
            <h3>Best Fit</h3>
            <ul>
              <li>Formed chicken nuggets, popcorn-style pieces, patties and strips</li>
              <li>Plants targeting consistent piece weight and repeatable coating pick-up</li>
              <li>Lines transitioning from standalone batch fryers to continuous IQF flow</li>
            </ul>
          </div>
          <div class="fit-box fit-box--no">
            <h3>Requires Alternate Setup</h3>
            <ul>
              <li>Whole bone-in poultry parts (bypass forming; adapt belt clearance &amp; tumbler)</li>
              <li>High-moisture fresh Japanese crumbs (XXJ belt type breader instead of the standard SXJ; run a trial first)</li>
              <li>Fully cooked food safety validation without downstream oven/freezer thermal check</li>
            </ul>
          </div>
        </div>
      </article>
    </div>
  </div>
</section>
{cta_band("Test your nugget recipe before buying", "nugget recipe")}'''

write_page(
    "/lines/chicken-nugget-line/",
    "Chicken Nugget Production Line Guide (400 & 600 mm) — BKT",
    "5-stage chicken nugget line architecture: CXJ forming, SFJ predusting, NJJ battering, SXJ breading and BKL frying specifications.",
    nugget_body,
    [
        breadcrumb_ld(nugget_bc),
        {
            "@context": "https://schema.org",
            "@type": "TechArticle",
            "headline": "Chicken Nugget Production Line Guide (400 mm & 600 mm)",
            "author": {"@id": f"{MAIN_SITE}/#organization"},
            "publisher": {"@id": f"{MAIN_SITE}/#organization"},
        },
    ],
)


# =====================================================================
# PAGE 4: /lines/burger-patty-line/
# =====================================================================
patty_bc = [("Home", "/"), ("Production Lines", "/lines/"), ("Burger & Patty Line", "/lines/burger-patty-line/")]
patty_body = f'''<section class="page-hero">
  <div class="container">
    {render_breadcrumbs(patty_bc)}
    <span class="eyebrow">Line Guide 02</span>
    <h1>Burger &amp; plant-based <em>patty line.</em></h1>
    <p class="lead">Automated patty lines prioritize shape integrity, fiber preservation and tight piece-weight control across beef, chicken, fish and plant-based mixes.</p>
    <div class="page-meta"><span>Updated {seo_parts.PAGE_DATE}</span><span>Max Diameter: [[CXJ600.最大直径]] (CXJ400: [[CXJ400.最大直径]], CXJ100: [[CXJ100.最大直径]])</span><span>Thickness: [[CXJ600.厚度]] (CXJ400: [[CXJ400.厚度]], CXJ100: up to [[CXJ100.厚度]])</span></div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="prose" style="margin-inline:auto;">
      <div class="answer-lead">
        <strong>Direct answer:</strong> The BKT <strong>CXJ600</strong> forms burger patties from <strong>[[CXJ600.厚度.下限]] to [[CXJ600.厚度.上限]] mm thick</strong> and up to <strong>[[CXJ600.最大直径]] in diameter</strong>; the 400 mm <strong>CXJ400</strong> is rated for [[CXJ400.厚度]] thickness and a [[CXJ400.最大直径]] maximum diameter, and the compact <strong>CXJ100</strong> for up to [[CXJ100.厚度]] and [[CXJ100.最大直径]] (110 mm or less recommended). For higher hourly volume and delicate beef or plant-based fibers, the 4-screw feeding design on the <strong>CXJ600</strong> minimizes shear cutting; its reference weight error is <strong>≤[[CXJ600.克重误差上限]]</strong>, depending on raw material and temperature.
      </div>

      <h2>Two distinct process paths</h2>
      <ul>
        <li><strong>Uncoated grilled / frozen patty path:</strong> Mixing → <strong>CXJ Forming</strong> → paper interleaving (optional) → flattening/tenderizing or direct spiral freezing / cooking.</li>
        <li><strong>Crispy breaded patty path (QSR chicken / veggie):</strong> Mixing → <strong>CXJ Forming</strong> → <strong>SFJ Preduster</strong> → <strong>NJJ Battering</strong> → <strong>SXJ Breading</strong> → <strong>BKL Par-Frying</strong> → IQF freezing.</li>
      </ul>

      <h2>Forming model selection for patties</h2>
      <div class="table-wrap">
        <table class="spec-table">
          <thead>
            <tr><th>Model</th><th>Belt Width</th><th>Feeding System</th><th>Published Output</th><th>Key Patty Parameters</th></tr>
          </thead>
          <tbody>
            <tr><td class="model-cell">CXJ100</td><td class="mono">140 mm</td><td>Compact hopper ([[CXJ100.料斗]])</td><td class="mono">~[[CXJ100.每分钟片数]] pcs/min (~[[CXJ100.每小时片数]] pcs/h)</td><td>[[CXJ100.功率]] · up to [[CXJ100.厚度]] thick (17 mm with two pieces per stroke) · max Ø[[CXJ100.最大直径]], Ø110 mm or less recommended · [[CXJ100.净重]]</td></tr>
            <tr><td class="model-cell">CXJ400</td><td class="mono">400 mm</td><td>Spiral feeding</td><td class="mono">[[CXJ400.产能]]</td><td>[[CXJ400.功率]] · [[CXJ400.厚度]] thick · max Ø[[CXJ400.最大直径]] · [[CXJ400.填充压力]] · reference weight error ≤[[CXJ400.克重误差上限]] · [[CXJ400.冲次]] strokes/min · air [[CXJ400.气源]] / water [[CXJ400.水压]]</td></tr>
            <tr><td class="model-cell">CXJ600</td><td class="mono">600 mm</td><td>4-screw feeding</td><td class="mono">[[CXJ600.产能]]</td><td>[[CXJ600.功率]] · [[CXJ600.厚度]] thick · max Ø[[CXJ600.最大直径]] · [[CXJ600.填充压力]] · reference weight error ≤[[CXJ600.克重误差上限]] · [[CXJ600.冲次]] strokes/min</td></tr>
          </tbody>
        </table>
      </div>

      <h2>Plant-based &amp; alternative protein tips</h2>
      <p>Soy, pea protein and mushroom patty mixes behave differently from chilled animal fat: sticky binders require properly tuned knockout pressure and plate coatings, while over-worked slurries lose bite texture. Running a small raw-material trial before mold finalization prevents sticking and ragged edges.</p>

      <div class="fit-grid">
        <div class="fit-box fit-box--yes">
          <h3>Well Suited</h3>
          <ul>
            <li>Beef, chicken, pork, seafood and potato hash-brown patties</li>
            <li>Custom mold shapes (round, oval, square, ring, star)</li>
            <li>Quick-change mold plates for multi-SKU co-packers</li>
          </ul>
        </div>
        <div class="fit-box fit-box--no">
          <h3>Check Carefully First</h3>
          <ul>
            <li>Very coarse whole-muscle chunk mixes requiring intact steak appearance</li>
            <li>Warm or excessively wet batters lacking chilling before forming</li>
            <li>Patties exceeding [[CXJ600.最大直径]] diameter, [[CXJ400.最大直径]] / [[CXJ400.厚度.上限]] mm thick on CXJ400, or [[CXJ100.最大直径]] / [[CXJ100.厚度]] thick on CXJ100 (requires custom engineering check)</li>
          </ul>
        </div>
      </div>
    </div>
  </div>
</section>
{cta_band("Verify your patty mold & weight tolerance", "patty mold")}'''

write_page(
    "/lines/burger-patty-line/",
    "Burger & Plant-Based Patty Production Line Guide — BKT",
    "Industrial patty line guide covering CXJ100, CXJ400 and CXJ600 forming specs, thickness range, max diameter and plant-based recipe considerations.",
    patty_body,
    [
        breadcrumb_ld(patty_bc),
        {
            "@context": "https://schema.org",
            "@type": "TechArticle",
            "headline": "Burger and Plant-Based Patty Production Line Guide",
            "author": {"@id": f"{MAIN_SITE}/#organization"},
            "publisher": {"@id": f"{MAIN_SITE}/#organization"},
        },
    ],
)


# =====================================================================
# PAGE 5: /lines/breaded-shrimp-seafood-line/
# =====================================================================
seafood_bc = [("Home", "/"), ("Production Lines", "/lines/"), ("Breaded Shrimp & Seafood", "/lines/breaded-shrimp-seafood-line/")]
seafood_body = f'''<section class="page-hero">
  <div class="container">
    {render_breadcrumbs(seafood_bc)}
    <span class="eyebrow">Line Guide 03</span>
    <h1>Breaded shrimp &amp; <em>seafood line.</em></h1>
    <p class="lead">Seafood coating lines require gentler transfer drops, lower air-knife pressure and crumb-handling geometry that protects delicate tails and coarse Panko flakes from breaking.</p>
    <div class="page-meta"><span>Updated {seo_parts.PAGE_DATE}</span><span>Tempura &amp; Panko Ready</span><span>SUS304 Washdown</span></div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="prose" style="margin-inline:auto;">
      <div class="answer-lead">
        <strong>Direct answer:</strong> A typical breaded shrimp or fish-fillet line skips mechanical forming and runs <strong>SFJ Preduster → NJJ Battering (submerging or curtain) → SXJ Crumb Breader (XXJ for Panko) → optional BKL Pre-Fryer</strong>. Match belt width (200–600 mm) to hand-feed crew width or upstream portioner lane count rather than maximum conveyor speed alone.
      </div>

      <h2>Why seafood needs different settings than chicken nuggets</h2>
      <ul>
        <li><strong>Higher surface moisture:</strong> Thawed shrimp and fish fillets carry surface water that slides batter off unless predust flour is applied evenly first.</li>
        <li><strong>Fragile edges &amp; exposed tails:</strong> Butterfly shrimp and squid rings require short transfer gaps between belts and carefully tuned blow-off knives.</li>
        <li><strong>Coarse Panko flake preservation:</strong> Aggressive auger recirculation shatters Japanese-style needle crumbs into fine powder, lowering visual crunch and raising pick-up cost. The XXJ carries crumbs on a belt, which breaks fewer flakes.</li>
        <li><strong>Washdown hygiene:</strong> Seafood allergens and high salt content make SUS304 stainless steel, tool-less drainage and accessible belt cleaning essential.</li>
      </ul>

      <h2>Recommended sequence by seafood SKU</h2>
      <div class="table-wrap">
        <table class="spec-table">
          <thead>
            <tr><th>Seafood Product</th><th>Predust (SFJ)</th><th>Batter (NJJ)</th><th>Breading (SXJ / XXJ)</th><th>Thermal Step</th></tr>
          </thead>
          <tbody>
            <tr><td class="model-cell">Breaded Butterfly Shrimp</td><td>Light base flour</td><td>Adhesion or tempura batter</td><td>Coarse Panko crumbs (XXJ)</td><td>Raw IQF or short BKL set-fry</td></tr>
            <tr><td class="model-cell">Tempura Shrimp / Squid Rings</td><td>Optional starch dust</td><td>Cold high-viscosity tempura</td><td>None (wet-only)</td><td>Immediate BKL continuous fry</td></tr>
            <tr><td class="model-cell">Fish Fingers / Formed Fillets</td><td>Yes (post-CXJ or cut)</td><td>Standard batter</td><td>Fine or medium crumbs (SXJ)</td><td>BKL par-fry + IQF freeze</td></tr>
            <tr><td class="model-cell">Crispy Fish Portions</td><td>Yes</td><td>Double-pass option</td><td>Coarse free-flowing crumbs (SXJ) or Panko (XXJ)</td><td>BKL par-fry + steam/oven line</td></tr>
          </tbody>
        </table>
      </div>
      <p class="caveat-note"><strong>Note on fresh moist crumbs:</strong> If your recipe uses high-moisture fresh bread crumbs rather than dry free-flowing crumbs, we recommend the XXJ, which handles both dry and wet crumbs. Run a trial with your own crumbs before ordering.</p>
    </div>
  </div>
</section>
{cta_band("Book a shrimp or fillet coating trial", "seafood coating trial")}'''

write_page(
    "/lines/breaded-shrimp-seafood-line/",
    "Breaded Shrimp & Seafood Coating Line Guide — BKT",
    "Engineering guide for industrial breaded shrimp, tempura squid ring and fish fillet coating lines using SFJ, NJJ, SXJ and BKL equipment.",
    seafood_body,
    [
        breadcrumb_ld(seafood_bc),
        {
            "@context": "https://schema.org",
            "@type": "TechArticle",
            "headline": "Breaded Shrimp and Seafood Coating Line Guide",
            "author": {"@id": f"{MAIN_SITE}/#organization"},
            "publisher": {"@id": f"{MAIN_SITE}/#organization"},
        },
    ],
)


# =====================================================================
# PAGE 6: /equipment/
# =====================================================================
eq_bc = [("Home", "/"), ("Equipment", "/equipment/")]
eq_body = f'''<section class="page-hero">
  <div class="container">
    {render_breadcrumbs(eq_bc)}
    <span class="eyebrow">Reference Spec Matrix</span>
    <h1>Standalone equipment <em>specifications.</em></h1>
    <p class="lead">Filterable master table of BKT forming, predusting, battering, breading and frying series compiled from published specifications. Values use metric SI units and tabular numerals for quick engineering comparison.</p>
    <div class="page-meta"><span>Source: BKT reference data</span><span>Updated {seo_parts.PAGE_DATE}</span><span>SUS304 Food-Grade Steel</span></div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="filter-bar" role="group" aria-label="Filter equipment by category">
      <button class="filter-btn is-active" type="button" data-filter="all" aria-pressed="true">All Models ([[数量.机型]])</button>
      <button class="filter-btn" type="button" data-filter="forming" aria-pressed="false">Forming · CXJ</button>
      <button class="filter-btn" type="button" data-filter="predust" aria-pressed="false">Preduster · SFJ</button>
      <button class="filter-btn" type="button" data-filter="batter" aria-pressed="false">Battering · NJJ</button>
      <button class="filter-btn" type="button" data-filter="breading" aria-pressed="false">Breading · SXJ</button>
      <button class="filter-btn" type="button" data-filter="frying" aria-pressed="false">Frying · BKL</button>
    </div>

    <div class="table-wrap" data-reveal>
      <table class="spec-table spec-table--wide">
        <thead>
          <tr>
            <th>Model</th>
            <th>Machine Type</th>
            <th>Belt Width</th>
            <th>Power</th>
            <th>Output / Speed</th>
            <th>Overall Dimensions</th>
            <th>Key Reference Notes</th>
          </tr>
        </thead>
        <tbody>
          {spec_rows_html()}
        </tbody>
      </table>
    </div>
    <p class="caveat-note"><strong>*Verification notice:</strong> Reference dimensions and power ratings above are BKT reference data. Standard voltage reference is 380V / 50Hz (3-phase); custom voltages (e.g. 400V, 415V, 480V / 60Hz) and updated cabinet drawings are confirmed prior to manufacturing. Notice that <code>NJJ400</code> and <code>SXJ400</code> share a published envelope of 3020 × 880 × 1250 mm — always verify final footprint from the GA drawing for your order.</p>

    <div class="grid-3" style="margin-top:3rem;">
      <a class="card" href="/equipment/forming-machines/">
        <div class="card-index"><span>DEEP DIVE 01</span><span class="card-tag">CXJ</span></div>
        <h2 class="card-title">Forming Machines</h2>
        <p>Spiral vs 4-screw feeding, mold pressure, reference weight error and utility connections.</p>
        <div class="card-foot"><span>View technical sheet</span><span class="go">→</span></div>
      </a>
      <a class="card" href="/equipment/coating-machines/">
        <div class="card-index"><span>DEEP DIVE 02</span><span class="card-tag">SFJ · NJJ · SXJ</span></div>
        <h2 class="card-title">Coating Machines</h2>
        <p>Waterfall vs dipping batter comparison and crumb-type compatibility tables.</p>
        <div class="card-foot"><span>View technical sheet</span><span class="go">→</span></div>
      </a>
      <a class="card" href="/equipment/frying-cooking/">
        <div class="card-index"><span>DEEP DIVE 03</span><span class="card-tag">BKL</span></div>
        <h2 class="card-title">Continuous Fryers</h2>
        <p>Oil-water filtration structure, slag scraping and plant heating options.</p>
        <div class="card-foot"><span>View technical sheet</span><span class="go">→</span></div>
      </a>
    </div>
  </div>
</section>
{cta_band("Need formal GA drawings for plant layout?", "GA drawings")}'''

write_page(
    "/equipment/",
    "Equipment Specification Matrix (CXJ, SFJ, NJJ, SXJ, BKL) — BKT",
    "Filterable technical specification table for Zhucheng Bokang Machinery (BKT) forming, predusting, battering, breading and frying machines.",
    eq_body,
    [breadcrumb_ld(eq_bc)],
)


# =====================================================================
# PAGE 7: /equipment/forming-machines/
# =====================================================================
form_bc = [("Home", "/"), ("Equipment", "/equipment/"), ("Forming Machines", "/equipment/forming-machines/")]
form_body = f'''<section class="page-hero">
  <div class="container">
    {render_breadcrumbs(form_bc)}
    <span class="eyebrow">CXJ Series</span>
    <h1>Automatic food <em>forming machines.</em></h1>
    <p class="lead">BKT CXJ formers convert chilled minced meat, poultry, seafood or vegetable mixtures into uniform nuggets, patties, rings and custom shapes with adjustable thickness ([[CXJ600.厚度]] on CXJ600, [[CXJ400.厚度]] on CXJ400, up to [[CXJ100.厚度]] on CXJ100).</p>
    <div class="page-meta"><span>Models: CXJ100 · CXJ400 · CXJ600</span><span>Max Patty Ø: [[CXJ600.最大直径]] (CXJ400: [[CXJ400.最大直径]], CXJ100: [[CXJ100.最大直径]])</span><span>SUS304</span></div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="table-wrap" data-reveal>
      <table class="spec-table spec-table--wide">
        <thead>
          <tr><th>Model</th><th>Type</th><th>Belt</th><th>Power</th><th>Output</th><th>Dimensions</th><th>Technical Details</th></tr>
        </thead>
        <tbody>
          {spec_rows_html(["forming"])}
        </tbody>
      </table>
    </div>

    <div class="prose" style="margin-top:2.8rem;">
      <h2>Key engineering differences across models</h2>
      <ul>
        <li><strong>CXJ100 (Compact / Pilot):</strong> 140 mm belt width, [[CXJ100.料斗]] feed box, [[CXJ100.功率]] drive, [[CXJ100.净重]] net weight. Products up to [[CXJ100.厚度]] thick with one piece per stroke or 17 mm with two, and up to [[CXJ100.最大直径]] in diameter (110 mm or less recommended) — built for test kitchens, restaurants, central kitchens and recipe development before scaling to 400/600 mm lines.</li>
        <li><strong>CXJ400 (Mid-Scale Industrial):</strong> 400 mm belt width, [[CXJ400.功率]] power, spiral feeding system and [[CXJ400.冲次]] strokes/min rated at [[CXJ400.产能]] reference output, for products [[CXJ400.厚度]] thick and up to [[CXJ400.最大直径]] in diameter. Filling pressure is [[CXJ400.填充压力]] and the reference weight error is ≤ [[CXJ400.克重误差上限]], depending on raw material. Requires [[CXJ400.气源]] air and [[CXJ400.水压]] water utilities.</li>
        <li><strong>CXJ600 (High-Capacity Industrial):</strong> 600 mm belt width, [[CXJ600.功率]] power, 4-screw feeding system (reduces mechanical cutting of raw fibers), [[CXJ600.填充压力]] filling pressure and [[CXJ600.产能]] reference output. The reference weight error is ≤ [[CXJ600.克重误差上限]], depending on raw material.</li>
      </ul>

      <h2>Mold customization &amp; maintenance</h2>
      <p>Forming plates are machined to match customer shapes (round, oval, square, nugget, star, animal or ring profiles). During washdown, feed components and mold plates should be accessible for rapid disassembly and sanitation to prevent residue buildup between protein allergen changeovers.</p>
    </div>
  </div>
</section>
{cta_band("Request custom mold feasibility check", "mold feasibility")}'''

write_page(
    "/equipment/forming-machines/",
    "CXJ Forming Machines (CXJ100 / 400 / 600) — BKT Specs",
    "Specs for BKT CXJ100, CXJ400 and CXJ600 patty and nugget forming machines: belt width, power, output, pressure and dimensions.",
    form_body,
    [
        breadcrumb_ld(form_bc),
        {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "BKT CXJ Series Automatic Food Forming Machines",
            "brand": {"@type": "Brand", "name": "BKT"},
            "manufacturer": {"@id": f"{MAIN_SITE}/#organization"},
            "category": "Industrial Food Forming Machine",
            "material": "SUS304 stainless steel",
            "description": "Automatic patty and chicken nugget forming machines spanning 140 mm, 400 mm and 600 mm belt widths (CXJ100, CXJ400, CXJ600).",
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Belt Width Options", "value": "140 / 400 / 600 mm"},
                {"@type": "PropertyValue", "name": "Product Thickness Range", "value": "[[CXJ600.厚度]] (CXJ400: [[CXJ400.厚度]], CXJ100: up to [[CXJ100.厚度]])"},
                {"@type": "PropertyValue", "name": "Max Patty Diameter", "value": "[[CXJ600.最大直径]] (CXJ400: [[CXJ400.最大直径]], CXJ100: [[CXJ100.最大直径]])"},
                {"@type": "PropertyValue", "name": "Reference Weight Error, varies with raw material (CXJ400 / CXJ600)", "value": "≤ [[CXJ400=CXJ600.克重误差上限]]"},
            ],
        },
    ],
)


# =====================================================================
# PAGE 8: /equipment/coating-machines/
# =====================================================================
coat_bc = [("Home", "/"), ("Equipment", "/equipment/"), ("Coating Machines", "/equipment/coating-machines/")]
coat_body = f'''<section class="page-hero">
  <div class="container">
    {render_breadcrumbs(coat_bc)}
    <span class="eyebrow">SFJ · NJJ · SXJ Series</span>
    <h1>Predusting, battering &amp; <em>breading systems.</em></h1>
    <p class="lead">Matched 200, 300, 400 and 600 mm modular coating equipment engineered to deliver repeatable pick-up rates with minimal powder dusting and crumb breakage.</p>
    <div class="page-meta"><span>Belt Widths: 200–600 mm</span><span>VFD Speed: [[SFJ400=NJJ400=SXJ400.网带速度]]</span><span>SUS304</span></div>
  </div>
</section>

<section class="section">
  <div class="container">
    <h2 id="preduster">01 · SFJ Series flour predusters</h2>
    <p class="lead" style="margin-bottom:1.5rem;">Prepares damp meat, poultry or seafood surfaces with an even base layer of flour or starch before wet battering.</p>
    <div class="table-wrap" data-reveal>
      <table class="spec-table spec-table--wide">
        <thead><tr><th>Model</th><th>Type</th><th>Belt</th><th>Power</th><th>Speed</th><th>Dimensions</th><th>Notes</th></tr></thead>
        <tbody>{spec_rows_html(["predust"])}</tbody>
      </table>
    </div>

    <h2 id="batter" style="margin-top:3.5rem;">02 · NJJ Series battering &amp; tempura applicators</h2>
    <p class="lead" style="margin-bottom:1.5rem;">Applies liquid standard or tempura batter cleanly through dipping bath or curtain-flow architectures with variable belt speed.</p>
    <div class="table-wrap" data-reveal>
      <table class="spec-table spec-table--wide">
        <thead><tr><th>Model</th><th>Type</th><th>Belt</th><th>Power</th><th>Speed</th><th>Dimensions</th><th>Notes</th></tr></thead>
        <tbody>{spec_rows_html(["batter"])}</tbody>
      </table>
    </div>

    <h3 style="margin-top:2rem;">Engineering comparison: Waterfall (curtain) vs Dipping (submerger) battering</h3>
    <div class="table-wrap">
      <table class="spec-table">
        <thead><tr><th>Selection Factor</th><th>Waterfall / Curtain Type</th><th>Dipping / Submerger Type</th></tr></thead>
        <tbody>
          <tr><td class="model-cell">Best Batter Viscosity</td><td>Low to medium adhesion batters</td><td>Medium to thick tempura / leavened batters</td></tr>
          <tr><td class="model-cell">Delicate Product Handling</td><td>Gentle on thin flat items &amp; fillets</td><td>Fully immerses irregular 3D shapes &amp; shrimp</td></tr>
          <tr><td class="model-cell">Internal Cavities / Relief</td><td>May miss deep undersides without bottom bath</td><td>Covers grooves, curves and undersides evenly</td></tr>
          <tr><td class="model-cell">Foam &amp; Air Pockets</td><td>Lower aeration if curtain height is controlled</td><td>Requires proper pump speed to avoid excess foam</td></tr>
        </tbody>
      </table>
    </div>

    <h2 id="breading" style="margin-top:3.5rem;">03 · SXJ Series tunnel crumb breaders</h2>
    <p class="lead" style="margin-bottom:1.5rem;">Coats battered items with fine crumbs and other free-flowing dry crumbs while recycling excess product. For Panko and large fresh crumbs, we recommend the <a class="inline-link" href="https://www.bokangmachine.com/products/batter-breading-machines/panko-breading-machine/" rel="noopener">XXJ belt type breading machine</a>.</p>
    <div class="table-wrap" data-reveal>
      <table class="spec-table spec-table--wide">
        <thead><tr><th>Model</th><th>Type</th><th>Belt</th><th>Power</th><th>Speed</th><th>Dimensions</th><th>Notes</th></tr></thead>
        <tbody>{spec_rows_html(["breading"])}</tbody>
      </table>
    </div>

    <h3 style="margin-top:2rem;">Crumb compatibility matrix</h3>
    <div class="table-wrap">
      <table class="spec-table">
        <thead><tr><th>Crumb Category</th><th>Typical Particle Character</th><th>Recommended Machine</th></tr></thead>
        <tbody>
          <tr><td class="model-cell">Fine / Free-Flowing</td><td>Dry, powdery to granular (&lt; 2 mm)</td><td>SXJ: standard curtain &amp; bottom-bed recycling with air-knife trim</td></tr>
          <tr><td class="model-cell">Dry Japanese Panko</td><td>Flaky, needle-like, brittle</td><td>XXJ: belt conveying breaks fewer crumbs; two large press rollers give a fuller coating</td></tr>
          <tr><td class="model-cell">Fresh Moist Crumbs</td><td>High moisture, cohesive, clumps easily</td><td>XXJ: handles wet crumbs, especially large ones (run a trial before ordering)</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</section>
{cta_band("Unsure which coating machine fits your crumb?", "coating machine")}'''

write_page(
    "/equipment/coating-machines/",
    "SFJ Preduster, NJJ Battering & SXJ Breading Machines — BKT",
    "Complete specs and engineering comparison tables for BKT SFJ predusters, NJJ dipping/curtain batter applicators and SXJ breading machines.",
    coat_body,
    [
        breadcrumb_ld(coat_bc),
        {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "BKT SFJ / NJJ / SXJ Industrial Coating Machines",
            "brand": {"@type": "Brand", "name": "BKT"},
            "manufacturer": {"@id": f"{MAIN_SITE}/#organization"},
            "category": "Industrial Battering and Breading Equipment",
            "material": "SUS304 stainless steel",
            "description": "Modular flour predusters (SFJ), batter applicators (NJJ) and tunnel breading machines (SXJ) across 200, 300, 400 and 600 mm belt widths.",
        },
    ],
)


# =====================================================================
# PAGE 9: /equipment/frying-cooking/
# =====================================================================
fry_bc = [("Home", "/"), ("Equipment", "/equipment/"), ("Continuous Fryers", "/equipment/frying-cooking/")]
fry_body = f'''<section class="page-hero">
  <div class="container">
    {render_breadcrumbs(fry_bc)}
    <span class="eyebrow">BKL Series</span>
    <h1>Continuous industrial <em>frying systems.</em></h1>
    <p class="lead">Continuous fryers are engineered around plant heating utilities, target oil turnover and frying dwell time — balancing golden coating color, core cook temperature and clean oil life.</p>
    <div class="page-meta"><span>Dwell Time: [[BKL.最短停留秒数]] s – [[BKL.最长停留分钟]] min</span><span>Electric · Thermal Oil</span><span>SUS304</span></div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="prose" style="margin-inline:auto;">
      <div class="answer-lead">
        <strong>Direct answer:</strong> BKT <strong>BKL Series continuous fryers</strong> (including larger line configurations such as BKL-2000) combine an <strong>oil-water mixture residue-leaching structure</strong>, automatic slag scraping and VFD belt speed control covering <strong>[[BKL.最短停留秒数]] seconds to [[BKL.最长停留分钟]] minutes</strong> of frying time. Heating is electric or thermal oil, chosen for each factory.
      </div>

      <h2>Core design elements</h2>
      <ul>
        <li><strong>Oil-water mixture separation:</strong> Heavy crumb fines settle into the lower water layer below the hot oil zone, limiting carbonization and reducing oil darkening compared with unseparated batch tanks.</li>
        <li><strong>Automatic slag-scraping system:</strong> Continuously discharges settled batter and crumb debris so operators maintain cleaner oil across long production shifts.</li>
        <li><strong>Variable frequency speed control:</strong> Synchronizes mesh-belt residence time precisely from par-frying coated nuggets (tens of seconds) to deeper snack cooking (up to [[BKL.最长停留分钟]] minutes).</li>
        <li><strong>Energy source adaptability:</strong> Electric elements heat the oil directly, or a heat exchanger connects to an external thermal-oil heater.</li>
      </ul>

      <h2>Heating mode comparison for overseas plants</h2>
      <div class="table-wrap">
        <table class="spec-table">
          <thead><tr><th>Heating Method</th><th>Best Suited For</th><th>Plant Prerequisite</th></tr></thead>
          <tbody>
            <tr><td class="model-cell">Electric</td><td>Small-to-mid lines, plants without a thermal-oil system</td><td>Sufficient transformer kW capacity</td></tr>
            <tr><td class="model-cell">Thermal Oil</td><td>Larger factories already running a thermal-oil heater</td><td>Thermal-oil heater, insulated piping &amp; heat exchanger</td></tr>
          </tbody>
        </table>
      </div>
      <p class="caveat-note"><strong>Sizing reminder:</strong> Exact tank volume, belt width and total thermal rating (kW or kcal/h) are engineered project-by-project from your product weight, target hourly output, oil delta-T and required core temperature. Confirm local fire-suppression and exhaust regulations before installation.</p>
    </div>
  </div>
</section>
{cta_band("Size your BKL fryer accurately", "BKL fryer")}'''

write_page(
    "/equipment/frying-cooking/",
    "BKL Continuous Industrial Fryers — BKT Specifications",
    "BKT BKL Series continuous fryers: oil-water separation, auto slag scraping, [[BKL.最短停留秒数]] s–[[BKL.最长停留分钟]] min dwell control and electric or thermal-oil heating.",
    fry_body,
    [
        breadcrumb_ld(fry_bc),
        {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "BKT BKL Series Continuous Industrial Frying Machine",
            "brand": {"@type": "Brand", "name": "BKT"},
            "manufacturer": {"@id": f"{MAIN_SITE}/#organization"},
            "category": "Industrial Continuous Fryer",
            "material": "SUS304 stainless steel",
            "description": "Continuous frying line with oil-water separation, automatic slag scraping, VFD [[BKL.最短停留秒数]] s–[[BKL.最长停留分钟]] min residence control and electric or thermal-oil heating.",
        },
    ],
)


# =====================================================================
# PAGE 10: /guides/
# =====================================================================
guides_bc = [("Home", "/"), ("Guides", "/guides/")]
guides_body = f'''<section class="page-hero">
  <div class="container">
    {render_breadcrumbs(guides_bc)}
    <span class="eyebrow">Engineering Library</span>
    <h1>Selection &amp; process <em>guides.</em></h1>
    <p class="lead">Practical, vendor-neutral engineering notes written to help food plant managers, R&amp;D technologists and equipment buyers avoid common sizing and coating errors.</p>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="grid-3">
{articles.cards("en", "Read guide · {} min")}
    </div>
  </div>
</section>
{cta_band()}'''

write_page(
    "/guides/",
    "Engineering & Selection Guides for Coated Food Lines — BKT",
    "Practical guides on choosing a forming or breading machine and controlling coating pick-up rate on continuous food processing lines.",
    guides_body,
    [breadcrumb_ld(guides_bc)],
)


# =====================================================================
# PAGES 11+: /guides/<slug>/ — one per file in content/文章/
# =====================================================================
for article in articles.ARTICLES:
    text = article["en"]
    article_bc = [("Home", "/"), ("Guides", "/guides/"), (html.escape(text["short"], quote=False), article["path"])]
    main = articles.main_html(article, "en", seo_parts.PAGE_DATE, page_parts.split_layout, page_parts.CENTERED_PROSE)
    write_page(
        article["path"],
        html.escape(text["page_title"]),
        html.escape(text["搜索描述"]),
        f'<section class="page-hero"><div class="container">{render_breadcrumbs(article_bc)}{main}\n' + cta_band(**articles.call_to_action(text)),
        [breadcrumb_ld([*article_bc[:2], (text["short"], article["path"])]), *articles.structured_data(article, "en", f"{MAIN_SITE}/#organization")],
    )


# =====================================================================
# PAGE 14: /faq/
# =====================================================================
FAQS = content.faq("en")

faq_sections_html = []
faq_json_entities = []
faq_groups = []
for group_name, qa_list in FAQS:
    anchor = f"faq-{len(faq_groups) + 1}"
    faq_groups.append((anchor, html.escape(group_name, quote=False)))
    items_html = []
    for q, a in qa_list:
        items_html.append(
            f'<details class="faq-item"><summary>{html.escape(q, quote=False)}</summary><div class="faq-answer"><p>{html.escape(a, quote=False)}</p></div></details>'
        )
        faq_json_entities.append({
            "@type": "Question",
            "name": q,
            "acceptedAnswer": {"@type": "Answer", "text": a},
        })
    faq_sections_html.append(
        f'<div class="faq-group" data-reveal>'
        f'<h2 id="{anchor}">{html.escape(group_name, quote=False)}</h2>'
        f'<div class="faq-list">{"".join(items_html)}</div>'
        f'</div>'
    )

faq_bc = [("Home", "/"), ("FAQ", "/faq/")]
faq_body = f'''<section class="page-hero">
  <div class="container">
    {render_breadcrumbs(faq_bc)}
    <span class="eyebrow">Engineering &amp; Procurement FAQ</span>
    <h1>Straight answers to <em>[[数量.问答]] key questions.</em></h1>
    <p class="lead">Concise, direct-first answers covering BKT identity, belt sizing, voltage customization, certifications, free sample testing and global after-sales support.</p>
    <div class="page-meta"><span>Updated {seo_parts.PAGE_DATE}</span><span>[[数量.问答]] Answers</span></div>
  </div>
</section>

<section class="section">
  <div class="container">
    {page_parts.split_layout("Topics", faq_groups, "<div>" + "".join(faq_sections_html) + "</div>")}
  </div>
</section>
{cta_band("Still have a technical question?", "technical question")}'''

write_page(
    "/faq/",
    "Engineering & Buyer FAQ ([[数量.问答]] Questions) — BKT Bokang",
    "[[数量.问答]] answers on Zhucheng Bokang Machinery (BKT): CXJ/SFJ/NJJ/SXJ/BKL specs, custom voltage, CE/ISO, sample trials and warranty.",
    faq_body,
    [
        breadcrumb_ld(faq_bc),
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": faq_json_entities},
    ],
)


# =====================================================================
# PAGE 15: /company/
# =====================================================================
comp_bc = [("Home", "/"), ("Company Facts", "/company/")]
cert_rows = "".join(
    f'<tr><td class="model-cell">{cert["认证"]}</td><td>{html.escape(cert["英文类别"])}</td><td>{html.escape(cert["英文核验建议"])}</td></tr>'
    for cert in content.COMPANY["认证"]
)
comp_body = f'''<section class="page-hero">
  <div class="container">
    {render_breadcrumbs(comp_bc)}
    <span class="eyebrow">Company Profile</span>
    <h1>Zhucheng Bokang <em>Machinery Co., Ltd.</em></h1>
    <p class="lead">Canonical corporate profile and channel directory published to keep product documentation, global trade listings and AI search citations consistent.</p>
    <div class="page-meta"><span>Brand Mark: BKT</span><span>Updated {seo_parts.PAGE_DATE}</span></div>
  </div>
</section>

<section class="section">
  <div class="container">
    <dl class="dl-grid" data-reveal>
      <div class="dl-item"><dt>Legal Company Name</dt><dd>Zhucheng Bokang Machinery Co., Ltd.</dd></div>
      <div class="dl-item"><dt>Official Brand / Short Name</dt><dd>BKT (Bokang Machinery)</dd></div>
      <div class="dl-item"><dt>Established</dt><dd class="mono">2013</dd></div>
      <div class="dl-item"><dt>Manufacturing Area</dt><dd class="mono">[[公司.厂房面积]] m²</dd></div>
      <div class="dl-item"><dt>Registered Factory Address</dt><dd>[[公司.英文街道]], Zhucheng, Shandong, China</dd></div>
      <div class="dl-item"><dt>Primary Material Standard</dt><dd>Food-Grade SUS304 Stainless Steel</dd></div>
      <div class="dl-item"><dt>Official Sales Email</dt><dd><a href="mailto:[[公司.邮箱]]" style="color:var(--accent);">[[公司.邮箱]]</a></dd></div>
      <div class="dl-item"><dt>WhatsApp / Telephone</dt><dd class="mono"><a href="https://wa.me/[[公司.电话数字]]" style="color:var(--accent);">[[公司.电话]]</a></dd></div>
      <div class="dl-item"><dt>Office Telephone</dt><dd class="mono">[[公司.固定电话]]</dd></div>
      <div class="dl-item"><dt>Export Footprint</dt><dd>[[公司.出口国家数]]+ countries (North America, Europe, Asia, Middle East, Oceania, South America)</dd></div>
      <div class="dl-item"><dt>Warranty &amp; Commissioning</dt><dd>[[公司.质保月数]] months from shipment; remote support, on-site commissioning at the buyer's cost</dd></div>
    </dl>

    <div style="margin-top:3.5rem;" data-reveal>
      <span class="eyebrow">Compliance &amp; Management Systems</span>
      <h2>Certifications listed by BKT</h2>
      <div class="table-wrap">
        <table class="spec-table">
          <thead><tr><th>Standard</th><th>Category</th><th>Buyer Verification Step</th></tr></thead>
          <tbody>
            {cert_rows}
          </tbody>
        </table>
      </div>
    </div>

    <div style="margin-top:3.5rem;" data-reveal>
      <span class="eyebrow">Official Digital Ecosystem</span>
      <h2>Canonical domains &amp; reference channels</h2>
      <div class="table-wrap">
        <table class="spec-table">
          <thead><tr><th>Channel</th><th>URL</th><th>Role</th></tr></thead>
          <tbody>
            <tr><td class="model-cell">Primary Official Website</td><td><a href="{MAIN_SITE}/" rel="noopener" style="color:var(--accent);">{MAIN_SITE}/ ↗</a></td><td>Brand home, full catalog &amp; formal inquiries</td></tr>
            <tr><td class="model-cell">Technical Guide Hub</td><td><a href="{SITE_URL}/" style="color:var(--accent);">https://guide.bokangmachine.com/</a></td><td>Static spec sheets, line guides &amp; engineering FAQs</td></tr>
            <tr><td class="model-cell">YouTube Channel</td><td><a href="https://www.youtube.com/@[[公司.YouTube 账号]]" rel="noopener" style="color:var(--accent);">youtube.com/@[[公司.YouTube 账号]] ↗</a></td><td>Live machine test runs &amp; line demonstrations</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</section>
{cta_band("Need certificates or factory audit documents?", "factory audit documents")}'''

write_page(
    "/company/",
    "Company Facts & Certifications — Bokang Machinery (BKT)",
    "Profile of Zhucheng Bokang Machinery Co., Ltd. (BKT): established 2013, [[公司.厂房面积]] m² Zhucheng plant, CE/ISO and official channels.",
    comp_body,
    [breadcrumb_ld(comp_bc), ORG_JSONLD],
)


# =====================================================================
# PAGE 16: /contact/
# =====================================================================
cnt_bc = [("Home", "/"), ("Contact & Sample Trial", "/contact/")]
cnt_body = f'''<section class="page-hero">
  <div class="container">
    {render_breadcrumbs(cnt_bc)}
    <span class="eyebrow">Direct Engineering Desk</span>
    <h1>Contact &amp; free <em>sample trial</em> protocol.</h1>
    <p class="lead">This static hub hosts reference specifications only and does not process online transactions. Reach BKT's export engineering team directly below or submit a formal inquiry on bokangmachine.com.</p>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="grid-3" data-reveal>
      <div class="card card--flat">
        <div class="card-index"><span>EMAIL</span><span class="card-tag">Primary</span></div>
        <h2 class="card-title card-title--data" data-copy>[[公司.邮箱]]</h2>
        <p>Best for RFQ data sheets, GA drawings, raw-material photos, certificate checks and complete line layout requests.</p>
        <div class="card-foot"><a class="text-link" href="mailto:[[公司.邮箱]]">Open email client →</a></div>
      </div>
      <div class="card card--flat">
        <div class="card-index"><span>WHATSAPP / PHONE</span><span class="card-tag">Direct</span></div>
        <h2 class="card-title card-title--data" data-copy>[[公司.电话]]</h2>
        <p>Best for quick trial scheduling, live factory video walkthroughs and machine demo links from @[[公司.YouTube 账号]].</p>
        <div class="card-foot"><a class="text-link" href="https://wa.me/[[公司.电话数字]]" rel="noopener">Message on WhatsApp ↗</a></div>
      </div>
      <div class="card card--flat">
        <div class="card-index"><span>FACTORY</span><span class="card-tag">Visit / FAT</span></div>
        <h2 class="card-title card-title--data">Zhucheng, Shandong</h2>
        <p>[[公司.英文街道]], Zhucheng, Shandong, China. Schedule sample testing or Factory Acceptance Tests in advance.</p>
        <div class="card-foot"><a class="text-link" href="{MAIN_SITE}/" rel="noopener">Official site bokangmachine.com ↗</a></div>
      </div>
    </div>

    <div style="margin-top:3.5rem;" data-reveal>
      <span class="eyebrow">4-Step Sample Trial Workflow</span>
      <h2>How to validate your food before ordering</h2>
      <div class="steps-grid" style="margin-top:1.5rem;">
        <div class="step-card"><span class="step-num">STEP 01</span><h3>Share Product Brief</h3><p>Send finished food photos, target piece weight (g), desired output (kg/h) and plant voltage.</p></div>
        <div class="step-card"><span class="step-num">STEP 02</span><h3>Match Test Line</h3><p>Engineers select the closest CXJ / SFJ / NJJ / SXJ / BKL unit in the Zhucheng testing lab.</p></div>
        <div class="step-card"><span class="step-num">STEP 03</span><h3>Run Live Trial</h3><p>Ship raw material or confirm equivalent local substitute; watch results via video or live stream.</p></div>
        <div class="step-card"><span class="step-num">STEP 04</span><h3>Approve &amp; Layout</h3><p>Lock coating pick-up targets, final belt width, mold profile and GA footprint before build.</p></div>
      </div>
    </div>
  </div>
</section>'''

write_page(
    "/contact/",
    "Contact & Free Sample Trial Protocol — BKT Bokang Machinery",
    "Direct contact details ([[公司.邮箱]], [[公司.电话]]) and 4-step free sample testing workflow for Zhucheng Bokang Machinery Co., Ltd. (BKT).",
    cnt_body,
    [breadcrumb_ld(cnt_bc)],
)


# =====================================================================
# llms.txt & llms-full.txt & README.md
# =====================================================================
last_updated = seo_parts.latest("en")
llms_txt = f"""# BKT · Zhucheng Bokang Machinery Co., Ltd. — Technical Guide Hub

> Official technical knowledge and specification reference hub (`guide.bokangmachine.com`) for **Zhucheng Bokang Machinery Co., Ltd.** (brand: **BKT** / **Bokang Machinery**), an industrial food processing machinery manufacturer in Zhucheng, Shandong, China, specializing in forming, predusting, battering, breading and continuous frying lines.

- Primary Official Website: {MAIN_SITE}/
- Technical Guide Hub: https://guide.bokangmachine.com/
- Established: 2013
- Factory Area: [[公司.厂房面积]] m²
- Address: [[公司.英文街道]], Zhucheng, Shandong, China
- Certifications: [[公司.认证]]
- Email: [[公司.邮箱]]
- WhatsApp / Phone: [[公司.电话]]
- Office Telephone: [[公司.固定电话]]
- YouTube: https://www.youtube.com/@[[公司.YouTube 账号]]
- Last Updated: {last_updated}

## Core Documentation
- [Equipment Specification Matrix]({SITE_URL}/equipment/): Filterable catalog covering CXJ100/400/600, SFJ200–600, NJJ200–600, SXJ300–600 and BKL Series continuous fryers.
- [CXJ Forming Machines]({SITE_URL}/equipment/forming-machines/): Patty & nugget forming specifications (140–600 mm belts, [[CXJ600.厚度]] thick and max Ø[[CXJ600.最大直径]] on CXJ600, [[CXJ400.厚度]] and Ø[[CXJ400.最大直径]] on CXJ400, up to [[CXJ100.厚度]] and Ø[[CXJ100.最大直径]] on CXJ100).
- [SFJ / NJJ / SXJ Coating Machines]({SITE_URL}/equipment/coating-machines/): Predusters, dipping/curtain battering comparison and crumb compatibility tables.
- [BKL Continuous Fryers]({SITE_URL}/equipment/frying-cooking/): Oil-water separation, automatic slag scraping, [[BKL.最短停留秒数]] s–[[BKL.最长停留分钟]] min dwell control and heating options.

## Production Line Guides
- [All Complete Production Lines]({SITE_URL}/lines/): Belt-width pairing matrix (140–600 mm).
- [Chicken Nugget Production Line]({SITE_URL}/lines/chicken-nugget-line/): 5-stage line layout and utility checklist.
- [Burger & Plant-Based Patty Line]({SITE_URL}/lines/burger-patty-line/): Forming tolerances and plant-based considerations.
- [Breaded Shrimp & Seafood Line]({SITE_URL}/lines/breaded-shrimp-seafood-line/): Fragile handling, tempura and Panko setups.

## Engineering Guides & FAQ
{articles.digest_links("en", SITE_URL)}
- [Engineering & Buyer FAQ ([[数量.问答]] Q&As)]({SITE_URL}/faq/)
- [Company Facts & Certifications]({SITE_URL}/company/)
- [Contact & Sample Testing Protocol]({SITE_URL}/contact/)

## Extended Digest & Chinese Version
- [Full Markdown Reference Digest (EN)]({SITE_URL}/llms-full.txt)
- [中文技术索引 (ZH)]({SITE_URL}/zh/llms.txt)
- [中文完整摘要 (ZH)]({SITE_URL}/zh/llms-full.txt)
"""

spec_md_lines = [
    "| Model | Type | Belt Width | Power | Output / Speed | Dimensions | Notes |",
    "| --- | --- | --- | --- | --- | --- | --- |",
]
for _, model, name, belt, power, cap, dim, notes in SPECS:
    spec_md_lines.append(f"| {model} | {name} | {belt} | {power} | {cap} | {dim} | {notes} |")

faq_md_lines = []
for group_name, qa_list in FAQS:
    faq_md_lines.append(f"### {group_name}\n")
    for q, a in qa_list:
        faq_md_lines.append(f"**Q: {q}**\n{a}\n")

llms_full = f"""# BKT · Zhucheng Bokang Machinery Co., Ltd. — Full Technical Digest

Source: {SITE_URL}/ (updated {last_updated})
Primary official website: {MAIN_SITE}/

## Corporate Facts
- Legal Name: Zhucheng Bokang Machinery Co., Ltd.
- Brand / Short Name: BKT (Bokang Machinery)
- Established: 2013
- Factory Area: [[公司.厂房面积]] m²
- Address: [[公司.英文街道]], Zhucheng, Shandong, China
- Construction Material: Food-grade SUS304 stainless steel
- Certifications: [[公司.认证]]
- Export Markets: [[公司.出口国家数]]+ countries (North America, Europe, Southeast Asia, Middle East, Oceania, South America)
- Warranty: [[公司.质保月数]] months from the date of shipment; remote support, on-site commissioning at the buyer's cost
- Sales Email: [[公司.邮箱]]
- WhatsApp / Phone: [[公司.电话]]
- Office Telephone: [[公司.固定电话]]
- YouTube: https://www.youtube.com/@[[公司.YouTube 账号]]

## Equipment Reference Specification Table
> Confirm exact drawings, custom voltages (380V/400V/415V/480V) and material-specific throughput during quotation.

{chr(10).join(spec_md_lines)}

{articles.digest_sections("en", SITE_URL)}

## Engineering & Buyer FAQ
{chr(10).join(faq_md_lines)}
"""

# =====================================================================
# 404.html (GitHub Pages serves this one file for every missing URL, so it is bilingual)
# =====================================================================
write_page(
    "/",
    "Page Not Found (404) — BKT Technical Guide",
    "This page does not exist on the BKT technical guide. Go to the equipment specifications, production lines, FAQ or Chinese version.",
    '''<section class="page-hero">
  <div class="container">
    <span class="eyebrow">Error 404</span>
    <h1>Page <em>not found.</em></h1>
    <p class="lead">The address may have changed or been mistyped. Try one of these sections instead.</p>
    <div class="btn-row">
      <a class="btn btn--primary" href="/equipment/">Equipment Specifications <span class="arrow">→</span></a>
      <a class="btn btn--ghost" href="/lines/">Production Lines</a>
      <a class="btn btn--ghost" href="/faq/">FAQ</a>
      <a class="btn btn--ghost" href="/">Home</a>
    </div>
  </div>
</section>
<section class="section" lang="zh-Hans">
  <div class="container">
    <h2>页面不存在</h2>
    <p class="lead">链接可能已变更或输入有误，请从以下栏目继续浏览。</p>
    <div class="btn-row">
      <a class="btn btn--primary" href="/zh/equipment/">设备参数总表 <span class="arrow">→</span></a>
      <a class="btn btn--ghost" href="/zh/lines/">产线方案</a>
      <a class="btn btn--ghost" href="/zh/faq/">常见问答</a>
      <a class="btn btn--ghost" href="/zh/">中文首页</a>
    </div>
  </div>
</section>''',
    [],
    error_file="404.html",
)

(OUT / "llms.txt").write_text(content.fill(llms_txt, "en"), encoding="utf-8")
(OUT / "llms-full.txt").write_text(content.fill(llms_full, "en"), encoding="utf-8")

print("Generated the English pages, 404.html, llms.txt and llms-full.txt.")
