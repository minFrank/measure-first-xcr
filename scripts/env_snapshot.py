"""env_snapshot.py — 采集评测环境锁，写 plans/env-lock.json（P1-12/P1-2）。

字段纳入 EPISODE fingerprint 的环境部分；一期先采平台侧与机器侧。
跑法: python scripts/env_snapshot.py
"""
from __future__ import annotations

import datetime
import json
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "plans" / "env-lock.json"


def sh(cmd: list[str]) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=15)
        return (r.stdout or r.stderr or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def main() -> int:
    lock = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    lock["status"] = "captured"
    lock["captured_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    lock["machine"] = {
        "os": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "cpu": platform.processor() or sh(["wmic", "cpu", "get", "name"]).splitlines()[-1].strip()
               if platform.system() == "Windows" else platform.processor(),
        "machine": platform.machine(),
    }
    # deps lock: hash requirements files (platform) — engine venvs per-episode later
    import hashlib
    req = ROOT / "app" / "requirements.txt"
    lock["platform_deps_sha256"] = (
        hashlib.sha256(req.read_bytes()).hexdigest()[:16] if req.exists() else "")
    # engine-side: record episode criteria + manifest presence (identity chain)
    eps = []
    for d in sorted((ROOT / "ocr-bench").iterdir()) if (ROOT / "ocr-bench").is_dir() else []:
        if not d.is_dir():
            continue
        ep_f = d / "EPISODE.json"
        if not ep_f.exists():
            continue
        ep = json.loads(ep_f.read_text(encoding="utf-8"))
        eps.append({
            "episode": ep.get("episode", d.name),
            "criteria_ref": ep.get("criteria_ref", ""),
            "fingerprint": ep.get("fingerprint") or ep.get("run_manifest", ""),
        })
    lock["episodes"] = eps
    OUT.write_text(json.dumps(lock, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"env-lock.json updated: machine={lock['machine']['os']} "
          f"py={lock['machine']['python']} episodes={len(eps)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
