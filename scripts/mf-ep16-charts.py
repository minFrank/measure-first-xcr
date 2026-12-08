"""生成 B 版（图表主导）所需的三张图：分桶热力图 / 离散度区间图 / 失败率条形图。

输出：ocr-bench/mf-ep16/charts/{heatmap,spread,failrate}.png（900 宽，2x）
"""
import json
import subprocess
from pathlib import Path

BENCH = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
OUT = BENCH / "charts"
OUT.mkdir(exist_ok=True)
CHROME = r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"

data = json.loads((BENCH / "_chart_data.json").read_text(encoding="utf-8"))
stats = json.loads((BENCH / "_latest_stats.json").read_text(encoding="utf-8"))
fail = json.loads((BENCH / "_fail_rate.json").read_text(encoding="utf-8"))

BASE_CSS = """
*{margin:0;padding:0;box-sizing:border-box}
body{width:900px;background:#fff;font-family:"PingFang SC","Microsoft YaHei",sans-serif;position:relative}
h2{font-size:19px;color:#0f172a;font-weight:700}
.note{font-size:11.5px;color:#94a3b8;margin-top:3px}
.wm{position:absolute;right:14px;bottom:8px;font-size:10px;color:#b6bdc9}
"""


def shot(html: str, name: str, h: int) -> None:
    p = OUT / f"{name}.html"
    p.write_text(html, encoding="utf-8")
    out = OUT / f"{name}.png"
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", f"--window-size=900,{h}",
                    f"--screenshot={out}", p.as_uri()], capture_output=True, timeout=90)
    print(f"  {'OK' if out.exists() else 'ERR'} {name}.png ({out.stat().st_size//1024 if out.exists() else 0}KB)")


# ── 1) 分桶热力图 ────────────────────────────────────────────
def color(v: float) -> str:
    # 0.25 红 → 0.6 琥珀 → 0.95 绿
    if v is None:
        return "#f1f5f9"
    if v >= 0.9:
        return "#15803d"
    if v >= 0.8:
        return "#4d9f5f"
    if v >= 0.7:
        return "#a3b56b"
    if v >= 0.6:
        return "#d0a24a"
    if v >= 0.45:
        return "#c97a35"
    return "#b91c1c"


cols = ["论文", "结构", "形态", "内容", "中文"]
rows_html = ""
for r in data:
    cells = ""
    for c in cols:
        v = r["med"].get(c)
        bg = color(v)
        txt = f"{v:.3f}" if v is not None else "—"
        cells += f'<td style="background:{bg};color:#fff;text-align:center;font-weight:600">{txt}</td>'
    rows_html += f'<tr><td style="font-weight:600;color:#0f172a">{r["name"]}</td>{cells}</tr>'

