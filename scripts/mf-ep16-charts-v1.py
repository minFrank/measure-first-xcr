"""mf-ep16 全套 7 张正文图：V1 配色（靛蓝+暖橙）+ premium 风格（衬线/细线/留白）。

与 cover-premium-P1 的封面同源设计令牌，保证里外一致。
对应文章方案 B（反直觉叙事）章节：
  一 ranking   二 heatmap   三 failrate(+spread)   四 compare   五 samples   六 method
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

# ── 设计令牌（V1 · 靛蓝+暖橙，与封面同源）──
PAPER = "#faf9f5"
INK = "#1a1a1a"
INK_2 = "#5c5c5c"
MUTED = "#8b8276"
LINE = "#e5e2da"
A = "#2c5c9c"       # 主数据（靛蓝）
B = "#d97706"       # 跳色（暖橙）
WARN = "#c2410c"    # 失效（赭红）
SERIF = '"Georgia","Noto Serif CJK SC","Noto Serif SC",serif'
SANS = '"Segoe UI","Noto Sans CJK SC","Noto Sans SC",sans-serif'

LOGO = '''<svg width="14" height="14" viewBox="0 0 100 100" fill="none" stroke="currentColor"
  stroke-width="10" stroke-linecap="round" style="flex:0 0 auto">
  <path d="M6 34 V18 Q6 6 18 6 H34"/><path d="M66 6 H82 Q94 6 94 18 V34"/>
  <path d="M94 66 V82 Q94 94 82 94 H66"/><path d="M34 94 H18 Q6 94 6 82 V66"/>
  <line x1="28" y1="50" x2="72" y2="50" stroke-width="9"/></svg>'''


def page(body, height, h1, sub, foot, hi=""):
    hi_html = f'<span style="color:{B}">{hi}</span>' if hi else ""
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{height:100%}}
body{{width:900px;background:{PAPER};font-family:{SANS};-webkit-font-smoothing:antialiased;color:{INK}}}
.wrap{{display:flex;flex-direction:column;min-height:{height}px;padding:0 64px}}
.head{{padding:24px 0 12px;border-bottom:1px solid {LINE};display:flex;align-items:center;gap:8px;color:{INK_2}}}
.head .mark{{font-size:10.5px;font-weight:500;letter-spacing:1.2px;text-transform:uppercase;color:{A}}}
.head .date{{margin-left:auto;font-size:10.5px;letter-spacing:.6px;color:{MUTED}}}
.body{{padding:52px 0 0;flex:1}}
h1{{font-family:{SERIF};font-size:34px;font-weight:400;letter-spacing:-.2px;line-height:1.28}}
.sub{{font-family:{SERIF};font-size:14.5px;color:{INK_2};margin-top:14px;line-height:1.65;font-style:italic}}
.content{{margin-top:48px;flex:1}}
footer{{padding:22px 0 26px;border-top:1px solid {LINE};display:flex;align-items:baseline}}
footer .src{{font-size:9.5px;color:{MUTED};letter-spacing:.5px;text-transform:uppercase}}
footer .num{{margin-left:auto;font-family:{SERIF};font-style:italic;font-size:11px;color:{MUTED}}}
</style></head><body><div class="wrap">
<div class="head">{LOGO}<span class="mark">先测 · OCR 实测 · mf-ep16</span><span class="date">2026-12</span></div>
<div class="body"><h1>{h1}{hi_html}</h1><div class="sub">{sub}</div><div class="content">{body}</div></div>
<footer><span class="src">{foot}</span><span class="num">先实测，再理论</span></footer>
</div></body></html>"""


