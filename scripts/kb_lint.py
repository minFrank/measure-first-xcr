#!/usr/bin/env python3
"""kb_lint.py — 知识库与期数据的结构校验（K6）。

只做「可断言」的检查，不评价内容好坏：

  E1  EPISODE.json 缺 criteria_ref，或 critiria 文件不存在 / 版本对不上
  E2  cell 缺必填字段（engine / sample_id / status / run_id）
  E3  cell 引用的引擎在 kb/engines/ 无档案
  E4  引擎档案 frontmatter 缺字段或值为 TODO
  E5  kb/samples/*/ 缺 SOURCES.md
  E6  leaderboard.json 引用的引擎无档案，或 criteria_version 不一致
  E7  episodes.json 与 ocr-bench/*/EPISODE.json 不一致

用法：
    python scripts/kb_lint.py
    python scripts/kb_lint.py --repo D:\\work\\ocr-realtest
    python scripts/kb_lint.py --strict     # WARN 也算失败

退出码：0 无 FAIL；1 有 FAIL。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:  # 输出含中文与符号，强制 UTF-8
    sys.stdout.reconfigure(encoding="utf-8-sig", errors="replace")  # type: ignore[attr-defined]
except Exception:
    pass

REQUIRED_ENGINE_FIELDS = [
    "name", "owner", "license", "license_evidence", "weights_ref",
    "star_at", "lineage", "first_tested", "last_tested",
]
REQUIRED_CELL_FIELDS = ["run_id", "cell_key", "engine", "sample_id", "status"]
TODO_MARKS = ("todo", "tbd", "待核", "待补", "")


def parse_front_matter(text: str) -> dict:
    """极简 YAML frontmatter 解析（只支持 key: value 单行）。"""
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    fm = {}
    for line in text[3:end].splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        fm[k.strip()] = v.strip().strip("'\"")
    return fm


def is_todo(v: str) -> bool:
    return str(v).strip().lower() in TODO_MARKS or str(v).strip().lower().startswith("todo")


class Report:
    def __init__(self):
        self.fails: list[str] = []
        self.warns: list[str] = []
        self.passed = 0

    def ok(self):
        self.passed += 1

    def fail(self, code: str, msg: str):
        self.fails.append(f"[{code}] {msg}")

    def warn(self, code: str, msg: str):
        self.warns.append(f"[{code}] {msg}")

    def dump(self) -> int:
        for w in self.warns:
            print(f"WARN  {w}")
        for f in self.fails:
            print(f"FAIL  {f}")
        print()
        print(f"通过 {self.passed} · 警告 {len(self.warns)} · 失败 {len(self.fails)}")
        return 0 if not self.fails else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--strict", action="store_true", help="WARN 也视为失败")
    args = ap.parse_args()

    repo = Path(args.repo)
    kb = repo / "kb"
    bench = repo / "ocr-bench"
    rep = Report()

    # ---------- E1 期数据：criteria_ref ----------
    episodes = {}
    for ep_dir in sorted(p for p in bench.glob("*") if p.is_dir()):
        ep_file = ep_dir / "EPISODE.json"
        if not ep_file.exists():
            rep.warn("E1", f"{ep_dir.name}: 无 EPISODE.json（不参与榜单）")
            continue
        try:
            ep = json.loads(ep_file.read_text(encoding="utf-8-sig", errors="replace"))
        except json.JSONDecodeError as e:
            rep.fail("E1", f"{ep_dir.name}: EPISODE.json 解析失败 {e}")
            continue
        episodes[ep_dir.name] = ep
        ref = str(ep.get("criteria_ref") or "")
        if not ref or "@" not in ref:
            rep.fail("E1", f"{ep_dir.name}: 缺 criteria_ref（形如 cer-v1@1）")
            continue
        slug, _, ver = ref.partition("@")
        crit = kb / "criteria" / f"{slug}.md"
        if not crit.exists():
            rep.fail("E1", f"{ep_dir.name}: criteria_ref 指向不存在的 {crit}")
            continue
        fm = parse_front_matter(crit.read_text(encoding="utf-8-sig", errors="replace"))
        if str(fm.get("version", "")) != ver:
            rep.fail("E1", f"{ep_dir.name}: criteria_ref 版本 {ver} 与 {crit.name} 的 version={fm.get('version')} 不一致")
        else:
            rep.ok()

    # ---------- E2/E3 cell 字段与引擎引用 ----------
    used_engines: dict[str, int] = {}
    for ep_dir in sorted(p for p in bench.glob("*") if p.is_dir()):
        cells_dir = ep_dir / "cells"
        if not cells_dir.exists():
            continue
        n_ok = 0
        for cell_file in cells_dir.rglob("*.json"):
            try:
                cell = json.loads(cell_file.read_text(encoding="utf-8-sig", errors="replace"))
            except json.JSONDecodeError as e:
                rep.fail("E2", f"{cell_file.relative_to(repo)}: 解析失败 {e}")
                continue
            missing = [k for k in REQUIRED_CELL_FIELDS if cell.get(k) in (None, "")]
            if missing:
                rep.fail("E2", f"{cell_file.relative_to(repo)}: 缺字段 {missing}")
                continue
            used_engines[cell["engine"]] = used_engines.get(cell["engine"], 0) + 1
            n_ok += 1
        if n_ok:
            rep.ok()
            print(f"  {ep_dir.name}: {n_ok} 个 cell 字段完整")

    # ---------- E3/E4 引擎档案 ----------
    engine_docs = {}
    for f in sorted((kb / "engines").glob("*.md")):
        engine_docs[f.stem] = parse_front_matter(f.read_text(encoding="utf-8-sig", errors="replace"))

    for eng, n in sorted(used_engines.items()):
        if eng not in engine_docs:
            rep.fail("E3", f"引擎 {eng}（{n} 个 cell）在 kb/engines/ 无档案")
            continue
        fm = engine_docs[eng]
        missing = [k for k in REQUIRED_ENGINE_FIELDS if k not in fm]
        todo = [k for k in REQUIRED_ENGINE_FIELDS if k in fm and is_todo(fm[k])]
        if missing:
            rep.fail("E4", f"{eng}: frontmatter 缺字段 {missing}")
        elif todo:
            # 明确写 TODO 是诚实（不知道就说不知道）；缺失或填假值才是问题
            rep.warn("E4", f"{eng}: 待核字段 {todo}")
        else:
            rep.ok()

    for eng, fm in sorted(engine_docs.items()):
        if eng not in used_engines:
            rep.warn("E3", f"引擎档案 {eng} 未被任何期引用（孤儿）")

    # ---------- E5 样本母本 ----------
    samples_dir = kb / "samples"
    if samples_dir.exists():
        for d in sorted(p for p in samples_dir.iterdir() if p.is_dir()):
            if not (d / "SOURCES.md").exists():
                rep.fail("E5", f"kb/samples/{d.name}: 缺 SOURCES.md")
            else:
                rep.ok()

    # ---------- E6 榜单 ----------
    lb_file = kb / "leaderboard.json"
    if lb_file.exists():
        try:
            lb = json.loads(lb_file.read_text(encoding="utf-8-sig", errors="replace"))
        except json.JSONDecodeError as e:
            rep.fail("E6", f"leaderboard.json 解析失败 {e}")
            lb = None
        if isinstance(lb, dict):
            rows = lb.get("rows") or lb.get("engines") or []
            for row in rows if isinstance(rows, list) else []:
                eng = row.get("engine") if isinstance(row, dict) else None
                if eng and eng not in engine_docs:
                    rep.fail("E6", f"榜单引擎 {eng} 无档案")
                cv = row.get("criteria_version") if isinstance(row, dict) else None
                if cv:
                    for ep_name in row.get("episodes", []) if isinstance(row, dict) else []:
                        ep = episodes.get(ep_name)
                        if ep and not str(ep.get("criteria_ref", "")).endswith(f"@{cv}"):
                            rep.fail("E6", f"榜单 {eng} 的 criteria_version={cv} 与 {ep_name} 的 {ep.get('criteria_ref')} 不一致")
                else:
                    rep.ok()

    # ---------- E7 episodes.json ----------
    idx_file = kb / "episodes.json"
    if idx_file.exists():
        try:
            idx = json.loads(idx_file.read_text(encoding="utf-8-sig", errors="replace"))
        except json.JSONDecodeError as e:
            rep.fail("E7", f"episodes.json 解析失败 {e}")
            idx = None
        if isinstance(idx, dict):
            listed = set(idx.keys())
            actual = set(episodes.keys())
            for missing in sorted(actual - listed):
                rep.warn("E7", f"episodes.json 缺 {missing} 条目")
            for extra in sorted(listed - actual):
                rep.warn("E7", f"episodes.json 有 {extra}，但 ocr-bench/ 无对应目录")
            if not (actual - listed):
                rep.ok()

    rc = rep.dump()
    if args.strict and rep.warns:
        print("--strict: 有警告，按失败处理")
        return 1
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
