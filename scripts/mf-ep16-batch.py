"""mf-ep16 批跑（checkpoint 断点续跑 + 埋点）。

口径：SCORING.md（cer-v1@2 / teds@1）；运行协议进 EPISODE.json。
原则：失败格记 error 不中断；已完成格跳过（断点续跑）；每格落 cells/。
"""
from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path

BASE = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
SAMPLES = Path(r"D:/work/ocr-realtest/ocr-bench/samples")
CELLS = BASE / "cells"
CELLS.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location(
    "adapters", Path(__file__).resolve().parent / "mf-ep16-adapters.py")
ad = importlib.util.module_from_spec(spec)
sys.modules["adapters"] = ad
spec.loader.exec_module(ad)

spec2 = importlib.util.spec_from_file_location(
    "score", Path(__file__).resolve().parent / "mf-ep16-score.py")
sc = importlib.util.module_from_spec(spec2)
sys.modules["score"] = sc
spec2.loader.exec_module(sc)


# mf-ep16 样本清单（中文常见表格；SROIE 仅 CER 口径）
def load_queue() -> list[tuple[str, str]]:
    """返回 [(sample_id, img_path)]，已含 PubTabNet/控制组/中文无线/自造票据。"""
    plan = json.loads((BASE / "samples_plan.json").read_text(encoding="utf-8"))
    queue: list[tuple[str, str]] = []
    for sid in plan.get("pubtabnet_paper", []) + plan.get("cn_borderless", []):
        img = SAMPLES / sid / "img.png"
        if img.exists():
            queue.append((sid, str(img)))
    for sid in sorted(d.name for d in SAMPLES.iterdir()
                      if d.is_dir() and d.name.startswith("ctrl_")):
        queue.append((sid, str(SAMPLES / sid / "img.png")))
    return queue


# 引擎→解释器映射（transformers 版本冲突，ep15 实测必须分环境）
INTERP = {
    "glmocr": r"C:/Users/Frank/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe",
    "hunyuanocr": r"C:/Users/Frank/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe",
    "deepseek_ocr": r"D:/work/ocr-realtest/.venv-ep15ds/Scripts/python.exe",
}
SUBPROC_ENGINES = set(INTERP)


def run_one_subprocess(engine: str, img: str) -> dict:
    """VLM 引擎走子进程（对应解释器，规避 transformers 版本冲突）。"""
    import subprocess
    code = (
        "import importlib.util,sys,json;"
        "spec=importlib.util.spec_from_file_location('adapters',"
        "'D:/work/ocr-realtest/scripts/mf-ep16-adapters.py');"
        "ad=importlib.util.module_from_spec(spec);sys.modules['adapters']=ad;spec.loader.exec_module(ad);"
        f"r=ad.run_engine('{engine}', r'{img}');"
        "print('JSON_OUT:'+json.dumps(r, ensure_ascii=False))"
    )
    r = subprocess.run([INTERP[engine], "-c", code], capture_output=True,
                       text=True, timeout=1800)
    for line in r.stdout.splitlines():
        if line.startswith("JSON_OUT:"):
            return json.loads(line[len("JSON_OUT:"):])
    return {"text": "", "confidence": 0.0, "table_html": "",
            "error_type": f"subprocess:{r.stderr[-120:] if r.stderr else 'no_output'}"}


def run_one(engine: str, sample_id: str, img: str) -> dict:
    """单格跑测：识别 + 埋点 + 判分 + 落盘。翻车不抛（记 error）。"""
    t0 = time.time()
    if engine in SUBPROC_ENGINES:
        out = run_one_subprocess(engine, img)
    else:
        out = ad.run_engine(engine, img)
    wall = round(time.time() - t0, 3)
    gt_html = ""
    for cand in ("gt_table.html", "gt.txt"):
        p = SAMPLES / sample_id / cand
        if p.exists():
            gt_html = p.read_text(encoding="utf-8", errors="replace")
            break
    s = sc.score_one(sample_id, gt_html if "<table" in gt_html else out.get("table_html", ""), out.get("table_html", ""))
    return {
        "sample_id": sample_id,
        "engine": engine,
        "teds": s.teds,
        "cer": s.cer,
        "excluded": s.excluded,
        "error_type": out.get("error_type", "") or s.error_type,
        "wall_s": wall,
        "pred_text": out.get("text", "")[:2000],
        "pred_html": out.get("table_html", "")[:8000],
    }


