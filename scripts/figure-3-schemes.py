"""OCR 实测插图：三套不同形式（象限图 / 小倍数 / 榜单卡）。"""
import json
import subprocess
from pathlib import Path

BENCH = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
OUT = Path(r"D:/work/ocr-realtest/kb/brand/_test")
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"

data = json.loads((BENCH / "_chart_data.json").read_text(encoding="utf-8"))
fail = json.loads((BENCH / "_fail_rate.json").read_text(encoding="utf-8"))
rows = sorted(data, key=lambda r: -r["overall"]["med"])

INK, INK2, MUTED = "#1a1410", "#6b5d4f", "#a89b8c"
PAPER, BAND = "#fdfbf7", "#0d1b2e"
BLUE, WARN, RULE = "#1a56db", "#c2410c", "#e8e2d6"

LOGO = '''<svg width="17" height="17" viewBox="0 0 100 100" fill="none" stroke="#f5f1e8"
  stroke-width="9" stroke-linecap="round"><path d="M6 34 V18 Q6 6 18 6 H34"/><path d="M66 6 H82 Q94 6 94 18 V34"/>
  <path d="M94 66 V82 Q94 94 82 94 H66"/><path d="M34 94 H18 Q6 94 6 82 V66"/>
  <line x1="28" y1="50" x2="72" y2="50" stroke-width="8"/><circle cx="50" cy="50" r="9" fill="#f5f1e8" stroke="none"/></svg>'''


