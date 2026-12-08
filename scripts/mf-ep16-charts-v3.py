"""mf-ep16 配图 v3：补齐品牌规范（先测 logo + 公众号水印）+ 提升质感。

品牌规范（插图）：
  顶部左：先测 SVG 扫描框 logo + 「先测」+ 系列标（OCR 实测 · mf-ep16）
  底部左：数据注脚（样本数 / 判据 / 可复跑）
  底部右：公众号 · AI 积木师（渠道水印）
"""
import json
import subprocess
from pathlib import Path

BENCH = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
OUT = BENCH / "charts"
OUT.mkdir(exist_ok=True)
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"

data = json.loads((BENCH / "_chart_data.json").read_text(encoding="utf-8"))
fail = json.loads((BENCH / "_fail_rate.json").read_text(encoding="utf-8"))

BLUE = "#1a56db"

# 先测 SVG logo（与封面同源：四角扫描框 + 扫描线 + 圆点）
LOGO = f'''<svg width="20" height="20" viewBox="0 0 100 100" fill="none"
  stroke="{BLUE}" stroke-width="9" stroke-linecap="round" style="flex:0 0 auto">
  <path d="M6 34 V18 Q6 6 18 6 H34"/><path d="M66 6 H82 Q94 6 94 18 V34"/>
  <path d="M94 66 V82 Q94 94 82 94 H66"/><path d="M34 94 H18 Q6 94 6 82 V66"/>
  <line x1="28" y1="50" x2="72" y2="50" stroke-width="8"/>
  <circle cx="50" cy="50" r="8" fill="{BLUE}" stroke="none"/></svg>'''

CSS = f"""
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{height:100%}}
body{{width:900px;background:#fff;font-family:"PingFang SC","Microsoft YaHei",sans-serif;
  -webkit-font-smoothing:antialiased;color:#0f172a}}
.wrap{{padding:30px 44px 34px;position:relative;display:flex;flex-direction:column;min-height:100%}}
header{{display:flex;align-items:center;gap:8px;padding-bottom:14px;border-bottom:1px solid #f0f2f6}}
header .name{{font-size:14px;font-weight:700;letter-spacing:.5px}}
header .series{{font-size:11px;color:#a3adba;margin-left:4px;letter-spacing:.3px}}
header .meta{{margin-left:auto;font-size:10.5px;color:#c3cad6;letter-spacing:.3px}}
h2{{font-size:26px;font-weight:700;letter-spacing:-.3px;line-height:1.32;margin-top:24px}}
.sub{{font-size:12.5px;color:#94a3b8;margin-top:7px;line-height:1.65}}
.content{{flex:1;margin-top:26px}}
footer{{display:flex;align-items:center;margin-top:26px;padding-top:14px;border-top:1px solid #f0f2f6}}
footer .src{{font-size:11.5px;color:#8a94a3;letter-spacing:.2px}}
footer .wm{{margin-left:auto;font-size:12px;color:#6b7280;letter-spacing:.3px;font-weight:600}}
"""


def page(h2: str, sub: str, content: str, h: int, name: str, note: str = "62 张样本 · TEDS 判分 · 数据可复跑") -> None:
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<div class="wrap">
  <header>
    {LOGO}
    <span class="name">先测</span>
    <span class="series">OCR 实测 · mf-ep16 表格识别</span>
    <span class="meta">2026-12</span>
  </header>
  <h2>{h2}</h2>
  <div class="sub">{sub}</div>
  <div class="content">{content}</div>
  <footer><span class="src">{note}</span><span class="wm">公众号 · AI 积木师</span></footer>
