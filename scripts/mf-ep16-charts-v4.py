"""mf-ep16 v4：
  1. spread 数字在线段上（醒目）+ 底部图例 + 文字精简
  2. compare 原图主要、错误对比次要 + 文字精简
  3. 所有插图文字减到最少
"""
import json
import subprocess
from pathlib import Path

BENCH = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
SAMPLES = Path(r"D:/work/ocr-realtest/ocr-bench/samples")
OUT = BENCH / "charts"
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"

data = json.loads((BENCH / "_chart_data.json").read_text(encoding="utf-8"))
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
.body{{padding:48px 0 0;flex:1}}
h1{{font-family:{SERIF};font-size:30px;font-weight:400;letter-spacing:-.2px;line-height:1.28}}
.content{{margin-top:36px;flex:1}}
footer{{padding:18px 0 22px;border-top:1px solid {LINE};display:flex;align-items:baseline}}
footer .src{{font-size:9.5px;color:{MUTED};letter-spacing:.5px;text-transform:uppercase}}
footer .num{{margin-left:auto;font-family:{SERIF};font-style:italic;font-size:11px;color:{MUTED}}}
</style></head><body><div class="wrap">
<div class="head">{LOGO}<span class="mark">先测 · OCR 实测 · mf-ep16</span><span class="date">2026-12</span></div>
<div class="body"><h1>{h1}</h1><div class="content">{body}</div></div>
<footer><span class="src">{foot}</span><span class="num">先实测，再理论</span></footer>
</div></body></html>"""


# ═══ v4-spread：数字在线段上（醒目）+ 底部图例 ═══
sp = ""
for r in rows:
    ov = r["overall"]
    lo, med, hi_ = ov["min"], ov["med"], ov["max"]
    span = hi_ - lo
    left = lo * 100
    width = (hi_ - lo) * 100
    span_color = WARN if span > 0.8 else (B if span > 0.5 else A)
    sp += f'''<div style="display:flex;align-items:baseline;gap:14px;margin-bottom:26px">
  <div style="width:118px;font-size:12px;color:{INK_2};text-align:right">{r['name']}</div>
  <div style="flex:1;position:relative;height:50px">
    <!-- 数字（在线段上方，醒目） -->
    <div style="position:absolute;left:{lo*100:.2f}%;top:0;transform:translateX(-50%);font-family:{SERIF};font-size:15px;font-weight:600;color:{INK_2};letter-spacing:-.2px">{lo:.3f}</div>
    <div style="position:absolute;left:{med*100:.2f}%;top:0;transform:translateX(-50%);font-family:{SERIF};font-size:17px;font-weight:700;color:{INK};letter-spacing:-.3px">{med:.3f}</div>
    <div style="position:absolute;left:{hi_*100:.2f}%;top:0;transform:translateX(-50%);font-family:{SERIF};font-size:15px;font-weight:600;color:{INK_2};letter-spacing:-.2px">{hi_:.3f}</div>
    <!-- 线段 + 端点 + 中位点 -->
    <div style="position:absolute;left:{left:.2f}%;top:32px;width:{width:.2f}%;height:3px;background:{span_color}"></div>
    <div style="position:absolute;left:{lo*100:.2f}%;top:28px;width:3px;height:11px;background:{span_color};transform:translateX(-50%)"></div>
    <div style="position:absolute;left:{med*100:.2f}%;top:25px;width:3px;height:17px;background:{INK};transform:translateX(-50%)"></div>
    <div style="position:absolute;left:{hi_*100:.2f}%;top:28px;width:3px;height:11px;background:{span_color};transform:translateX(-50%)"></div>
  </div>
  <div style="width:76px;font-family:{SERIF};font-size:18px;font-weight:700;color:{span_color};text-align:right;font-variant-numeric:tabular-nums;letter-spacing:-.3px">{span:.3f}</div>
</div>'''

body_spread = f'''<div>{sp}</div>
<div style="margin-top:36px;padding-top:18px;border-top:1px solid {LINE};display:flex;gap:32px;font-family:{SANS};font-size:11px;color:{MUTED};letter-spacing:.3px">
  <span style="display:flex;align-items:center;gap:6px"><span style="font-family:{SERIF};font-size:13px;font-weight:600;color:{INK_2}">0.170</span>= 最低</span>
  <span style="display:flex;align-items:center;gap:6px"><span style="font-family:{SERIF};font-size:13px;font-weight:700;color:{INK}">0.930</span>= 中位</span>
  <span style="display:flex;align-items:center;gap:6px"><span style="font-family:{SERIF};font-size:13px;font-weight:600;color:{INK_2}">1.000</span>= 最高</span>
  <span style="display:flex;align-items:center;gap:6px;margin-left:auto"><span style="font-family:{SERIF};font-size:15px;font-weight:700;color:{WARN}">0.830</span>= 跨度（越大越不稳）</span>
</div>'''

html = page(body_spread, 820, "分数跨度 · 一眼看谁稳", "62 张样本 · TEDS 区间")
(OUT / "v4-spread.html").write_text(html, encoding="utf-8")


# ═══ v4-compare：原图主、错误次 + 文字精简 ═══
sample = "pubtabnet_PMC5793366_003_00"
cases = [
    {"eng": "PaddleOCR-VL", "teds": 0.965, "label": "✓ 还原正确", "color": GREEN,
     "err": ""},
    {"eng": "HunyuanOCR", "teds": 0.873, "label": "⚠ 字错", "color": B,
     "err": "Actively → Racially"},
    {"eng": "StructEqTable", "teds": 0.008, "label": "✗ 格式错乱", "color": WARN,
     "err": "LaTeX 塞进 td"},
]

small_cards = ""
for c in cases:
    err_html = f'<div style="margin-top:6px;font-size:10px;color:{WARN};font-weight:600">✗ {c["err"]}</div>' if c["err"] else '<div style="margin-top:6px;font-size:10px;color:{GREEN};font-weight:600">✓ 与原图一致</div>'
    small_cards += f'''<div style="flex:1;border:1px solid {LINE};border-radius:3px;padding:12px 14px;background:#fff">
  <div style="display:flex;align-items:baseline;gap:8px">
    <div style="font-family:{SERIF};font-size:20px;color:{c['color']};letter-spacing:-.3px">{c['teds']:.3f}</div>
    <div style="font-size:11px;color:{INK_2}">{c['eng']}</div>
    <div style="margin-left:auto;font-family:{SANS};font-size:10px;color:{c['color']};font-weight:600">{c['label']}</div>
  </div>
  {err_html}
</div>'''

sample_img = (SAMPLES / sample / "img.png").as_uri()
body_compare = f'''<!-- 原图（主要，大图） -->
<div style="display:flex;gap:22px;align-items:flex-start">
  <div style="flex:1.5;border:1px solid {LINE};border-radius:3px;background:#fff;padding:14px">
    <img src="{sample_img}" style="width:100%;display:block">
  </div>
  <div style="flex:1;display:flex;flex-direction:column;gap:8px;font-family:{SANS};font-size:10.5px;color:{MUTED};line-height:1.75">
    <div><span style="color:{INK};font-weight:600">原图</span> · 论文表格</div>
    <div>ID: pubtabnet_PMC5793366_003_00</div>
    <div>三引擎识别同一张，差异点：</div>
    <div style="margin-top:4px;padding-left:10px;border-left:2px solid {B}">
      <div><span style="color:{INK_2}">第 4 列</span> · 专名多</div>
      <div><span style="color:{INK_2}">第 5 列</span> · 行话多</div>
    </div>
    <div style="margin-top:auto;padding-top:14px;font-family:{SERIF};font-style:italic;font-size:10px">重点看下方三栏识别错误</div>
  </div>
</div>

<!-- 三栏（次要，简化） -->
<div style="margin-top:18px;display:flex;gap:10px">{small_cards}</div>'''

html = page(body_compare, 820, "同一张表 · 三个引擎 · 三种结果", "样本 pubtabnet_PMC5793366_003_00")
(OUT / "v4-compare.html").write_text(html, encoding="utf-8")


for name, h in [("v4-spread", 820), ("v4-compare", 820)]:
    p = OUT / f"{name}.html"
    png = OUT / f"{name}.png"
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", f"--window-size=900,{h}",
                    f"--screenshot={png}", p.as_uri()], capture_output=True, timeout=90)
    from PIL import Image
    im = Image.open(png)
    print(f"{name:14} {im.size[0]}×{im.size[1]}  {png.stat().st_size//1024}KB")
