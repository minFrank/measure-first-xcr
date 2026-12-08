"""生成「同表三引擎输出」对比图（原图 / VL / Hunyuan / StructEqTable）。"""
import json
import subprocess
from pathlib import Path

BENCH = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
CELLS = BENCH / "cells"
SAMPLES = Path(r"D:/work/ocr-realtest/ocr-bench/samples")
OUT = BENCH / "charts"
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"

SID = "pubtabnet_PMC5793366_003_00"
ENGINES = [("paddleocr_vl", "PaddleOCR-VL", "#1a56db"),
           ("hunyuanocr", "HunyuanOCR", "#0f766e"),
           ("struct_eqtable", "StructEqTable", "#b91c1c")]

LOGO = '''<svg width="20" height="20" viewBox="0 0 100 100" fill="none" stroke="#1a56db"
  stroke-width="9" stroke-linecap="round" style="flex:0 0 auto">
  <path d="M6 34 V18 Q6 6 18 6 H34"/><path d="M66 6 H82 Q94 6 94 18 V34"/>
  <path d="M94 66 V82 Q94 94 82 94 H66"/><path d="M34 94 H18 Q6 94 6 82 V66"/>
  <line x1="28" y1="50" x2="72" y2="50" stroke-width="8"/>
  <circle cx="50" cy="50" r="8" fill="#1a56db" stroke="none"/></svg>'''

# 原图
img_uri = (SAMPLES / SID / "img.png").as_uri()

# 三引擎输出
cards = ""
for eng, label, color in ENGINES:
    f = CELLS / f"{eng}__{SID}.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    teds = d.get("teds")
    html = d.get("pred_html") or d.get("table_html") or ""
    # 只取前 6 行，避免太长
    bad = not (isinstance(teds, (float, int)) and teds >= 0.5)
    verdict = "还原正确" if (teds or 0) >= 0.9 else ("结构对、字有错" if (teds or 0) >= 0.5 else "输出格式错乱")
    cards += f'''<div class="col">
  <div class="ch">
    <span class="dot" style="background:{color}"></span>
    <span class="nm">{label}</span>
    <span class="sc" style="color:{color}">{teds:.3f}</span>
  </div>
  <div class="vd" style="color:{color}">{verdict}</div>
  <div class="out">{html}</div>
</div>'''

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{height:100%}}
body{{width:900px;background:#fff;font-family:"PingFang SC","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased}}
.wrap{{padding:30px 40px 30px;display:flex;flex-direction:column;min-height:100%}}
header{{display:flex;align-items:center;gap:8px;padding-bottom:14px;border-bottom:1px solid #f0f2f6}}
header .name{{font-size:14px;font-weight:700;letter-spacing:.5px}}
header .series{{font-size:11px;color:#a3adba;margin-left:4px}}
header .meta{{margin-left:auto;font-size:10.5px;color:#c3cad6}}
h2{{font-size:25px;font-weight:700;margin-top:22px;line-height:1.3;letter-spacing:-.3px}}
.sub{{font-size:12.5px;color:#94a3b8;margin-top:7px;line-height:1.6}}
.grid{{display:grid;grid-template-columns:0.9fr 1fr 1fr 1fr;gap:14px;margin-top:22px;flex:1}}
.box{{border:1px solid #eef1f5;border-radius:6px;overflow:hidden;display:flex;flex-direction:column;background:#fff}}
.box .hd{{padding:9px 11px;font-size:11.5px;font-weight:600;color:#475569;background:#fbfcfe;border-bottom:1px solid #f0f2f6}}
.box .bd{{padding:8px;flex:1;overflow:hidden;display:flex;align-items:flex-start;justify-content:center}}
.box img{{max-width:100%;max-height:100%;object-fit:contain}}
.col .ch{{display:flex;align-items:center;gap:6px;padding:9px 11px 4px}}
.col .dot{{width:7px;height:7px;border-radius:50%}}
.col .nm{{font-size:11.5px;font-weight:600;color:#0f172a}}
.col .sc{{margin-left:auto;font-size:12.5px;font-weight:700;font-variant-numeric:tabular-nums}}
.col .vd{{padding:0 11px 6px;font-size:10px;font-weight:600}}
.col .out{{flex:1;overflow:hidden;padding:6px 8px;font-size:7px;line-height:1.25;color:#334155;
  border-top:1px solid #f4f6f9;max-height:230px}}
.col .out table{{border-collapse:collapse;width:100%;table-layout:fixed}}
.col .out td{{border:1px solid #e2e8f0;padding:1px 2px;overflow:hidden;word-break:break-all;vertical-align:top}}
footer{{display:flex;align-items:center;margin-top:20px;padding-top:13px;border-top:1px solid #f0f2f6}}
footer .src{{font-size:11.5px;color:#8a94a3}}
footer .wm{{margin-left:auto;font-size:12px;color:#6b7280;font-weight:600;letter-spacing:.3px}}
</style></head><body><div class="wrap">
<header>{LOGO}<span class="name">先测</span><span class="series">OCR 实测 · mf-ep16 表格识别</span><span class="meta">2026-12</span></header>
<h2>同一张表，三种结果</h2>
<div class="sub">样本 PMC5793366 · 原图 486×438 · 左起：原图 / 三个引擎各自输出的表格（TEDS 越高越接近标准答案）</div>
<div class="grid">
  <div class="box"><div class="hd">原图</div><div class="bd"><img src="{img_uri}"></div></div>
  {cards}
</div>
<footer><span class="src">62 张样本 · TEDS 判分 · 数据可复跑</span><span class="wm">公众号 · AI 积木师</span></footer>
</div></body></html>"""

p = OUT / "compare.html"
p.write_text(html, encoding="utf-8")
out = OUT / "compare.png"
subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                "--force-device-scale-factor=2", "--window-size=900,600",
                f"--screenshot={out}", p.as_uri()], capture_output=True, timeout=90)

from PIL import Image
im = Image.open(out)
print(f"✅ compare.png {im.size[0]}×{im.size[1]} {out.stat().st_size//1024}KB")

# 底部留白检查
g = im.convert("L"); W, H = g.size; px = g.load()
last = max((y for y in range(H-1, -1, -1) if min(px[x, y] for x in range(0, W, 7)) < 200), default=0)
print(f"内容底 y={last} / 画布 {H} → 留白 {H-last}px(2x)")
