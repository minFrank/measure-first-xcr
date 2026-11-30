#!/usr/bin/env python
"""smoke_ep14.py — ep14 迷你冒烟（12-3 决策点依据）：3 张泰语图 × 2 引擎全链。

链路验证目标：样本库取图 → 引擎推理 → 输出文本 → 与 GT 对 CER（判分）。
  引擎 A Typhoon OCR 2 0.8B（llama-cpp-python + mmproj，GGUF Q4_K_M）
  引擎 B OpenThai2.2-OCR-Text（onnxruntime：det 出框 + rec 识别两段式）

用法：python scripts/smoke_ep14.py [--n 3]
"""
from __future__ import annotations

import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, "ocr-bench", "samples")
MODEL_DIR = r"D:/models/models/ocr/ep14-sea"
PROMPT = ("Transcribe this document page to plain text. "
          "Output only the text content in reading order.")


def cer(pred: str, gt: str) -> float:
    """字符错误率 = (S+D+I)/N（Levenshtein）——判据口径与 cer-v1 一致。"""
    p, g = pred.strip(), gt.strip()
    if not g:
        return 1.0 if p else 0.0
    prev = list(range(len(g) + 1))
    for i, pc in enumerate(p, 1):
        cur = [i] + [0] * len(g)
        for j, gc in enumerate(g, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (pc != gc))
        prev = cur
    return prev[-1] / len(g)


def pick_samples(n: int, only: str | None = None, sids_file: str | None = None) -> list[tuple[str, str, str]]:
    """从库里取 n 张泰语样本：(id, 图路径, GT)。only=指定单张；sids_file=按清单取（口径分层后用）。"""
    out = []
    want = None
    if sids_file:
        import json
        want = set(json.load(open(sids_file, encoding="utf-8")))
    for sid in sorted(os.listdir(SAMPLES)):
        if want is not None and sid not in want:
            continue
        if not sid.startswith("thai_"):
            continue
        if only and sid != only:
            continue
        d = os.path.join(SAMPLES, sid)
        img = os.path.join(d, "img.png")
        if not os.path.isfile(img):
            img = os.path.join(d, "img.jpg")
        gt_p = os.path.join(d, "gt.txt")
        if os.path.isfile(img) and os.path.isfile(gt_p):
            out.append((sid, img, open(gt_p, encoding="utf-8").read()))
        if len(out) >= n:
            break
    return out


def smoke_typhoon(samples) -> None:
    from llama_cpp import Llama
    from llama_cpp.llama_chat_format import MTMDChatHandler as LlavaChatHandler
    print("\n=== 引擎 A：Typhoon OCR 2 0.8B（llama-cpp-python）===")
    t0 = time.time()
    handler = LlavaChatHandler(clip_model_path=os.path.join(MODEL_DIR, "mmproj-typhoon-ocr2-0.8b-f16.gguf"))
    llm = Llama(model_path=os.path.join(MODEL_DIR, "typhoon-ocr2-0.8b-Q4_K_M.gguf"),
                chat_handler=handler, n_ctx=8192, n_threads=os.cpu_count(), verbose=False)
    print(f"加载 {time.time()-t0:.1f}s")
    for sid, img, gt in samples:
        t = time.time()
        res = llm.create_chat_completion(messages=[{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"file://{img}"}},
                {"type": "text", "text": PROMPT},
            ],
        }])
        pred = (res["choices"][0]["message"]["content"] or "").strip()
        c = cer(pred, gt)
        print(f"  [{sid}] CER={c:.4f}  {time.time()-t:.1f}s  预览: {pred[:60]!r}")
    del llm


def smoke_openthai(samples) -> None:
    """引擎 B：OpenThai2.2-OCR-Text 全链（官方 runtime/line_engine 一键识别 → CER）。"""
    print("\n=== 引擎 B：OpenThai2.2-OCR-Text（onnxruntime + 官方 line_engine）===")
    sys.path.insert(0, MODEL_DIR)
    from runtime.line_engine import _worker_init, _worker_read  # 官方 runtime 包导入（det→切行→rec→泰语规范化）
    _worker_init(MODEL_DIR, 1)  # 官方进程池初始化入口（加载 det+rec+dict）
    for sid, img, gt in samples:
        t = time.time()
        png = open(img, "rb").read()
        r = _worker_read(png)  # 官方一键识别
        pred = r["text"]
        c = cer(pred, gt)
        print(f"  [{sid}] CER={c:.4f}  {time.time()-t:.1f}s  conf={r.get('confidence')}  预览: {pred[:60]!r}")


