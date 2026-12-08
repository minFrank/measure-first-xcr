"""GLM/DeepSeek 跑完 → 自动启动 StructEqTable 补跑（26 格）。"""
import json
import subprocess
import time
from pathlib import Path

BASE = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
SAMPLES = Path(r"D:/work/ocr-realtest/ocr-bench/samples")
CELLS = BASE / "cells"
LOG = BASE / "_work/chain.log"
PY = r"D:/work/ocr-realtest/.venv-mf16/Scripts/python.exe"
BATCH = r"D:/work/ocr-realtest/scripts/mf-ep16-batch.py"
TARGET_N = 62


def log(msg: str) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def count(eng: str) -> int:
    plan = json.loads((BASE / "samples_plan.json").read_text(encoding="utf-8"))
    target = set(plan.get("pubtabnet_paper", []) + plan.get("cn_borderless", []))
    target |= {d.name for d in SAMPLES.iterdir() if d.is_dir() and d.name.startswith("ctrl_")}
    have = {f.name.split("__", 1)[1][:-5] for f in CELLS.glob(f"{eng}__*.json")}
    return len(target & have)


def main() -> None:
    log("chain 启动：等 glm/deepseek 满 62 → 补 struct")
    while True:
        g, d = count("glmocr"), count("deepseek_ocr")
        log(f"glm={g}/62 deepseek={d}/62")
        if g >= TARGET_N and d >= TARGET_N:
            log("GLM/DeepSeek 已满 → 启动 StructEqTable 补跑")
            break
        time.sleep(300)

    p = subprocess.run([PY, BATCH], env={**__import__("os").environ, "ENGINES": "struct_eqtable"},
                       cwd=r"D:/work/ocr-realtest", capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    log("struct 补跑结束 exit=%s" % p.returncode)
    log("\n".join((p.stdout or "").splitlines()[-3:]))


if __name__ == "__main__":
    main()
