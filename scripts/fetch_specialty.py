#!/usr/bin/env python
"""fetch_specialty.py — 专项赛道样本抓取（公式/手写），复用 admin_io 四校验入库。

三源（2026-11-28 许可核验）：
  unimer-test  UniMER-Test（公式）Apache-2.0 —— HF zip 直载，SPE/CPE/SCE 三类抽样；
               HWE 子集来源含 HME100K（版权复杂）不入库。
  iam-line     IAM-line（手写英文行级）MIT —— HF datasets-server 行级 API。
  gnhk         GNHK（手机拍手写）CC BY 4.0 —— 地址待核，暂跳过（如实记录）。

用法：python scripts/fetch_specialty.py <source_id> [--n 每类抽样数] [--dry]
"""
from __future__ import annotations

import base64
import datetime
import io
import json
import os
import sys
import urllib.parse
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from app import admin_io  # noqa: E402

BATCH = os.environ.get("BATCH_ID") or ("bspecialty-" + datetime.datetime.now().strftime("%H%M%S"))
UA = {"User-Agent": "Mozilla/5.0 (ocr-realtest fetcher)"}


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def fetch_unimer(n_per_class: int = 30, dry: bool = False) -> list[dict]:
    """UniMER-Test：zip 下载解包。配对纪律（2026-11-29 实测核）：
       cpe/hwe 的 GT txt 逐行 ↔ 图按文件名排序（UniMERNet 官方 test.py load_data 逻辑），配对可验证 → 入库；
       spe/sce 的 GT 行数与图数不符（spe 234884 行/6762 图、sce 6522 非空/4742 图，多行公式无可判分隔符），
       配对不可靠 → 不入库（如实记录，待官方口径核实）。HWE 子集含 HME100K 来源（版权复杂）——本函数一并排除 hwe。
       实际入库类：cpe（复杂印刷公式）。
    """
    url = "https://huggingface.co/datasets/wanderkid/UniMER_Dataset/resolve/main/UniMER-Test.zip"
    cache = os.path.join(ROOT, "data", "unimer-test.zip")
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    if os.path.isfile(cache) and os.path.getsize(cache) > 100e6:
        print(f"用本地缓存 {cache}（{os.path.getsize(cache)/1e6:.1f}MB）")
        blob = open(cache, "rb").read()
    else:
        print(f"下载 UniMER-Test.zip（~147MB）… {url}")
        blob = _get(url)
        open(cache, "wb").write(blob)
        print(f"下载完成 {len(blob)/1e6:.1f}MB（已缓存），解包抽样…")
    results: list[dict] = []
    zf = zipfile.ZipFile(io.BytesIO(blob))
    names = zf.namelist()
    # 逐类：图按名排序 ↔ GT 逐行（官方 load_data）
    plan = [("cpe", "formula")]           # 配对可验证且版权干净的唯一类
    skipped = ["spe", "sce"]              # GT 配对不可验证（行数≠图数）
    print(f"入库类: {[a for a, _ in plan]}；跳过（配对不可靠）: {skipped}；跳过（版权复杂）: [hwe]")
    for cls, scene in plan:
        imgs = sorted(n for n in names if n.startswith(f"UniMER-Test/{cls}/") and n.endswith(".png"))
        gt_lines = zf.read(f"UniMER-Test/{cls}.txt").decode("utf-8", errors="replace").splitlines()
        gt_lines = [l for l in gt_lines if l.strip()]
        assert len(imgs) == len(gt_lines), f"{cls} 配对数不符 {len(imgs)} vs {len(gt_lines)}"
        for i, full in enumerate(imgs[:n_per_class]):
            gid = f"unimer_{cls}_{i:03d}"
            img = zf.read(full)
            gt = gt_lines[i].strip()
            if not dry:
                try:
                    admin_io.ingest(gid, img, gt.encode("utf-8"), scene, [],
                                    "UniMER-Test（wanderkid/UniMER_Dataset · Apache-2.0）",
                                    "import", license_evidence="HF 数据集页 License: apache-2.0（2026-11-28 核）")
                    results.append({"id": gid, "cls": cls, "ok": True})
                except Exception as e:  # noqa: BLE001
                    results.append({"id": gid, "cls": cls, "ok": False, "err": str(e)[:80]})
            else:
                results.append({"id": gid, "cls": cls, "ok": True})
        print(f"{cls}: {min(len(imgs), n_per_class)} 张（配对 {len(imgs)}/{len(gt_lines)} ✓）")
    return results


def fetch_iam(n: int = 60, dry: bool = False) -> list[dict]:
    """IAM-line：datasets-server 行级 API（同 SROIE 模式），行图 + 行文本 GT。"""
    results: list[dict] = []
    got = 0
    offset = 0
    while got < n:
        url = ("https://datasets-server.huggingface.co/rows?dataset=Teklia%2FIAM-line"
               f"&config=default&split=test&offset={offset}&length=20")
        try:
            d = json.loads(_get(url))
        except Exception as e:  # noqa: BLE001
            print(f"iam rows api @{offset} err: {e}")
            break
        rows = d.get("rows", [])
        if not rows:
            break
        for row in rows:
            if got >= n:
                break
            r = row.get("row", row)
            img_b64 = r.get("image") or (r.get("images") or [None])[0]
            text = r.get("text") or r.get("label") or r.get("transcription") or ""
            if not img_b64 or not text:
                continue
            if isinstance(img_b64, dict):
                img_b64 = img_b64.get("bytes") or img_b64.get("src", "")
            img = None
            if isinstance(img_b64, str) and img_b64.startswith("http"):
                try:
                    img = _get(img_b64)  # cached-assets URL 直载
                except Exception:  # noqa: BLE001
                    continue
            elif isinstance(img_b64, str):
                if img_b64.startswith("data:"):
                    img_b64 = img_b64.split(",", 1)[-1]
                try:
                    img = base64.b64decode(img_b64)
                except Exception:  # noqa: BLE001
                    continue
            elif isinstance(img_b64, (bytes, bytearray)):
                img = bytes(img_b64)
            if not img:
                continue
            gid = f"iam_test_{offset}_{got:03d}"
            if not dry:
                try:
                    admin_io.ingest(gid, img, text.strip().encode("utf-8"), "hand", [],
                                    "IAM-line（Teklia/IAM-line · MIT）",
                                    "import", license_evidence="okraPDF 基准文明示 MIT-licensed hosted on HF（2026-11-28 核）")
                    results.append({"id": gid, "ok": True})
                except Exception as e:  # noqa: BLE001
                    results.append({"id": gid, "ok": False, "err": str(e)[:80]})
            got += 1
        offset += 20
    print(f"iam 抓取 {got} 行")
    return results


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    source_id = sys.argv[1]
    n = 30
    dry = "--dry" in sys.argv
    if "--n" in sys.argv:
        n = int(sys.argv[sys.argv.index("--n") + 1])
    print(f"专项抓取 {source_id} n={n} dry={dry} batch={BATCH}")
    if source_id == "unimer-test":
        rs = fetch_unimer(n, dry)
    elif source_id == "iam-line":
        rs = fetch_iam(n * 2, dry)  # 行级小样本翻倍
    else:
        print(f"源 {source_id} 未实现（gnhk 地址待核）——如实跳过")
        return
    ok = sum(1 for x in rs if x.get("ok"))
    print(f"完成: {ok} 入库 / {len(rs)} 尝试")
    for x in rs[:5]:
        print(" ", x)


if __name__ == "__main__":
    main()
