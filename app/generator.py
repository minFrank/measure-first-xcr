"""generator.py — 测试样本生成器（PRD v3.2 §17.3 管线① · PIL 场景模板）。

一套文档排版引擎 + 14 场景预设：标题/正文/表格/竖排/双栏 + 属性变体
（rotation/lowres/lowcontrast/seal）。GT = 渲染源文本逐字（合成天然精确）。
生成参数（scene/seed/字体/尺寸）全量入溯源 meta.gen_params。
只被 admin 写路径调用；不写任何文件（返回内存 bytes）。
"""
from __future__ import annotations

import hashlib
import io
import random

from PIL import Image, ImageDraw, ImageFont

F_SONG = "C:/Windows/Fonts/simsun.ttc"
F_HEI = "C:/Windows/Fonts/simhei.ttf"
F_KAI = "C:/Windows/Fonts/simkai.ttf"
F_YAHEI = "C:/Windows/Fonts/msyh.ttc"


class GenError(Exception):
    """场景/参数不合法。"""


# ---- 内容池（虚构演示文本 · 首行标注实测样例纪律）----
POOL = {
    "book": [
        ["第一章 绪论", "文字识别的目标，是把版面上的字符变成可编辑的文本。", "版面结构与字符识别同等重要，两者共同决定最终质量。"],
        ["第二章 方法", "识别流程分为检测与识别两个阶段，检测定位文字区域。", "识别阶段把区域内的图像转换成字符序列。"],
    ],
    "doc": [
        ["关于开展年度考核工作的通知", "各部门：现将本年度考核安排通知如下，请遵照执行。", "考核时间：十二月一日至十二月十五日。"],
        ["会议纪要", "时间：十一月二十日　地点：三楼会议室", "出席人员共十二人，形成决议三项。"],
    ],
    "contract": [
        ["技术服务合同", "甲方：宁远科技有限公司　乙方：启帆信息技术有限公司", "第一条　服务内容：文档数字化处理技术服务。", "第二条　服务期限：一年，自签署之日起算。"],
    ],
    "invoice": [
        ["【实测样例 非真实票据】", "增值税电子普通发票", "发票代码 044032200111　发票号码 25893417", "购买方：青禾商贸有限公司　金额 1280.00 元"],
    ],
    "form": [
        ["设备登记表", "设备名称　　　规格型号　　　数量　　　保管人", "扫描仪　　　　SK-200　　　　2　　　　周敏", "打印机　　　　PR-500　　　　1　　　　李伟"],
    ],
    "table": [
        ["家庭月度开支明细", "类别　项目　金额　占比　备注", "居住　房贷　6800.00　46.3%　每月15日扣款", "食品　菜场　1860.00　12.6%　现金为主"],
        ["期末成绩表", "姓名　语文　数学　英语　总分", "陈思远　92　108　96　296", "李雨桐　87　115　91　293"],
    ],
    "menu": [
        ["今日菜单", "红烧狮子头　　　38元", "清蒸鲈鱼　　　　68元", "蒜蓉时蔬　　　　18元", "番茄蛋汤　　　　12元"],
    ],
    "poster": [
        ["社区义诊", "内科外科中医科", "血压血糖免费测", "六十五岁以上优先"],
    ],
    "paper": [
        ["文档解析方法综述", "摘要：本文梳理了文档解析的主流方法与评测口径。", "1  引言", "文档解析关注版面理解与文字识别的协同。"],
    ],
    "resume": [
        ["个人简历", "姓名：陈晨　学历：本科　专业：计算机科学", "工作经历：二零二二年至今　软件开发工程师", "技能：Python　数据处理　文档数字化"],
    ],
    "mixed": [
        ["产品发布会", "主讲：研发团队　时间：周六上午九点", "新品支持多语种文字识别", "扫码了解详情（示意图形区域）"],
    ],
    "shot": [
        ["本地部署的文字识别服务方案对比", "方案一　直接调用开源引擎，改动最小。", "方案二　封装成常驻服务，支持并发队列。", "方案三　走云端接口，按次计费。"],
    ],
    "formula": [
        ["【实测样例】", "一元二次方程求根公式", "x = (-b ± √(b² - 4ac)) / (2a)", "判别式 Δ = b² - 4ac"],
    ],
    "hand": [
        ["【实测样例】", "读书笔记", "今天读完了第三章，理解了识别流程。", "明天继续做练习题。"],
    ],
}

