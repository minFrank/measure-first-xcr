"""StructEqTable 补齐 → 自动重跑流水线 B1-B8 → 通知「可以签 B9」。

衔接断点修复（2026-12-08）：
  B9 闸门现在要求 B4（数据覆盖）ok。但 StructEqTable 还在补跑，
  B4 会一直是 warn。本脚本等它补满，自动重跑流水线，让 B4 转 ok。

判定：
  ① struct_eqtable 覆盖的样本数 ≥ 目标 62
  ② 且没有 mf-ep16-batch.py 批跑进程存活（真跑完，不是卡住）
"""
import json
import subprocess
import sys
import time
from pathlib import Path

BENCH = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
SAMPLES = Path(r"D:/work/ocr-realtest/ocr-bench/samples")
CELLS = BENCH / "cells"
PY = r"D:/work/ocr-realtest/.venv-mf16/Scripts/python.exe"
PIPELINE = r"D:/work/ocr-realtest/scripts/mf-ep16-pipeline.py"
ARTICLE = "a_202612081803_iapb"
LOG = BENCH / "_work" / "struct_chain.log"
CHECK = 300


def target_samples() -> set[str]:
    plan = json.loads((BENCH / "samples_plan.json").read_text(encoding="utf-8"))
    t = set(plan.get("pubtabnet_paper", []) + plan.get("cn_borderless", []))
    t |= {d.name for d in SAMPLES.iterdir() if d.is_dir() and d.name.startswith("ctrl_")}
    return t


def coverage(engine: str) -> int:
    target = target_samples()
    have = {f.name.split("__", 1)[1][:-5] for f in CELLS.glob(f"{engine}__*.json")}
    return len(target & have)


def batch_alive() -> bool:
    try:
        import psutil
    except ImportError:
        return True
    for p in psutil.process_iter(["cmdline"]):
        try:
            if "mf-ep16-batch.py" in " ".join(p.info.get("cmdline") or []):
                return True
        except Exception:
            continue
    return False


def log(msg: str) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def main() -> None:
    target = len(target_samples())
    log(f"struct 衔接器启动：等 struct_eqtable 覆盖 ≥{target} 且无批跑进程")
    rounds = 0
    while True:
        cov = coverage("struct_eqtable")
        alive = batch_alive()
        log(f"struct 覆盖 {cov}/{target} | 批跑存活={alive}")
        if cov >= target and not alive:
            log("✅ struct 已补齐 → 重跑流水线 B1-B8")
            break
        if not alive and cov < target:
            rounds += 1
            if rounds >= 3:
                log(f"⚠️ 批跑进程已退出但只有 {cov}/{target} —— 需人工介入，退出")
                sys.exit(2)
        else:
            rounds = 0
        time.sleep(CHECK)

    r = subprocess.run([PY, PIPELINE, "--article-id", ARTICLE],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = r.stdout or ""
    log("流水线重跑结果:\n" + "\n".join(out.splitlines()[-11:]))

    # 判定 B4 是否已 ok
    ok_b4 = "B4 coverage  ✅" in out or "B4 coverage ✅" in out
    if ok_b4:
        log("🎯 B4 已过 —— 现在可以签 B9 真人闸门了")
    else:
        log("⚠️ B4 仍未过，需看产物 pipeline/B4_coverage.json")


if __name__ == "__main__":
    main()
