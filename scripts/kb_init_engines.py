#!/usr/bin/env python3
"""kb_init_engines.py — 从各期 cells 聚合生成引擎档案骨架（kb/engines/）。

只做两件事：
1. **聚合**既有 cell 的成绩（每期中位 CER / 中位 wall / 样本数）——这是允许的，章程要求
   "历期成绩表聚合自 cells，不手抄"。
2. 把**不知道的**字段明确写成 TODO，绝不猜许可、不编 star 数。

已存在的档案默认不覆盖（--force 覆盖）。

用法：
    python scripts/kb_init_engines.py --dry-run
    python scripts/kb_init_engines.py
    python scripts/kb_init_engines.py --force
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8-sig", errors="replace")  # type: ignore[attr-defined]
except Exception:
    pass

REPO = Path(__file__).resolve().parent.parent
BENCH = REPO / "ocr-bench"
ENGINES = REPO / "kb" / "engines"

# 引擎展示名（已知的写全名，未知的用 slug）
DISPLAY = {
    "gotocr": "GOT-OCR2.0",
    "paddleocr": "PaddleOCR",
    "rapidocr": "RapidOCR",
    "easyocr": "EasyOCR",
    "glmocr": "GLM-OCR",
    "rapidocrlite-medium": "RapidOCR（lite-medium 档）",
    "simdpaddleocr": "SimdPaddleOCR（SIMD 版）",
    "simdpaddleocr-default": "SimdPaddleOCR（default 档）",
    "oxr": "OXR-Doc",
    "paddleocr_vl": "PaddleOCR-VL",
    "xiaomi_vl": "Xiaomi MiMo-VL",
    "ovis_ocr2": "OvisOCR2",
    "monkey_rec": "MonkeyOCR（Recognition）",
    "surya_2_5": "Surya OCR 2.5",
}


def load_cells() -> dict[str, dict]:
    """engine -> {episodes: {ep: [cells]}, samples: set, first, last}"""
    data: dict[str, dict] = {}
    for ep_dir in sorted(p for p in BENCH.iterdir() if p.is_dir()):
        ep_file = ep_dir / "EPISODE.json"
        if not ep_file.exists():
            continue
        ep = json.loads(ep_file.read_text(encoding="utf-8-sig", errors="replace"))
        ep_name = ep.get("episode") or ep_dir.name
        ep_date = str(ep.get("date") or "")
        for cell_file in (ep_dir / "cells").rglob("*.json"):
            try:
                cell = json.loads(cell_file.read_text(encoding="utf-8-sig", errors="replace"))
            except json.JSONDecodeError:
                continue
            eng = cell.get("engine")
            if not eng:
                continue
            row = data.setdefault(eng, {"episodes": {}, "samples": set(), "dates": []})
            row["episodes"].setdefault(ep_name, []).append(cell)
            if cell.get("sample_id"):
                row["samples"].add(cell["sample_id"])
            if ep_date:
                row["dates"].append(ep_date)
    return data


def fmt(v, digits=4, suffix=""):
    return f"{v:.{digits}f}{suffix}" if isinstance(v, (int, float)) else "—"


def build_profile(eng: str, row: dict) -> str:
    dates = sorted(set(row["dates"]))
    first, last = (dates[0], dates[-1]) if dates else ("TODO", "TODO")
    name = DISPLAY.get(eng, eng)
    lines = [
        "---",
        f"name: {name}",
        "owner: TODO(待核)",
        "license: TODO(待核)",
        "license_evidence: TODO(读 LICENSE 正文后填路径)",
        "weights_ref: TODO(指向 MANIFEST 的路径+sha256)",
        "star_at: TODO(建卡时 GitHub 星数)",
        "lineage: " + ("TODO(技术路线)" if eng not in {"gotocr", "paddleocr", "rapidocr", "easyocr"} else "TODO(补技术路线)"),
        f"first_tested: {first}",
        f"last_tested: {last}",
        "---",
        "",
        f"# {name}",
        "",
        "> 本档案由 `scripts/kb_init_engines.py` 从各期 cells 聚合生成。",
        "> **成绩表是聚合值，不是手抄**；许可与权重等未核实项一律标 TODO。",
        "",
        "## 历期成绩（聚合自 cells）",
        "",
        "| 期 | 样本数 | CER 中位 | wall 中位(s) | 峰值内存(MB) |",
        "|---|---|---|---|---|",
    ]
    for ep_name in sorted(row["episodes"]):
        cells = row["episodes"][ep_name]
        cers = [c.get("cer_median") for c in cells if isinstance(c.get("cer_median"), (int, float))]
        walls = [c.get("wall_median") for c in cells if isinstance(c.get("wall_median"), (int, float))]
        rss = [c.get("peak_rss_mb") for c in cells if isinstance(c.get("peak_rss_mb"), (int, float))]
        lines.append(
            f"| {ep_name} | {len(cells)} | {fmt(statistics.median(cers) if cers else None)} | "
            f"{fmt(statistics.median(walls) if walls else None, 1)} | "
            f"{fmt(statistics.median(rss) if rss else None, 0)} |"
        )
    lines += [
        "",
        f"累计样本：{len(row['samples'])} 个",
        "",
        "## 待核清单",
        "",
        "- [ ] LICENSE 正文与 `license_evidence` 路径",
        "- [ ] `weights_ref`（MANIFEST 路径 + sha256）",
        "- [ ] `star_at`（建卡时 GitHub 星数）",
        "- [ ] `lineage`（技术路线：检测器/识别器/是否 VLM）",
        "",
        "## 引用纪律",
        "",
        "稿内提到本引擎时，必须链到本档案；本档案未核实的字段不得在正文当已知事实使用。",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="覆盖已存在档案")
    args = ap.parse_args()

    data = load_cells()
    if not data:
        print("没有找到任何 cell，先跑迁移脚本")
        return 1

    ENGINES.mkdir(parents=True, exist_ok=True)
    created = skipped = 0
    for eng in sorted(data):
        out = ENGINES / f"{eng}.md"
        if out.exists() and not args.force:
            print(f"SKIP  {eng}.md 已存在")
            skipped += 1
            continue
        text = build_profile(eng, data[eng])
        if not args.dry_run:
            out.write_text(text, encoding="utf-8")
        print(f"WRITE {out.name}  ({len(data[eng]['episodes'])} 期 / {len(data[eng]['samples'])} 样本)")
        created += 1
    print()
    print(f"生成 {created} 个，跳过 {skipped} 个")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