heat = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BASE_CSS}
body{{padding:26px 30px}}
table{{width:100%;border-collapse:separate;border-spacing:3px;margin-top:14px;font-size:13px}}
th{{font-size:12px;color:#64748b;font-weight:600;padding:4px 2px}}
td{{padding:9px 6px;border-radius:5px}}
.legend{{display:flex;gap:6px;align-items:center;margin-top:12px;font-size:11px;color:#94a3b8}}
.sw{{width:26px;height:10px;border-radius:2px}}
</style></head><body>
<h2>七个引擎，五个场景：谁在哪一档</h2>
<div class="note">TEDS 中位 · 越高越好 · 每格是该场景下该引擎的中位分数</div>
<table>
<tr><th style="text-align:left">引擎</th>{"".join(f"<th>{c}</th>" for c in cols)}</tr>
{rows_html}
</table>
<div class="legend"><span>低</span>
<span class="sw" style="background:#b91c1c"></span><span class="sw" style="background:#c97a35"></span>
<span class="sw" style="background:#d0a24a"></span><span class="sw" style="background:#a3b56b"></span>
<span class="sw" style="background:#4d9f5f"></span><span class="sw" style="background:#15803d"></span>
<span>高</span><span style="margin-left:14px">· 中文表单 4 张全满分，无区分度</span></div>
<div class="wm">公众号 · AI 积木师</div>
</body></html>"""
shot(heat, "heatmap", 400)


# ── 2) 离散度区间图 ──────────────────────────────────────────
rows = ""
for r in data:
    o = r["overall"]
    lo, p25, med, p75, hi = o["min"], o["p25"], o["med"], o["p75"], o["max"]
    def pct(x): return (x - 0) / 1.0 * 100
    rows += f'''<div style="display:flex;align-items:center;margin-bottom:16px">
  <div style="width:130px;font-size:13px;font-weight:600;color:#0f172a">{r["name"]}</div>
  <div style="flex:1;position:relative;height:26px;background:#f1f5f9;border-radius:5px">
    <div style="position:absolute;left:{pct(lo):.1f}%;width:{pct(hi)-pct(lo):.1f}%;top:9px;height:8px;background:#dbeafe;border-radius:4px"></div>
    <div style="position:absolute;left:{pct(p25):.1f}%;width:{pct(p75)-pct(p25):.1f}%;top:5px;height:16px;background:#3b82f6;opacity:.55;border-radius:4px"></div>
    <div style="position:absolute;left:{pct(med):.1f}%;top:2px;width:3px;height:22px;background:#0f172a;border-radius:2px"></div>
  </div>
  <div style="width:74px;text-align:right;font-size:12px;color:#475569"><b>{med:.3f}</b><br><span style="font-size:10px;color:#94a3b8">P25 {p25:.2f}</span></div>
</div>'''

spread = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BASE_CSS}
body{{padding:26px 30px 34px}}
</style></head><body>
<h2>分数稳不稳，看这条区间</h2>
<div class="note">浅色 = 最低到最高 · 蓝色块 = 中间 50% 的样本 · 黑线 = 中位</div>
<div style="margin-top:22px">{rows}</div>
<div class="note" style="margin-top:6px">宽区间 = 同一引擎在不同表上表现差异大；PaddleOCR-VL / Hunyuan / DeepSeek 的中间 50% 都落在 0.79 以上，RapidTable 只有 0.57 起</div>
<div class="wm">公众号 · AI 积木师</div>
</body></html>"""
shot(spread, "spread", 470)


# ── 3) 失败率条形图 ──────────────────────────────────────────
mx = max(fail.values())
bars = ""
for name, v in sorted(fail.items(), key=lambda x: -x[1]):
    w = v / mx * 100
    hot = v >= 20
    bars += f'''<div style="display:flex;align-items:center;margin-bottom:13px">
  <div style="width:130px;font-size:13px;font-weight:600;color:#0f172a">{name}</div>
  <div style="flex:1;background:#f1f5f9;border-radius:5px;height:24px;position:relative">
    <div style="width:{w:.1f}%;height:100%;background:{"#dc2626" if hot else "#60a5fa"};border-radius:5px"></div>
  </div>
  <div style="width:56px;text-align:right;font-size:13px;font-weight:700;color:{"#dc2626" if hot else "#475569"}">{v:.1f}%</div>
</div>'''

failhtml = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BASE_CSS}
body{{padding:26px 30px 34px}}
</style></head><body>
<h2>最该看的一张图：它会崩多少张</h2>
<div class="note">TEDS 低于 0.3 的样本占比（基本等于「这张表没还原出来」）· 越低越好</div>
<div style="margin-top:22px">{bars}</div>
<div class="note" style="margin-top:8px">PaddleOCR-VL / Hunyuan / DeepSeek：62 张里只崩 1 张；StructEqTable 崩 12 张（22.6%），PaddleOCR 3.x 崩 21 张（33.9%）</div>
<div class="wm">公众号 · AI 积木师</div>
</body></html>"""
shot(failhtml, "failrate", 400)

print("\n全部图已生成 →", OUT)
