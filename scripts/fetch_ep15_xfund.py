#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ep15 参考样本：XFUND 中文表单跑测副本。

许可注记：XFUND 官方 CC BY-NC-SA 4.0（非商用）——只落本地跑测副本到
data/reference_samples/xfund_zh/，不进开源库，稿内注明非商用限制。
源：doc-analysis/XFUND v1.0 官方发布（github release zh.val）。

抽样口径（可复现）：ZH 测试集(zh.val) 全部表单，按 id 字典序。
GT 提取：document[] 各实体 text 按读取序(y 带 60px 分行 → x1)拼接。
原始实体标注一并存 labels_raw.json，供后续重derive口径（不重下图）。
"""
import json
import os
import zipfile
from pathlib import Path

DEST = Path(r"D:/work/ocr-realtest/data/reference_samples/xfund_zh")
IMGS = DEST / "images"
IMGS.mkdir(parents=True, exist_ok=True)

# unzip images
zpath = DEST / "zh.val.zip"
with zipfile.ZipFile(zpath) as z:
    names = [n for n in z.namelist() if n.lower().endswith((".jpg", ".jpeg", ".png"))]
    print("zip image entries:", len(names), flush=True)
    for n in names:
        tgt = IMGS / os.path.basename(n)
        if not (tgt.exists() and tgt.stat().st_size > 1000):
            with z.open(n) as src, open(tgt, "wb") as out:
                out.write(src.read())
print("images on disk:", len(list(IMGS.glob('*'))), flush=True)

d = json.loads((DEST / "zh.val.json").read_text(encoding="utf-8"))
docs = sorted(d["documents"], key=lambda x: x.get("id", ""))

gt = {}
meta = {}
labels_raw = {}
ok = 0
missing = 0
for doc in docs:
    did = doc.get("id", "")
    img = doc.get("img", {}) or {}
    fname = img.get("fname", "")
    ipath = IMGS / os.path.basename(fname)
    if not ipath.exists():
        missing += 1
        print(f"MISSING img for {did}: {fname}", flush=True)
        continue
    ents = doc.get("document", [])
    # reading order: y-band (60px) then x1
    def _k(e):
        b = e.get("box", [0, 0, 0, 0])
        return (int(b[1]) // 60, int(b[0]))
    ordered = sorted([e for e in ents if isinstance(e, dict) and e.get("text")], key=_k)
    text = " ".join(e["text"].strip() for e in ordered if e["text"].strip())
    gt[os.path.basename(fname)] = text
    meta[os.path.basename(fname)] = {"doc_id": did, "n_entities": len(ents)}
    labels_raw[did] = ents
    ok += 1

(DEST / "gt.json").write_text(json.dumps(gt, ensure_ascii=False, indent=1), encoding="utf-8")
(DEST / "ref_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
(DEST / "labels_raw.json").write_text(json.dumps(labels_raw, ensure_ascii=False), encoding="utf-8")
short = sum(1 for v in gt.values() if len(v.strip()) < 10)
print(f"DONE, forms paired: {ok}, missing: {missing}, gt entries: {len(gt)}, short_gt(<10): {short}")
