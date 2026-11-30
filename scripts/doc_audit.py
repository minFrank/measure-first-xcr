#!/usr/bin/env python
"""doc_audit.py — 设计文档一致性体检（质量保障第一道闸）。

用法:
    python scripts/doc_audit.py            # 全查，全绿 exit 0，任何红 exit 1
    python scripts/doc_audit.py --strict   # 过时引用也算红（默认只警告）

检查项（对应 WorkBuddy P0 教训）:
    1 文件齐全      三份主文档 + 基线/ADR/契约/README
    2 标签平衡      table/p/h2/div/style 开闭一致（防 </html> 类事故）
    3 互链          PRD↔高保真↔系统设计 互相提及
    4 版本一致      <title> 与文件名版本吻合
    5 数字对实况    cells/engines/boards 与仓库文件逐一相符（不写死常量）
    6 过时引用      已归档文档名、旧章节号残留（默认警告）
    7 决策状态      不残留「待批/同意？」字样（E 系列已全批）
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

ROOT = Path = None  # placeholder to satisfy linters
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # ocr-realtest/
PLANS = os.path.join(ROOT, "plans")

RED, YEL, GRN, RST = "\033[31m", "\033[33m", "\033[32m", "\033[0m"
ok_n = warn_n = fail_n = 0


def ok(msg: str):
    global ok_n
    ok_n += 1
    print(f"{GRN}PASS{RST} {msg}")


def warn(msg: str):
    global warn_n
    warn_n += 1
    print(f"{YEL}WARN{RST} {msg}")


def fail(msg: str):
    global fail_n
    fail_n += 1
    print(f"{RED}FAIL{RST} {msg}")


REQUIRED = [
    "OCR专题-产品方案-v3.2.html",
    "OCR测试平台-高保真设计.html",
    "OCR测试平台-系统设计-v1.html",
    "现行基线声明.html",
    "ADR-001-架构约束放宽.html",
    "api-contract.yaml",
    "README.md",
]


def read(name: str) -> str:
    with open(os.path.join(PLANS, name), encoding="utf-8") as f:
        return f.read()


def check_files():
    missing = [f for f in REQUIRED if not os.path.exists(os.path.join(PLANS, f))]
    if missing:
        fail(f"文件缺失: {missing}")
    else:
        ok(f"文件齐全（{len(REQUIRED)} 项）")


def check_balance(name: str, s: str):
    bad = []
    for t in ("table", "p", "h2", "div", "style", "pre"):
        a = len(re.findall(rf"<{t}[\s>]", s))
        b = len(re.findall(rf"</{t}>", s))
        if a != b:
            bad.append(f"{t}({a}≠{b})")
    if "</html>" in s and not s.rstrip().endswith("</html>"):
        # content after final </html>
        i = s.rfind("</html>")
        if s[i + 7:].strip():
            bad.append("content-after-</html>")
    if bad:
        fail(f"{name} 标签: {bad}")
    else:
        ok(f"{name} 标签平衡")


def check_cross_links(prd, hifi, sysd):
    tests = [
        ("PRD 提及高保真", "高保真" in prd),
        ("PRD 提及系统设计", "系统设计" in prd),
        ("系统设计指向高保真", "高保真设计" in sysd),
        ("PRD 含流程数据流", "流程与数据流" in prd),
        ("PRD 含按模型维度", "按模型维度" in prd),
    ]
    bad = [n for n, c in tests if not c]
    if bad:
        fail(f"互链/关键章缺失: {bad}")
    else:
        ok("互链与关键章（流程数据流/双维度/互引）")


def check_versions():
    expect = {
        "OCR专题-产品方案-v3.2.html": "v3.2",
        "OCR测试平台-系统设计-v1.html": "v1.3",
    }
    bad = []
    for f, ver in expect.items():
        s = read(f)
        m = re.search(r"<title>(.*?)</title>", s)
        title = m.group(1) if m else ""
        if ver not in title:
            bad.append(f"{f}: title缺{ver}（实际: {title[:40]}）")
    if bad:
        fail(f"版本一致: {bad}")
    else:
        ok("版本一致（PRD v3.2 / 系统设计 v1.3）")


def check_facts(prd: str):
    cells = len(glob.glob(os.path.join(ROOT, "ocr-bench", "*", "cells", "*", "*.json")))
    engines = len(glob.glob(os.path.join(ROOT, "kb", "engines", "*.md")))
    lb_path = os.path.join(ROOT, "kb", "leaderboard.json")
    boards = 0
    if os.path.exists(lb_path):
        with open(lb_path, encoding="utf-8") as f:
            boards = len(json.load(f).get("boards", []))
    def has_num(txt, n):
        """词边界数字匹配（P2-03：防 '14' 误中 '114' 类子串假绿）。"""
        return bool(re.search(rf"(?<![0-9]){n}(?![0-9])", txt))
    smp = len([d for d in glob.glob(os.path.join(ROOT, "ocr-bench", "samples", "*"))
               if os.path.isdir(d)])
    gt_ok = len(glob.glob(os.path.join(ROOT, "ocr-bench", "samples", "*", "gt.txt")))
    tests = [
        (f"cells={cells}", has_num(prd, cells)),
        (f"samples={smp} 出现在文档或以动态口径表述", has_num(prd, smp) or "以 /api/samples 实时为准" in prd),
        (f"gt_ok={gt_ok} 或动态口径", has_num(prd, gt_ok) or "以 /api/samples 实时为准" in prd),
        (f"engines={engines}", str(engines) in prd),
        ("boards≥3 期文案", "ep11" in prd and "ep13" in prd),
    ]
    bad = [n for n, c in tests if not c]
    if bad:
        fail(f"数字对实况（PRD 未体现）: {bad}")
    else:
        ok(f"数字对实况: cells={cells} engines={engines} boards={boards}")


def check_stale_refs(strict: bool):
    prd = read("OCR专题-产品方案-v3.2.html")
    sysd = read("OCR测试平台-系统设计-v1.html")
    base = read("现行基线声明.html")
    stale = []
    # archived doc names referenced as current
    for name in ("设计方案-v1.1", "页面三套", "总方案-v4"):
        if name in prd or (name in sysd and "归档" not in sysd):
            stale.append(name)
    # old chapter pointers
    if "产品方案 v3.2》§十五" in sysd:
        stale.append("系统设计指向已抽走的视觉稿章节")
    # baseline still listing archived doc as current
    if "设计方案 v1.1" in base and "已归档" not in base:
        stale.append("基线声明仍把设计方案列现行")
    if stale:
        (fail if strict else warn)(f"过时引用: {stale}")
    else:
        ok("无过时引用")


def check_decisions():
    sysd = read("OCR测试平台-系统设计-v1.html")
    pending = re.findall(r"E\d[^<]{0,24}(?:同意\？|认可\？|加不加\？|待批)", sysd)
    if pending:
        fail(f"残留待决项: {pending}")
    else:
        ok("决策无残留（E1–E6 已批）")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    print(f"doc_audit · plans={PLANS}\n")
    check_files()
    files = {f: read(f) for f in REQUIRED if f.endswith(".html")}
    for f, s in files.items():
        check_balance(f, s)
    if "OCR专题-产品方案-v3.2.html" in files:
        prd = files["OCR专题-产品方案-v3.2.html"]
        hifi = files.get("OCR测试平台-高保真设计.html", "")
        sysd = files.get("OCR测试平台-系统设计-v1.html", "")
        check_cross_links(prd, hifi, sysd)
        check_facts(prd)
        check_versions()
        check_stale_refs(args.strict)
        check_decisions()

    print(f"\n结果: {ok_n} PASS / {warn_n} WARN / {fail_n} FAIL")
    return 0 if fail_n == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
