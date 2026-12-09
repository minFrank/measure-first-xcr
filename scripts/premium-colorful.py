"""活泼配色两版：V1 靛蓝+橙 / V2 墨绿+珊瑚。封面 + 插图各一张，里外一致。"""
import subprocess
from pathlib import Path

OUT = Path(r"D:/work/ocr-realtest/kb/brand/_test")
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"

SERIF = '"Georgia","Noto Serif CJK SC","Noto Serif SC",serif'
SANS = '"Segoe UI","Noto Sans CJK SC","Noto Sans SC",sans-serif'

PAPER = "#faf9f5"
INK = "#1a1a1a"
INK_2 = "#5c5c5c"
MUTED = "#8b8276"
LINE = "#e5e2da"
WARN = "#c2410c"

THEMES = {
    "V1": dict(name="靛蓝+橙", A="#2c5c9c", B="#d97706", A_soft="#4a7ab8"),
    "V2": dict(name="墨绿+珊瑚", A="#2d6a4f", B="#e76f51", A_soft="#4a8a6b"),
    "V3": dict(name="紫+琥珀金", A="#6b21a8", B="#d97706", A_soft="#8b5fbf"),
}

DATA = [
    ("PaddleOCR-VL",   0.930, 1.6),
    ("HunyuanOCR",     0.919, 1.6),
    ("DeepSeek-OCR",   0.867, 1.6),
    ("GLM-OCR",        0.840, 3.2),
    ("RapidTable",     0.818, 6.5),
    ("StructEqTable",  0.729, 19.4),
    ("PaddleOCR 3.x",  0.430, 33.9),
]
ENG1 = "PaddleOCR-VL · HunyuanOCR · DeepSeek-OCR · GLM-OCR"
ENG2 = "RapidTable · StructEqTable · PaddleOCR 3.x"

LOGO = '''<svg width="14" height="14" viewBox="0 0 100 100" fill="none" stroke="currentColor"
  stroke-width="10" stroke-linecap="round" style="flex:0 0 auto">
  <path d="M6 34 V18 Q6 6 18 6 H34"/><path d="M66 6 H82 Q94 6 94 18 V34"/>
  <path d="M94 66 V82 Q94 94 82 94 H66"/><path d="M34 94 H18 Q6 94 6 82 V66"/>
  <line x1="28" y1="50" x2="72" y2="50" stroke-width="9"/></svg>'''


# ── 封面（900×383）──
def cover(t):
    A, B = t["A"], t["B"]
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:900px;height:383px;background:{PAPER};overflow:hidden;color:{INK};
  font-family:{SERIF};-webkit-font-smoothing:antialiased}}