# 场景预设：布局差异（字体组/标题字号/正文字号/表格线/竖排/双栏/边距）
PRESETS = {
    "book":     dict(font=F_SONG, title_sz=30, body_sz=22, table=False, vertical=False, cols=1, margin=70),
    "doc":      dict(font=F_HEI, title_sz=28, body_sz=21, table=False, vertical=False, cols=1, margin=80),
    "contract": dict(font=F_SONG, title_sz=30, body_sz=21, table=False, vertical=False, cols=1, margin=85),
    "invoice":  dict(font=F_SONG, title_sz=26, body_sz=20, table=True, vertical=False, cols=1, margin=60),
    "form":     dict(font=F_SONG, title_sz=26, body_sz=20, table=True, vertical=False, cols=1, margin=60),
    "table":    dict(font=F_SONG, title_sz=26, body_sz=20, table=True, vertical=False, cols=1, margin=60),
    "menu":     dict(font=F_KAI, title_sz=32, body_sz=23, table=False, vertical=False, cols=1, margin=75),
    "poster":   dict(font=F_HEI, title_sz=44, body_sz=26, table=False, vertical=False, cols=1, margin=70),
    "paper":    dict(font=F_SONG, title_sz=26, body_sz=18, table=False, vertical=False, cols=2, margin=60),
    "resume":   dict(font=F_YAHEI, title_sz=28, body_sz=20, table=False, vertical=False, cols=1, margin=75),
    "mixed":    dict(font=F_YAHEI, title_sz=30, body_sz=21, table=False, vertical=False, cols=1, margin=65),
    "shot":     dict(font=F_YAHEI, title_sz=24, body_sz=18, table=False, vertical=False, cols=1, margin=45),
    "formula":  dict(font=F_SONG, title_sz=28, body_sz=24, table=False, vertical=False, cols=1, margin=75),
    "hand":     dict(font=F_KAI, title_sz=30, body_sz=23, table=False, vertical=False, cols=1, margin=75),
}
ATTRS_SUPPORTED = ("rotation", "lowres", "lowcontrast", "seal", "vertical")


def _vary(lines: list[str], rnd: random.Random) -> list[str]:
    """seed 驱动的内容变体：数字/编号随机化（GT 与图同源，天然一致）。
    否则同场景同内容池渲染出同图（哈希去重会拦）。"""
    import re as _re
    out = []
    for ln in lines:
        def repl(m):
            return str(rnd.randint(1, 9999))
        varied = _re.sub(r"\d+", repl, ln)
        if varied == ln:  # 无数字的行：追加变化的样例编号角标
            varied = f"{ln}（样例 {rnd.randint(100, 999)}）"
        out.append(varied)
    return out