</div></body></html>"""
    p = OUT / f"{name}.html"
    p.write_text(html, encoding="utf-8")
    out = OUT / f"{name}.png"
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", f"--window-size=900,{h}",
                    f"--screenshot={out}", p.as_uri()], capture_output=True, timeout=90)
    from PIL import Image
    im = Image.open(out)
    print(f"  {name:10} {im.size[0]}×{im.size[1]}  {out.stat().st_size // 1024}KB")


# ── 1) 总榜 ────────────────────────────────────────────────
ordered = sorted(data, key=lambda r: -r["overall"]["med"])
rows = ""
for i, r in enumerate(ordered, 1):
    o = r["overall"]
    dim = o["n"] < 62
    fill = "linear-gradient(90deg,#cdd7e6,#b9c6da)" if dim else f"linear-gradient(90deg,{BLUE},#5a8ce8)"
    rows += f'''<div style="display:flex;align-items:center;height:42px">
  <div style="width:24px;font-size:11.5px;color:#c9d0da;font-weight:600">{i if not dim else "—"}</div>
  <div style="width:140px;font-size:13.5px;font-weight:600">{r["name"]}</div>
  <div style="flex:1;position:relative;height:18px;background:#f7f9fc;border-radius:2px">
    <div style="width:{o["med"]*100:.1f}%;height:100%;background:{fill};border-radius:2px"></div>
  </div>
  <div style="width:56px;text-align:right;font-size:15.5px;font-weight:700;
    font-variant-numeric:tabular-nums">{o["med"]:.3f}</div>
  <div style="width:44px;text-align:right;font-size:10.5px;color:#b6bdc9;
    font-variant-numeric:tabular-nums">{("n="+str(o["n"])) if dim else ""}</div>
</div>'''
content1 = rows + '''<div style="display:flex;margin-left:164px;margin-top:6px;font-size:10px;color:#c9d0da">
  <span>0</span><span style="margin-left:auto">1.0</span></div>'''
page("七个引擎，中位 TEDS", "越高越好 · 1.0 = 完全还原结构与文字 · 灰条 = 样本未补齐（不参与排名）",
     content1, 565, "ranking")


# ── 2) 热力图 ─────────────────────────────────────────────
def shade(v):
    if v is None: return "#f7f9fc"
    t = max(0.0, min(1.0, (v - 0.25) / 0.75))
    return f"rgb({int(238-(238-11)*t)},{int(242-(242-62)*t)},{int(248-(248-168)*t)})"

cols = [("论文", "34 张大表"), ("结构", "9 类"), ("形态", "10 类"), ("内容", "5 类")]
head = "".join(f'<th><div style="font-size:12px;color:#475569;font-weight:600">{c}</div>'
               f'<div style="font-size:9.5px;color:#c3cad6;font-weight:400;margin-top:3px">{s}</div></th>'
               for c, s in cols)
trs = ""
for r in data:
    tds = ""
    for c, _ in cols:
        v = r["med"].get(c)
        color = "#fff" if (v or 0) >= 0.75 else "#1e293b"
        tds += (f'<td style="background:{shade(v)};color:{color};text-align:center;font-weight:600;'
                f'font-size:13.5px;font-variant-numeric:tabular-nums;border:2.5px solid #fff;'
                f'border-radius:2px">{f"{v:.2f}" if v is not None else "—"}</td>')
    trs += f'<tr><td style="font-size:13px;font-weight:600;padding-right:14px;white-space:nowrap">{r["name"]}</td>{tds}</tr>'
content2 = f'''<table style="width:100%;border-collapse:collapse;table-layout:fixed">
<thead><tr><th></th>{head}</tr></thead><tbody>{trs}</tbody></table>
<div style="display:flex;align-items:center;gap:4px;margin-top:16px;font-size:10.5px;color:#94a3b8">
  <span>低</span>
  <span style="width:26px;height:8px;background:rgb(238,242,248);border-radius:1px"></span>
  <span style="width:26px;height:8px;background:rgb(182,197,222);border-radius:1px"></span>
  <span style="width:26px;height:8px;background:rgb(126,152,197);border-radius:1px"></span>
  <span style="width:26px;height:8px;background:rgb(70,107,173);border-radius:1px"></span>
  <span style="width:26px;height:8px;background:rgb(11,62,168);border-radius:1px"></span>
  <span>高</span>
  <span style="margin-left:14px">GLM 在结构/内容两科第一，论文表只有 0.78</span>
</div>'''
page("换一个场景，换一套排名", "每个场景下该引擎的 TEDS 中位 · 颜色越深越高",
     content2, 570, "heatmap")


# ── 3) 离散度 ─────────────────────────────────────────────
rows3 = ""
for r in data:
    o = r["overall"]
    rows3 += f'''<div style="display:flex;align-items:center;height:44px">
  <div style="width:140px;font-size:13px;font-weight:600">{r["name"]}</div>
  <div style="flex:1;position:relative;height:22px;background:#f7f9fc;border-radius:2px">
    <div style="position:absolute;left:{o["min"]*100:.1f}%;width:{(o["max"]-o["min"])*100:.1f}%;
      top:7px;height:8px;background:#e8ecf2;border-radius:4px"></div>
    <div style="position:absolute;left:{o["p25"]*100:.1f}%;width:{(o["p75"]-o["p25"])*100:.1f}%;
      top:3px;height:16px;background:#b9c6da;border-radius:2px"></div>
    <div style="position:absolute;left:{o["med"]*100:.1f}%;top:0;width:2.5px;height:22px;
      background:#0f172a;border-radius:1px"></div>
  </div>
  <div style="width:56px;text-align:right;font-size:15px;font-weight:700;
    font-variant-numeric:tabular-nums">{o["med"]:.3f}</div>
</div>'''
content3 = rows3 + '''<div style="display:flex;margin-left:140px;margin-top:6px;font-size:10px;color:#c9d0da">
  <span>0</span><span style="margin-left:auto">1.0</span></div>
<div style="display:flex;gap:18px;margin-top:16px;font-size:10.5px;color:#94a3b8">
  <span><i style="display:inline-block;width:16px;height:3px;background:#e8ecf2;vertical-align:middle;margin-right:5px"></i>全距</span>
  <span><i style="display:inline-block;width:16px;height:8px;background:#b9c6da;vertical-align:middle;margin-right:5px"></i>P25–P75</span>
  <span><i style="display:inline-block;width:2.5px;height:11px;background:#0f172a;vertical-align:middle;margin-right:5px"></i>中位</span>
</div>'''
page("分数稳不稳：看中间 50% 落在哪", "细线 = 最差到最好 · 浅块 = 中间 50% 的样本 · 深线 = 中位",
     content3, 615, "spread")


# ── 4) 失败率 ─────────────────────────────────────────────
mx = max(fail.values())
bars = ""
for name, v in sorted(fail.items(), key=lambda x: -x[1]):
    hot = v >= 20
    col = "#dc2626" if hot else "#b9c6da"
    txt = "#dc2626" if hot else "#475569"
    bars += f'''<div style="display:flex;align-items:center;height:44px">
  <div style="width:140px;font-size:13px;font-weight:600">{name}</div>
  <div style="flex:1;background:#f7f9fc;border-radius:2px;height:20px;position:relative">
    <div style="width:{v/mx*100:.1f}%;height:100%;background:{col};border-radius:2px"></div>
  </div>
  <div style="width:58px;text-align:right;font-size:15.5px;font-weight:700;color:{txt};
    font-variant-numeric:tabular-nums">{v:.1f}%</div>
</div>'''
content4 = bars + '''<div style="font-size:11.5px;color:#64748b;margin-top:16px;line-height:1.7">
PaddleOCR-VL / Hunyuan / DeepSeek 各 62 张里只崩 1 张；
<b style="color:#dc2626">StructEqTable 崩 12 张，PaddleOCR 3.x 崩 21 张</b>
</div>'''
page("会崩多少张", "TEDS 低于 0.3 的样本占比 —— 基本等于「这张表没还原出来」· 越低越好",
     content4, 600, "failrate")

print("\n全部重出 →", OUT)
