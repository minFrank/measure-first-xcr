"""mf-ep16 v5：统一改进 5 张图（ranking/heatmap/failrate/samples/method）。

统一原则：
  - 副标 ≤ 20 字
  - footer ≤ 15 字
  - 数字 ≥ 15px 加粗，跨度/失效等重点数字加色
  - 第一名加底色/加粗
  - 删冗余（no. X、重复说明）
"""
import json
import subprocess
from pathlib import Path

BENCH = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
CELLS = BENCH / "cells"
SAMPLES = Path(r"D:/work/ocr-realtest/ocr-bench/samples")
OUT = BENCH / "charts"
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"

data = json.loads((BENCH / "_chart_data.json").read_text(encoding="utf-8"))
fail = json.loads((BENCH / "_fail_rate.json").read_text(encoding="utf-8"))
rows = sorted(data, key=lambda r: -r["overall"]["med"])

PAPER = "#ffffff"
INK = "#1a1a1a"
INK_2 = "#5c5c5c"
MUTED = "#8b8276"
LINE = "#e5e2da"
A = "#2c5c9c"
B = "#d97706"
WARN = "#c2410c"
GREEN = "#2d6a4f"
SERIF = '"Georgia","Noto Serif CJK SC","Noto Serif SC",serif'
SANS = '"Segoe UI","Noto Sans CJK SC","Noto Sans SC",sans-serif'

LOGO = '''<svg width="14" height="14" viewBox="0 0 100 100" fill="none" stroke="currentColor"
  stroke-width="10" stroke-linecap="round" style="flex:0 0 auto">
  <path d="M6 34 V18 Q6 6 18 6 H34"/><path d="M66 6 H82 Q94 6 94 18 V34"/>
  <path d="M94 66 V82 Q94 94 82 94 H66"/><path d="M34 94 H18 Q6 94 6 82 V66"/>
  <line x1="28" y1="50" x2="72" y2="50" stroke-width="9"/></svg>'''


