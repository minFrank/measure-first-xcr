"""高级感插图两版（Bloomberg/FT 风格）：A 极简条形 / B 大数字纵向。"""
import json
import subprocess
from pathlib import Path

BENCH = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
OUT = Path(r"D:/work/ocr-realtest/kb/brand/_test")
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"

data = json.loads((BENCH / "_chart_data.json").read_text(encoding="utf-8"))
fail = json.loads((BENCH / "_fail_rate.json").read_text(encoding="utf-8"))
rows = sorted(data, key=lambda r: -r["overall"]["med"])

# ── Bloomberg/FT 风格令牌 ──
PAPER = "#fbfbf9"
INK   = "#0a0a0a"
INK_2 = "#6b6b6b"
MUTED = "#a3a3a3"
LINE  = "#e6e4df"
ACC   = "#1a1a1a"        # 数据主色（深墨，不是蓝）
WARN  = "#b4402c"        # 仅失效用
SERIF = '"Georgia","Noto Serif CJK SC","Noto Serif SC",serif'
SANS  = '"Inter","Helvetica Neue","PingFang SC",sans-serif'

TITLE = "第一只领先 1.1 个百分点"
SUB = "七个引擎在 62 张真实表上的 TEDS 中位 · 分差小，但失效比例差 20 倍"

LOGO = f'''<svg width="14" height="14" viewBox="0 0 100 100" fill="none" stroke="{INK}"
  stroke-width="10" stroke-linecap="round">
  <path d="M6 34 V18 Q6 6 18 6 H34"/><path d="M66 6 H82 Q94 6 94 18 V34"/>
  <path d="M94 66 V82 Q94 94 82 94 H66"/><path d="M34 94 H18 Q6 94 6 82 V66"/>
  <line x1="28" y1="50" x2="72" y2="50" stroke-width="9"/></svg>'''


def shell(body, height, foot_src):
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{height:100%}}
body{{width:900px;background:{PAPER};font-family:{SANS};-webkit-font-smoothing:antialiased;color:{INK}}}
.wrap{{display:flex;flex-direction:column;min-height:{height}px;padding:0 64px}}
.head{{padding:26px 0 12px;border-bottom:1px solid {LINE};display:flex;align-items:center;gap:8px}}
.head .mark{{font-size:10.5px;font-weight:500;letter-spacing:1.2px;text-transform:uppercase;color:{INK_2}}}
.head .date{{margin-left:auto;font-size:10.5px;letter-spacing:.6px;color:{MUTED}}}
.body{{padding:56px 0 0;flex:1}}
h1{{font-family:{SERIF};font-size:38px;font-weight:400;letter-spacing:-.2px;line-height:1.28}}
.sub{{font-family:{SERIF};font-size:15px;color:{INK_2};margin-top:16px;line-height:1.65;font-style:italic}}
.content{{margin-top:56px;flex:1}}
footer{{padding:24px 0 28px;border-top:1px solid {LINE};display:flex;align-items:baseline}}
footer .src{{font-size:9.5px;color:{MUTED};letter-spacing:.5px;text-transform:uppercase}}
footer .num{{margin-left:auto;font-family:{SERIF};font-style:italic;font-size:11px;color:{MUTED}}}
</style></head><body><div class="wrap">
<div class="head">{LOGO}<span class="mark">先测 · OCR 实测 · mf-ep16</span><span class="date">2026-12</span></div>
<div class="body"><h1>{TITLE}</h1><div class="sub">{SUB}</div><div class="content">{body}</div></div>
<footer><span class="src">{foot_src}</span><span class="num">先实测，再理论</span></footer>
</div></body></html>"""


# ═══ A · 极简条形（数据墨水比高）═══
bars = ""
maxv = 1.0
for i, r in enumerate(rows):
    m = r["overall"]["med"]
    f = fail[r["name"]]
    w = (m - 0.4) / 0.6 * 100      # 放大区间，让差距可见
    is_top = i == 0
    # 条形只有 1 色，失效率用红只标在数字后
    bar_color = ACC if is_top else "#8b8b8b"
    warn = f'<span style="color:{WARN};font-size:11px"> {f:.1f}%</span>' if f >= 15 else f'<span style="color:{MUTED};font-size:11px"> {f:.1f}%</span>'
    bars += f'''<div style="display:flex;align-items:baseline;gap:18px;margin-bottom:15px">
  <div style="width:112px;font-size:11.5px;color:{INK_2};text-align:right;letter-spacing:.2px">{r['name']}</div>
  <div style="flex:1;height:2px;background:transparent;position:relative">
    <div style="width:{w:.1f}%;height:2px;background:{bar_color};position:absolute;top:0"></div>
  </div>
  <div style="width:64px;font-family:{SERIF};font-size:17px;font-weight:400;font-variant-numeric:tabular-nums;
       color:{INK if is_top else INK_2};text-align:right;letter-spacing:-.3px">{m:.3f}</div>
  <div style="width:56px;text-align:right">{warn}</div>
</div>'''

html_a = shell(f'<div>{bars}</div>', 820, "TEDS 中位 · 62 张样本 · 失效 = TEDS < 0.3")

# ═══ B · 大数字纵向列表（数字是主角）═══
items = ""
for i, r in enumerate(rows):
    m = r["overall"]["med"]
    f = fail[r["name"]]
    is_top = i == 0
    warn = f'<span style="color:{WARN};font-size:10.5px;letter-spacing:.4px">失效 {f:.1f}%</span>' if f >= 15 else f'<span style="color:{MUTED};font-size:10.5px;letter-spacing:.4px">失效 {f:.1f}%</span>'
    items += f'''<div style="display:flex;align-items:baseline;padding:18px 0;border-bottom:1px solid {LINE}">
  <div style="width:112px;font-family:{SERIF};font-size:26px;font-weight:400;letter-spacing:-.4px;
       font-variant-numeric:tabular-nums;color:{INK if is_top else INK_2};line-height:1">{m:.3f}</div>
  <div style="flex:1">
    <div style="font-size:13px;font-weight:500;letter-spacing:.2px;color:{INK}">{r['name']}</div>
    <div style="margin-top:5px">{warn}</div>
  </div>
  <div style="font-family:{SERIF};font-style:italic;font-size:11px;color:{MUTED}">no. {i+1}</div>
</div>'''

html_b = shell(f'<div>{items}</div>', 880, "TEDS 中位 · 62 张样本 · TEDS < 0.3 判定失效")

for name, html, h in [("premium-A-bars", html_a, 820), ("premium-B-bignumbers", html_b, 880)]:
    p = OUT / f"{name}.html"
    p.write_text(html, encoding="utf-8")
    png = OUT / f"{name}.png"
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", f"--window-size=900,{h}",
                    f"--screenshot={png}", p.as_uri()], capture_output=True, timeout=90)
    from PIL import Image
    im = Image.open(png)
    print(f"{name:26} {im.size[0]}×{im.size[1]}  {png.stat().st_size//1024}KB")
