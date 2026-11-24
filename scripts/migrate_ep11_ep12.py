#!/usr/bin/env python3
"""migrate_ep11_ep12.py — 把 ep11 / ep12 的历史实测结果迁成 ocr-bench/ 规范结构。

原则（与 docs/TEST-CHARTER.md 一致）：
1. **只搬运既有数字**，不重算、不补齐、不推测。缺失字段一律写 null 并注明。
2. 每条 cell 带 `migrated_from`：源文件、源键、源 sha256，可逐条回溯。
3. 幂等：重复运行覆盖输出目录，不产生重复。

输出结构（对齐 ep13-docparse）：
    ocr-bench/ep11-ocr/
        EPISODE.json
        PROVENANCE.md
        cells/<图片>__<引擎>__<mode>-r<rep>.json
    ocr-bench/ep12-ocr2/
        EPISODE.json
        PROVENANCE.md
        cells/<图片>__<引擎>.json

用法：
    python scripts/migrate_ep11_ep12.py --dry-run
    python scripts/migrate_ep11_ep12.py
    python scripts/migrate_ep11_ep12.py --repo D:\\work\\ocr-realtest --src D:\\study\\ai-jms\\ai-jms-small-llm-builder
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

DEFAULT_REPO = Path(r"D:\work\ocr-realtest")
DEFAULT_SRC = Path(r"D:\study\ai-jms\ai-jms-small-llm-builder")
DEFAULT_SRC_EP12_EXTRA = Path(r"D:\study\ai-jms\ai-jms-small-llm-builder")

CELL_SCHEMA = 6


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    try:
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return "unavailable"


def num(v):
    """只接受数字；其余原样返回（含 None）。"""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v
    return None


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def base_fingerprint(ep: str, src_file: Path, src_key: str) -> dict:
    return {
        "git": ep,
        "weights_sha": "migrated:unavailable",
        "deps": "migrated:unavailable",
        "config_hash": "migrated",
        "extract_v": "migrated",
        "gt_v": "migrated",
        "gt_hash": "migrated",
        "sample_sha": "migrated:unavailable",
        "engine_version": "migrated:unavailable",
        "host_manifest_id": "host-1",
        "seed": 0,
        "order": 0,
        "source_file": str(src_file),
        "source_sha256": sha256_of(src_file),
        "source_key": src_key,
    }


# ---------------------------------------------------------------- ep11

def migrate_ep11(repo: Path, src: Path, dry: bool) -> dict:
    src_file = src / "ep11-ocr" / "result.json"
    if not src_file.exists():
        return {"ep": "ep11", "ok": False, "reason": f"缺源文件 {src_file}"}

    d = json.loads(src_file.read_text(encoding="utf-8-sig", errors="replace"))
    cells = d.get("cells") or {}
    out_dir = repo / "ocr-bench" / "ep11-ocr"
    cells_dir = out_dir / "cells"

    written, engines, samples, skipped = 0, set(), set(), 0
    if not dry:
        if cells_dir.exists():
            shutil.rmtree(cells_dir)
        cells_dir.mkdir(parents=True, exist_ok=True)

    for key, v in cells.items():
        if not isinstance(v, dict):
            skipped += 1
            continue
        engine = v.get("engine") or key.split("__")[0]
        img = v.get("img") or (key.split("__")[1] + ".png" if len(key.split("__")) > 1 else key)
        mode = v.get("mode") or (key.split("__")[2] if len(key.split("__")) > 2 else "hot")
        rep = v.get("attempt")
        sample_id = Path(str(img)).stem
        engines.add(engine)
        samples.add(sample_id)

        # ep11 的 median/min/max 单位是秒；n 是重复次数，但没有逐次明细
        wall_median = num(v.get("median"))
        n_valid = num(v.get("n"))
        status = "complete" if str(v.get("status")) == "ok" else str(v.get("status") or "unknown")

        cell = {
            "schema": CELL_SCHEMA,
            "run_id": f"ep11-ocr-{mode}",
            "cell_key": key,
            "engine": engine,
            "layer": None,  # 期未记录，不臆造
            "sample_id": sample_id,
            "set": "EP11",
            "input": {"kind": "image", "sha256": "migrated:unavailable", "page_no": 1, "dpi": None},
            "fingerprint": base_fingerprint("ep11", src_file, key),
            "target_valid": None,
            "max_attempts": None,
            "status": status,
            "err": v.get("err") or None,
            "err_kind": None,
            "n_attempt": n_valid,
            "n_valid": n_valid,
            "n_fail": None,
            "wall_median": wall_median,
            "wall_min": num(v.get("min")),
            "wall_max": num(v.get("max")),
            "wall_spread_pct": num(v.get("spread_pct")),
            "wall_iqr": None,
            "cer_median": num(v.get("cer_main")),
            "cer_ws": num(v.get("cer_ws")),
            "gt_norm_len": num(v.get("gt_norm_len")),
            "n_lines": num(v.get("n_lines")),
            "peak_rss_mb": num(v.get("peak_rss_mb")),
            "model_bytes": num(v.get("model_bytes")),
            "settings": v.get("settings") or {},
            "seg": v.get("seg") or {},
            "burnin": bool(v.get("burnin")),
            "session": v.get("session"),
            "cell_success_rate": None,
            "trunc_rate": None,
            "unstable": None,
            "reps": [],  # 源数据无逐次明细，留空而不是编造
            "migrated_from": {
                "episode": "ep11",
                "file": str(src_file),
                "key": key,
                "note": "逐次明细在源头即不存在；仅保留 n/min/median/max/spread",
            },
        }
        if not dry:
            # 文件名用源键，保证不同 session/attempt 不会互相覆盖
            safe = re.sub(r"[^A-Za-z0-9_.-]", "_", key)
            write_json(cells_dir / f"{safe}.json", cell)
        written += 1

    episode = {
        "episode": "ep11",
        "title": "OCR 首期实测（3 引擎 · 14 样本 · 冷/热启动）",
        "date": "2026-10-23",
        "criteria_ref": "cer-v1@1",
        "spec_version": "legacy-ep11",
        "source": {"file": str(src_file), "sha256": sha256_of(src_file)},
        "counts": {"cells": written, "engines": len(engines), "samples": len(samples), "skipped": skipped},
        "notes": [
            "由 migrate_ep11_ep12.py 自动迁移：只搬运既有数字，缺失字段为 null",
            "ep11 无逐次明细（reps=[]），只有 n/min/median/max/spread_pct",
            "层（layer）与 sample_sha 在源头未记录，未臆造",
        ],
        "migrated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    if not dry:
        write_json(out_dir / "EPISODE.json", episode)
        (out_dir / "PROVENANCE.md").write_text(
            f"""# ep11 数据来源

