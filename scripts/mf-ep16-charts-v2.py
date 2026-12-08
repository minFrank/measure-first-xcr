"""mf-ep16 配图 v2：统一设计系统，修底部裁切，提升质感。

设计规范：
  画布 900 宽 · 页边距 44px · 底部留 56px（水印 + 呼吸）
  主色 #1a56db · 强调 #dc2626 · 灰阶 #0f172a/#475569/#94a3b8/#e8ecf2/#fafbfc
  标题 2 行：28px 主标 + 13px 副标（说明怎么读）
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

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
body{width:900px;background:#fff;font-family:"PingFang SC","Microsoft YaHei",sans-serif;
  -webkit-font-smoothing:antialiased}
.wrap{padding:40px 44px 58px;position:relative}
h2{font-size:27px;font-weight:700;color:#0f172a;letter-spacing:-.3px;line-height:1.3}
.sub{font-size:13px;color:#94a3b8;margin-top:7px;line-height:1.6}
.hr{height:1px;background:#e8ecf2;margin:22px 0 26px}
.wm{position:absolute;right:44px;bottom:20px;font-size:10.5px;color:#c3cad6;letter-spacing:.5px}
.wm::before{content:"";display:inline-block;width:14px;height:1px;background:#dfe3ea;vertical-align:middle;margin-right:7px}
"""


def shot(html: str, name: str, h: int) -> None:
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
    w = o["med"] / 1.0 * 100
    dim = o["n"] < 62
    fill = "linear-gradient(90deg,#c7d4e8,#a8bcd8)" if dim else "linear-gradient(90deg,#1a56db,#4f86e8)"
    rows += f'''<div style="display:flex;align-items:center;height:44px">
  <div style="width:26px;font-size:12px;color:#c3cad6;font-weight:600">{i if not dim else "—"}</div>
  <div style="width:142px;font-size:14px;font-weight:600;color:#0f172a">{r["name"]}</div>
  <div style="flex:1;position:relative;height:20px;background:#fafbfc;border-radius:3px">
    <div style="width:{w:.1f}%;height:100%;background:{fill};border-radius:3px"></div>
  </div>
  <div style="width:58px;text-align:right;font-size:16px;font-weight:700;color:#0f172a;
    font-variant-numeric:tabular-nums">{o["med"]:.3f}</div>
  <div style="width:46px;text-align:right;font-size:11px;color:#94a3b8;font-variant-numeric:tabular-nums">
    {("n="+str(o["n"])) if dim else ""}</div>
</div>'''

