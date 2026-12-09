"""OCR 实测专用插图模板样张（配套 C/D 深色封面）。

浅色纸感底 + 深色品牌栏，呼应封面；数据用品牌蓝，警戒值用赭红。
"""
import json
import subprocess
from pathlib import Path

BENCH = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
OUT = Path(r"D:/work/ocr-realtest/kb/brand/_test")
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"

data = json.loads((BENCH / "_chart_data.json").read_text(encoding="utf-8"))
fail = json.loads((BENCH / "_fail_rate.json").read_text(encoding="utf-8"))
rows = sorted(data, key=lambda r: -r["overall"]["med"])

# ── 设计令牌 ──
INK      = "#1a1410"   # 暖黑
INK_2    = "#6b5d4f"   # 次级文字
MUTED    = "#a89b8c"   # 三级
PAPER    = "#fdfbf7"   # 纸底
BAND     = "#0d1b2e"   # 品牌栏（深）
BLUE     = "#1a56db"   # 数据主色
BLUE_L   = "#dbe4f5"   # 数据浅
WARN     = "#c2410c"   # 警戒
RULE     = "#e8e2d6"   # 分隔线

LOGO = '''<svg width="17" height="17" viewBox="0 0 100 100" fill="none" stroke="#f5f1e8"
  stroke-width="9" stroke-linecap="round" style="flex:0 0 auto">
  <path d="M6 34 V18 Q6 6 18 6 H34"/><path d="M66 6 H82 Q94 6 94 18 V34"/>
  <path d="M94 66 V82 Q94 94 82 94 H66"/><path d="M34 94 H18 Q6 94 6 82 V66"/>
  <line x1="28" y1="50" x2="72" y2="50" stroke-width="8"/>
  <circle cx="50" cy="50" r="9" fill="#f5f1e8" stroke="none"/></svg>'''


def frame(title, subtitle, body, footer_src, height):
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{height:100%}}
body{{width:900px;background:{PAPER};font-family:"PingFang SC","Microsoft YaHei",sans-serif;
  -webkit-font-smoothing:antialiased;color:{INK}}}
.wrap{{display:flex;flex-direction:column;min-height:{height}px}}
.band{{background:{BAND};padding:13px 44px;display:flex;align-items:center;gap:9px}}
.band .nm{{color:#f5f1e8;font-size:13.5px;font-weight:700;letter-spacing:.6px}}
.band .se{{color:#7b8fb0;font-size:10.5px;margin-left:2px}}
.band .dt{{margin-left:auto;color:#5d7292;font-size:10px;letter-spacing:.4px}}
.body{{padding:34px 44px 0;flex:1;display:flex;flex-direction:column}}
h2{{font-size:25px;font-weight:700;letter-spacing:-.2px;line-height:1.3}}
.desc{{font-size:12px;color:{INK_2};margin-top:7px;line-height:1.65}}
.content{{margin-top:26px;flex:1}}
footer{{display:flex;align-items:center;padding:15px 44px 20px;border-top:1px solid {RULE};margin-top:22px}}
footer .src{{font-size:11px;color:{MUTED}}}
footer .wm{{margin-left:auto;font-size:11.5px;color:{MUTED};font-weight:600;letter-spacing:.4px}}
</style></head><body><div class="wrap">
<div class="band">{LOGO}<span class="nm">先测</span><span class="se">OCR 实测 · mf-ep16 表格识别</span><span class="dt">2026-12</span></div>
<div class="body"><h2>{title}</h2><div class="desc">{subtitle}</div><div class="content">{body}</div></div>
<footer><span class="src">{footer_src}</span><span class="wm">公众号 · AI 积木师</span></footer>
</div></body></html>"""


# ── 样张 1：榜单 ──
bars = ""
maxv = 1.0
for i, r in enumerate(rows):
    v = r["overall"]["med"]
    w = v / maxv * 100
    is_top = i == 0
    note = "论文表强，控制组弱" if r["name"] == "StructEqTable" else ""
    if r["name"] == "GLM-OCR": note = "结构/内容两科第一"
    if r["name"] == "PaddleOCR 3.x": note = "传统工具链"
    bars += f"""<div style="display:flex;align-items:center;gap:14px;margin-bottom:13px">
  <div style="width:132px;text-align:right;font-size:12.5px;font-weight:{'700' if is_top else '600'};
       color:{INK if is_top else INK_2};white-space:nowrap">{r['name']}</div>
  <div style="flex:1;height:20px;background:{RULE};border-radius:2px;position:relative;overflow:hidden">
    <div style="width:{w:.1f}%;height:100%;background:{BLUE if not is_top else BAND};border-radius:2px"></div>
  </div>
  <div style="width:46px;font-size:13.5px;font-weight:{'700' if is_top else '600'};
       font-variant-numeric:tabular-nums;color:{INK if is_top else INK_2}">{v:.3f}</div>
  <div style="width:112px;font-size:10px;color:{MUTED}">{note}</div>
</div>"""

html1 = frame("七个引擎，62 张表的 TEDS 中位",
              "同一批样本、同一套判分；按中位排序，括号内为该引擎的相对位置",
              bars, "62 张样本 · TEDS 判分 · 数据可复跑", 760)

# ── 样张 2：失败率 ──
fb = ""
for r in rows:
    name = r["name"]; v = fail[name]
    w = v / 34 * 100
    color = WARN if v >= 15 else (BLUE if v <= 2 else "#7c93c9")
    fb += f"""<div style="display:flex;align-items:center;gap:14px;margin-bottom:14px">
  <div style="width:132px;text-align:right;font-size:12.5px;font-weight:600;color:{INK_2};white-space:nowrap">{name}</div>
  <div style="flex:1;height:22px;background:{RULE};border-radius:2px;overflow:hidden">
    <div style="width:{w:.1f}%;height:100%;background:{color};border-radius:2px"></div>
  </div>
  <div style="width:52px;font-size:13.5px;font-weight:600;font-variant-numeric:tabular-nums;color:{INK}">{v:.1f}%</div>
</div>"""

html2 = frame("TEDS 低于 0.3，等于这张表没还原出来",
              "按引擎统计：62 张样本里有多少张「基本失效」——这个数字比中位分数更能决定敢不敢上线",
              fb, "TEDS < 0.3 判定为失效 · 62 张样本", 720)

for name, html, h in [("figure-ranking", html1, 760), ("figure-failrate", html2, 720)]:
    p = OUT / f"{name}.html"
    p.write_text(html, encoding="utf-8")
    png = OUT / f"{name}.png"
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", f"--window-size=900,{h}",
                    f"--screenshot={png}", p.as_uri()], capture_output=True, timeout=90)
    from PIL import Image
    im = Image.open(png)
    print(f"{name:18} {im.size[0]}×{im.size[1]}  {png.stat().st_size//1024}KB")
