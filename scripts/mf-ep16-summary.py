"""mf-ep16 首批判分汇总：按引擎 × 场景桶统计 TEDS / CER。

场景桶：
- paper    ：PubTabNet 论文表格
- cn       ：中文无线表（form_/gen_form_）
- ctrl     ：自造控制组（ctrl_*，合并单元格/嵌套表等）
"""
import json
import statistics
from collections import defaultdict
from pathlib import Path

CELLS = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16/cells")
SAMPLES = Path(r"D:/work/ocr-realtest/ocr-bench/samples")


def has_real_gt(sid: str) -> bool:
    """pubtabnet 必须有 gt_table.html（真 HTML GT）；其他样本读 gt_table.html/gt.txt 皆可。"""
    if str(sid).startswith("pubtabnet"):
        return (SAMPLES / str(sid) / "gt_table.html").exists()
    return True


def bucket(sid: str) -> str:
    if sid.startswith("pubtabnet"):
        return "paper"
    if sid.startswith("ctrl_"):
        return "ctrl"
    return "cn"


def main():
    agg = defaultdict(lambda: defaultdict(list))
    fails = defaultdict(int)
    for f in sorted(CELLS.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        eng = d.get("engine", "?")
        sid = d.get("sample_id", "?")
        if not has_real_gt(sid):
            continue
        if d.get("error_type"):
            fails[eng] += 1
            continue
        t = d.get("teds")
        if isinstance(t, (int, float)):
            agg[eng][bucket(sid)].append(float(t))
            agg[eng]["ALL"].append(float(t))

    print("=== mf-ep16 首批榜单（TEDS 中位 / 均值）===\n")
    rows = []
    for eng, buckets in agg.items():
        allv = buckets["ALL"]
        if not allv:
            continue
        rows.append((eng, statistics.median(allv), sum(allv) / len(allv), len(allv),
                     statistics.median(buckets["paper"]) if buckets["paper"] else None,
                     statistics.median(buckets["cn"]) if buckets["cn"] else None,
                     statistics.median(buckets["ctrl"]) if buckets["ctrl"] else None,
                     len(buckets["paper"]), len(buckets["cn"]), len(buckets["ctrl"])))
    rows.sort(key=lambda r: -r[1])
    hdr = f"{'引擎':<18}{'总中位':>8}{'总均值':>8}{'格数':>6}{'论文':>8}{'中文':>8}{'控制组':>9}"
    print(hdr)
    print("-" * len(hdr))
    for r in rows:
        f = lambda x: f"{x:.3f}" if x is not None else "  -  "
        print(f"{r[0]:<18}{r[1]:>8.3f}{r[2]:>8.3f}{r[3]:>6}{f(r[4]):>8}{f(r[5]):>8}{f(r[6]):>9}")

    print("\n样本分布: 论文 %d / 中文 %d / 控制组 %d" % (
        len(next(iter(agg.values()))["paper"]),
        len(next(iter(agg.values()))["cn"]),
        len(next(iter(agg.values()))["ctrl"])))
    if fails:
        print("\n失败格（error_type 非空）:")
        for k, v in fails.items():
            print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