# ═══ 1 · ranking（大数字纵向）═══
items = ""
for i, r in enumerate(rows):
    m, f = r["overall"]["med"], fail[r["name"]]
    is_top = i == 0
    num_color = B if is_top else A
    warn_color = WARN if f >= 15 else MUTED
    items += f'''<div style="display:flex;align-items:baseline;padding:17px 0;border-bottom:1px solid {LINE}">
  <div style="width:112px;font-family:{SERIF};font-size:26px;letter-spacing:-.4px;font-variant-numeric:tabular-nums;color:{num_color};line-height:1">{m:.3f}</div>
  <div style="flex:1"><div style="font-size:13px;font-weight:500;letter-spacing:.2px">{r['name']}</div>
    <div style="margin-top:5px;font-size:10.5px;letter-spacing:.4px;color:{warn_color}">失效 {f:.1f}%</div></div>
  <div style="font-family:{SERIF};font-style:italic;font-size:11px;color:{MUTED}">no. {i+1}</div></div>'''
html = page(items, 880, "第一名只领先 ", "七个引擎在 62 张真实表上的 TEDS 中位 · 分数接近，但失效比例差 20 倍",
            "TEDS 中位 · 62 张样本 · 失效 = TEDS < 0.3", hi="1.1%")
(OUT / "v1-ranking.html").write_text(html, encoding="utf-8")

# ═══ 2 · heatmap（分场景网格）═══
SCENES = [("论文表", "论文"), ("结构类", "结构"), ("形态类", "形态"), ("内容类", "内容"), ("中文表", "中文")]
blocks = ""
for label, key in SCENES:
    bars = ""
    top_v = max((r["med"].get(key) or 0) for r in rows)
    for r in rows:
        v = r["med"].get(key)
        if v is None:
            continue
        w = v * 100
        is_first = abs(v - top_v) < 1e-6
        bars += f'''<div style="display:flex;align-items:center;gap:7px;margin-bottom:5px">
  <div style="width:96px;font-size:9.5px;color:{INK if is_first else INK_2};text-align:right;white-space:nowrap;overflow:hidden">{r['name']}</div>
  <div style="flex:1;height:9px;background:{LINE};border-radius:1px"><div style="width:{w:.0f}%;height:100%;background:{B if is_first else A};border-radius:1px"></div></div>
  <div style="width:30px;font-size:9px;color:{MUTED};font-variant-numeric:tabular-nums">{v:.2f}</div></div>'''
    blocks += f'''<div style="border:1px solid {LINE};border-radius:3px;padding:11px 12px">
  <div style="font-family:{SERIF};font-size:12.5px;font-weight:400;color:{INK};margin-bottom:9px">{label}</div>{bars}</div>'''
body = f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">{blocks}</div>'
html = page(body, 880, "换个场景，排名就变一套", "五个场景分开看：没有哪个引擎全场景通吃，橙色是该场景的第一名",
            "每格为该场景 7 引擎的 TEDS 中位")
(OUT / "v1-heatmap.html").write_text(html, encoding="utf-8")

# ═══ 3 · failrate（横向条）═══
fb = ""
for r in rows:
    n, f = r["name"], fail[r["name"]]
    w = f / 34 * 100
    color = WARN if f >= 15 else (B if f <= 2 else A)
    fb += f'''<div style="display:flex;align-items:baseline;gap:14px;margin-bottom:15px">
  <div style="width:118px;font-size:11.5px;color:{INK_2};text-align:right;letter-spacing:.2px">{n}</div>
  <div style="flex:1;height:2px;background:transparent"><div style="width:{w:.1f}%;height:2px;background:{color}"></div></div>
  <div style="width:56px;font-family:{SERIF};font-size:17px;font-variant-numeric:tabular-nums;color:{INK if f>=15 else INK_2};text-align:right;letter-spacing:-.3px">{f:.1f}%</div>
</div>'''
html = page(f'<div>{fb}</div>', 800, "真正拉开差距的是 ", "TEDS 低于 0.3，等于这张表没还原出来 · 失效比例才是敢不敢上线的关键",
            "TEDS < 0.3 判定失效 · 62 张样本", hi="崩不崩")
