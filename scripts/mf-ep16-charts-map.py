import subprocess
from pathlib import Path

BENCH = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
OUT = BENCH / "charts"
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"

PAPER = "#ffffff"; INK = "#1a1a1a"; INK_2 = "#5c5c5c"; MUTED = "#8b8276"
LINE = "#e5e2da"; A = "#2c5c9c"; B = "#d97706"; WARN = "#c2410c"; GREEN = "#2d6a4f"
SERIF = '"Georgia","Noto Serif CJK SC","Noto Serif SC",serif'
SANS = '"Segoe UI","Noto Sans CJK SC","Noto Sans SC",sans-serif'
LOGO = '''<svg width="14" height="14" viewBox="0 0 100 100" fill="none" stroke="currentColor" stroke-width="10" stroke-linecap="round" style="flex:0 0 auto"><path d="M6 34 V18 Q6 6 18 6 H34"/><path d="M66 6 H82 Q94 6 94 18 V34"/><path d="M94 66 V82 Q94 94 82 94 H66"/><path d="M34 94 H18 Q6 94 6 82 V66"/><line x1="28" y1="50" x2="72" y2="50" stroke-width="9"/></svg>'''

def node(x, y, w, h, main, cnt, fill):
    return f'''<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{fill}" stroke="{LINE}"/>
<text x="{x+16}" y="{y+h/2+5}" font-family='{SANS}' font-size="15" font-weight="600" fill="{INK}">{main}<tspan font-family='{SERIF}' font-size="17" font-weight="700" fill="{A}" dx="8">{cnt}</tspan></text>'''

def leaf(x, y, txt, bold=""):
    b = f'<tspan font-family=\'{SERIF}\' font-weight="700" fill="{INK}">{bold}</tspan>' if bold else ""
    return f'<text x="{x}" y="{y}" font-family=\'{SANS}\' font-size="12.5" fill="{INK_2}">· {txt}{b}</text>'

W, H = 772, 430
svg = f'''<svg width="100%" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">
<rect x="6" y="173" width="150" height="58" rx="5" fill="{A}"/>
<text x="81" y="200" text-anchor="middle" font-family='{SANS}' font-size="16" font-weight="700" fill="#fff">62 张真实表格</text>
<text x="81" y="218" text-anchor="middle" font-family='{SANS}' font-size="10.5" fill="#cdd8ea">中英文 · 合并/嵌套/倾斜</text>
<line x1="156" y1="202" x2="192" y2="202" stroke="{LINE}" stroke-width="2"/>
<line x1="192" y1="58" x2="192" y2="348" stroke="{LINE}" stroke-width="2"/>
<line x1="192" y1="58" x2="216" y2="58" stroke="{LINE}" stroke-width="2"/>
<line x1="192" y1="202" x2="216" y2="202" stroke="{LINE}" stroke-width="2"/>
<line x1="192" y1="348" x2="216" y2="348" stroke="{LINE}" stroke-width="2"/>
{node(216, 36, 300, 44, "PubTabNet 论文表", "34", "#f7f4ee")}
{leaf(232, 100, "真实学术论文表格，筛含", "合并单元格")}
{leaf(232, 121, "许可 CDLA-Sharing-1.0")}
{node(216, 180, 300, 44, "自造控制组", "24", "#f7f4ee")}
{leaf(232, 246, "结构", "9")}<text x="270" y="246" font-family='{SANS}' font-size="12.5" fill="{INK_2}">· 合并单元格 / 多层嵌套</text>
{leaf(232, 268, "形态", "10")}<text x="282" y="268" font-family='{SANS}' font-size="12.5" fill="{INK_2}">· 无边框 / 跨页 / 倾斜 / 超宽</text>
{leaf(232, 290, "内容", "5")}<text x="270" y="290" font-family='{SANS}' font-size="12.5" fill="{INK_2}">· 密集文字数字</text>
{node(216, 326, 300, 44, "中文表单", "4", "#f7f4ee")}
{leaf(232, 392, "中文票据 / 复杂表单")}
</svg>'''

body = f'<div>{svg}</div>'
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
<div class="body"><h1>样本构成 · 62 张怎么来</h1><div class="content">{body}</div></div>
<footer><span class="src">3 类来源 · 含合并/嵌套/倾斜难例</span><span class="num">先实测，再理论</span></footer>
</div></body></html>"""

(OUT / "v5-samplemap.html").write_text(html, encoding="utf-8")
png = OUT / "v5-samplemap.png"
subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                "--force-device-scale-factor=2", "--window-size=900,640",
                f"--screenshot={png}", (OUT / "v5-samplemap.html").as_uri()],
               capture_output=True, timeout=90)
print("v5-samplemap", png.stat().st_size // 1024, "KB")