.wrap{{width:900px;height:383px;padding:36px 56px 32px;display:flex;flex-direction:column;position:relative}}
.head{{display:flex;align-items:center;gap:8px;color:{INK_2};padding-bottom:12px;border-bottom:1px solid {LINE}}}
.head .nm{{font-family:{SANS};font-size:11px;font-weight:500;letter-spacing:1.2px;text-transform:uppercase;color:{A}}}
.head .date{{margin-left:auto;font-family:{SANS};font-size:11px;letter-spacing:.6px;color:{MUTED}}}
h1{{font-family:{SERIF};font-size:52px;font-weight:400;letter-spacing:-.4px;line-height:1.15;margin-top:28px}}
h1 .hi{{color:{B}}}
.eng{{margin-top:22px;font-family:{SANS};font-size:14.5px;line-height:1.65;letter-spacing:.15px}}
.eng .a{{color:{A}}}
.eng .b{{color:{MUTED}}}
.meta{{font-family:{SANS};font-size:11px;letter-spacing:.5px;color:{MUTED};margin-top:auto}}
.wm{{position:absolute;right:56px;bottom:32px;font-family:{SERIF};font-style:italic;font-size:11px;color:{MUTED}}}
</style></head><body><div class="wrap">
<div class="head">{LOGO}<span class="nm">先测 · OCR 实测 · mf-ep16</span><span class="date">2026-12</span></div>
<h1>七引擎表格识别实测</h1>
<div class="eng"><span class="a">{ENG1}</span><br><span class="b">{ENG2}</span></div>
<div class="meta">62 张真实表 · TEDS 判分 · 2026-12</div>
<div class="wm">先实测，再理论</div>
</div></body></html>"""


# ── 插图（900×880，B 大数字风格）──
def figure(t):
    A, B, As = t["A"], t["B"], t["A_soft"]
    items = ""
    for i, (name, med, f) in enumerate(DATA):
        is_top = i == 0
        num_color = B if is_top else A
        warn_color = WARN if f >= 15 else MUTED
        items += f'''<div style="display:flex;align-items:baseline;padding:18px 0;border-bottom:1px solid {LINE}">
  <div style="width:118px;font-family:{SERIF};font-size:28px;font-weight:400;letter-spacing:-.4px;
       font-variant-numeric:tabular-nums;color:{num_color};line-height:1">{med:.3f}</div>
  <div style="flex:1">
    <div style="font-size:13px;font-weight:500;letter-spacing:.2px;color:{INK}">{name}</div>
    <div style="margin-top:5px;font-family:{SANS};font-size:10.5px;letter-spacing:.4px;color:{warn_color}">失效 {f:.1f}%</div>
  </div>
  <div style="font-family:{SERIF};font-style:italic;font-size:11px;color:{MUTED}">no. {i+1}</div>
</div>'''
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{height:100%}}
body{{width:900px;background:{PAPER};font-family:{SANS};-webkit-font-smoothing:antialiased;color:{INK}}}
.wrap{{display:flex;flex-direction:column;min-height:880px;padding:0 64px}}
.head{{padding:26px 0 12px;border-bottom:1px solid {LINE};display:flex;align-items:center;gap:8px;color:{INK_2}}}
.head .mark{{font-size:10.5px;font-weight:500;letter-spacing:1.2px;text-transform:uppercase;color:{A}}}
.head .date{{margin-left:auto;font-size:10.5px;letter-spacing:.6px;color:{MUTED}}}
.body{{padding:56px 0 0;flex:1}}
h1{{font-family:{SERIF};font-size:38px;font-weight:400;letter-spacing:-.2px;line-height:1.28}}
h1 .hi{{color:{B}}}
.sub{{font-family:{SERIF};font-size:15px;color:{INK_2};margin-top:16px;line-height:1.65;font-style:italic}}
.content{{margin-top:56px;flex:1}}
footer{{padding:24px 0 28px;border-top:1px solid {LINE};display:flex;align-items:baseline}}
footer .src{{font-size:9.5px;color:{MUTED};letter-spacing:.5px;text-transform:uppercase}}
footer .num{{margin-left:auto;font-family:{SERIF};font-style:italic;font-size:11px;color:{MUTED}}}
</style></head><body><div class="wrap">
<div class="head">{LOGO}<span class="mark">先测 · OCR 实测 · mf-ep16</span><span class="date">2026-12</span></div>
<div class="body">
  <h1>第一只领先 <span class="hi">1.1%</span></h1>
  <div class="sub">七个引擎在 62 张真实表上的 TEDS 中位 · 分差小，但失效比例差 20 倍</div>
  <div class="content">{items}</div>
</div>
<footer><span class="src">TEDS 中位 · 62 张样本 · 失效 = TEDS < 0.3</span><span class="num">先实测，再理论</span></footer>
</div></body></html>"""


for key, t in THEMES.items():
    for kind, html, h in [("cover", cover(t), 383), ("figure", figure(t), 880)]:
        p = OUT / f"{key}-{kind}.html"
        p.write_text(html, encoding="utf-8")
        png = OUT / f"{key}-{kind}.png"
        subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=2", f"--window-size=900,{h}",
                        f"--screenshot={png}", p.as_uri()], capture_output=True, timeout=90)
        from PIL import Image
        im = Image.open(png)
        print(f"{key}-{kind:8} {t['name']:10} {im.size[0]}×{im.size[1]}  {png.stat().st_size//1024}KB")
