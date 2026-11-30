#!/usr/bin/env python
"""fetch_source.py — 三方抓取管线（PRD v3.2 §17.3 管线② · 稳定抓取源）。

按 kb/sources.json 登记表抓取入库（调 admin_io 四校验 · 可复跑幂等）：
  python scripts/fetch_source.py icdar2019-sroie --n 30
  python scripts/fetch_source.py --list

纪律：
- 只抓 status=ready 且 redistribute=true 的源（reference_only / pending_license 拒抓）
- 无许可不入库（registry 里 license 必填）
- 图统一转 PNG；GT=词列表拼接；抽样规则记录进 meta.gen_params（可复现）
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from app import admin_io  # noqa: E402

HF_ROWS = "https://datasets-server.huggingface.co/rows"


class FetchError(Exception):
    pass


def load_registry() -> dict:
    with open(os.path.join(ROOT, "kb", "sources.json"), encoding="utf-8") as f:
        return json.load(f)


def get_source(reg: dict, sid: str) -> dict:
    for s in reg["sources"]:
        if s["id"] == sid:
            return s
    raise FetchError(f"源不在登记表：{sid}")


def fetch_hf_rows(src: dict, n: int) -> list[dict]:
    """HF datasets-server rows API：抽样前 n 行（offset=0，可复现）。"""
    ds = src["url"].rstrip("/").split("/")[-2:]
    dataset = f"{ds[0]}/{ds[1]}"
    for split in ("test", "train"):
        url = f"{HF_ROWS}?dataset={dataset}&config=default&split={split}&offset=0&length={n}"
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                d = json.loads(r.read())
            rows = [x.get("row", x) for x in d.get("rows", [])]
            if rows:
                for i, row in enumerate(rows):
                    row["_split"] = split
                    row["_offset"] = i
                return rows
        except Exception:  # noqa: BLE001  404 等 → 试下一个 split
            continue
    raise FetchError("可试的 split 都取不到行（test/train）")


def to_png(img_bytes: bytes) -> bytes:
    from PIL import Image
    im = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def ingest_sroie(src: dict, rows: list[dict], dry: bool = False, batch_id: str | None = None) -> list[dict]:
    out = []
    for row in rows:
        key = str(row.get("key") or f"{row['_split']}{row['_offset']:03d}")
        sample_id = "sroie_" + re.sub(r"[^A-Za-z0-9_-]", "_", key)[:40]
        img_url = (row.get("image") or {}).get("src", "")
        if not img_url:
            continue
        with urllib.request.urlopen(img_url, timeout=30) as r:
            img = to_png(r.read())
        words = row.get("words") or []
        gt = " ".join(str(w) for w in words).encode("utf-8")
        if not gt.strip():
            continue  # GT 纪律：空 GT 不入库
        ent = row.get("entities") or {}
        if dry:
            out.append({"sample_id": sample_id, "gt_len": len(gt), "words": len(words)})
            continue
        try:
            r = admin_io.ingest(
                sample_id=sample_id, img=img, gt=gt, scene="invoice",
                attrs=[], license_=src["license"], pipeline="import",
                source_detail=f"{src['url']} rows API（split={row['_split']}, offset={row['_offset']}）",
                gen_params={"fetch": "hf-rows-api", "split": row["_split"], "offset": row["_offset"],
                            "key": key, "entities": ent},
                note=f"三方抓取：{src['name']}", batch_id=batch_id,
                source="external", license_evidence=src.get("license_evidence") or src.get("url", ""),
            )
            out.append(r)
        except admin_io.Reject as e:
            if "重复样本" in str(e):
                out.append({"sample_id": sample_id, "skipped": "已入库"})
            else:
                raise
    return out


def ingest_pubtabnet(src: dict, rows: list[dict], dry: bool = False, batch_id: str | None = None) -> list[dict]:
    """PubTabNet_OTSL：GT = cells 单元格文本（去 <b> 等标签）按行拼接。"""
    import re as _re
    out = []
    for row in rows:
        fname = str(row.get("filename") or f"r{row['_offset']:03d}")
        sample_id = "pubtabnet_" + _re.sub(r"[^A-Za-z0-9_-]", "_", fname.replace(".png", ""))[:48]
        img_url = (row.get("image") or {}).get("src", "")
        if not img_url:
            continue
        with urllib.request.urlopen(img_url, timeout=30) as r:
            img = to_png(r.read())
        lines = []
        for cell_group in (row.get("cells") or []):
            for cell in (cell_group if isinstance(cell_group, list) else []):
                toks = cell.get("tokens") or []
                txt = "".join(toks)
                txt = _re.sub(r"<[^>]+>", "", txt).strip()
                if txt:
                    lines.append(txt)
        gt = "\n".join(lines).encode("utf-8")
        if not gt.strip():
            continue
        if dry:
            out.append({"sample_id": sample_id, "gt_len": len(gt), "cells": len(lines)})
            continue
        try:
            r = admin_io.ingest(
                sample_id=sample_id, img=img, gt=gt, scene="table",
                attrs=[], license_=src["license"], pipeline="import",
                source_detail=f"{src['url']} rows API（split={row['_split']}, offset={row['_offset']}）",
                gen_params={"fetch": "hf-rows-api", "split": row["_split"], "offset": row["_offset"],
                            "filename": fname, "rows": row.get("rows"), "cols": row.get("cols")},
                note=f"三方抓取：{src['name']}", batch_id=batch_id,
                source="external", license_evidence=src.get("license_evidence") or src.get("url", ""),
            )
            out.append(r)
        except admin_io.Reject as e:
            if "重复样本" in str(e):
                out.append({"sample_id": sample_id, "skipped": "已入库"})
            else:
                raise
    return out


HANDLERS = {
    "icdar2019-sroie": ingest_sroie,
    "pubtabnet": ingest_pubtabnet,
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("source_id", nargs="?", help="registry 里的源 id")
    ap.add_argument("--n", type=int, default=30, help="抽样行数（默认 30，可复现取前 N 行）")
    ap.add_argument("--dry", action="store_true", help="只列出将入库的样本，不落盘")
    ap.add_argument("--list", action="store_true", help="列出登记表")
    args = ap.parse_args()

    reg = load_registry()
    if args.list:
        for s in reg["sources"]:
            print(f"{s['id']:20s} {s['status']:16s} {s['license'][:28]:30s} scene={','.join(s['scene'])}")
        return 0
    if not args.source_id:
        print("用法: python scripts/fetch_source.py <source_id> [--n 30] [--dry] | --list")
        return 1

    src = get_source(reg, args.source_id)
    if src["status"] != "ready":
        print(f"拒绝抓取：{src['id']} 状态为 {src['status']}（只抓 ready；许可/分发限制见 kb/sources.json）")
        return 1
    if not src.get("redistribute"):
        print(f"拒绝抓取：{src['id']} redistribute=false（只登记引用不入仓）")
        return 1
    if src.get("fetch") != "hf-rows-api":
        print(f"该源抓取方式为 {src.get('fetch')}（manual），请按 fetch_detail 手动下载后走数据管理页上传/登记管线")
        return 1

    print(f"抓取 {src['id']}（{src['name']}）· 抽样前 {args.n} 行 · 许可 {src['license']}")
    rows = fetch_hf_rows(src, args.n)
    print(f"取到 {len(rows)} 行，开始入库（四校验）...")
    import uuid as _uuid
    batch_id = f"b-{_uuid.uuid4().hex[:10]}" if not args.dry else None
    handler = HANDLERS.get(args.source_id)
    if not handler:
        print(f"该源还没有 handler（fetch={src.get('fetch')}）：{args.source_id}")
        return 1
    results = handler(src, rows, dry=args.dry, batch_id=batch_id)
    ok = [r for r in results if "batch_id" in r or "skipped" in r or "gt_len" in r]
    for r in results[:5]:
        print(" ", json.dumps(r, ensure_ascii=False)[:140])
    print(f"完成：{len(ok)} 条（新建 {len([r for r in results if 'batch_id' in r])} · 跳过 {len([r for r in results if r.get('skipped')])}）")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except FetchError as e:
        print("抓取失败:", e)
        sys.exit(1)