- 源文件：`{src_file}`
- sha256：`{sha256_of(src_file)}`
- 迁移脚本：`scripts/migrate_ep11_ep12.py`
- 迁移时间：{episode['migrated_at']}

## 搬运规则

| ep11 字段 | 规范字段 | 说明 |
|---|---|---|
| `median` | `wall_median` | 单位秒，原样搬运 |
| `min` / `max` | `wall_min` / `wall_max` | 新增字段，保留离散度 |
| `spread_pct` | `wall_spread_pct` | 原样 |
| `cer_main` | `cer_median` | 原样 |
| `cer_ws` | `cer_ws` | 保留 |
| `n` | `n_valid` / `n_attempt` | 源为重复次数，无逐次记录 |
| `status` | `status` | `ok` -> `complete` |

**未搬运**：无逐次 reps、无 sample 哈希、无 layer —— 源头没有，不补。
""",
            encoding="utf-8",
        )
    return {"ep": "ep11", "ok": True, "cells": written, "engines": sorted(engines),
            "samples": len(samples), "skipped": skipped, "out": str(out_dir)}


# ---------------------------------------------------------------- ep12

def migrate_ep12(repo: Path, src: Path, dry: bool) -> dict:
    src_file = src / "ep12-ocr2" / "result_ep12.json"
    if not src_file.exists():
        return {"ep": "ep12", "ok": False, "reason": f"缺源文件 {src_file}"}

    d = json.loads(src_file.read_text(encoding="utf-8-sig", errors="replace"))
    rows = d.get("rows") or []
    out_dir = repo / "ocr-bench" / "ep12-ocr2"
    cells_dir = out_dir / "cells"

    if not dry:
        if cells_dir.exists():
            shutil.rmtree(cells_dir)
        cells_dir.mkdir(parents=True, exist_ok=True)

    engines, samples = set(), set()
    written = 0
    for r in rows:
        engine = r.get("engine")
        img = r.get("img")
        if not engine or not img:
            continue
        sample_id = Path(str(img)).stem
        engines.add(engine)
        samples.add(sample_id)
        err = r.get("err")
        cell_key = f"{sample_id}__{engine}"
        cell = {
            "schema": CELL_SCHEMA,
            "run_id": "ep12-ocr2",
            "cell_key": cell_key,
            "engine": engine,
            "layer": None,
            "sample_id": sample_id,
            "set": "EP12",
            "input": {"kind": "image", "sha256": "migrated:unavailable", "page_no": 1, "dpi": None},
            "fingerprint": base_fingerprint("ep12", src_file, cell_key),
            "target_valid": None,
            "max_attempts": None,
            "status": "error" if err else "complete",
            "err": None,
            "err_kind": None,
            "n_attempt": 1,
            "n_valid": 0 if err else 1,
            "n_fail": 1 if err else 0,
            "wall_median": num(r.get("median")),
            "wall_iqr": None,
            "cer_median": num(r.get("cer")),
            "peak_rss_mb": num(r.get("peak")),
            "n_lines": num(r.get("n_lines")),
            "gt_len": num(r.get("gt_len")),
            "hyp_len": num(r.get("hyp_len")),
            "cell_success_rate": 1.0 if not err else 0.0,
            "trunc_rate": None,
            "unstable": None,
            "reps": [],
            "migrated_from": {
                "episode": "ep12",
                "file": str(src_file),
                "key": cell_key,
                "note": "源为汇总行（每 cell 一行），无逐次明细",
            },
        }
        if not dry:
            write_json(cells_dir / f"{sample_id}__{engine}.json", cell)
        written += 1

    episode = {
        "episode": "ep12",
        "title": "OCR 第二期实测（6 引擎 · 26 样本）",
        "date": "2026-10-26",
        "criteria_ref": "cer-v1@1",
        "spec_version": "legacy-ep12",
        "source": {"file": str(src_file), "sha256": sha256_of(src_file)},
        "counts": {"cells": written, "engines": len(engines), "samples": len(samples),
                   "excluded_gt_incomplete": d.get("excluded_gt_incomplete") or []},
        "notes": [
            "由 migrate_ep11_ep12.py 自动迁移：只搬运既有数字，缺失字段为 null",
            "源为汇总行（每 cell 一行），无逐次明细（reps=[]）",
            f"源标注 GT 不完整而排除的样本：{d.get('excluded_gt_incomplete')}",
        ],
        "migrated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    if not dry:
        write_json(out_dir / "EPISODE.json", episode)
        (out_dir / "PROVENANCE.md").write_text(
            f"""# ep12 数据来源

