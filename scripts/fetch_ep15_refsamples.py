#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ep15 参考样本：OmniDocBench 简体中文研报页跑测副本（榜单基准本身）。

许可注记：OmniDocBench README 零许可声明（与 MDPBench 同款）——
只落本地跑测副本到 data/reference_samples/omnidocbench_cn/，不进开源库。
用 chenweijie/OmniDocBench 社区转换版（image_path 为真实文件名，可与 images/ 配对）。

抽样口径（可复现）：page_attribute.language 含 simplified_chinese
且 data_source == research_report，按 image_path 字典序取前 60 页。
"""
import json
import os
import urllib.request
from pathlib import Path

BASE = "https://hf-mirror.com/datasets/chenweijie/OmniDocBench/resolve/main"
DEST = Path(r"D:/work/ocr-realtest/data/reference_samples/omnidocbench_cn")
DEST.mkdir(parents=True, exist_ok=True)
IMGS = DEST / "images"
IMGS.mkdir(parents=True, exist_ok=True)

ann_path = DEST / "OmniDocBench.json"
if not ann_path.exists() or ann_path.stat().st_size < 1_000_000:
    print("downloading annotations (65MB) ...", flush=True)
    urllib.request.urlretrieve(f"{BASE}/OmniDocBench.json", ann_path)
ann = json.loads(ann_path.read_text(encoding="utf-8"))
print(f"pages: {len(ann)}", flush=True)

picked = []
for p in ann:
    pi = p.get("page_info", {})
    pa = pi.get("page_attribute", {})
    lang = str(pa.get("language", ""))
    ds = str(pa.get("data_source", ""))
    if "simplified_chinese" in lang and ds == "research_report":
        ip = pi.get("image_path", "")
        texts = [d.get("text", "") for d in p.get("layout_dets", []) if isinstance(d, dict)]
        joined = "".join(t for t in texts if isinstance(t, str))
        picked.append((ip, joined))
picked.sort(key=lambda x: x[0])  # deterministic order
print(f"simplified_chinese research_report pages: {len(picked)}", flush=True)

TARGET = 60
gt = {}
ok = 0
for ip, joined in picked[:TARGET]:
    name = os.path.basename(ip)
    out = IMGS / name
    if not (out.exists() and out.stat().st_size > 1000):
        try:
            urllib.request.urlretrieve(f"{BASE}/images/{name}", out)
        except Exception as e:
            print(f"skip {name}: {e}", flush=True)
            continue
    gt[name] = joined
    ok += 1
    print(f"[{ok}] {name}  gt_len={len(joined)}", flush=True)

(DEST / "gt.json").write_text(json.dumps(gt, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"DONE, images on disk: {ok}, gt entries: {len(gt)}")