(OUT / "v1-failrate.html").write_text(html, encoding="utf-8")

# ═══ 4 · spread（离散度，箱线简化）═══
sp = ""
for r in rows:
    ov = r["overall"]
    lo, p25, med, p75, hi_ = ov["min"], ov["p25"], ov["med"], ov["p75"], ov["max"]
    x0, x1 = lo, hi_
    sp += f'''<div style="display:flex;align-items:center;gap:12px;margin-bottom:17px">
  <div style="width:112px;font-size:11.5px;color:{INK_2};text-align:right">{r['name']}</div>
  <div style="flex:1;height:22px;position:relative">
    <div style="position:absolute;left:{x0*100:.2f}%;top:10px;width:{(x1-x0)*100:.2f}%;height:1px;background:{A}"></div>
    <div style="position:absolute;left:{p25*100:.2f}%;top:6px;width:{(p75-p25)*100:.2f}%;height:10px;background:{B if r['name']=='PaddleOCR-VL' else '#c2410c'};opacity:.25"></div>
    <div style="position:absolute;left:{med*100:.2f}%;top:5px;width:2px;height:12px;background:{INK};transform:translateX(-50%)"></div>
    <div style="position:absolute;left:{x0*100:.2f}%;top:8px;width:1px;height:6px;background:{MUTED};transform:translateX(-50%)"></div>
    <div style="position:absolute;left:{x1*100:.2f}%;top:8px;width:1px;height:6px;background:{MUTED};transform:translateX(-50%)"></div>
  </div>
  <div style="width:120px;font-family:{SERIF};font-size:12px;color:{MUTED};font-variant-numeric:tabular-nums">{lo:.2f}–{hi_:.2f}</div>
</div>'''

html = page(f'<div>{sp}</div><div style="margin-top:24px;font-family:{SERIF};font-style:italic;font-size:11px;color:{MUTED}">黑线=中位 · 浅色带=中间 50% · 细线两端=最小最大</div>',
            820, "分数接近，不代表稳定", "7 引擎 TEDS 分布区间 · 跨度越大越不稳，同样中位下藏的问题越多",
            "62 张样本 · TEDS 分布区间")
(OUT / "v1-spread.html").write_text(html, encoding="utf-8")

# ═══ 5 · samples（4 张代表样本）═══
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
    img = (SAMPLES / sid / "img.png").as_uri()
    cards += f'''<div style="border:1px solid {LINE};border-radius:3px;overflow:hidden;background:#fff">
  <div style="height:150px;display:flex;align-items:center;justify-content:center;background:#fdfdfb;padding:8px">
    <img src="{img}" style="max-width:100%;max-height:134px;object-fit:contain"></div>
  <div style="padding:10px 12px;border-top:1px solid {LINE}">
    <div style="font-family:{SERIF};font-size:12.5px;color:{INK}">{label}</div>
    <div style="display:flex;justify-content:space-between;margin-top:4px">
      <span style="font-size:10.5px;color:{MUTED}">{tag}</span>
      <span style="font-family:{SERIF};font-size:11px;color:{A};font-variant-numeric:tabular-nums">{lo:.2f}–{hi_:.2f}</span>
    </div></div></div>'''
body = f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">{cards}</div>'
html = page(body, 820, "我们测的不是玩具表", "按难度挑 4 张代表 · 右侧是七个引擎在这张表上的 TEDS 跨度——跨度越大越分高下",
            "62 张样本 · TEDS 判分 · 数据可复跑")
(OUT / "v1-samples.html").write_text(html, encoding="utf-8")

# ═══ 6 · compare（同表三引擎对比）═══
sample = "pubtabnet_PMC5793366_003_00"
col_items = []
for eng, teds, label, note in [
    ("PaddleOCR-VL", 0.965, "还原正确", "行列、合并单元格都对"),
    ("HunyuanOCR", 0.873, "格式对·字错", "专名被改写"),
    ("StructEqTable", 0.008, "格式错乱", "LaTeX 塞进 td"),
]:
    img_path = SAMPLES / sample / "img.png"
    col_items.append((eng, teds, label, note))
