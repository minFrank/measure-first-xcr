"""premium 风格封面两版：P1 深墨衬线 / P2 纸色衬线（与 premium 插图完全一致）。"""
import subprocess
from pathlib import Path

OUT = Path(r"D:/work/ocr-realtest/kb/brand/_test")
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"

SERIF = '"Georgia","Noto Serif CJK SC","Noto Serif SC",serif'
SANS = '"Segoe UI","Noto Sans CJK SC","Noto Sans SC",sans-serif'

TITLE = "七引擎表格识别实测"
ENG1 = "PaddleOCR-VL · HunyuanOCR · DeepSeek-OCR · GLM-OCR"
ENG2 = "RapidTable · StructEqTable · PaddleOCR 3.x"
META = "62 张真实表 · TEDS 判分 · 2026-12"

LOGO_DARK = '''<svg width="22" height="22" viewBox="0 0 100 100" fill="none" stroke="currentColor"
  stroke-width="9" stroke-linecap="round" style="flex:0 0 auto">
  <path d="M6 34 V18 Q6 6 18 6 H34"/><path d="M66 6 H82 Q94 6 94 18 V34"/>
  <path d="M94 66 V82 Q94 94 82 94 H66"/><path d="M34 94 H18 Q6 94 6 82 V66"/>
  <line x1="28" y1="50" x2="72" y2="50" stroke-width="8"/></svg>'''


def build(bg, fg, fg2, muted, accent):
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:900px;height:383px;background:{bg};overflow:hidden;color:{fg};
  font-family:{SERIF};-webkit-font-smoothing:antialiased}}
.wrap{{width:900px;height:383px;padding:36px 56px 32px;display:flex;flex-direction:column;position:relative}}
.head{{display:flex;align-items:center;gap:8px;color:{fg2};padding-bottom:12px;border-bottom:1px solid {muted}}}
.head .nm{{font-family:{SANS};font-size:11px;font-weight:500;letter-spacing:1.2px;text-transform:uppercase}}
.head .date{{margin-left:auto;font-family:{SANS};font-size:11px;letter-spacing:.6px;color:{muted}}}
h1{{font-family:{SERIF};font-size:52px;font-weight:400;letter-spacing:-.4px;line-height:1.15;margin-top:28px}}
.eng{{margin-top:22px;font-family:{SANS};font-size:14.5px;line-height:1.65;color:{accent};letter-spacing:.15px}}
.meta{{font-family:{SANS};font-size:11px;letter-spacing:.5px;color:{muted};margin-top:auto}}
.wm{{position:absolute;right:56px;bottom:32px;font-family:{SERIF};font-style:italic;font-size:11px;color:{muted}}}
</style></head><body><div class="wrap">
<div class="head">{LOGO_DARK}<span class="nm">先测 · OCR 实测 · mf-ep16</span><span class="date">2026-12</span></div>
<h1>{TITLE}</h1>
<div class="eng">{ENG1}<br>{ENG2}</div>
<div class="meta">{META}</div>
<div class="wm">先实测，再理论</div>
</div></body></html>"""


# P1: 深墨底 + 米白衬线（在列表里仍抢眼）
P1 = build(bg="#16150f", fg="#f5f1e8", fg2="#c9c2b4", muted="#4a463c", accent="#d8d2c4")
# P2: 纸色底 + 墨黑衬线（与 premium 插图完全统一）
P2 = build(bg="#fbfbf9", fg="#0a0a0a", fg2="#6b6b6b", muted="#c4c2bc", accent="#1a1a1a")

for name, html in [("cover-premium-P1-dark", P1), ("cover-premium-P2-paper", P2)]:
    p = OUT / f"{name}.html"
    p.write_text(html, encoding="utf-8")
    png = OUT / f"{name}.png"
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", "--window-size=900,383",
                    f"--screenshot={png}", p.as_uri()], capture_output=True, timeout=90)
    from PIL import Image
    im = Image.open(png)
    print(f"{name:26} {im.size[0]}×{im.size[1]}  {png.stat().st_size//1024}KB")