def run_batch_subprocess(engine: str, jobs: list[tuple[str, str]]) -> None:
    """VLM 引擎批量子进程：一次加载模型跑完全部格（每格重载浪费数小时）。"""
    import subprocess
    job_json = json.dumps([{"sample_id": sid, "img": img} for sid, img in jobs])
    code = f"""
import importlib.util, sys, json
spec = importlib.util.spec_from_file_location('adapters', 'D:/work/ocr-realtest/scripts/mf-ep16-adapters.py')
ad = importlib.util.module_from_spec(spec); sys.modules['adapters'] = ad; spec.loader.exec_module(ad)
jobs = json.loads({json.dumps(job_json)})
for j in jobs:
    r = ad.run_engine('{engine}', j['img'])
    print('CELL::' + j['sample_id'] + '::' + json.dumps(r, ensure_ascii=False), flush=True)
"""
    proc = subprocess.Popen([INTERP[engine], "-c", code], stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True)
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parent))
    for line in proc.stdout:
        if line.startswith("CELL::"):
            _, sample_id, payload = line.split("::", 2)
            rec = {"sample_id": sample_id, "engine": engine, **json.loads(payload)}
            t = score_cell(sample_id, rec)
            rec.update(t)
            (CELLS / f"{engine}__{sample_id}.json").write_text(
                json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[batch] {engine} × {sample_id}: {rec['error_type'] or 'TEDS=' + str(rec['teds'])}", flush=True)
    proc.wait()


def score_cell(sample_id: str, out: dict) -> dict:
    gt_html = ""
    for cand in ("gt_table.html", "gt.txt"):
        pp = SAMPLES / sample_id / cand
        if pp.exists():
            gt_html = pp.read_text(encoding="utf-8", errors="replace")
            break
    sres = sc.score_one(sample_id, gt_html if "<table" in gt_html else out.get("table_html", ""),
                        out.get("table_html", ""))
    return {"teds": sres.teds, "cer": sres.cer, "excluded": sres.excluded,
            "error_type": out.get("error_type", "") or sres.error_type}


def main() -> None:
    import os as _os
    _sel = _os.environ.get("ENGINES", "").strip()
    engines = ([x.strip() for x in _sel.split(",") if x.strip()] if _sel else
               ["rapid_table", "paddleocr", "struct_eqtable", "paddleocr_vl",
                "glmocr", "hunyuanocr", "deepseek_ocr"])
    queue = load_queue()
    print(f"样本 {len(queue)} 张 × 引擎 {len(engines)} 个 = {len(queue) * len(engines)} 格")
    done = 0
    for engine in engines:
        if engine in SUBPROC_ENGINES:
            jobs = [(sid, img) for sid, img in queue
                    if not (CELLS / f"{engine}__{sid}.json").exists()]
            if jobs:
                print(f"=== {engine} 批量子进程 {len(jobs)} 格（一次加载）===")
                run_batch_subprocess(engine, jobs)
            done += len(queue) - len(jobs)
            continue
        for sample_id, img in queue:
            cell = CELLS / f"{engine}__{sample_id}.json"
            if cell.exists():
                done += 1
                continue
            rec = run_one(engine, sample_id, img)
            cell.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[{done + 1}] {engine} × {sample_id}: {rec['error_type'] or 'TEDS=' + str(rec['teds'])}")
            done += 1
    print(f"批跑完成：{done} 格落 cells/")


if __name__ == "__main__":
    main()
