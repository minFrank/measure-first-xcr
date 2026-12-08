"""重出样本示意图（lo-hi 依赖最新 cells）。"""
import json
import subprocess
from pathlib import Path

BENCH = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
CELLS = BENCH / "cells"
SAMPLES = Path(r"D:/work/ocr-realtest/ocr-bench/samples")
OUT = BENCH / "charts"
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"
ENG = ["paddleocr_vl","hunyuanocr","deepseek_ocr","glmocr","rapid_table","struct_eqtable","paddleocr"]

pick = [
    ("ctrl_simple_2x3", "2×3 极简表", "入门"),
    ("ctrl_span_both", "行列双向合并", "结构难"),
    ("ctrl_nested_3level", "三层嵌套表头", "结构难"),
    ("ctrl_skewed_photo", "倾斜拍照", "形态难"),
]

items = []
for sid, label, tag in pick:
    vals = []
    for e in ENG:
        f = CELLS / f"{e}__{sid}.json"
        if f.exists():
            t = json.loads(f.read_text(encoding="utf-8")).get("teds")
            if isinstance(t, (int, float)): vals.append(t)
    items.append({"label": label, "tag": tag,
                  "lo": min(vals) if vals else 0, "hi": max(vals) if vals else 0,
                  "img": (SAMPLES / sid / "img.png").as_uri(),
                  "n": len(vals)})

for it in items:
    print(f'  {it["label"]:14} 七引擎 {it["lo"]:.2f}–{it["hi"]:.2f}（{it["n"]} 个引擎有分）')

cards = ""
for it in items:
    cards += f'''<div style="border:1px solid #eef1f5;border-radius:6px;overflow:hidden;background:#fff">
  <div style="height:150px;display:flex;align-items:center;justify-content:center;background:#fbfcfe;padding:8px">
    <img src="{it['img']}" style="max-width:100%;max-height:134px;object-fit:contain">
  </div>
  <div style="padding:10px 12px;border-top:1px solid #f0f2f6">
    <div style="font-size:12.5px;font-weight:600;color:#0f172a">{it['label']}</div>
    <div style="display:flex;justify-content:space-between;margin-top:4px">
      <span style="font-size:10.5px;color:#94a3b8">{it['tag']}</span>
      <span style="font-size:10.5px;color:#1a56db;font-weight:600;font-variant-numeric:tabular-nums">
        七引擎 {it['lo']:.2f}–{it['hi']:.2f}</span>
    </div>
  </div>
</div>'''

LOGO = '''<svg width="20" height="20" viewBox="0 0 100 100" fill="none" stroke="#1a56db"
  stroke-width="9" stroke-linecap="round" style="flex:0 0 auto">
  <path d="M6 34 V18 Q6 6 18 6 H34"/><path d="M66 6 H82 Q94 6 94 18 V34"/>
  <path d="M94 66 V82 Q94 94 82 94 H66"/><path d="M34 94 H18 Q6 94 6 82 V66"/>
  <line x1="28" y1="50" x2="72" y2="50" stroke-width="8"/>
  <circle cx="50" cy="50" r="8" fill="#1a56db" stroke="none"/></svg>'''

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{height:100%}}
body{{width:900px;background:#fff;font-family:"PingFang SC","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased}}
.wrap{{padding:30px 44px 34px;display:flex;flex-direction:column;min-height:100%}}
header{{display:flex;align-items:center;gap:8px;padding-bottom:14px;border-bottom:1px solid #f0f2f6}}
header .name{{font-size:14px;font-weight:700;letter-spacing:.5px}}
header .series{{font-size:11px;color:#a3adba;margin-left:4px}}
header .meta{{margin-left:auto;font-size:10.5px;color:#c3cad6}}
h2{{font-size:26px;font-weight:700;letter-spacing:-.3px;margin-top:24px;line-height:1.32}}
.sub{{font-size:12.5px;color:#94a3b8;margin-top:7px;line-height:1.65}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:24px;flex:1}}
footer{{display:flex;align-items:center;margin-top:20px;padding-top:14px;border-top:1px solid #f0f2f6}}
footer .src{{font-size:11.5px;color:#8a94a3}}
footer .wm{{margin-left:auto;font-size:12px;color:#6b7280;font-weight:600;letter-spacing:.3px}}
</style></head><body><div class="wrap">
<header>{LOGO}<span class="name">先测</span><span class="series">OCR 实测 · mf-ep16 表格识别</span><span class="meta">2026-12</span></header>
<h2>62 张表长什么样</h2>
<div class="sub">按难度挑 4 张代表 · 右侧是「七个引擎在这张表上的 TEDS 最高与最低」——跨度越大，越能分出高下</div>
<div class="grid">{cards}</div>
<footer><span class="src">62 张样本 · TEDS 判分 · 数据可复跑</span><span class="wm">公众号 · AI 积木师</span></footer>
</div></body></html>"""

p = OUT / "samples.html"
p.write_text(html, encoding="utf-8")
out = OUT / "samples.png"
subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                "--force-device-scale-factor=2", "--window-size=900,660",
                f"--screenshot={out}", p.as_uri()], capture_output=True, timeout=90)
from PIL import Image
im = Image.open(out)
print(f"\nsamples.png {im.size[0]}×{im.size[1]} {out.stat().st_size//1024}KB")
