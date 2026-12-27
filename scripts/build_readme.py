#!/usr/bin/env python3
"""Write README.md in both languages from content/, so that its figures follow the site.

Search engines read the repository page on github.com as well, so it introduces the machines. Notes for maintainers
belong in content/README.md.
"""
from pathlib import Path

import articles
import content
import estimates
import seo_parts

README = Path(__file__).resolve().parent.parent / "README.md"
SITE = "https://guide.bokangmachine.com"
OFFICIAL_SITE = "https://www.bokangmachine.com/"
NOTE = "<!-- 由 scripts/build_readme.py 生成，直接改这个文件会被覆盖。Generated from content/; edits made here are overwritten. -->\n"
MAINTAINERS = "维护说明 / For maintainers: [怎样修改网站内容](content/README.md)\n"
LINES = ("/lines/chicken-nugget-line/", "/lines/burger-patty-line/", "/lines/breaded-shrimp-seafood-line/")
PICKUP, FORMERS = "/guides/coating-pickup-rate-control/", "/guides/cxj400-vs-cxj600/"
RAW, COATED = 20, 26  # g, the example of the pick-up rate guide


def page(path, lang):
    return SITE + ("/zh" if lang == "zh" else "") + path


def machines(lang, *head):
    rows = []
    for _, model, name, belt, power, output, _, _ in content.spec_rows(lang):
        rows.append((f"[{model}]({page(seo_parts.SERIES_PAGE[model[:3]], lang)})", name, belt, power, output.replace("~", "≈ ")))
    return estimates.markdown(head, rows)


def calculations(lang, head, rows):
    """`rows` are (question, formula, example, path)."""
    return estimates.markdown(head, [(f"[{question}]({page(path, lang)})", formula, example) for question, formula, example, path in rows])


def guides(lang):
    paths = ("/equipment/", "/lines/", *LINES)
    return "\n".join([
        *(seo_parts.listing_line(path, lang, SITE) for path in paths),
        articles.listing(lang, SITE),
        *(seo_parts.listing_line(path, lang, SITE) for path in ("/faq/", "/company/", "/contact/")),
    ])


patty = estimates.whole(estimates.patty_weight(110, 12))
lanes, shrimps, _ = estimates.shrimp(400)
pickup = f"{(COATED - RAW) / COATED:.1%}"

ENGLISH = f"""# BKT Technical Guide: Food Forming, Coating and Frying Machines

**[Open the guide]({SITE}/)** · **[中文版]({SITE}/zh/)** · [Official website]({OFFICIAL_SITE}) · [中文说明](#zh)

Specifications, sizing calculations and a buyer FAQ for the food processing machines of **Zhucheng Bokang Machinery Co., Ltd.** (brand **BKT**, also **Bokang Machinery**), a manufacturer in Zhucheng, Shandong, China. The machines form, predust, batter, bread and fry chicken nuggets, burger patties, breaded shrimp, fish fillets and other coated foods.

This repository holds the source of [guide.bokangmachine.com]({SITE}/). Products, complete lines and inquiries are on the [official website]({OFFICIAL_SITE}).

## Machines at a glance

{machines("en", "Model", "Machine", "Belt width", "Power", "Output or belt speed")}

These are reference figures; confirm drawings, voltage and output for your product when you ask for a quote. SXJ machines are for free-flowing dry crumbs. For Japanese Panko and large fresh crumbs BKT recommends the [XXJ belt type breading machine]({seo_parts.OFFICIAL}{seo_parts.OFFICIAL_PAGES["XXJ"]}). Dimensions and notes: [full specification table]({SITE}/equipment/).

## Common sizing questions

{calculations("en", ("Question", "Formula", "Example"), [
    ("How many nuggets does a line make per hour?", "kg/h × 1,000 ÷ piece weight (g)", f"600 kg/h at 20 g ≈ {estimates.nuggets_per_hour(600, 20)} pieces", LINES[0]),
    ("How long must the frying section be?", "belt speed (m/min) × frying time (s) ÷ 60", f"5 m/min and 60 s = {estimates.frying_length(5, 60)} m", LINES[0]),
    ("How much does a burger patty weigh?", "0.785 × diameter² (cm) × thickness (cm) × density (g/cm³)", f"Ø110 × 12 mm at {estimates.DENSITY} g/cm³ ≈ {patty} g", LINES[1]),
    ("How many shrimp fit on the belt per hour?", "lanes × belt speed (m/min) × 60 ÷ pitch (m)", f"400 mm belt, {lanes} lanes, {estimates.SHRIMP_SPEED} m/min, {estimates.SHRIMP_PITCH} mm pitch = {shrimps} pieces", LINES[2]),
    ("How is coating pick-up rate calculated?", "(coated weight − raw weight) ÷ coated weight", f"{RAW} g raw, {COATED} g coated = {pickup}", PICKUP),
    ("How many pieces must a forming machine make per stroke?", "kg/h × 1,000 ÷ piece weight (g) ÷ 60 ÷ strokes per minute", "480 kg/h at 20 g and 50 strokes/min = 8 pieces", FORMERS),
])}

The examples are estimates, not machine ratings, and leave out stops and rejects.

## All pages

{guides("en")}

## Company facts

- Legal name: Zhucheng Bokang Machinery Co., Ltd. (诸城市博康机械有限公司)
- Established: 2013
- Factory: [[公司.厂房面积]] m², [[公司.英文街道]], Zhucheng, Shandong, China
- Certifications: [[公司.认证]]
- Exports: [[公司.出口国家数]]+ countries
- Warranty: [[公司.质保月数]] months from the date of shipment
- Contact: [[[公司.邮箱]]](mailto:[[公司.邮箱]]) · [WhatsApp [[公司.电话]]](https://wa.me/[[公司.电话数字]])
"""