def page(body, height, title, desc, src):
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{height:100%}}
body{{width:900px;background:{PAPER};font-family:"PingFang SC","Microsoft YaHei",sans-serif;color:{INK};-webkit-font-smoothing:antialiased}}
.wrap{{display:flex;flex-direction:column;min-height:{height}px}}
.band{{background:{BAND};padding:13px 44px;display:flex;align-items:center;gap:9px}}
.band .nm{{color:#f5f1e8;font-size:13.5px;font-weight:700;letter-spacing:.6px}}
.band .se{{color:#7b8fb0;font-size:10.5px}}
.band .dt{{margin-left:auto;color:#5d7292;font-size:10px}}
.body{{padding:32px 44px 0;flex:1;display:flex;flex-direction:column}}
h2{{font-size:24px;font-weight:700;letter-spacing:-.2px;line-height:1.32}}
.desc{{font-size:12px;color:{INK2};margin-top:7px;line-height:1.65}}
.content{{margin-top:24px;flex:1}}
footer{{display:flex;align-items:center;padding:14px 44px 18px;border-top:1px solid {RULE};margin-top:20px}}
footer .src{{font-size:11px;color:{MUTED}}}
footer .wm{{margin-left:auto;font-size:11.5px;color:{MUTED};font-weight:600}}
</style></head><body><div class="wrap">
<div class="band">{LOGO}<span class="nm">先测</span><span class="se">OCR 实测 · mf-ep16 表格识别</span><span class="dt">2026-12</span></div>
<div class="body"><h2>{title}</h2><div class="desc">{desc}</div><div class="content">{body}</div></div>
<footer><span class="src">{src}</span><span class="wm">公众号 · AI 积木师</span></footer>
</div></body></html>"""


# ═══ 方案 1：象限图（中位 vs 失败率）═══
PW, PH = 760, 420
X0, Y0, XW, YH = 96, 34, 600, 330          # 绘图区
xmin, xmax = 0.35, 1.0
ymax = 36.0

def px(v): return X0 + (v - xmin) / (xmax - xmin) * XW
def py(v): return Y0 + (v / ymax) * YH     # 失败率高 → 往下

pts = ""
# 右上角三个点（PaddleOCR-VL / HunyuanOCR / DeepSeek-OCR）分数接近 → 标签错开到点上下
# 布局：第一名标签放上方，第二/三名依次往下错开
offsets = {"PaddleOCR-VL": (0, -22), "HunyuanOCR": (0, 14), "DeepSeek-OCR": (0, 40),
           "GLM-OCR": (0, -20), "RapidTable": (0, 16), "StructEqTable": (0, -12),
           "PaddleOCR 3.x": (0, -22)}
for r in rows:
    n, m = r["name"], r["overall"]["med"]
    f = fail[n]
    x, y = px(m), py(f)
    col = WARN if f >= 15 else (BLUE if f <= 2 else "#3f6fb5")
    dx, dy = offsets.get(n, (0, -12))
    # 标签在点正上方/下方，水平居中对齐点
    pts += f'''<circle cx="{x:.1f}" cy="{y:.1f}" r="5.5" fill="{col}"/>
<text x="{x:.1f}" y="{y+dy:.1f}" text-anchor="middle" font-size="11.5" font-weight="600"
  fill="{INK}">{n}</text>
<text x="{x:.1f}" y="{y+dy+13:.1f}" text-anchor="middle" font-size="9.5" fill="{MUTED}">{m:.3f} · {f:.1f}%</text>'''

svg1 = f'''<svg width="{PW}" height="{PH}" viewBox="0 0 {PW} {PH}" font-family="PingFang SC, Microsoft YaHei">
<rect x="{X0}" y="{Y0}" width="{XW}" height="{YH}" fill="none" stroke="{RULE}"/>
<!-- 象限分割 -->
<line x1="{px(0.85):.0f}" y1="{Y0}" x2="{px(0.85):.0f}" y2="{Y0+YH}" stroke="{RULE}" stroke-dasharray="4 4"/>
<line x1="{X0}" y1="{py(10):.0f}" x2="{X0+XW}" y2="{py(10):.0f}" stroke="{RULE}" stroke-dasharray="4 4"/>
<!-- 象限标注 -->
<text x="{X0+XW-10}" y="{Y0+22}" text-anchor="end" font-size="10.5" fill="#8a9a86" font-weight="600">又准又稳</text>
<text x="{X0+10}" y="{Y0+22}" font-size="10.5" fill="#a89b8c" font-weight="600">稳但不够准</text>
<text x="{X0+10}" y="{Y0+YH-60}" font-size="10.5" fill="{WARN}" font-weight="600">又差又爱崩</text>
<!-- 轴 -->
<text x="{X0+XW/2}" y="{Y0+YH+34}" text-anchor="middle" font-size="11" fill="{INK2}">TEDS 中位（越高越好 →）</text>
<text x="{X0-14}" y="{Y0+YH/2}" text-anchor="middle" font-size="11" fill="{INK2}"
  transform="rotate(-90 {X0-14} {Y0+YH/2})">失效比例（越低越好 ↓）</text>
<text x="{X0}" y="{Y0+YH+16}" font-size="9.5" fill="{MUTED}">0.35</text>
<text x="{X0+XW}" y="{Y0+YH+16}" text-anchor="end" font-size="9.5" fill="{MUTED}">1.00</text>
<text x="{X0-8}" y="{Y0+4}" text-anchor="end" font-size="9.5" fill="{MUTED}">0%</text>
<text x="{X0-8}" y="{Y0+YH}" text-anchor="end" font-size="9.5" fill="{MUTED}">36%</text>
{pts}
</svg>'''

html1 = page(svg1, 640, "准和稳，是两件事",
             "横轴是 TEDS 中位（平均表现），纵轴是失效比例（有多少张彻底做不出来）——右上角才是能直接用的",
             "62 张样本 · 7 引擎 · TEDS 判分")

# ═══ 方案 2：分场景小倍数 ═══
SCENES = [("论文表", "论文"), ("结构类", "结构"), ("形态类", "形态"), ("内容类", "内容"), ("中文表", "中文")]
blocks = ""
for label, key in SCENES:
    bars = ""
    for r in rows:
        v = r["med"].get(key)
        if v is None: continue
        w = v * 100
        top = r["name"] == "PaddleOCR-VL"
        bars += f'''<div style="display:flex;align-items:center;gap:7px;margin-bottom:5px">
  <div style="width:96px;font-size:9.5px;color:{INK2 if not top else INK};text-align:right;white-space:nowrap;overflow:hidden">{r['name']}</div>
  <div style="flex:1;height:9px;background:{RULE};border-radius:1px"><div style="width:{w:.0f}%;height:100%;background:{BAND if top else '#8fa9d4'};border-radius:1px"></div></div>
  <div style="width:30px;font-size:9px;color:{MUTED};font-variant-numeric:tabular-nums">{v:.2f}</div>
</div>'''
    blocks += f'''<div style="border:1px solid {RULE};border-radius:4px;padding:11px 12px">
  <div style="font-size:11.5px;font-weight:700;color:{INK};margin-bottom:9px">{label}</div>{bars}</div>'''

grid2 = f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">{blocks}</div>'
html2 = page(grid2, 800, "换一个场景，排名就换一套",
             "五个场景分开看：没有哪个引擎全场景通吃，蓝色是每个场景的第一名",
             "每格为该场景 7 引擎的 TEDS 中位")

# ═══ 方案 3：Top3 大卡 ═══
top = rows[:3]
cards = ""
for i, r in enumerate(top):
    m = r["overall"]["med"]; f = fail[r["name"]]
    hi = i == 0
    cards += f'''<div style="flex:1;border:1px solid {RULE};border-radius:5px;padding:16px 16px 14px;
        {'background:' + BAND + ';border-color:' + BAND if hi else ''}">
  <div style="font-size:11px;color:{'#7b8fb0' if hi else MUTED};font-weight:600">{'TOP 1' if hi else f'TOP {i+1}'}</div>
  <div style="font-size:14.5px;font-weight:700;color:{'#f5f1e8' if hi else INK};margin-top:7px;white-space:nowrap">{r['name']}</div>
  <div style="font-size:38px;font-weight:700;color:{'#f5f1e8' if hi else INK};line-height:1.1;margin-top:9px;
       font-variant-numeric:tabular-nums">{m:.3f}</div>
  <div style="font-size:10.5px;color:{'#7b8fb0' if hi else MUTED};margin-top:5px">TEDS 中位 · 失效 {f:.1f}%</div>
</div>'''

rest = ""
for r in rows[3:]:
    m = r["overall"]["med"]; f = fail[r["name"]]
    rest += f'''<div style="display:flex;align-items:center;padding:9px 2px;border-bottom:1px solid {RULE}">
  <div style="width:150px;font-size:12px;color:{INK2};font-weight:600">{r['name']}</div>
  <div style="flex:1;height:6px;background:{RULE};border-radius:1px;margin:0 12px">
    <div style="width:{m*100:.0f}%;height:100%;background:#8fa9d4;border-radius:1px"></div></div>
  <div style="width:44px;font-size:12px;color:{INK};font-variant-numeric:tabular-nums;text-align:right">{m:.3f}</div>
  <div style="width:52px;font-size:10.5px;color:{WARN if f>=15 else MUTED};text-align:right">{f:.1f}%</div>
</div>'''

body3 = f'''<div style="display:flex;gap:12px">{cards}</div>
<div style="margin-top:22px">
  <div style="font-size:11px;color:{MUTED};font-weight:600;margin-bottom:4px">其余四个</div>{rest}
</div>'''
html3 = page(body3, 720, "第一只领先 1.1 个百分点",
             "分差这么小，别只看名次——失效比例才是真正的分水岭（最右列）",
             "62 张样本 · TEDS 中位 · 失效 = TEDS < 0.3")

for name, html, h in [("fig-1-quadrant", html1, 640), ("fig-2-smallmultiple", html2, 800), ("fig-3-topcards", html3, 720)]:
    p = OUT / f"{name}.html"
    p.write_text(html, encoding="utf-8")
    png = OUT / f"{name}.png"
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", f"--window-size=900,{h}",
                    f"--screenshot={png}", p.as_uri()], capture_output=True, timeout=90)
    from PIL import Image
    im = Image.open(png)
    print(f"{name:22} {im.size[0]}×{im.size[1]}  {png.stat().st_size//1024}KB")