first = col_items[0]
left_img = (SAMPLES / sample / "img.png").as_uri()
body = f'''<div style="display:flex;gap:14px">
  <div style="width:280px">
    <div style="border:1px solid {LINE};border-radius:3px;background:#fff;padding:10px;display:flex;align-items:center;justify-content:center;height:340px">
      <img src="{left_img}" style="max-width:100%;max-height:320px;object-fit:contain"></div>
    <div style="margin-top:10px;font-family:{SERIF};font-size:11px;color:{MUTED};font-style:italic">原图 · 论文表格</div>
  </div>
  <div style="flex:1;display:flex;flex-direction:column;justify-content:space-between;height:340px">
    {"".join([f"""<div style="border:1px solid {LINE};border-radius:3px;padding:13px 15px">
      <div style="display:flex;align-items:baseline;gap:12px">
        <div style="font-family:{SERIF};font-size:22px;color:{B if t>0.9 else (A if t>0.5 else WARN)};letter-spacing:-.3px">{t:.3f}</div>
        <div style="font-size:13px;font-weight:500;color:{INK}">{e}</div>
        <div style="margin-left:auto;font-family:{SERIF};font-style:italic;font-size:11px;color:{MUTED}">{label}</div>
      </div>
      <div style="margin-top:6px;font-size:11px;color:{INK_2}">{note}</div>
    </div>""" for e,t,label,note in col_items])}
  </div>
</div>'''
html = page(body, 780, "同一张表，三个引擎三种结果", "这不叫「差一点」，这叫「已经不是表格了」",
            "样本 pubtabnet_PMC5793366_003_00 · TEDS 0.965 / 0.873 / 0.008")
(OUT / "v1-compare.html").write_text(html, encoding="utf-8")

# ═══ 7 · method（方法）═══
steps = [("①", "裁切表图", "62 张真实表，PubTabNet + 中文票据 + 控制组"),
         ("②", "七引擎识别", "只测「给裁好的表图 → 还原结构与文字」"),
         ("③", "输出 HTML", "统一转 HTML，不比较 markdown/LaTeX 变体"),
         ("④", "TEDS 判分", "含 I 候选字：CER + TEDS 合成")]
st_html = ""
for num, name, desc in steps:
    st_html += f'''<div style="display:flex;align-items:baseline;gap:14px;padding:14px 0;border-bottom:1px solid {LINE}">
  <div style="font-family:{SERIF};font-size:22px;color:{A};width:36px">{num}</div>
  <div style="width:130px;font-family:{SERIF};font-size:16px;color:{INK}">{name}</div>
  <div style="flex:1;font-size:11.5px;color:{INK_2};line-height:1.6">{desc}</div></div>'''
html = page(f'<div>{st_html}</div>', 720, "方法", "只测「给裁好的表图 → 还原结构与文字」，不测整页找表 · 全本地可复跑",
            "62 张样本 · TEDS 判分 · 数据可复跑")
(OUT / "v1-method.html").write_text(html, encoding="utf-8")


# 渲染 7 张
HEIGHTS = {"v1-ranking": 880, "v1-heatmap": 880, "v1-failrate": 800, "v1-spread": 820,
           "v1-samples": 820, "v1-compare": 780, "v1-method": 720}
for name, h in HEIGHTS.items():
    p = OUT / f"{name}.html"
    png = OUT / f"{name}.png"
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", f"--window-size=900,{h}",
                    f"--screenshot={png}", p.as_uri()], capture_output=True, timeout=90)
    from PIL import Image
    im = Image.open(png)
    print(f"{name:16} {im.size[0]}×{im.size[1]}  {png.stat().st_size//1024}KB")
