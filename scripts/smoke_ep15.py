#!/usr/bin/env python
"""smoke_ep15.py — ep15 国产双旗舰迷你冒烟：单图 × 2 引擎全链（先单图验推理链+GT 口径，再放量）。

链路验证目标：参考样本取图 → 引擎推理 → 输出文本 → 与 GT 对 CER（cer-v1=(S+D+I)/N，Levenshtein）。
  引擎 A DeepSeek-OCR-2（transformers trust_remote_code 官方 infer()，CPU 补丁，bf16）
  引擎 B HunyuanOCR 1.5（transformers HunYuanVLForConditionalGeneration，bf16）

口径（冒烟版）：全文转写纯文本 prompt，与 data/reference_samples/<src>/gt.json 的全文 GT 对 CER；
全量跑测的官方 prompt（markdown/版式）与文本规范化口径另行定稿。
引擎身份只认模型 config.json：DeepSeek-OCR-2=deepseek_vl_v2，HunyuanOCR=hunyuan_vl。
原始输出落 data/ep15_raw/<engine>/<文件名>.txt（支持不重推理改口径重判）。

用法：python scripts/smoke_ep15.py [--engine both|deepseek|hunyuan] [--n 1]
      [--only <图像文件名>] [--src omnidocbench_cn|mdpbench|xfund_zh] [--max-new-tokens 8192]
"""
from __future__ import annotations

import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "data", "reference_samples")
RAW = os.path.join(ROOT, "data", "ep15_raw")
MODEL_ROOT = r"D:/models/models/ocr/ep15-cn"
DS_DIR = os.path.join(MODEL_ROOT, "DeepSeek-OCR-2")
HY_DIR = os.path.join(MODEL_ROOT, "HunyuanOCR")

PROMPT_DS = "<image>\nFree OCR. "  # 官方支持模式之一：纯文本转写
PROMPT_HY = "提取文档图片中正文的所有信息，按阅读顺序输出纯文本。"


def cer(pred: str, gt: str) -> float:
    """字错率 = (S+D+I)/N（Levenshtein）——cer-v1 口径，与 smoke_ep14 一致。"""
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


def pick_samples(src: str, n: int, only: str | None) -> list[tuple[str, str, str]]:
    """从参考副本取样本：(文件名, 图路径, GT)。gt.json = {文件名: 全文GT}。"""
    gt_p = os.path.join(REF, src, "gt.json")
    gts = json.load(open(gt_p, encoding="utf-8"))
    img_dir = os.path.join(REF, src, "images")
    out = []
    for name in sorted(gts):
        if only and name != only:
            continue
        img = os.path.join(img_dir, name)
        if os.path.isfile(img):
            out.append((name, img, gts[name]))
        if len(out) >= n:
            break
    return out


def save_raw(engine: str, name: str, text: str) -> None:
    d = os.path.join(RAW, engine)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, name + ".txt"), "w", encoding="utf-8") as f:
        f.write(text)


def report(engine: str, samples, preds_times) -> None:
    for (name, _, gt), (pred, t) in zip(samples, preds_times):
        c = cer(pred, gt)
        print(f"  [{engine}] {name}  CER={c:.4f}  {t:.1f}s  gt={len(gt)}字  预览: {pred[:60]!r}")


def _from_pretrained_compat(loader, path, **kw):
    """transformers 4.x 认 torch_dtype、5.x 认 dtype——两边兼容加载。"""
    import torch
    try:
        return loader(path, dtype=torch.bfloat16, **kw)
    except TypeError:
        return loader(path, torch_dtype=torch.bfloat16, **kw)


