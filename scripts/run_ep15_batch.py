#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""run_ep15_batch.py — ep15 批量推理（断点续跑；判分由 score_ep15.py 单独做，口径可后定）。

必须按引擎用对应解释器（transformers 版本冲突，实测过）：
  DeepSeek-OCR-2： .venv-ep15ds/Scripts/python.exe scripts/run_ep15_batch.py --engine deepseek --prompt-mode plain --allow-busy
  HunyuanOCR 1.5： python scripts/run_ep15_batch.py --engine hunyuan --prompt-mode plain --allow-busy

prompt 口径（待拍板，默认 plain=冒烟同款）：
  plain    —— 纯文本全页转写（DS: 'Free OCR.'；HY: 按阅读顺序输出纯文本）
  official —— 官方模式（DS: <|grounding|> markdown；HY: markdown+html表+latex，忽略页眉页脚）
原始输出：plain → data/ep15_raw/<engine>/（与冒烟同目录，已跑过的自动跳过）
          official → data/ep15_raw/<engine>_official/
每张落一行 data/ep15_results/batch_log.jsonl（含耗时，供全量时间外推修正）。
长跑纪律：本机常驻占 CPU —— 排空闲跑，或显式 --allow-busy 并向用户声明耗时不可横比。
"""
from __future__ import annotations

import importlib.metadata
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "data", "reference_samples")
RAW = os.path.join(ROOT, "data", "ep15_raw")
LOG = os.path.join(ROOT, "data", "ep15_results", "batch_log.jsonl")
MODEL_ROOT = r"D:/models/models/ocr/ep15-cn"

PROMPTS = {
    "plain": {
        "deepseek": "<image>\nFree OCR. ",
        "hunyuan": "提取文档图片中正文的所有信息，按阅读顺序输出纯文本。",
    },
    "official": {
        "deepseek": "<image>\n<|grounding|>Convert the document to markdown. ",
        "hunyuan": ("提取文档图片中正文的所有信息用markdown格式表示，其中页眉、页脚部分忽略，"
                    "表格用html格式表达，文档中公式用latex格式表示，按照阅读顺序组织进行解析。"),
    },
}
TF_REQ = {"deepseek": ("4.46", "<5"), "hunyuan": ("5.13", ">=5.13")}


def check_env(engine: str) -> str:
    v = importlib.metadata.version("transformers")
    lo, bound = TF_REQ[engine]
    ok = (bound == "<5" and v.startswith("4.46")) or (bound.startswith(">=") and tuple(map(int, v.split(".")[:2])) >= tuple(map(int, lo.split("."))))
    print(f"transformers={v}（{engine} 要求 {bound.startswith('>=') and '>= ' + lo or '4.46.x'}）→ {'OK' if ok else '版本不符，退出'}")
    if not ok:
        raise SystemExit(2)
    return v


def build_queue(src_sel: str, n: int, only: str | None, out_dir: str, list_file: str | None = None) -> list:
    queue = []
    # --list 清单模式：data/ep15_sample_150.txt（每行 path<TAB>标签）
    # path 形如 samples/<sid>（主库）或 <src>/images/<name>（参考副本）——混合路径分层抽样
    if list_file:
        ROOTP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for ln in open(list_file, encoding="utf-8"):
            ln = ln.strip()
            if not ln:
                continue
            path = ln.split("\t")[0]
            if path.startswith("samples/"):
                sid = path.split("/", 1)[1]
                img_dir = os.path.join(ROOTP, "ocr-bench", "samples", sid)
                img = next((os.path.join(img_dir, f) for f in os.listdir(img_dir)
                            if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))), None)
                name = sid
            else:
                src, _, nm = path.partition("/images/")
                img = os.path.join(ROOTP, "data", "reference_samples", src, "images", nm)
                name = nm
            if not img or not os.path.isfile(img):
                print("  [skip] 图缺失:", path)
                continue
            out = os.path.join(out_dir, name + ".txt")
            if os.path.isfile(out) and os.path.getsize(out) > 0:
                continue
            queue.append((path, name, img))
        return queue
    srcs = ("omnidocbench_cn", "mdpbench", "xfund_zh") if src_sel == "all" else (src_sel,)
    for src in srcs:
        gt = json.load(open(os.path.join(REF, src, "gt.json"), encoding="utf-8"))
        img_dir = os.path.join(REF, src, "images")
        # 选样口径：--n = 每源等距系统抽样（确定性、可复现，覆盖全排序列），
        # 先定目标集再滤已产出——断点续跑不漂移目标集。
        names = [nm for nm in sorted(gt)
                 if (not only or nm == only) and os.path.isfile(os.path.join(img_dir, nm))]
        if only or n >= len(names):
            picked = names
        else:
            step = len(names) / n
            picked = [names[int(i * step)] for i in range(n)]
        for name in picked:
            out = os.path.join(out_dir, name + ".txt")
            if os.path.isfile(out) and os.path.getsize(out) > 0:
                continue  # 断点续跑：已产出跳过
            queue.append((src, name, os.path.join(img_dir, name)))
    return queue


def run_deepseek(queue, prompt: str, out_dir: str, max_new_tokens: int) -> None:
    import torch
    from transformers import AutoModel, AutoTokenizer
    ds_dir = os.path.join(MODEL_ROOT, "DeepSeek-OCR-2")
    torch.Tensor.cuda = lambda self, *a, **k: self  # CPU 补丁：官方 infer 硬编码 .cuda()
    t0 = time.time()
    tokenizer = AutoTokenizer.from_pretrained(ds_dir, trust_remote_code=True)
    model = AutoModel.from_pretrained(ds_dir, trust_remote_code=True,
                                      use_safetensors=True,
                                      # transformers 4.46.x 只认 torch_dtype（dtype 会透传进 __init__ 报 TypeError，实测过）
                                      torch_dtype=torch.bfloat16).eval()
    print(f"加载 {time.time()-t0:.1f}s（bf16·CPU）")
    for src, name, img in queue:
        t = time.time()
        pred = model.infer(tokenizer, prompt=prompt, image_file=img,
                           output_path=os.path.join(out_dir, "_work"),
                           base_size=1024, image_size=768, crop_mode=True,
                           save_results=False, eval_mode=True)
        _save(out_dir, name, pred, "deepseek", src, time.time() - t)


def run_hunyuan(queue, prompt: str, out_dir: str, max_new_tokens: int) -> None:
    import torch
    from transformers import AutoProcessor, HunYuanVLForConditionalGeneration
    hy_dir = os.path.join(MODEL_ROOT, "HunyuanOCR")
    t0 = time.time()
    processor = AutoProcessor.from_pretrained(hy_dir, trust_remote_code=True, use_fast=False)
    model = HunYuanVLForConditionalGeneration.from_pretrained(
        hy_dir, dtype=torch.bfloat16, device_map="cpu", trust_remote_code=True).eval()
    print(f"加载 {time.time()-t0:.1f}s（bf16·CPU）")
    for src, name, img in queue:
        t = time.time()
        messages = [{"role": "user", "content": [
            {"type": "image", "image": img},
            {"type": "text", "text": prompt},
        ]}]
        inputs = processor.apply_chat_template(
            messages, add_generation_prompt=True, tokenize=True,
            return_dict=True, return_tensors="pt").to(model.device)
        with torch.inference_mode():
            out = model.generate(**inputs, max_new_tokens=max_new_tokens,
                                 do_sample=False, temperature=0.0, top_p=1.0,
                                 top_k=-1, repetition_penalty=1.08)
        pred = processor.batch_decode(
            out[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0]
        _save(out_dir, name, pred, "hunyuan", src, time.time() - t)


def _save(out_dir: str, name: str, pred: str, engine: str, src: str, sec: float) -> None:
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name + ".txt"), "w", encoding="utf-8", newline="") as f:
        f.write((pred or "").strip())
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"engine": engine, "src": src, "name": name,
                            "sec": round(sec, 1), "ts": round(time.time())}, ensure_ascii=False) + "\n")
    print(f"  [{engine}] {src}/{name}  {sec:.1f}s  {(pred or '')[:40]!r}", flush=True)


def main() -> int:
    argv = sys.argv
    get = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
    engine = get("--engine")
    mode = get("--prompt-mode", "plain")
    src_sel = get("--src", "all")
    n = int(get("--n", "100000"))
    only = get("--only")
    list_file = get("--list")
    max_new_tokens = int(get("--max-new-tokens", "8192"))
    dry = "--dry-run" in argv
    allow_busy = "--allow-busy" in argv

    if engine not in ("deepseek", "hunyuan"):
        print("必须指定 --engine deepseek|hunyuan（两引擎 transformers 版本冲突，分解释器各跑各的）")
        return 2
    if mode not in PROMPTS:
        print("--prompt-mode 只支持 plain|official")
        return 2
    if not dry and not allow_busy:
        print("长跑占 CPU：排空闲跑，或显式加 --allow-busy（并向用户声明耗时不可横比）")
        return 2

    out_dir = os.path.join(RAW, engine if mode == "plain" else f"{engine}_official")
    queue = build_queue(src_sel, n, only, out_dir, list_file)
    print(f"engine={engine} mode={mode} src={src_sel} 待跑 {len(queue)} 张（已产出自动跳过）")
    for src, name, img in queue[:20]:
        print("   ", src, name)
    if len(queue) > 20:
        print(f"    …… 其余 {len(queue)-20} 张")
    if dry or not queue:
        return 0

    v = check_env(engine)
    prompt = PROMPTS[mode][engine]
    print(f"prompt({mode})={prompt[:60]!r}  transformers={v}")
    if engine == "deepseek":
        run_deepseek(queue, prompt, out_dir, max_new_tokens)
    else:
        run_hunyuan(queue, prompt, out_dir, max_new_tokens)
    print(f"完成 {len(queue)} 张 → {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
