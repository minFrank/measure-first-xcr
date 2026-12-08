#!/usr/bin/env python
"""serve.py — 单命令启动（E3 已批）：python serve.py [--port 8880]

自动检查前端 dist 并提示构建；启动 uvicorn。
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=int(os.environ.get("OCR_PLATFORM_PORT", 8880)))
    ap.add_argument("--host", default="127.0.0.1")
    args = ap.parse_args()

    dist = ROOT / "web" / "dist" / "index.html"
    if not dist.exists():
        print("[serve] web/dist 不存在 — 前端未构建。")
        print("        cd web && npm install && npm run build   （开源用户也可直接用后端 API）")

    import uvicorn
    uvicorn.run("app.main:app", host=args.host, port=args.port, app_dir=str(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