def smoke_deepseek(samples, max_new_tokens: int) -> None:
    """引擎 A：DeepSeek-OCR-2 —— 官方 model.infer()，CPU 适配（Tensor.cuda 补丁 + autocast 自动降级）。
    注：远程建模代码只兼容 transformers 4.46.x（LlamaFlashAttention2），须用 .venv-ep15ds 跑。"""
    print("\n=== 引擎 A：DeepSeek-OCR-2（transformers trust_remote_code · CPU）===")
    import torch
    from transformers import AutoModel, AutoTokenizer
    torch.Tensor.cuda = lambda self, *a, **k: self  # CPU 补丁：官方 infer 硬编码 .cuda()
    t0 = time.time()
    tokenizer = AutoTokenizer.from_pretrained(DS_DIR, trust_remote_code=True)
    model = _from_pretrained_compat(AutoModel.from_pretrained, DS_DIR,
                                    trust_remote_code=True, use_safetensors=True)
    model = model.eval()
    print(f"加载 {time.time()-t0:.1f}s（dtype=bfloat16, device=cpu）")
    results = []
    print("（官方 infer() 内建 max_new_tokens=8192 固定值，--max-new-tokens 对本引擎不生效）")
    for name, img, _ in samples:
        t = time.time()
        out_dir = os.path.join(RAW, "deepseek", "_work")
        pred = model.infer(tokenizer, prompt=PROMPT_DS, image_file=img,
                           output_path=out_dir, base_size=1024, image_size=768,
                           crop_mode=True, save_results=False, eval_mode=True)
        pred = (pred or "").strip()
        save_raw("deepseek", name, pred)
        results.append((pred, time.time() - t))
    report("deepseek", samples, results)


def smoke_hunyuan(samples, max_new_tokens: int) -> None:
    """引擎 B：HunyuanOCR 1.5 —— HunYuanVLForConditionalGeneration（transformers ≥5.13）。"""
    print("\n=== 引擎 B：HunyuanOCR 1.5（transformers · CPU）===")
    import torch
    from transformers import AutoProcessor, HunYuanVLForConditionalGeneration
    t0 = time.time()
    processor = AutoProcessor.from_pretrained(HY_DIR, trust_remote_code=True, use_fast=False)
    model = HunYuanVLForConditionalGeneration.from_pretrained(
        HY_DIR, dtype=torch.bfloat16, device_map="cpu", trust_remote_code=True).eval()
    print(f"加载 {time.time()-t0:.1f}s（dtype=bfloat16, device=cpu）")
    results = []
    for name, img, _ in samples:
        t = time.time()
        messages = [{"role": "user", "content": [
            {"type": "image", "image": img},
            {"type": "text", "text": PROMPT_HY},
        ]}]
        inputs = processor.apply_chat_template(
            messages, add_generation_prompt=True, tokenize=True,
            return_dict=True, return_tensors="pt").to(model.device)
        with torch.inference_mode():
            out = model.generate(**inputs, max_new_tokens=max_new_tokens,
                                 do_sample=False, temperature=0.0, top_p=1.0,
                                 top_k=-1, repetition_penalty=1.08)
        pred = processor.batch_decode(
            out[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0].strip()
        save_raw("hunyuan", name, pred)
        results.append((pred, time.time() - t))
    report("hunyuan", samples, results)


def main() -> int:
    engine = "both"
    n = 1
    only = None
    src = "omnidocbench_cn"
    max_new_tokens = 8192
    argv = sys.argv
    if "--engine" in argv:
        engine = argv[argv.index("--engine") + 1]
    if "--n" in argv:
        n = int(argv[argv.index("--n") + 1])
    if "--only" in argv:
        only = argv[argv.index("--only") + 1]
    if "--src" in argv:
        src = argv[argv.index("--src") + 1]
    if "--max-new-tokens" in argv:
        max_new_tokens = int(argv[argv.index("--max-new-tokens") + 1])

    samples = pick_samples(src, n, only)
    print(f"冒烟样本 {len(samples)} 张（{src}）: {[s[0] for s in samples]}")
    if not samples:
        print("参考副本没取到样本——检查 data/reference_samples/{}".format(src))
        return 1
    if engine in ("both", "deepseek"):
        smoke_deepseek(samples, max_new_tokens)
    if engine in ("both", "hunyuan"):
        smoke_hunyuan(samples, max_new_tokens)
    print("\n冒烟完成（链路：参考样本→推理→判分 全通）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