def smoke_typhoon(samples) -> None:
    """引擎 A：Typhoon OCR 2 0.8B（transformers 本地 · AutoModelForImageTextToText）。"""
    print("\n=== 引擎 A：Typhoon OCR 2 0.8B（transformers 本地推理）===")
    import torch
    from PIL import Image
    from transformers import AutoModelForImageTextToText, AutoProcessor
    model_dir = os.path.join(MODEL_DIR, "typhoon")
    t0 = time.time()
    model = AutoModelForImageTextToText.from_pretrained(model_dir, dtype=torch.float32, device_map="cpu")
    processor = AutoProcessor.from_pretrained(model_dir)
    model.eval()
    print(f"加载 {time.time()-t0:.1f}s")
    from typhoon_ocr2 import PARSE_PROMPT, parse_elements  # 官方版式解析 prompt + 解析器
    for sid, img, gt in samples:
        t = time.time()
        messages = [{"role": "user", "content": [
            {"type": "image", "image": Image.open(img).convert("RGB")},
            {"type": "text", "text": PARSE_PROMPT},
        ]}]
        inputs = processor.apply_chat_template(
            messages, add_generation_prompt=True, tokenize=True,
            return_dict=True, return_tensors="pt")
        with torch.no_grad():
            out = model.generate(**inputs, max_new_tokens=4096)
        raw = processor.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()
        os.makedirs(os.path.join(ROOT, "data", "typhoon_raw"), exist_ok=True)
        open(os.path.join(ROOT, "data", "typhoon_raw", sid + ".txt"), "w", encoding="utf-8").write(raw)
        # 剥 markdown 围栏后再解析（模型会包 ```json … ```）
        cleaned = raw.strip()
        if "```" in cleaned:
            parts = cleaned.split("```")
            for part in parts:
                part = part.strip()
                if part.startswith("json"):
                    part = part[4:].strip()
                if part.startswith("[") or part.startswith("{"):
                    cleaned = part
                    break
        # 解析链（口径固化）：json_repair 修复生成瑕疵 → parse_elements 抽文本
        try:
            from json_repair import repair_json
            elems = parse_elements(repair_json(cleaned))
            pred = "\n".join(e.get("text", "") for e in elems if e.get("text"))
        except Exception:
            pred = raw  # 解析失败按原文判分（如实）
        c = cer(pred, gt)
        print(f"  [{sid}] CER={c:.4f}  {time.time()-t:.1f}s  预览: {pred[:60]!r}")


def smoke_typhoon_blocker() -> None:
    print("\n=== 引擎 A：Typhoon OCR 2 0.8B —— 推理环境 BLOCKER（如实记录）===")
    print("  尝试记录：llama-cpp-python 0.3.38 预编译 wheel CPU 指令非法（0xc000001d）；")
    print("  0.3.2 wheel 指令兼容但不认新 GGUF 格式（版本死锁）；Ollama 0.40 无 --image 入口、")
    print("  API images 路径 500（Modelfile 无 mmproj 挂载命令）。模型文件就绪（GGUF 734MB 已落盘），")
    print("  待选路线：A 装 torch+transformers 跑 safetensors 原生 / B 找 llama.cpp 官方二进制。")


def main():
    n = 3
    only = None
    if "--n" in sys.argv:
        n = int(sys.argv[sys.argv.index("--n") + 1])
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1]
    sids_file = None
    if "--sids-file" in sys.argv:
        sids_file = sys.argv[sys.argv.index("--sids-file") + 1]
    samples = pick_samples(10**6 if sids_file else n, only, sids_file)
    print(f"冒烟样本 {len(samples)} 张: {[s[0] for s in samples]}")
    if not samples:
        print("库里没有 thai_fullpage_ 样本——先跑 scripts/fetch_ep14.py data")
        return 1
    smoke_typhoon(samples)   # 引擎 A：transformers 本地
    smoke_openthai(samples)  # 引擎 B：onnxruntime 全链
    print("\n冒烟完成（链路：样本库→推理→判分 全通）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
