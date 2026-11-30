#!/usr/bin/env python3
"""kb_leaderboard.py — 从各期 cells 聚合出 per-episode 榜单（K4）。

设计取舍：
- **不做跨期总排名**：各期样本集不同（ep11 14 张 / ep12 26 张 / ep13 26 张），
  跨期混排会把"打不同的题"当成"水平差异"。所以按期分榜。
- 跨期可比的前提是 `criteria_ref` 一致；不一致的期会单独标注，不合并。
- 榜内数字全部现算自 cells，不手抄。

输出：kb/leaderboard.json

用法：
    python scripts/kb_leaderboard.py --dry-run
    python scripts/kb_leaderboard.py
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
except Exception:
    pass

REPO = Path(__file__).resolve().parent.parent
BENCH = REPO / "ocr-bench"
OUT = REPO / "kb" / "leaderboard.json"


def med(vals):
    vals = [v for v in vals if isinstance(v, (int, float))]
    return round(statistics.median(vals), 6) if vals else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    boards = []
    # four-tuple source: computed weights fingerprints (kb/engine-weights.json)
    weights_path = REPO / "kb" / "engine-weights.json"
    wsha = {}
    gtv_path = REPO / "kb" / "gt-version.json"
    GTV = json.loads(gtv_path.read_text(encoding="utf-8")).get("episodes", {}) if gtv_path.exists() else {}
    if weights_path.exists():
        wd = json.loads(weights_path.read_text(encoding="utf-8"))
        wsha = {k: v.get("weights_sha256") for k, v in wd.items()
                if isinstance(v, dict) and v.get("weights_sha256")}

    for ep_dir in sorted(p for p in BENCH.iterdir() if p.is_dir()):
        ep_file = ep_dir / "EPISODE.json"
        if not ep_file.exists():
            continue
        ep = json.loads(ep_file.read_text(encoding="utf-8-sig", errors="replace"))
        gt_v = GTV.get(ep_dir.name, {}).get("gt_tree_sha256", "")
        rows = {}
        for cell_file in (ep_dir / "cells").rglob("*.json"):
            try:
                c = json.loads(cell_file.read_text(encoding="utf-8-sig", errors="replace"))
            except json.JSONDecodeError:
                continue
            eng = c.get("engine")
            if not eng:
                continue
            rows.setdefault(eng, []).append(c)

        board = []
        for eng, cells in rows.items():
            ok = [c for c in cells if c.get("status") in ("complete", "ok")]
            board.append({
                "engine": eng,
                "cells": len(cells),
                "cells_ok": len(ok),
                "samples": len({c.get("sample_id") for c in cells if c.get("sample_id")}),
                "cer_median": med([c.get("cer_median") for c in ok]),
                "wall_median_s": med([c.get("wall_median") for c in ok]),
                "peak_rss_mb_median": med([c.get("peak_rss_mb") for c in ok]),
            })
        board.sort(key=lambda r: (r["cer_median"] is None, r["cer_median"] if r["cer_median"] is not None else 9e9))
        # four-tuple per row; tie_group/p90 null until criteria carries significance (approved)
        for r in board:
            r["weights_sha"] = wsha.get(r["engine"])
            r["criteria_version"] = ep.get("criteria_ref")
            r["gt_version"] = gt_v
            r["tie_group"] = None
            r["p90"] = None

        boards.append({
            "episode": ep.get("episode") or ep_dir.name,
            "date": ep.get("date"),
            "criteria_ref": ep.get("criteria_ref"),
            "gt_version": gt_v,
            "samples": len({c.get("sample_id") for cells in rows.values() for c in cells if c.get("sample_id")}),
            "ranked_by": "cer_median（升序，越低越好）",
            "order_note": "同期内排序；跨期不合并见文件尾 notes",
            "rows": board,
        })
        print(f"{ep.get('episode') or ep_dir.name}: {len(board)} 引擎")

    doc = {
        "schema": 1,
        "generated_by": "scripts/kb_leaderboard.py",
        "generated_at": __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "criteria_note": "只有 criteria_ref 相同的期理论上可合榜；本文件按期分榜，不做跨期总排名",
        "boards": boards,
        "notes": [
            "各期样本集不同，跨期混排无意义，故按期分榜",
            "ep11/ep12 为迁移数据：无逐次明细，只有中位数，不得报置信区间",
            "ep13 的 cells 含逐次 reps，可另算分布",
        ],
    }
    if not args.dry_run:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"写入 {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
