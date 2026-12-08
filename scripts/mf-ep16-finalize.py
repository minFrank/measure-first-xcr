"""StructEqTable 补齐后的一键更新：重算 → 改稿 → 重出图 → 重跑流水线。

用法：
  python scripts/mf-ep16-finalize.py            # 演练，只打印将要改什么
  python scripts/mf-ep16-finalize.py --apply    # 实际改稿 + 重出图
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
import sys
from pathlib import Path

BENCH = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
CELLS = BENCH / "cells"
SAMPLES = Path(r"D:/work/ocr-realtest/ocr-bench/samples")
ARTICLES = Path(r"D:/data/articles/bench/mf-ep16-table")
PY = r"D:/work/ocr-realtest/.venv-mf16/Scripts/python.exe"
ENGINES = ["paddleocr_vl", "hunyuanocr", "deepseek_ocr", "glmocr",
           "rapid_table", "struct_eqtable", "paddleocr"]


def target_samples() -> set[str]:
    plan = json.loads((BENCH / "samples_plan.json").read_text(encoding="utf-8"))
    t = set(plan.get("pubtabnet_paper", []) + plan.get("cn_borderless", []))
    t |= {d.name for d in SAMPLES.iterdir() if d.is_dir() and d.name.startswith("ctrl_")}
    return t


def stats() -> dict:
    target = target_samples()
    out = {}
    for e in ENGINES:
        v = []
        for sid in target:
            f = CELLS / f"{e}__{sid}.json"
            if f.exists():
                t = json.loads(f.read_text(encoding="utf-8")).get("teds")
                if isinstance(t, (int, float)):
                    v.append(t)
        if not v:
            continue
        out[e] = {"n": len(v), "median": round(statistics.median(v), 3),
                  "mean": round(statistics.mean(v), 3),
                  "sd": round(statistics.stdev(v), 3),
                  "fail": sum(1 for x in v if x < 0.3),
                  "fail_rate": round(sum(1 for x in v if x < 0.3) / len(v) * 100, 1)}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    s = stats()
    missing = 62 - s.get("struct_eqtable", {}).get("n", 0)
    print(f"=== 当前数据 ===")
    for e, v in s.items():
        print(f"  {e:16} n={v['n']:3} 中位 {v['median']:.3f} 失败率 {v['fail_rate']:5.1f}%")
    print()
    if missing > 0:
        print(f"⚠️ StructEqTable 还差 {missing} 格 —— 先别定稿")
        if not a.apply:
            return 1

    sq = s["struct_eqtable"]
    print(f"=== 将写入文章 ===")
    print(f"  StructEqTable: {sq['n']} 格 · 中位 {sq['median']:.3f} · 失败 {sq['fail']} 张（{sq['fail_rate']}%）")

    art = ARTICLES / "draft-b.md"
    t = art.read_text(encoding="utf-8")
    subs = []

    # 1) 格数：53/40 → 实际
    for pat in (r"53 格", r"40 格"):
        if re.search(pat, t):
            subs.append((pat, f"{sq['n']} 格"))

    # 2) 失败率与张数（图 4 段）
    t = re.sub(r"崩 12 张（[0-9.]+%）", f"崩 {sq['fail']} 张（{sq['fail_rate']}%）", t)
    # 3) 中位
    t = re.sub(r"StructEqTable（\d+ 格[^）]*）\s*\|\s*[\d.]+\s*\|\s*[\d.]+\s*\|\s*[\d.]+\s*\|\s*[\d.]+\s*\|\s*[\d.]+",
               lambda m: f"StructEqTable（{sq['n']} 格，不排名） | {sq['median']:.3f} | {sq['mean']:.3f} | {sq['sd']:.3f} | — | 0.006", t)

    if a.apply:
        art.write_text(t, encoding="utf-8")
        (ARTICLES / "draft.md").write_text(t, encoding="utf-8")
        print("✅ 文章已更新（draft-b.md + draft.md）")
        print("   重出失败率图 + 重跑流水线…")
        subprocess.run([PY, r"D:/work/ocr-realtest/scripts/mf-ep16-charts-v3.py"], timeout=300)
        subprocess.run([PY, r"D:/work/ocr-realtest/scripts/mf-ep16-pipeline.py",
                        "--article-id", "a_202612081803_iapb"], timeout=600)
        for n in ("failrate",):
            src = BENCH / "charts" / f"{n}.png"
            if src.exists():
                (ARTICLES / "charts").mkdir(exist_ok=True)
                (ARTICLES / "charts" / f"{n}.png").write_bytes(src.read_bytes())
        print("✅ 图与流水线已更新；步骤：人工核对 → 闸门 → 推送")
    else:
        print("\n（演练模式，未改动。加 --apply 执行）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