def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def render(scene: str, params: dict | None = None) -> tuple[bytes, bytes]:
    """按场景渲染一页样本图 + GT。返回 (png_bytes, gt_bytes)。"""
    if scene not in PRESETS:
        raise GenError(f"场景不在字典内（PRD 17.2）：{scene!r}；可用 {sorted(PRESETS)}")
    p = dict(params or {})
    for a in (p.get("attrs") or []):
        if a not in ATTRS_SUPPORTED:
            raise GenError(f"属性不支持：{a!r}；可用 {ATTRS_SUPPORTED}")
    seed = int(p.get("seed", 0))
    rnd = random.Random(f"{scene}:{seed}")
    pre = PRESETS[scene]
    w, h = int(p.get("w", 1000)), int(p.get("h", int(p.get("w", 1000)) * 1.414))  # A4 比例
    dpi = int(p.get("dpi", 150))

    lines_pool = POOL[scene]
    lines = list(rnd.choice(lines_pool))
    lines = _vary(lines, rnd)  # seed 驱动内容变体（同场景不同 seed 出不同图）
    gt_text = "\n".join(lines)

    img = Image.new("RGB", (w, h), "white")
    dr = ImageDraw.Draw(img)
    m = pre["margin"]
    y = m
    # 标题（第一行）
    ft = _font(pre["font"], pre["title_sz"])
    dr.text((m + (w - 2 * m) // 2 - int(dr.textlength(lines[0], ft)) // 2, y), lines[0], fill="black", font=ft)
    y += pre["title_sz"] * 2
    fb = _font(F_SONG if pre["font"] == F_SONG else pre["font"], pre["body_sz"])
    body = lines[1:]
    if pre["cols"] == 2:
        col_w = (w - 2 * m - 30) // 2
        half = max(1, (len(body) + 1) // 2)
        for ci, chunk in enumerate((body[:half], body[half:])):
            cx = m + ci * (col_w + 30)
            cy = y
            for ln in chunk:
                for seg in _wrap(ln, fb, col_w, dr):
                    dr.text((cx, cy), seg, fill="black", font=fb)
                    cy += int(pre["body_sz"] * 1.7)
        y += 0
    else:
        for ln in body:
            if pre["table"]:
                y = _draw_table_row(dr, ln, m, y, w, pre["body_sz"], fb)
            else:
                for seg in _wrap(ln, fb, w - 2 * m, dr):
                    dr.text((m, y), seg, fill="black", font=fb)
                    y += int(pre["body_sz"] * 1.75)
    # 属性变体
    attrs = list(p.get("attrs") or [])
    if "seal" in attrs:
        _draw_seal(dr, w - m - 110, h - m - 130)
    if "vertical" in attrs:
        img = _to_vertical(lines, pre, w, h)
        dr = ImageDraw.Draw(img)
    if "rotation" in attrs:
        img = img.rotate(rnd.uniform(-6, -2), expand=True, fillcolor="white")
    if "lowres" in attrs:
        small = img.resize((img.width // 3, img.height // 3))
        img = small.resize(img.size)
    if "lowcontrast" in attrs:
        img = img.point(lambda v: 128 + v // 2)

    buf = io.BytesIO()
    img.save(buf, format="PNG", dpi=(dpi, dpi))
    return buf.getvalue(), gt_text.encode("utf-8")


def _wrap(text: str, font, max_w, dr) -> list[str]:
    out, cur = [], ""
    for ch in text:
        if dr.textlength(cur + ch, font) <= max_w:
            cur += ch
        else:
            out.append(cur)
            cur = ch
    out.append(cur)
    return out or [""]


def _draw_table_row(dr, text: str, x: int, y: int, w: int, size: int, font) -> int:
    row_h = int(size * 1.9)
    dr.rectangle([x, y, w - x, y + row_h], outline="gray")
    cells = [c for c in text.split("　") if c] if "　" in text else text.split()
    if not cells:
        cells = [text]
    cw = (w - 2 * x) // max(1, len(cells))
    for i, c in enumerate(cells):
        dr.text((x + i * cw + 8, y + row_h // 2 - size // 2), c, fill="black", font=font)
        if i:
            dr.line([x + i * cw, y, x + i * cw, y + row_h], fill="gray")
    return y + row_h


def _draw_seal(dr, cx: int, cy: int, r: int = 85):
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(190, 30, 30), width=5)
    dr.text((cx - 26, cy - 12), "专用章", fill=(190, 30, 30),
            font=_font(F_HEI, 22))


def _to_vertical(lines, pre, w, h):
    img = Image.new("RGB", (w, h), "white")
    dr = ImageDraw.Draw(img)
    ft = _font(pre["font"], pre["title_sz"])
    fb = _font(pre["font"], pre["body_sz"])
    x = w - pre["margin"] - pre["title_sz"]
    dr.text((x, pre["margin"]), lines[0], fill="black", font=ft)
    x -= pre["title_sz"] * 2
    for ln in lines[1:]:
        y = pre["margin"] + pre["title_sz"] * 2
        for ch in ln:
            dr.text((x, y), ch, fill="black", font=fb)
            y += int(pre["body_sz"] * 1.25)
        x -= int(pre["body_sz"] * 1.8)
    return img


def next_seq(scene: str) -> int:
    """库里 gen_<scene>_NN 下一个空序号（幂等命名 · P1-08 撞名/删后重号安全）。"""
    import os as _os
    from pathlib import Path
    base = Path(_os.environ.get("OCR_REPO_ROOT", Path(__file__).resolve().parent.parent)) / "ocr-bench" / "samples"
    used = set()
    if base.is_dir():
        for d in base.iterdir():
            if d.name.startswith(f"gen_{scene}_"):
                try:
                    used.add(int(d.name.rsplit("_", 1)[1]))
                except ValueError:
                    continue
    n = 1
    while n in used:
        n += 1
    return n
