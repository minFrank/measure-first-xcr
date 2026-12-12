import subprocess
from pathlib import Path

BENCH = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
OUT = BENCH / "charts"
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"

PAPER = "#ffffff"; INK = "#1a1a1a"; INK_2 = "#5c5c5c"; MUTED = "#8b8276"
LINE = "#e5e2da"; A = "#2c5c9c"; B = "#d97706"
SERIF = '"Georgia","Noto Serif CJK SC","Noto Serif SC",serif'
SANS = '"Segoe UI","Noto Sans CJK SC","Noto Sans SC",sans-serif'
LOGO = '''<svg width="14" height="14" viewBox="0 0 100 100" fill="none" stroke="currentColor" stroke-width="10" stroke-linecap="round" style="flex:0 0 auto"><path d="M6 34 V18 Q6 6 18 6 H34"/><path d="M66 6 H82 Q94 6 94 18 V34"/><path d="M94 66 V82 Q94 94 82 94 H66"/><path d="M34 94 H18 Q6 94 6 82 V66"/><line x1="28" y1="50" x2="72" y2="50" stroke-width="9"/></svg>'''

def node(x, y, w, h, main, cnt):
    return f'''<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="#f7f4ee" stroke="{LINE}"/>
<text x="{x+16}" y="{y+h/2+5}" font-family='{SANS}' font-size="15" font-weight="600" fill="{INK}">{main}<tspan font-family='{SERIF}' font-size="17" font-weight="700" fill="{A}" dx="8">{cnt}</tspan></text>'''

def leaf(x, y, txt):
    return f'<text x="{x}" y="{y}" font-family=\'{SANS}\' font-size="12.5" fill="{INK_2}">· {txt}</text>'

W, H = 772, 440
svg = f'''<svg width="100%" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">
<rect x="6" y="173" width="150" height="58" rx="5" fill="{A}"/>
<text x="81" y="200" text-anchor="middle" font-family='{SANS}' font-size="16" font-weight="700" fill="#fff">7 个引擎</text>
<text x="81" y="218" text-anchor="middle" font-family='{SANS}' font-size="10.5" fill="#cdd8ea">三类架构 · 全本地</text>
<line x1="156" y1="202" x2="192" y2="202" stroke="{LINE}" stroke-width="2"/>
<line x1="192" y1="51" x2="192" y2="353" stroke="{LINE}" stroke-width="2"/>
<line x1="192" y1="51" x2="216" y2="51" stroke="{LINE}" stroke-width="2"/>
<line x1="192" y1="202" x2="216" y2="202" stroke="{LINE}" stroke-width="2"/>
<line x1="192" y1="353" x2="216" y2="353" stroke="{LINE}" stroke-width="2"/>
{node(216, 30, 360, 42, "端到端 VLM", "4")}
{leaf(232, 96, "PaddleOCR-VL 1.8 · HunyuanOCR 1.5")}
{leaf(232, 116, "DeepSeek-OCR 2 · GLM-OCR")}
<text x="232" y="136" font-family='{SANS}' font-size="12.5" fill="{MUTED}">Vision-Language Model（视觉语言模型）· 一步从图出表</text>
{node(216, 181, 360, 42, "表格结构专用", "2")}
{leaf(232, 247, "RapidTable · StructEqTable")}
<text x="232" y="267" font-family='{SANS}' font-size="12.5" fill="{MUTED}">专攻表格结构还原</text>
{node(216, 332, 360, 42, "传统 OCR 工具", "1")}
{leaf(232, 398, "PaddleOCR 3.x")}
<text x="232" y="418" font-family='{SANS}' font-size="12.5" fill="{MUTED}">命令行 / 脚本那套老牌工具</text>
</svg>'''

height = 620
html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{height:100%}}
body{{width:900px;background:{PAPER};font-family:{SANS};-webkit-font-smoothing:antialiased;color:{INK}}}
.wrap{{display:flex;flex-direction:column;min-height:{height}px;padding:0 64px}}
.head{{padding:22px 0 11px;border-bottom:1px solid {LINE};display:flex;align-items:center;gap:8px;color:{INK_2}}}
.head .mark{{font-size:10px;font-weight:500;letter-spacing:1.2px;text-transform:uppercase;color:{A}}}
.head .date{{margin-left:auto;font-size:10px;letter-spacing:.6px;color:{MUTED}}}
.body{{padding:36px 0 0;flex:1}}
h1{{font-family:{SERIF};font-size:30px;font-weight:400;letter-spacing:-.2px;line-height:1.28}}
.content{{margin-top:22px;flex:1}}
footer{{padding:16px 0 20px;border-top:1px solid {LINE};display:flex;align-items:baseline}}
footer .src{{font-size:9.5px;color:{MUTED};letter-spacing:.5px;text-transform:uppercase}}
footer .num{{margin-left:auto;font-family:{SERIF};font-style:italic;font-size:11px;color:{MUTED}}}
</style></head><body><div class="wrap">
<div class="head">{LOGO}<span class="mark">先测 · OCR 实测 · mf-ep16</span><span class="date">2026-12</span></div>
<div class="body"><h1>七引擎 · 三类架构</h1><div class="content">{svg}</div></div>
<footer><span class="src">端到端 VLM ×4 · 表格结构专用 ×2 · 传统 OCR ×1</span><span class="num">先实测，再理论</span></footer>
</div></body></html>"""

(OUT / "v5-engines.html").write_text(html, encoding="utf-8")
png = OUT / "v5-engines.png"
subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                "--force-device-scale-factor=2", "--window-size=900,640",
                f"--screenshot={png}", (OUT / "v5-engines.html").as_uri()],
               capture_output=True, timeout=90)
print("v5-engines", png.stat().st_size // 1024, "KB")
