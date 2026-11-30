#!/usr/bin/env python
"""fetch_ep14.py — ep14（东南亚盲区）数据与模型准备。

数据：ThaiOCRBench（scb10x · CC BY-SA 4.0 · 2026-11-28 核）取最小 parquet 分片抽样。
      只入「转写类任务」（Full-page OCR / Text Recognition / Handwritten Content Extraction）
      的样本（图 + answer 当 GT）；VQA/图表理解类不是图-文转写对，不入库。
模型：Typhoon OCR V2 0.8B（GGUF Q4_K_M + mmproj）· OpenThai2.2-OCR-Text（ONNX 全套）。
      落 D:/models/models/ocr/ep14-sea/（模型目录惯例，不入 git）。

用法：python scripts/fetch_ep14.py data [--n 每任务抽样] | models | all
"""
from __future__ import annotations

import datetime
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from app import admin_io  # noqa: E402

MODEL_DIR = r"D:/models/models/ocr/ep14-sea"
UA = {"User-Agent": "Mozilla/5.0 (ocr-realtest ep14 fetcher)"}
BATCH = os.environ.get("BATCH_ID") or ("b-ep14-" + datetime.datetime.now().strftime("%H%M%S"))
FULL_ONLY = "--full-only" in sys.argv
# kind=full 时的分任务目标（全文页 80 · 手写 23 全 · 行级 31 全 = 134 张口径干净的全文式）
TASK_TARGET = {"fullpage": 80, "hand": 23, "text": 31, "finegrained": 0}

PARQUET_URL = ("https://huggingface.co/datasets/scb10x/ThaiOCRBench/resolve/main/"
               "data/test-00002-of-00004.parquet")  # 最小分片 194.6MB
LICENSE_EVIDENCE = "HF cardData.license: cc-by-sa-4.0（2026-11-28 api/datasets 核）"

MODELS = [
    # (url, filename)
    ("https://huggingface.co/typhoon-ai/typhoon-ocr2-0.8b-GGUF/resolve/main/typhoon-ocr2-0.8b-Q4_K_M.gguf",
     "typhoon-ocr2-0.8b-Q4_K_M.gguf"),
    ("https://huggingface.co/typhoon-ai/typhoon-ocr2-0.8b-GGUF/resolve/main/mmproj-typhoon-ocr2-0.8b-f16.gguf",
     "mmproj-typhoon-ocr2-0.8b-f16.gguf"),
    ("https://huggingface.co/iapp/OpenThai2.0-OCR-Text/resolve/main/det.onnx", "openthai22-det.onnx"),
    ("https://huggingface.co/iapp/OpenThai2.0-OCR-Text/resolve/main/rec.onnx", "openthai22-rec.onnx"),
    ("https://huggingface.co/iapp/OpenThai2.0-OCR-Text/resolve/main/rec2.onnx", "openthai22-rec2.onnx"),
]

# 转写类任务（图 + answer 可作 GT）；其他任务不入
TX_TASKS = {
    "Full-page OCR": "fullpage",
    "Text recognition": "text",
    "Fine-grained text recognition": "finegrained",
    "Handwritten content extraction": "hand",
}


def fetch_data(n_per_task: int = 20, dry: bool = False) -> list[dict]:
    """ThaiOCRBench 抽样入库（泰语转写样本 → scene=doc/thai 相关）。"""
    try:
        import pyarrow.parquet as pq
    except ImportError:
        print("需要 pyarrow：pip install pyarrow")
        return []
    import glob
    shards = sorted(glob.glob(os.path.join(ROOT, "data", "test-*.parquet")))
    if not shards:
        print("没有本地 parquet 分片——先跑 data/_dl_shards.py")
        return []
    rows = []
    for sh in shards:
        t = pq.read_table(sh)
        rows.extend(t.to_pylist())
        print(f"  {os.path.basename(sh)}: {t.num_rows} 行")
    print("总行:", len(rows))

    # 补量模式：库内已有的同类样本计入 picked（跳过不重抓）
    picked: dict[str, int] = {}
    existing = set(os.listdir(os.path.join(ROOT, "ocr-bench", "samples")))
    results: list[dict] = []
    for idx, row in enumerate(rows):
        task = (row.get("Task") or row.get("task") or row.get("task_type") or "").strip()
        if task not in TX_TASKS:
            continue
        key = TX_TASKS[task]
        # kind=full：只取「问整页文字」的（判分口径干净）；排除坐标抽取与事实问答
        if FULL_ONLY:
            q = row.get("question") or ""
            if "พิกัด" in q or not ("ทั้งหมด" in q or "อะไรอยู่บ้าง" in q or "คืออะไร" in q):
                continue
        if picked.get(key, 0) >= TASK_TARGET.get(key, n_per_task):
            continue
        img = row.get("image") or row.get("img")
        if isinstance(img, dict):
            img = img.get("bytes")
        gt = row.get("answer") or row.get("text") or row.get("gt") or ""
        if not img or not isinstance(gt, str) or not gt.strip():
            continue
        gid = f"thai_{key}_{idx:04d}"
        if gid in existing:
            picked[key] = picked.get(key, 0) + 1  # 已入库：计入目标数，跳过
            continue
        scene = "hand" if key == "hand" else "doc"
        if not dry:
            try:
                attrs = ["handwriting"] if key == "hand" else ["mixedlang"]  # 合法属性字典（admin_io.ATTRS）
                admin_io.ingest(gid, bytes(img), gt.strip().encode("utf-8"), scene,
                                attrs,
                                "ThaiOCRBench（scb10x · CC BY-SA 4.0）",
                                "import", license_evidence=LICENSE_EVIDENCE,
                                note=f"thaiocrbench/{key}")
                results.append({"id": gid, "ok": True})
                picked[key] = picked.get(key, 0) + 1
            except Exception as e:  # noqa: BLE001
                results.append({"id": gid, "ok": False, "err": str(e)[:80]})
        else:
            picked[key] = picked.get(key, 0) + 1
    print("抽样计数:", picked)
    errs = [x for x in results if not x.get("ok")]
    for e in errs[:5]:
        print("  ERR", e)
    return results


def fetch_models() -> None:
    os.makedirs(MODEL_DIR, exist_ok=True)
    for url, name in MODELS:
        dst = os.path.join(MODEL_DIR, name)
        if os.path.isfile(dst) and os.path.getsize(dst) > 1e6:
            print(f"已有 {name}（{os.path.getsize(dst)/1e6:.1f}MB）跳过")
            continue
        print(f"下载 {name} …")
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=1800) as r, open(dst, "wb") as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
        print(f"  完成 {os.path.getsize(dst)/1e6:.1f}MB → {dst}")


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    n = 20
    if "--n" in sys.argv:
        n = int(sys.argv[sys.argv.index("--n") + 1])
    dry = "--dry" in sys.argv
    print(f"ep14 准备 {what} n={n} dry={dry} batch={BATCH}")
    if what in ("data", "all"):
        rs = fetch_data(n, dry)
        print(f"data: {sum(1 for x in rs if x.get('ok'))} 入库 / {len(rs)} 尝试")
    if what in ("models", "all"):
        fetch_models()
        print("models done")


if __name__ == "__main__":
    main()