- 源文件：`{src_file}`
- sha256：`{sha256_of(src_file)}`
- 迁移脚本：`scripts/migrate_ep11_ep12.py`
- 迁移时间：{episode['migrated_at']}

## 搬运规则

| ep12 字段 | 规范字段 | 说明 |
|---|---|---|
| `median` | `wall_median` | 单位秒（源即秒），原样 |
| `cer` | `cer_median` | 原样 |
| `peak` | `peak_rss_mb` | 原样（MB） |
| `n_lines` `gt_len` `hyp_len` | 同名保留 | 便于复核 CER 分母 |
| `err` | `status` | true -> `error` |

**未搬运**：无逐次 reps、无 sample 哈希、无 layer —— 源头没有，不补。
**源标注排除**：`excluded_gt_incomplete`（见 EPISODE.json）。
""",
            encoding="utf-8",
        )
    return {"ep": "ep12", "ok": True, "cells": written, "engines": sorted(engines),
            "samples": len(samples), "out": str(out_dir)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(DEFAULT_REPO))
    ap.add_argument("--src", default=str(DEFAULT_SRC))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    repo, src = Path(args.repo), Path(args.src)
    print(f"repo = {repo}")
    print(f"src  = {src}")
    print(f"dry-run = {args.dry_run}")

    results = [migrate_ep11(repo, src, args.dry_run), migrate_ep12(repo, src, args.dry_run)]
    print()
    ok = True
    for r in results:
        if not r.get("ok"):
            ok = False
            print(f"[FAIL] {r['ep']}: {r.get('reason')}")
            continue
        print(f"[OK] {r['ep']}: cells={r['cells']} engines={len(r['engines'])} -> {r['out']}")
        print(f"     engines: {', '.join(r['engines'])}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
