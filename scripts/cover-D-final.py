"""D 方案定稿封面：深蓝底 + 七个引擎名完整列出。"""
import subprocess
from pathlib import Path

OUT = Path(r"D:/work/ocr-realtest/kb/brand/_test")
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"

BG, FG, SUB, ACCENT, WM = "#0d1b2e", "#f5f1e8", "#7ba3f5", "#4d8bff", "#546a8a"

TITLE = "七引擎表格识别实测"
ENG1 = "PaddleOCR-VL · HunyuanOCR · DeepSeek-OCR · GLM-OCR"
ENG2 = "RapidTable · StructEqTable · PaddleOCR 3.x"
META = "62 张真实表 · TEDS 判分 · 2026-12"

LOGO = f'''<svg width="26" height="26" viewBox="0 0 100 100" fill="none" stroke="{FG}"
  stroke-width="9" stroke-linecap="round" style="flex:0 0 auto">
  <path d="M6 34 V18 Q6 6 18 6 H34"/><path d="M66 6 H82 Q94 6 94 18 V34"/>
  <path d="M94 66 V82 Q94 94 82 94 H66"/><path d="M34 94 H18 Q6 94 6 82 V66"/>
  <line x1="28" y1="50" x2="72" y2="50" stroke-width="8"/>
  <circle cx="50" cy="50" r="9" fill="{FG}" stroke="none"/></svg>'''

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:900px;height:383px;background:{BG};font-family:"PingFang SC","Microsoft YaHei",sans-serif;
 -webkit-font-smoothing:antialiased;overflow:hidden}}
.wrap{{width:900px;height:383px;padding:40px 70px 30px;display:flex;flex-direction:column;position:relative}}
.brand{{display:flex;align-items:center;gap:9px}}
.brand .nm{{font-size:17px;font-weight:700;color:{FG};letter-spacing:1.2px}}
.brand .sl{{font-size:11.5px;color:{SUB};letter-spacing:.6px;opacity:.75;margin-left:3px}}
h1{{font-size:52px;font-weight:700;color:{FG};letter-spacing:-.6px;line-height:1.16;margin-top:26px}}
.eng{{margin-top:16px}}
.eng div{{font-size:15px;color:{ACCENT};font-weight:600;letter-spacing:.2px;line-height:1.55}}
.meta{{font-size:12.5px;color:{SUB};margin-top:auto;letter-spacing:.4px;opacity:.8}}
.wm{{position:absolute;right:44px;bottom:28px;font-size:11.5px;color:{WM};font-weight:600;letter-spacing:.5px}}
</style></head><body><div class="wrap">
<div class="brand">{LOGO}<span class="nm">先测</span><span class="sl">先实测，再理论</span></div>
<h1>{TITLE}</h1>
<div class="eng"><div>{ENG1}</div><div>{ENG2}</div></div>
<div class="meta">{META}</div>
<div class="wm">公众号 · AI 积木师</div>
</div></body></html>"""

p = OUT / "cover-D-final.html"
p.write_text(html, encoding="utf-8")
png = OUT / "cover-D-final.png"
subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                "--force-device-scale-factor=2", "--window-size=900,383",
                f"--screenshot={png}", p.as_uri()], capture_output=True, timeout=90)
from PIL import Image
im = Image.open(png)
print(f"cover-D-final {im.size[0]}×{im.size[1]}  {png.stat().st_size//1024}KB")
