"""重做 mf-ep16 方法图（v3 设计系统：先测 logo + 水印 + 统一版式）。"""
import subprocess
from pathlib import Path

BENCH = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
OUT = BENCH / "charts"
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"

LOGO = '''<svg width="20" height="20" viewBox="0 0 100 100" fill="none" stroke="#1a56db"
  stroke-width="9" stroke-linecap="round" style="flex:0 0 auto">
  <path d="M6 34 V18 Q6 6 18 6 H34"/><path d="M66 6 H82 Q94 6 94 18 V34"/>
  <path d="M94 66 V82 Q94 94 82 94 H66"/><path d="M34 94 H18 Q6 94 6 82 V66"/>
  <line x1="28" y1="50" x2="72" y2="50" stroke-width="8"/>
  <circle cx="50" cy="50" r="8" fill="#1a56db" stroke="none"/></svg>'''

NODES = [
    ("① 裁切表图", "论文难表 34<br>控制组 24", False),
    ("② 七引擎识别", "VLM ×4 / 专用 ×2<br>传统 ×1", False),
    ("③ 输出 HTML", "含 rowspan / colspan<br>结构 + 文本", True),
    ("④ TEDS 判分", "树编辑距离<br>失败计 0 不剔除", False),
]

flow = ""
for i, (t, d, hl) in enumerate(NODES):
    if i:
        flow += '<div class="arr">→</div>'
    cls = "node hl" if hl else "node"
    flow += f'<div class="{cls}"><div class="t">{t}</div><div class="d">{d}</div></div>'

KPIS = [("62 张", "样本（含合并单元格）"), ("TEDS", "主指标（结构+文本）"),
        ("真 HTML GT", "官方 html_restored 重建"), ("全本地", "可复跑 · 数据落盘")]

kpis = "".join(f'<div class="k"><div class="n">{n}</div><div class="l">{l}</div></div>' for n, l in KPIS)

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{height:100%}}
body{{width:900px;background:#fff;font-family:"PingFang SC","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased}}
.wrap{{padding:30px 40px 30px;display:flex;flex-direction:column;min-height:100%}}
header{{display:flex;align-items:center;gap:8px;padding-bottom:14px;border-bottom:1px solid #f0f2f6}}
header .name{{font-size:14px;font-weight:700;letter-spacing:.5px}}
header .series{{font-size:11px;color:#a3adba;margin-left:4px}}
header .meta{{margin-left:auto;font-size:10.5px;color:#c3cad6}}
h2{{font-size:25px;font-weight:700;margin-top:20px;letter-spacing:-.3px}}
.sub{{font-size:12.5px;color:#94a3b8;margin-top:6px}}
.flow{{display:flex;align-items:center;margin-top:24px}}
.node{{flex:1;border:1px solid #e6ebf2;border-radius:6px;padding:12px 10px;text-align:center;background:#fdfefe}}
.node .t{{font-size:13px;font-weight:600;color:#0f172a}}
.node .d{{font-size:10.5px;color:#94a3b8;margin-top:5px;line-height:1.55}}
.node.hl{{background:linear-gradient(135deg,#1a56db,#4f86e8);border-color:#1a56db}}
.node.hl .t{{color:#fff}}
.node.hl .d{{color:rgba(255,255,255,.88)}}
.arr{{font-size:15px;color:#c3cad6;margin:0 7px}}
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:22px;flex:1}}
.k{{border:1px solid #f0f2f6;border-radius:6px;padding:10px 12px;background:#fbfcfe}}
.k .n{{font-size:16px;font-weight:700;color:#1a56db;line-height:1.2}}
.k .l{{font-size:10.5px;color:#8a94a3;margin-top:3px}}
footer{{display:flex;align-items:center;margin-top:20px;padding-top:13px;border-top:1px solid #f0f2f6}}
footer .src{{font-size:11.5px;color:#8a94a3}}
footer .wm{{margin-left:auto;font-size:12px;color:#6b7280;font-weight:600;letter-spacing:.3px}}
</style></head><body><div class="wrap">
<header>{LOGO}<span class="name">先测</span><span class="series">OCR 实测 · mf-ep16 表格识别</span><span class="meta">2026-12</span></header>
<h2>怎么测的</h2>
<div class="sub">只测「给裁好的表图 → 还原结构与文字」，不测整页找表</div>
<div class="flow">{flow}</div>
<div class="kpis">{kpis}</div>
<footer><span class="src">62 张样本 · TEDS 判分 · 数据可复跑</span><span class="wm">公众号 · AI 积木师</span></footer>
</div></body></html>"""

p = OUT / "method.html"
p.write_text(html, encoding="utf-8")
out = OUT / "method.png"
subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                "--force-device-scale-factor=2", "--window-size=900,430",
                f"--screenshot={out}", p.as_uri()], capture_output=True, timeout=90)

from PIL import Image
im = Image.open(out)
g = im.convert("L"); W, H = g.size; px = g.load()
last = max((y for y in range(H-1, -1, -1) if min(px[x, y] for x in range(0, W, 7)) < 200), default=0)
print(f"✅ method.png {im.size[0]}×{im.size[1]} {out.stat().st_size//1024}KB 底部留白 {H-last}px(2x)")
