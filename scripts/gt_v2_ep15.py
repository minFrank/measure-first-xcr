#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""gt_v2_ep15.py — 构建 ep15 参考副本 GT 第二版（omnidocbench_cn 专改，另两源原样复制）。

背景：gt.json（v1，fetch_ep15_refsamples.py 生成）= layout_dets 全部 text 按列表序拼接，
     不含表格内容（表格只有 html 标注）、顺序非阅读序、页眉页脚混排在尾部——
     引擎全页转写时 CER 被插入项与错序抬高（冒烟实测 CER>0.8 有口径因素）。

GT v2（本脚本产出，两个变体，供判分口径拍板）：
  gt_v2_full.json —— 全页转写口径：
      1) order!=None 的正文块按标注 order 重排：text 块取 text；
         表格块（html）转纯文本——单元格去标签后 ' | ' 分隔、行 '\n' 分隔；
      2) order=None 的页眉/页脚/页码类块按 poly 坐标 y 带(40px)+x 排序，
         位于页首半区的置顶、页尾半区的置底（与引擎全页转写输出形态对齐）；
      3) 无文本块（figure/text_mask/table_mask/need_mask/abandon 等）不参与。
  gt_v2_body.json —— 正文口径：仅 order!=None 正文块（表格转文本后并入），
      与 HunyuanOCR 官方 prompt「页眉、页脚部分忽略」对齐。

mdPbench / xfund_zh：GT 本身即全页转写文本（无表格缺口），v2 原样复制 v1。
用法：python scripts/gt_v2_ep15.py
"""
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "data", "reference_samples")
BAND = 40  # y 带宽（px）——与 fetch_ep15_xfund.py 读取序口径一致


def html_table_to_text(html: str) -> str:
    """表格 html → 纯文本：行 '\n' 分隔、单元格 ' | ' 分隔，单元格内标签去除、空白折叠。"""
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", html, flags=re.S | re.I)
    out_rows = []
    for r in rows:
        cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, flags=re.S | re.I)
        vals = []
        for c in cells:
            c = re.sub(r"<br\s*/?>", " ", c, flags=re.I)
            c = re.sub(r"<[^>]+>", "", c)
            vals.append(re.sub(r"\s+", " ", c).strip())
        if vals:
            out_rows.append(" | ".join(vals))
    return "\n".join(out_rows)


def det_text(d: dict) -> str:
    """块 → 文本：text 优先，表格 html 转文本，其余（图/遮罩/弃用）空。"""
    t = str(d.get("text") or "").strip()
    if t:
        return t
    h = str(d.get("html") or "").strip()
    if h:
        return html_table_to_text(h)
    return ""


def poly_yx(d: dict):
    """poly 两种形态都收：[[x,y],...] 或扁平 [x1,y1,...,x4,y4]（OmniDocBench 实测为扁平）。"""
    poly = d.get("poly") or []
    if not poly:
        return None
    if isinstance(poly[0], (list, tuple)):
        pts = [(p[0], p[1]) for p in poly if isinstance(p, (list, tuple)) and len(p) >= 2]
    else:
        nums = [float(v) for v in poly if isinstance(v, (int, float))]
        pts = [(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
    if not pts:
        return None
    return sum(p[1] for p in pts) / len(pts), sum(p[0] for p in pts) / len(pts)


def build_page(dets: list, page_h: float, mode: str) -> str:
    body, plain = [], []
    for d in dets:
        if not isinstance(d, dict):
            continue
        t = det_text(d)
        if not t:
            continue
        if d.get("order") is not None:
            body.append((d["order"], t))
        else:
            yx = poly_yx(d)
            plain.append((yx if yx else (0.0, 0.0), t))
    body.sort(key=lambda x: x[0])
    parts = [t for _, t in body]
    if mode == "full":
        plain.sort(key=lambda x: ((int(x[0][0]) // BAND), x[0][1]))
        top = [t for (y, _), t in plain if y < page_h / 2]
        bottom = [t for (y, _), t in plain if y >= page_h / 2]
        parts = top + parts + bottom
    return "\n".join(parts)


def main() -> int:
    src = os.path.join(REF, "omnidocbench_cn")
    gt1 = json.load(open(os.path.join(src, "gt.json"), encoding="utf-8"))
    ann = json.load(open(os.path.join(src, "OmniDocBench.json"), encoding="utf-8"))
    by_name = {os.path.basename(str(e.get("page_info", {}).get("image_path", ""))): e for e in ann}

    v2_full, v2_body = {}, {}
    for name in sorted(gt1):
        e = by_name.get(name)
        if not e:
            print(f"WARN: 标注里没找到 {name}")
            continue
        pi = e.get("page_info", {})
        dets = e.get("layout_dets", [])
        v2_full[name] = build_page(dets, float(pi.get("height") or 0), "full")
        v2_body[name] = build_page(dets, float(pi.get("height") or 0), "body")

    json.dump(v2_full, open(os.path.join(src, "gt_v2_full.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump(v2_body, open(os.path.join(src, "gt_v2_body.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    import statistics
    dl = [len(v2_full[k]) - len(gt1[k]) for k in v2_full]
    print(f"omnidocbench_cn: {len(v2_full)} 页 | v1 均长 {statistics.mean(len(gt1[k]) for k in gt1):.0f} 字"
          f" | v2_full 均长 {statistics.mean(len(v2_full[k]) for k in v2_full):.0f} 字"
          f" | v2_body 均长 {statistics.mean(len(v2_body[k]) for k in v2_body):.0f} 字"
          f" | v2_full-v1 长度差均值 {statistics.mean(dl):+.0f} 字")

    for other in ("mdpbench", "xfund_zh"):
        o = os.path.join(REF, other)
        for v in ("gt_v2_full.json", "gt_v2_body.json"):
            shutil.copyfile(os.path.join(o, "gt.json"), os.path.join(o, v))
        n = len(json.load(open(os.path.join(o, "gt.json"), encoding="utf-8")))
        print(f"{other}: {n} 页 | v2 = v1 原样复制（全页转写 GT，无表格缺口）")

    # 抽查一页全文预览
    k = sorted(v2_full)[0]
    print(f"\n== 抽查 {k} ==")
    print("v2_full 前 200 字:", repr(v2_full[k][:200]))
    print("v2_full 后 120 字:", repr(v2_full[k][-120:]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
