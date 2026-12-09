"""mf-ep16 v2 重做：spread 简化 + compare 真实错误对比。

针对用户反馈：
  - spread「理解成本高」→ 简化为棒棒糖图（min—中位—max + 跨度数字）
  - compare「识别错误没编排进去」→ 加真实 pred_html 片段，高亮错误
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

# ── 设计令牌（V1）──
PAPER = "#faf9f5"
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


# ═══ v2-spread：棒棒糖图（一眼看懂「跨度」）═══
sp = ""
for r in rows:
    ov = r["overall"]
    lo, med, hi_ = ov["min"], ov["med"], ov["max"]
    span = hi_ - lo
    # 用百分比定位（与容器解耦）
    left = lo * 100
    width = (hi_ - lo) * 100
    medp = med * 100
    span_color = WARN if span > 0.7 else (B if span > 0.5 else A)
    sp += f'''<div style="display:flex;align-items:center;gap:14px;margin-bottom:16px">
  <div style="width:118px;font-size:11.5px;color:{INK_2};text-align:right">{r['name']}</div>
  <div style="flex:1;height:26px;position:relative">
    <div style="position:absolute;left:{left:.2f}%;top:12px;width:{width:.2f}%;height:2px;background:{span_color}"></div>
    <div style="position:absolute;left:{lo*100:.2f}%;top:8px;width:2px;height:10px;background:{MUTED};transform:translateX(-50%)"></div>
    <div style="position:absolute;left:{medp:.2f}%;top:6px;width:3px;height:14px;background:{INK};transform:translateX(-50%)"></div>
    <div style="position:absolute;left:{hi_*100:.2f}%;top:8px;width:2px;height:10px;background:{MUTED};transform:translateX(-50%)"></div>
    <div style="position:absolute;left:{lo*100:.2f}%;top:-2px;transform:translateX(-50%);font-family:{SERIF};font-size:10px;color:{MUTED}">{lo:.2f}</div>
    <div style="position:absolute;left:{hi_*100:.2f}%;top:-2px;transform:translateX(-50%);font-family:{SERIF};font-size:10px;color:{MUTED}">{hi_:.2f}</div>
  </div>
  <div style="width:88px;font-family:{SERIF};font-size:17px;color:{span_color};text-align:right;font-variant-numeric:tabular-nums;letter-spacing:-.3px">{span:.2f}</div>
</div>'''

body_spread = f'''<div>{sp}</div>
<div style="margin-top:28px;display:flex;gap:26px;font-family:{SERIF};font-style:italic;font-size:11px;color:{MUTED}">
  <span>│ 左端 = 最低分</span>
  <span>┃ 中间 = 中位</span>
  <span>│ 右端 = 最高分</span>
  <span style="color:{WARN};font-style:normal;font-weight:600">右侧数字 = 跨度（越大越不稳）</span>
</div>'''

html = page(body_spread, 820, "同样中位，谁的分数跨度大", "每根线是 62 张样本的「最低—中位—最高」，右侧数字是跨度（最高−最低）· 跨度越大，同引擎在不同表上差得越远",
            "62 张样本 · TEDS 分布区间")
(OUT / "v2-spread.html").write_text(html, encoding="utf-8")

# ═══ v2-compare：真实错误对比 ═══
sample = "pubtabnet_PMC5793366_003_00"
cases = [
    {
        "eng": "PaddleOCR-VL", "teds": 0.965, "label": "还原正确", "color": GREEN, "badge": "✓",
        "excerpt": [
            ("第 4 列表头", "$Actively screen for interest in rural practice ^{b}$", ""),
            ("第 5 列", "Immersion duration", ""),
            ("结构", "<td colspan=\"6\">Stated a mission…</td>  ✅ 合并正确", ""),
        ],
    },
    {
        "eng": "HunyuanOCR", "teds": 0.873, "label": "格式对·字错", "color": B, "badge": "⚠",
        "excerpt": [
            ("第 4 列表头", "Racially screen for interest in rural practice", "Actively → Racially"),
            ("第 5 列", "Inmersion duration", "Immersion → Inmersion"),
            ("结构", "合并正确，仅字错", ""),
        ],
    },
    {
        "eng": "StructEqTable", "teds": 0.008, "label": "格式错乱", "color": WARN, "badge": "✗",
        "excerpt": [
            ("第 1 列", "<td>\\begin{tabular}{llllll}</td>", "LaTeX 整段塞进 td"),
            ("第 2 列", "<td>\\hline \\multicolumn{6}{l}{Medical school}</td>", "结构错位"),
            ("结果", "CER 1.57 · 输出已不是表格", ""),
        ],
    },
]

cards_html = ""
for c in cases:
    rows_html = ""
    for field, val, err in c["excerpt"]:
        err_html = f'<div style="margin-top:3px;font-size:9.5px;color:{WARN};font-weight:600">✗ {err}</div>' if err else ""
        rows_html += f'''<div style="margin-bottom:9px">
  <div style="font-size:9px;color:{MUTED};letter-spacing:.5px;text-transform:uppercase">{field}</div>
  <div style="font-family:{SANS};font-size:11px;color:{INK};margin-top:2px;word-break:break-all">{val}</div>
  {err_html}</div>'''
    cards_html += f'''<div style="flex:1;border:1px solid {LINE};border-radius:3px;padding:14px 15px;background:#fff;display:flex;flex-direction:column">
  <div style="display:flex;align-items:baseline;gap:9px;padding-bottom:10px;border-bottom:1px solid {LINE}">
    <div style="font-family:{SERIF};font-size:24px;color:{c['color']};letter-spacing:-.3px">{c['teds']:.3f}</div>
    <div style="font-size:11px;font-weight:500;color:{INK}">{c['eng']}</div>
    <div style="margin-left:auto;font-family:{SERIF};font-style:italic;font-size:10px;color:{c['color']};font-weight:600">{c['badge']} {c['label']}</div>
  </div>
  <div style="margin-top:11px;flex:1">{rows_html}</div>
</div>'''

sample_img = (SAMPLES / sample / "img.png").as_uri()
body_compare = f'''<div style="margin-bottom:18px;display:flex;gap:14px;align-items:flex-end">
  <div style="width:180px;border:1px solid {LINE};border-radius:3px;background:#fff;padding:8px">
    <img src="{sample_img}" style="width:100%;display:block">
  </div>
  <div style="font-family:{SERIF};font-style:italic;font-size:11px;color:{MUTED};line-height:1.7">
    原图：一张澳大利亚乡村医学教育的论文表格<br>
    样本 ID: pubtabnet_PMC5793366_003_00<br>
    三列重点看 <span style="color:{INK_2};font-style:normal;font-weight:600">第 4 列、第 5 列</span>（专名和行话多）
  </div>
</div>
<div style="display:flex;gap:12px">{cards_html}</div>'''

html = page(body_compare, 880, "同一张表，三个引擎三种结果", "不只是分数差 0.09 或 0.96——是识别出的内容已经不一样了",
            "样本 pubtabnet_PMC5793366_003_00 · TEDS 0.965 / 0.873 / 0.008")
(OUT / "v2-compare.html").write_text(html, encoding="utf-8")

# 渲染
for name, h in [("v2-spread", 820), ("v2-compare", 880)]:
    p = OUT / f"{name}.html"
    png = OUT / f"{name}.png"
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", f"--window-size=900,{h}",
                    f"--screenshot={png}", p.as_uri()], capture_output=True, timeout=90)
    from PIL import Image
    im = Image.open(png)
    print(f"{name:14} {im.size[0]}×{im.size[1]}  {png.stat().st_size//1024}KB")