def page(body, height, h1, foot):
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{height:100%}}
body{{width:900px;background:{PAPER};font-family:{SANS};-webkit-font-smoothing:antialiased;color:{INK}}}
.wrap{{display:flex;flex-direction:column;min-height:{height}px;padding:0 64px}}
.head{{padding:22px 0 11px;border-bottom:1px solid {LINE};display:flex;align-items:center;gap:8px;color:{INK_2}}}
.head .mark{{font-size:10px;font-weight:500;letter-spacing:1.2px;text-transform:uppercase;color:{A}}}
.head .date{{margin-left:auto;font-size:10px;letter-spacing:.6px;color:{MUTED}}}
.body{{padding:44px 0 0;flex:1}}
h1{{font-family:{SERIF};font-size:30px;font-weight:400;letter-spacing:-.2px;line-height:1.28}}
.content{{margin-top:34px;flex:1}}
footer{{padding:16px 0 20px;border-top:1px solid {LINE};display:flex;align-items:baseline}}
footer .src{{font-size:9.5px;color:{MUTED};letter-spacing:.5px;text-transform:uppercase}}
footer .num{{margin-left:auto;font-family:{SERIF};font-style:italic;font-size:11px;color:{MUTED}}}
</style></head><body><div class="wrap">
<div class="head">{LOGO}<span class="mark">先测 · OCR 实测 · mf-ep16</span><span class="date">2026-12</span></div>
<div class="body"><h1>{h1}</h1><div class="content">{body}</div></div>
<footer><span class="src">{foot}</span><span class="num">先实测，再理论</span></footer>
</div></body></html>"""


# ═══ 1 · ranking：删 no.X、精简副标/footer、第一名加底色 ═══
items = ""
for i, r in enumerate(rows):
    m, f = r["overall"]["med"], fail[r["name"]]
    is_top = i == 0
    num_color = B if is_top else A
    warn_color = WARN if f >= 15 else MUTED
    bg = "#f5f5f5" if is_top else "transparent"
    border_top = f"border-top:2px solid {B}" if is_top else ""
    items += f'''<div style="display:flex;align-items:baseline;padding:18px 14px;border-bottom:1px solid {LINE};background:{bg};{border_top}">
  <div style="width:112px;font-family:{SERIF};font-size:{'30px' if is_top else '26px'};font-weight:{'700' if is_top else '400'};letter-spacing:-.4px;font-variant-numeric:tabular-nums;color:{num_color};line-height:1">{m:.3f}</div>
  <div style="flex:1">
    <div style="font-size:{'13.5px' if is_top else '13px'};font-weight:{'700' if is_top else '500'};letter-spacing:.2px">{r['name']}</div>
    <div style="margin-top:5px;font-size:10.5px;letter-spacing:.4px;color:{warn_color}">失效 {f:.1f}%</div>
  </div>
</div>'''
html = page(items, 820, "第一名只领先 1.1%", "TEDS 中位 · 失效 = TEDS<0.300")
(OUT / "v5-ranking.html").write_text(html, encoding="utf-8")

# ═══ 2 · heatmap：精简底部、并列标注、对称布局（2×3 网格）═══
SCENES = [("论文表", "论文"), ("结构类", "结构"), ("形态类", "形态"), ("内容类", "内容"), ("中文表", "中文")]
blocks = ""
for label, key in SCENES:
    bars = ""
    vals_in_scene = [(r["name"], r["med"].get(key)) for r in rows if r["med"].get(key) is not None]
    top_v = max(v for _, v in vals_in_scene)
    top_names = [n for n, v in vals_in_scene if abs(v - top_v) < 1e-6]
    is_tie = len(top_names) > 1
    for name, v in vals_in_scene:
        w = v * 100
        is_first = abs(v - top_v) < 1e-6
        bars += f'''<div style="display:flex;align-items:center;gap:7px;margin-bottom:5px">
  <div style="width:96px;font-size:9.5px;color:{INK if is_first else INK_2};text-align:right;white-space:nowrap;overflow:hidden">{name}</div>
  <div style="flex:1;height:9px;background:{LINE};border-radius:1px"><div style="width:{w:.0f}%;height:100%;background:{B if is_first else A};border-radius:1px"></div></div>
  <div style="width:38px;font-size:9px;color:{MUTED};font-variant-numeric:tabular-nums">{v:.3f}</div></div>'''
    tie_badge = f'<div style="font-size:9px;color:{B};font-weight:600;margin-top:4px">并列第一</div>' if is_tie else ""
    blocks += f'''<div style="border:1px solid {LINE};border-radius:3px;padding:11px 12px">
  <div style="display:flex;align-items:baseline;gap:8px;margin-bottom:9px">
    <div style="font-family:{SERIF};font-size:12.5px;color:{INK}">{label}</div>
    {tie_badge}
  </div>{bars}</div>'''
body = f'<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px">{blocks}</div>'
html = page(body, 780, "换个场景，排名就变一套", "5 场景 · 7 引擎 · TEDS 中位 · 橙色 = 第一名")
(OUT / "v5-heatmap.html").write_text(html, encoding="utf-8")

# ═══ 3 · failrate：横向条 + 失效数字放大 ═══
fb = ""
for r in rows:
    n, f = r["name"], fail[r["name"]]
    w = f / 34 * 100
    color = WARN if f >= 15 else (B if f <= 2 else A)
    fb += f'''<div style="display:flex;align-items:baseline;gap:14px;margin-bottom:17px">
  <div style="width:118px;font-size:11.5px;color:{INK_2};text-align:right">{n}</div>
  <div style="flex:1;height:3px;background:transparent"><div style="width:{w:.1f}%;height:3px;background:{color}"></div></div>
  <div style="width:62px;font-family:{SERIF};font-size:{'20px' if f>=15 else '17px'};font-weight:700;font-variant-numeric:tabular-nums;color:{color};text-align:right;letter-spacing:-.3px">{f:.1f}%</div>
</div>'''
html = page(f'<div>{fb}</div>', 760, "崩不崩，差约 21 倍", "TEDS<0.300 = 这张表没还原出来")
(OUT / "v5-failrate.html").write_text(html, encoding="utf-8")

# ═══ 4 · samples：副标精简、图片放大、得分加粗 ═══
pick = [("ctrl_simple_2x3", "2×3 极简表", "入门"),
        ("ctrl_span_both", "行列双向合并", "结构难"),
        ("ctrl_nested_3level", "三层嵌套表头", "结构难"),
        ("ctrl_skewed_photo", "倾斜拍照", "形态难")]
cards = ""
for sid, label, tag in pick:
    vals = []
    for e in ["paddleocr_vl", "hunyuanocr", "deepseek_ocr", "glmocr", "rapid_table", "struct_eqtable", "paddleocr"]:
        f = CELLS / f"{e}__{sid}.json"
        if f.exists():
            t = json.loads(f.read_text(encoding="utf-8")).get("teds")
            if isinstance(t, (int, float)):
                vals.append(t)
    lo, hi_ = min(vals), max(vals)
    span = hi_ - lo
    img = (SAMPLES / sid / "img.png").as_uri()
    cards += f'''<div style="border:1px solid {LINE};border-radius:3px;overflow:hidden;background:#fff">
  <div style="height:170px;display:flex;align-items:center;justify-content:center;background:#ffffff;padding:10px">
    <img src="{img}" style="max-width:100%;max-height:150px;object-fit:contain"></div>
  <div style="padding:11px 13px;border-top:1px solid {LINE}">
    <div style="font-family:{SERIF};font-size:13px;color:{INK}">{label}</div>
    <div style="display:flex;justify-content:space-between;align-items:baseline;margin-top:5px">
      <span style="font-size:10px;color:{MUTED}">{tag}</span>
      <span style="font-family:{SERIF};font-size:13px;font-weight:700;color:{WARN if span>0.6 else A};font-variant-numeric:tabular-nums">{lo:.3f}–{hi_:.3f}</span>
    </div></div></div>'''
body = f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">{cards}</div>'
html = page(body, 800, "4 张代表样本 · 分数跨度", "跨度越大越分高下")
(OUT / "v5-samples.html").write_text(html, encoding="utf-8")

# ═══ 5 · method：精简 ═══
steps = [("①", "裁切表图", "62 张真实表"),
         ("②", "七引擎识别", "只测表图→结构+文字"),
         ("③", "输出 HTML", "统一格式"),
         ("④", "TEDS 判分", "结构+文本")]
st = ""
for num, name, desc in steps:
    st += f'''<div style="display:flex;align-items:baseline;gap:16px;padding:16px 0;border-bottom:1px solid {LINE}">
  <div style="font-family:{SERIF};font-size:24px;color:{A};width:36px">{num}</div>
  <div style="width:130px;font-family:{SERIF};font-size:17px;color:{INK}">{name}</div>
  <div style="flex:1;font-size:12px;color:{INK_2}">{desc}</div></div>'''
html = page(f'<div>{st}</div>', 700, "方法", "不测整页找表 · 全本地可复跑")
(OUT / "v5-method.html").write_text(html, encoding="utf-8")


for name, h in [("v5-ranking", 820), ("v5-heatmap", 780), ("v5-failrate", 760),
                ("v5-samples", 800), ("v5-method", 700)]:
    p = OUT / f"{name}.html"
    png = OUT / f"{name}.png"
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", f"--window-size=900,{h}",
                    f"--screenshot={png}", p.as_uri()], capture_output=True, timeout=90)
    from PIL import Image
    im = Image.open(png)
    print(f"{name:16} {im.size[0]}×{im.size[1]}  {png.stat().st_size//1024}KB")
