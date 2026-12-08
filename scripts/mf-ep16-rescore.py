"""mf-ep16 重判：用真 HTML GT 重算已有格（不重跑引擎）。

背景：PubTabNet 旧 GT 是纯文本（判分失效，全 1.0）；
新抓的样本有 gt_table.html（html_restored 重建）。
本脚本对每格：优先 gt_table.html → 重算 TEDS/CER。
"""
import importlib.util
import json
import sys
from pathlib import Path

BASE = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
CELLS = BASE / "cells"
SAMPLES = Path(r"D:/work/ocr-realtest/ocr-bench/samples")

spec = importlib.util.spec_from_file_location(
    "sc", Path(r"D:/work/ocr-realtest/scripts/mf-ep16-score.py"))
sc = importlib.util.module_from_spec(spec)
sys.modules["sc"] = sc
spec.loader.exec_module(sc)


def main() -> None:
    updated, skipped, no_gt = 0, 0, 0
    for f in sorted(CELLS.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        sid = d.get("sample_id")
        gt_html_p = SAMPLES / str(sid) / "gt_table.html"
        if not gt_html_p.exists():
            no_gt += 1
            continue
        if d.get("error_type"):
            skipped += 1
            continue
        gt_html = gt_html_p.read_text(encoding="utf-8", errors="replace")
        pred = d.get("pred_html") or d.get("table_html") or ""  # 两种批跑模式字段不同
        try:
            r = sc.score_one(sid, gt_html, pred)
        except Exception as e:
            skipped += 1
            continue
        d["teds"] = r.teds
        d["cer"] = r.cer
        d["excluded"] = r.excluded
        if r.error_type:
            d["error_type"] = r.error_type
        f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        updated += 1
    print(f"重判完成：更新 {updated} 格 / 跳过 {skipped} / 无真GT {no_gt}")


if __name__ == "__main__":
    main()