html1 = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}
.rowline{{border-bottom:1px solid #f4f6f9}}
.axis{{display:flex;margin-left:168px;margin-top:8px;font-size:10.5px;color:#c3cad6}}
</style></head><body><div class="wrap">
<h2>七个引擎，中位 TEDS</h2>
<div class="sub">越高越好 · 1.0 = 完全还原结构与文字 · 灰条 = 样本未补齐（不参与排名）</div>
<div class="hr"></div>
{rows}
<div class="axis"><span>0</span><span style="margin-left:auto">1.0</span></div>
<div class="wm">公众号 · AI 积木师</div>
</div></body></html>"""
shot(html1, "ranking", 460)


# ── 2) 热力图（修底部裁切：高度 520）────────────────────────
def shade(v: float) -> str:
    if v is None: return "#f4f6f9"
    # 单色蓝：0.25 → #1a56db 的浅色，1.0 → #0b3ea8
    t = max(0.0, min(1.0, (v - 0.25) / 0.75))
    r = int(232 - (232 - 11) * t)
    g = int(238 - (238 - 62) * t)
    b = int(245 - (245 - 168) * t)
    return f"rgb({r},{g},{b})"

cols = [("论文", "34 张大表"), ("结构", "9 类"), ("形态", "10 类"), ("内容", "5 类")]
head = "".join(f'<th><div style="font-size:12.5px;color:#475569;font-weight:600">{c}</div>'
               f'<div style="font-size:10px;color:#c3cad6;font-weight:400;margin-top:2px">{s}</div></th>'
               for c, s in cols)
body_rows = ""
for r in data:
    tds = ""
    for c, _ in cols:
        v = r["med"].get(c)
        bg = shade(v)
        txt = f"{v:.2f}" if v is not None else "—"
        color = "#fff" if (v or 0) >= 0.75 else "#1e293b"
        tds += (f'<td style="background:{bg};color:{color};text-align:center;font-weight:600;'
                f'font-size:14px;font-variant-numeric:tabular-nums;border:3px solid #fff;border-radius:2px">{txt}</td>')
    body_rows += f'<tr><td style="font-size:13.5px;font-weight:600;color:#0f172a;padding-right:14px;white-space:nowrap">{r["name"]}</td>{tds}</tr>'

html2 = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}
table{{width:100%;border-collapse:collapse;table-layout:fixed}}
th{{padding:0 0 10px;text-align:center;vertical-align:bottom}}
td{{height:38px}}
th:first-child,td:first-child{{width:150px;text-align:left}}
.legend{{display:flex;align-items:center;gap:5px;margin-top:18px;font-size:11px;color:#94a3b8}}
.sw{{width:30px;height:9px;border-radius:1px}}
</style></head><body><div class="wrap">
<h2>换一个场景，换一套排名</h2>
<div class="sub">每个场景下该引擎的 TEDS 中位 · 颜色越深越高 · 论文表 34 张，控制组按缺口分成 3 类</div>
<div class="hr"></div>
<table><thead><tr><th></th>{head}</tr></thead><tbody>{body_rows}</tbody></table>
<div class="legend"><span>低</span>
<span class="sw" style="background:rgb(232,238,245)"></span>
<span class="sw" style="background:rgb(180,196,222)"></span>
<span class="sw" style="background:rgb(128,154,199)"></span>
<span class="sw" style="background:rgb(76,112,176)"></span>
<span class="sw" style="background:rgb(11,62,168)"></span>
<span>高</span>
<span style="margin-left:16px">· GLM 在结构/内容两科第一，论文表只有 0.78</span></div>
<div class="wm">公众号 · AI 积木师</div>
</div></body></html>"""
shot(html2, "heatmap", 500)


# ── 3) 离散度 ─────────────────────────────────────────────
rows3 = ""
for r in data:
    o = r["overall"]
    lo, p25, med, p75, hi = o["min"], o["p25"], o["med"], o["p75"], o["max"]
    rows3 += f'''<div style="display:flex;align-items:center;height:46px">
  <div style="width:142px;font-size:13.5px;font-weight:600;color:#0f172a">{r["name"]}</div>
  <div style="flex:1;position:relative;height:24px;background:#fafbfc;border-radius:3px">
    <div style="position:absolute;left:{lo*100:.1f}%;width:{(hi-lo)*100:.1f}%;top:8px;height:8px;
      background:#e8ecf2;border-radius:4px"></div>
    <div style="position:absolute;left:{p25*100:.1f}%;width:{(p75-p25)*100:.1f}%;top:4px;height:16px;
      background:#a8bcd8;border-radius:3px"></div>
    <div style="position:absolute;left:{med*100:.1f}%;top:1px;width:2.5px;height:22px;
      background:#0f172a;border-radius:1px"></div>
  </div>
  <div style="width:62px;text-align:right;font-size:15px;font-weight:700;color:#0f172a;
    font-variant-numeric:tabular-nums">{med:.3f}</div>
</div>'''

html3 = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}
.axis{{display:flex;margin-left:142px;margin-top:10px;font-size:10.5px;color:#c3cad6}}
.lg{{display:flex;gap:20px;margin-top:20px;font-size:11px;color:#94a3b8}}
.lg i{{display:inline-block;vertical-align:middle;margin-right:5px}}
</style></head><body><div class="wrap">
<h2>分数稳不稳：看中间 50% 落在哪</h2>
<div class="sub">细线 = 最差到最好 · 浅蓝块 = 中间 50% 的样本 · 深线 = 中位</div>
<div class="hr"></div>
{rows3}
<div class="axis"><span>0</span><span style="margin-left:auto">1.0</span></div>
<div class="lg">
  <span><i style="width:18px;height:3px;background:#e8ecf2"></i>全距</span>
  <span><i style="width:18px;height:9px;background:#a8bcd8"></i>P25–P75</span>
  <span><i style="width:2.5px;height:12px;background:#0f172a"></i>中位</span>
</div>
<div class="wm">公众号 · AI 积木师</div>
</div></body></html>"""
shot(html3, "spread", 540)


# ── 4) 失败率 ─────────────────────────────────────────────
mx = max(fail.values())
bars = ""
for name, v in sorted(fail.items(), key=lambda x: -x[1]):
    w = v / mx * 100
    hot = v >= 20
    col = "#dc2626" if hot else "#a8bcd8"
    txt = "#dc2626" if hot else "#475569"
    bars += f'''<div style="display:flex;align-items:center;height:46px">
  <div style="width:142px;font-size:13.5px;font-weight:600;color:#0f172a">{name}</div>
  <div style="flex:1;background:#fafbfc;border-radius:3px;height:22px;position:relative">
    <div style="width:{w:.1f}%;height:100%;background:{col};border-radius:3px"></div>
  </div>
  <div style="width:60px;text-align:right;font-size:16px;font-weight:700;color:{txt};
    font-variant-numeric:tabular-nums">{v:.1f}%</div>
</div>'''

html4 = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}
</style></head><body><div class="wrap">
<h2>会崩多少张</h2>
<div class="sub">TEDS 低于 0.3 的样本占比 —— 基本等于「这张表没还原出来」· 越低越好</div>
<div class="hr"></div>
{bars}
<div class="sub" style="margin-top:18px">
PaddleOCR-VL / Hunyuan / DeepSeek 各 62 张里只崩 1 张；<b style="color:#dc2626">StructEqTable 崩 12 张，PaddleOCR 3.x 崩 21 张</b>
</div>
<div class="wm">公众号 · AI 积木师</div>
</div></body></html>"""
shot(html4, "failrate", 480)

print("\n全部重出 →", OUT)
