"""kb_index.py — 生成只读聚合索引 kb/index.json（P1-8 增长上限）。

索引是可重建的派生文件（不违背「文件为正本」）：平台读索引而非全量遍历 cells。
同时把 source_commit 写入 index（E2 出处方案；leaderboard 的同字段由 kb_leaderboard.py 负责）。
跑法: python scripts/kb_index.py
"""
from __future__ import annotations

import datetime
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git_commit() -> str:
    try:
        r = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:  # noqa: BLE001
        return ""


def main() -> int:
    engines = []
    eng_dir = ROOT / "kb" / "engines"
    if eng_dir.is_dir():
        for f in sorted(eng_dir.glob("*.md")):
            txt = f.read_text(encoding="utf-8", errors="replace")
            m = txt.split("---")
            fm = {}
            if len(m) >= 3:
                for line in m[1].splitlines():
                    if ":" in line:
                        k, v = line.split(":", 1)
                        fm[k.strip()] = v.strip()
            engines.append({
                "file": f.name,
                "name": fm.get("name", f.stem),
                "license": fm.get("license", ""),
                "identity_verified": bool(fm.get("weights_ref")),
                "first_tested": fm.get("first_tested", ""),
                "last_tested": fm.get("last_tested", ""),
            })

    episodes = []
    bench = ROOT / "ocr-bench"
    if bench.is_dir():
        for d in sorted(p for p in bench.iterdir() if p.is_dir()):
            ep_file = d / "EPISODE.json"
            if not ep_file.exists():
                continue
            ep = json.loads(ep_file.read_text(encoding="utf-8"))
            cells = list((d / "cells").glob("*/*.json")) if (d / "cells").is_dir() else []
            status: dict[str, int] = {}
            fails = 0
            for c in cells:
                try:
                    data = json.loads(c.read_text(encoding="utf-8"))
                except Exception:  # noqa: BLE001
                    status["_unparsable"] = status.get("_unparsable", 0) + 1
                    continue
                st = str(data.get("status", "?"))
                status[st] = status.get(st, 0) + 1
                if st != "complete" or data.get("err"):
                    fails += 1
            episodes.append({
                "dir": d.name,
                "episode": str(ep.get("episode", d.name)),
                "date": str(ep.get("date", "")),
                "criteria_ref": str(ep.get("criteria_ref", "")),
                "cells_total": len(cells),
                "status": status,
                "fails": fails,
            })

    lb_path = ROOT / "kb" / "leaderboard.json"
    boards = []
    if lb_path.exists():
        lb = json.loads(lb_path.read_text(encoding="utf-8"))
        boards = [{"episode": b.get("episode"), "criteria_ref": b.get("criteria_ref"),
                   "rows": len(b.get("rows", []))} for b in lb.get("boards", [])]

    index = {
        "schema": 1,
        "generated_by": "scripts/kb_index.py",
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "source_commit": git_commit(),
        "engines": engines,
        "episodes": episodes,
        "boards": boards,
        "note": "derived index (rebuildable); facts live in kb/ + ocr-bench/",
    }
    out = ROOT / "kb" / "index.json"
    out.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"kb/index.json written: engines={len(engines)} episodes={len(episodes)} "
          f"boards={len(boards)} commit={index['source_commit']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