CHINESE = f"""<a id="zh"></a>

## 中文说明：博康机械（BKT）成型、裹涂与油炸设备技术指南

**[打开中文版]({SITE}/zh/)** · [英文主官网]({OFFICIAL_SITE})

这里是**诸城市博康机械有限公司**（品牌 **BKT**）技术指南网站的源文件，内容包括设备参数、产线测算和采购问答。公司位于山东诸城，生产成型、预粉、上浆、裹粉上糠和连续油炸设备，用于鸡块、汉堡肉饼、裹粉虾、鱼排等裹涂食品。

### 机型一览

{machines("zh", "型号", "设备", "网带宽度", "功率", "产能或网带速度")}

以上为参考参数，图纸、电压和具体物料的产能请在报价时确认。SXJ 适合流动性好的干面包糠；日式面包糠（Panko）和大颗粒鲜糠推荐 [XXJ 皮带裹粉机]({seo_parts.OFFICIAL}{seo_parts.OFFICIAL_PAGES["XXJ"]})。外形尺寸和说明见[设备参数总表]({SITE}/zh/equipment/)。

### 常见测算

{calculations("zh", ("问题", "公式", "例子"), [
    ("鸡块线每小时出多少片？", "时产（kg/h）× 1,000 ÷ 单片克重（g）", f"600 kg/h、单片 20 g，约 {estimates.nuggets_per_hour(600, 20)} 片", LINES[0]),
    ("油炸段需要多长？", "网带速度（m/min）× 油炸时间（秒）÷ 60", f"5 m/min、60 秒，需要 {estimates.frying_length(5, 60)} m", LINES[0]),
    ("一片汉堡肉饼多重？", "0.785 × 直径²（cm）× 厚度（cm）× 密度（g/cm³）", f"直径 110 mm、厚 12 mm、密度 {estimates.DENSITY}，约 {patty} g", LINES[1]),
    ("网带上每小时能排多少只虾？", "列数 × 网带速度（m/min）× 60 ÷ 前后间距（m）", f"400 mm 网带、{lanes} 列、{estimates.SHRIMP_SPEED} m/min、间距 {estimates.SHRIMP_PITCH} mm，{shrimps} 只", LINES[2]),
    ("裹涂率怎么算？", "（裹涂后重 − 裸坯重）÷ 裹涂后重", f"裸坯 {RAW} g、裹涂后 {COATED} g，裹涂率 {pickup}", PICKUP),
    ("成型机每冲次要出几片？", "时产（kg/h）× 1,000 ÷ 单片克重（g）÷ 60 ÷ 每分钟冲次", "480 kg/h、单片 20 g、每分钟 50 次，每次 8 片", FORMERS),
])}

例子是估算值，不是设备标称值，未计停机和次品。

### 全部页面

{guides("zh")}

### 公司信息

- 法定名称：诸城市博康机械有限公司（Zhucheng Bokang Machinery Co., Ltd.）
- 成立时间：2013 年
- 工厂：[[公司.厂房面积]] m²，山东省诸城市[[公司.中文街道]]
- 认证：[[公司.认证]]
- 出口：[[公司.出口国家数]] 多个国家与地区
- 质保：[[公司.质保月数]] 个月，从发货之日起算
- 联系：[[[公司.邮箱]]](mailto:[[公司.邮箱]]) · [WhatsApp [[公司.电话]]](https://wa.me/[[公司.电话数字]])
"""


def main():
    parts = (NOTE, content.fill(ENGLISH, "en"), content.fill(CHINESE, "zh"), MAINTAINERS)
    README.write_text("\n".join(parts), encoding="utf-8")
    print("Generated README.md in both languages.")


if __name__ == "__main__":
    main()
