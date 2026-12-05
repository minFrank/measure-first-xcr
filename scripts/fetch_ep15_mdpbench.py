#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ep15 参考样本：MDPBench 模糊摄影页跑测副本。

许可注记：MDPBench README 零许可声明——只落本地跑测副本到
data/reference_samples/mdpbench/，不进开源库（稿内注明商用限制）。
源：Delores-Lin/MDPBench（HF 镜像 hf-mirror），标注兼容 OmniDocBench。

抽样口径（可复现）：图名含 _blur（= 模糊摄影成像条件），按语言优先级
简体中文→英文→繁体中文→日文 取前 50（同语言内按 image_path 字典序）。
"""
import json
import os
import urllib.request
from pathlib import Path

BASE = "https://hf-mirror.com/datasets/Delores-Lin/MDPBench/resolve/main/MDPBench_img_public"
DEST = Path(r"D:/work/ocr-realtest/data/reference_samples/mdpbench")
IMGS = DEST / "images"
IMGS.mkdir(parents=True, exist_ok=True)

ann = json.loads((DEST / "MDPBench_public.json").read_text(encoding="utf-8"))
print(f"pages: {len(ann)}", flush=True)

LANG_RANK = {"simplified_chinese": 0, "english": 1, "Traditional-Chinese": 2, "Japanese": 3}

cand = []
for p in ann:
    pi = p.get("page_info", {})
    pa = pi.get("page_attribute", {})
    lg = str(pa.get("language", ""))
    ip = str(pi.get("image_path", ""))
    if "_blur" not in ip:
        continue
    if lg not in LANG_RANK:
        continue
    texts = [d.get("text", "") for d in p.get("layout_dets", []) if isinstance(d, dict)]
    joined = "".join(t for t in texts if isinstance(t, str))
    cand.append((LANG_RANK[lg], ip, lg, joined))

cand.sort(key=lambda x: (x[0], x[1]))  # deterministic: lang priority then filename
print("blur candidates (zh/en/trad/ja):", len(cand), flush=True)

TARGET = 50
gt = {}
meta = {}
ok = 0
for rank, ip, lg, joined in cand[:TARGET]:
    name = os.path.basename(ip)
    out = IMGS / name
    if not (out.exists() and out.stat().st_size > 1000):
        try:
            urllib.request.urlretrieve(f"{BASE}/{name}", out)
        except Exception as e:
            print(f"skip {name}: {e}", flush=True)
            continue
    gt[name] = joined
    meta[name] = {"language": lg, "condition": "blur_photo"}
    ok += 1
    print(f"[{ok}] {lg} {name}  gt_len={len(joined)}", flush=True)

(DEST / "gt.json").write_text(json.dumps(gt, ensure_ascii=False, indent=1), encoding="utf-8")
(DEST / "ref_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
from collections import Counter
print("lang breakdown:", Counter(m["language"] for m in meta.values()))
print(f"DONE, images on disk: {ok}, gt entries: {len(gt)}")
