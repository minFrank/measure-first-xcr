"""封面配色三方案对比（mf-ep16 真实标题）。

A 奶油衬线  —— 照搬赛博禅心：暖米底 + 暖黑字 + 衬线大字
B 奶油现代  —— 同底色，无衬线 + 品牌蓝强调
C 墨黑反白  —— 深底 + 米字，高对比印刷感
"""
import subprocess
from pathlib import Path

OUT = Path(r"D:/work/ocr-realtest/kb/brand/_test")
OUT.mkdir(parents=True, exist_ok=True)
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"

TITLE = "七引擎表格识别实测"
SUB = "PaddleOCR-VL · HunyuanOCR · DeepSeek-OCR 等"
META = "62 张表 · TEDS 判分 · 2026-12"

SERIF = '"Georgia","Source Han Serif SC","Songti SC","SimSun",serif'
SANS = '"PingFang SC","Microsoft YaHei","Segoe UI",sans-serif'

SCHEMES = {
 "A": dict(name="A-奶油衬线", bg="#f7efe5", fg="#241e15", sub="#6b5d4f",
           accent="#241e15", logo="#241e15", wm="#a89b8c", font=SERIF, weight="400"),
 "B": dict(name="B-奶油现代", bg="#f7efe5", fg="#241e15", sub="#1a56db",
           accent="#1a56db", logo="#1a56db", wm="#b0a595", font=SANS, weight="700"),
 "C": dict(name="C-墨黑反白", bg="#16130f", fg="#f7efe5", sub="#c4b5a0",
           accent="#e8c39e", logo="#f7efe5", wm="#6d6252", font=SERIF, weight="400"),
 "D": dict(name="D-深蓝品牌", bg="#0d1b2e", fg="#f5f1e8", sub="#7ba3f5",
           accent="#4d8bff", logo="#f5f1e8", wm="#546a8a", font=SANS, weight="700"),
}

TPL = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:900px;height:383px;background:{bg};font-family:{font};-webkit-font-smoothing:antialiased;overflow:hidden}}
.wrap{{width:900px;height:383px;padding:44px 70px 34px;display:flex;flex-direction:column;position:relative}}
.brand{{display:flex;align-items:center;gap:9px;margin-bottom:34px}}
.brand .nm{{font-size:17px;font-weight:{weight};color:{logo};letter-spacing:1.2px}}
.brand .sl{{font-size:11.5px;color:{subc};letter-spacing:.6px;opacity:.72;margin-left:3px}}
h1{{font-size:57px;font-weight:{weight};color:{fg};letter-spacing:-.5px;line-height:1.14}}
.sub{{font-size:19px;color:{subc};margin-top:15px;font-weight:{weight};letter-spacing:.2px}}
.meta{{font-size:13px;color:{subc};margin-top:auto;opacity:.7;letter-spacing:.4px}}
.wm{{position:absolute;right:44px;bottom:30px;font-size:11.5px;color:{wm};font-weight:600;letter-spacing:.5px}}
</style></head><body><div class="wrap">
<div class="brand">
  <svg width="26" height="26" viewBox="0 0 100 100" fill="none" stroke="{logo}" stroke-width="9" stroke-linecap="round">
    <path d="M6 34 V18 Q6 6 18 6 H34"/><path d="M66 6 H82 Q94 6 94 18 V34"/>
    <path d="M94 66 V82 Q94 94 82 94 H66"/><path d="M34 94 H18 Q6 94 6 82 V66"/>
    <line x1="28" y1="50" x2="72" y2="50" stroke-width="8"/><circle cx="50" cy="50" r="9" fill="{logo}" stroke="none"/>
  </svg>
  <span class="nm">先测</span><span class="sl">先实测，再理论</span>
</div>
<h1>{title}</h1>
<div class="sub">{sub}</div>
<div class="meta">{meta}</div>
<div class="wm">公众号 · AI 积木师</div>
</div></body></html>"""

for k, s in SCHEMES.items():
    html = TPL.format(bg=s["bg"], fg=s["fg"], subc=s["sub"], logo=s["logo"], wm=s["wm"],
                      font=s["font"], weight=s["weight"], title=TITLE, sub=SUB, meta=META)
    p = OUT / f"scheme-{k}.html"
    p.write_text(html, encoding="utf-8")
    png = OUT / f"scheme-{k}.png"
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", "--window-size=900,383",
                    f"--screenshot={png}", p.as_uri()], capture_output=True, timeout=90)
    from PIL import Image
    im = Image.open(png)
    print(f"{s['name']:12} {im.size[0]}×{im.size[1]}  {png.stat().st_size//1024}KB")
