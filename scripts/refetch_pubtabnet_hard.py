"""重抓 PubTabNet 难样本（含合并单元格），GT = 真 HTML。

用法：python scripts/refetch_pubtabnet_hard.py [目标数]
"""
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pubtabnet_gt import cell_texts, fetch_rows, has_merge, rebuild_html  # noqa: E402

SAMPLES = Path(r"D:/work/ocr-realtest/ocr-bench/samples")
TARGET = int(sys.argv[1]) if len(sys.argv) > 1 else 40


def main():
    picked = 0
    offset = 0
    stats = {"scanned": 0, "merged": 0, "saved": 0}
    while picked < TARGET and offset < 3000:
        rows = fetch_rows(offset, 20)
        if not rows:
            break
        for row in rows:
            stats["scanned"] += 1
            if not has_merge(row):
                continue
            stats["merged"] += 1
            cells = cell_texts(row)
            # 难度窗口：别太小（<6 格）也别超大（>400 格，CPU 跑不动）
            if not (6 <= len(cells) <= 400):
                continue
            fname = str(row.get("filename") or f"r{offset}")
            sid = "pubtabnet_" + fname.replace(".png", "").replace("/", "_")[:48]
            d = SAMPLES / sid
            if d.exists():
                picked += 1
                continue
            img_url = (row.get("image") or {}).get("src", "")
            if not img_url:
                continue
            d.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(img_url, timeout=60) as r:
                (d / "img.png").write_bytes(r.read())
            html = rebuild_html(row)
            (d / "gt_table.html").write_text(html, encoding="utf-8")
            (d / "gt.txt").write_text("\n".join(c for c in cells if c), encoding="utf-8")
            (d / "meta.json").write_text(json.dumps({
                "sample_id": sid, "scene": "table", "source": "PubTabNet_OTSL",
                "has_merge": True, "cells": len(cells), "cols": row.get("cols"),
                "license": "CDLA-Sharing-1.0",
                "note": "2026-12-06 重抓：GT 用 html_restored 重建为真 HTML（修判分失效）",
            }, ensure_ascii=False, indent=2), encoding="utf-8")
            stats["saved"] += 1
            picked += 1
            print(f"[{picked}/{TARGET}] {sid} cells={len(cells)} cols={row.get('cols')}", flush=True)
            if picked >= TARGET:
                break
        offset += 20
    print("stats:", stats)


if __name__ == "__main__":
    main()
