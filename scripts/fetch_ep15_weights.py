#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ep15 权重下载：DeepSeek-OCR 2 + HunyuanOCR（hf-mirror 镜像，snapshot_download API）。"""
import os
from huggingface_hub import snapshot_download

os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
DEST = r"D:/models/models/ocr/ep15-cn"

for repo, folder in [
    ("deepseek-ai/DeepSeek-OCR-2", "DeepSeek-OCR-2"),
    ("tencent/HunyuanOCR", "HunyuanOCR"),
]:
    print(f"=== {repo} ===", flush=True)
    try:
        p = snapshot_download(repo_id=repo, local_dir=os.path.join(DEST, folder))
        print(f"OK -> {p}", flush=True)
    except Exception as e:
        print(f"FAIL {repo}: {e}", flush=True)
print("ALL DONE")
