#!/usr/bin/env python
"""migrate_samples.py — 样本全局化迁移（PRD v3.2 §17.1 · 一次性，幂等可复跑）。

把散在三期的样本实体迁入全局库 ocr-bench/samples/<global_id>/：
  img.png · gt.txt(可缺) · meta.json
- 图 GT 成对的照迁；ep12 独有 8 张 GT 文本未随仓库留存 → gt=null、meta.gt_missing=true
- poster_01 id 冲突（ep12/ep13 不同图）→ 拆 poster_01 / poster_01_ep13
- 打标依据：GT 文本内容 + vision 识别 + ep13 manifest.category + control/SOURCES.md
  （依据写进 meta.tag_basis，不造数；许可未登记的如实写「待核」）

只写 ocr-bench/samples/，不改任何期正本。
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E11_SRC = r"D:/study/ai-jms/ai-jms-small-llm-builder/ep11-ocr"
E12_SRC = r"D:/study/ai-jms/ai-jms-small-llm-builder/ep12-ocr2"
E13 = os.path.join(ROOT, "ocr-bench", "ep13-docparse")
TARGET = os.path.join(ROOT, "ocr-bench", "samples")

# ---- 打标表（scene/attrs/note/source_detail/license）----
# scene=内容类型（PRD 17.2 字典）；attrs=成像特征；license 无登记的如实「待核」
S = "自产"
P = "待核"
ARX = "arXiv 2409.01704 PDF 页（control/SOURCES.md 记载；据 GT 内容归类）"
WEB = "真实网页 Chrome 打印（control/SOURCES.md 记载；据 GT 内容归类）"
SYN = "合成版面（control/SOURCES.md 记载「合成版面」；GT 头标注实测样例）"
E12U = "ep12 样本（ep12 无 SOURCES 登记；据内容推断，待核）"

TAG = {
    # id:            (scene,   attrs,                 note,                 source_detail, license)
    "book_01":      ("paper",  [],                    "OCR 论文正文页",     ARX, P),
    "book_02":      ("paper",  [],                    "OCR 论文图注页",     ARX, P),
    "book_03":      ("book",   [],                    "中文正文书页",       SYN, S),
    "hard_01":      ("paper",  ["hardcase"],          "论文长文密集页",     ARX, P),
    "hard_02":      ("book",   ["hardcase"],          "产品说明书",         SYN, S),
    "invoice_01":   ("invoice", [],                   "实测样例 非真实票据", SYN, S),
    "invoice_02":   ("invoice", [],                   "实测样例 非真实票据", SYN, S),
    "lc_01":        ("shot",   ["lowcontrast"],       "资讯流截图低对比版", WEB, P),
    "lc_02":        ("paper",  ["lowcontrast"],       "论文页低对比版",     ARX, P),
    "lc_03":        ("invoice", ["lowcontrast"],      "发票低对比版",       SYN, S),
    "shot_01":      ("shot",   [],                    "资讯流网页截图",     WEB, P),
    "shot_02":      ("shot",   [],                    "政府要闻页截图",     WEB, P),
    "shot_03":      ("shot",   [],                    "网页文章截图",       WEB, P),
    "skew_01":      ("paper",  ["rotation"],          "book_01 旋转版",     ARX, P),
    "skew_02":      ("paper",  ["rotation"],          "book_02 旋转版",     ARX, P),
    "skew_03":      ("table",  ["rotation"],          "table_02 旋转版",    SYN, S),
    "table_01":     ("table",  [],                    "成绩表",             SYN, S),
    "table_02":     ("table",  [],                    "开支明细表",         SYN, S),
    # ep13 合成 8 张（manifest.category 有据）
    "cn_doc_01":    ("doc",    [],                    "公文",               "本机合成（SOURCES.md）", S),
    "contract_01":  ("contract", [],                  "合同",               "本机合成（SOURCES.md）", S),
    "form_01":      ("form",   [],                    "表单",               "本机合成（SOURCES.md）", S),
    "menu_01":      ("menu",   [],                    "菜单",               "本机合成（SOURCES.md）", S),
    "mixed_01":     ("mixed",  [],                    "混合版面",           "本机合成（SOURCES.md）", S),
    "paper_01":     ("paper",  [],                    "双栏论文",           "本机合成（SOURCES.md）", S),
    "resume_01":    ("resume", [],                    "简历",               "本机合成（SOURCES.md）", S),
    "poster_01_ep13": ("poster", [],                  "海报（ep13 合成版）", "本机合成（SOURCES.md）", S),
    # ep12 独有（vision 识别 2026-11-28 有据；GT 文本未留存）
    "poster_01_ep12": ("poster", [],                  "海报·春季公开课",   E12U, P),
    "poster_02":    ("poster", [],                    "海报·社区义诊",     E12U, P),
    "lowres_01":    ("paper",  ["lowres"],            "论文页低清版",       E12U, P),
    "lowres_02":    ("shot",   ["lowres"],            "百度首页截图低清版", E12U, P),
    "seal_01":      ("doc",    ["seal"],              "在职证明·带公章",   E12U, P),
    "seal_02":      ("doc",    ["seal"],              "学籍证明·带印章",   E12U, P),
    "vert_01":      ("doc",    ["vertical"],          "会议纪要·竖排",     E12U, P),
    "vert_02":      ("book",   ["vertical"],          "药品说明·竖排",     E12U, P),
}

TAG_BASIS = {
    "gt_text": "GT 文本内容判场景（skew/lc 与底图 GT 相同=属性变体）",
    "vision": "vision 识别（2026-11-28，ep12 独有 8 张无 GT）",
    "manifest": "ep13 samples/manifest.json category 字段",
    "sources": "ep13 control/SOURCES.md 来源登记",
}


def sha256_file(p: str) -> str:
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def episode_refs() -> dict[str, list[str]]:
    """从各期 cells 统计 (sample_id -> [episode...])，poster_01 按期拆分。
    ep13 cells 的 sample_id 是 sample_uuid（manifest 有映射），先还原成 sample_id。"""
    refs: dict[str, set[str]] = {}
    # ep13: uuid -> sample_id
    uuid_map: dict[str, str] = {}
    mp_path = os.path.join(E13, "samples", "manifest.json")
    if os.path.isfile(mp_path):
        for x in json.load(open(mp_path, encoding="utf-8")).get("samples", []):
            if x.get("sample_uuid") and x.get("sample_id"):
                uuid_map[x["sample_uuid"]] = x["sample_id"]
    specs = [
        ("ep11", os.path.join(ROOT, "ocr-bench", "ep11-ocr", "cells"), "flat_a"),   # engine__sample__mode.json
        ("ep12", os.path.join(ROOT, "ocr-bench", "ep12-ocr2", "cells"), "flat_b"),  # sample__engine.json
        ("ep13", os.path.join(ROOT, "ocr-bench", "ep13-docparse", "cells"), "sub"),  # engine/*.json
    ]
    for ep, cdir, mode in specs:
        if not os.path.isdir(cdir):
            continue
        for f in os.listdir(cdir):
            full = os.path.join(cdir, f)
            if mode == "sub":
                if not os.path.isdir(full):
                    continue
                for g in os.listdir(full):
                    if not g.endswith(".json"):
                        continue
                    try:
                        d = json.load(open(os.path.join(full, g), encoding="utf-8"))
                        sid = d.get("sample_id") or d.get("sample") or ""
                    except Exception:
                        continue
                    if sid:
                        sid = uuid_map.get(sid, sid)  # ep13 UUID -> sample_id
                        refs.setdefault(sid, set()).add(ep)
                continue
            if not f.endswith(".json"):
                continue
            stem = os.path.splitext(f)[0]
            if mode == "flat_a":
                parts = stem.split("__")
                sid = parts[1] if len(parts) >= 2 else ""
            else:
                sid = stem.split("__")[0]
            if sid:
                sid = uuid_map.get(sid, sid)  # ep13 UUID -> sample_id
                refs.setdefault(sid, set()).add(ep)
    # poster_01 拆分：ep12 版归 poster_01_ep12、ep13 版归 poster_01_ep13
    out: dict[str, list[str]] = {}
    for sid, eps in refs.items():
        if sid == "poster_01":
            if "ep12" in eps:
                out.setdefault("poster_01_ep12", []).append("ep12")
            if "ep13" in eps:
                out.setdefault("poster_01_ep13", []).append("ep13")
            continue
        out.setdefault(sid, []).extend(sorted(eps))
    return {k: sorted(set(v)) for k, v in out.items()}


def locate(sid: str) -> tuple[str | None, str | None]:
    """返回 (img_path, gt_path)；来源优先 ep13 正本 → ep11 源 → ep12 源。"""
    gid = sid
    orig = sid
    if sid == "poster_01_ep13":
        orig = "poster_01"
        p = os.path.join(E13, "samples", "poster_01.png")
        g = os.path.join(E13, "gt", "poster_01.txt")
        return (p if os.path.isfile(p) else None, g if os.path.isfile(g) else None)
    if sid == "poster_01_ep12":
        orig = "poster_01"
        p = os.path.join(E12_SRC, "report_assets", "poster_01.png")
        return (p if os.path.isfile(p) else None, None)
    p13 = os.path.join(E13, "samples", orig + ".png")
    g13 = os.path.join(E13, "gt", orig + ".txt")
    if os.path.isfile(p13):
        return p13, (g13 if os.path.isfile(g13) else None)
    p11 = os.path.join(E11_SRC, "output", "samples", orig + ".png")
    g11 = os.path.join(E11_SRC, "gt", orig + ".txt")
    if os.path.isfile(p11):
        return p11, (g11 if os.path.isfile(g11) else None)
    p12 = os.path.join(E12_SRC, "report_assets", orig + ".png")
    return (p12 if os.path.isfile(p12) else None, None)


def main() -> int:
    refs = episode_refs()
    os.makedirs(TARGET, exist_ok=True)
    now = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    migrated, skipped, missing = 0, 0, []

    for sid in sorted(TAG):
        scene, attrs, note, source_detail, license_ = TAG[sid]
        img_src, gt_src = locate(sid)
        if not img_src:
            missing.append(sid)
            continue
        dst = os.path.join(TARGET, sid)
        os.makedirs(dst, exist_ok=True)
        img_dst = os.path.join(dst, "img.png")
        if not os.path.isfile(img_dst) or sha256_file(img_dst) != sha256_file(img_src):
            shutil.copy2(img_src, img_dst)
        gt_dst = os.path.join(dst, "gt.txt")
        if gt_src and (not os.path.isfile(gt_dst) or sha256_file(gt_dst) != sha256_file(gt_src)):
            shutil.copy2(gt_src, gt_dst)
        src_cls = "synthetic" if license_ == "自产" else "external"
        meta = {
            "sample_id": sid,
            "orig_id": "poster_01" if sid.startswith("poster_01_") else sid,
            "img": "img.png",
            "gt": "gt.txt" if gt_src else None,
            "gt_missing": gt_src is None,
            "sha256": sha256_file(img_dst),
            "gt_sha256": sha256_file(gt_dst) if gt_src else None,
            "scene": scene,
            "attrs": attrs,
            "note": note,
            "source": src_cls,
            "source_detail": source_detail,
            "license": license_,
            "license_evidence": "ocr-bench/ep13-docparse/control/SOURCES.md" if "SOURCES" in source_detail or "合成" in source_detail else None,
            "publishable": license_ != "待核",  # P0-01 处置：待核历史样本不进公开清单
            "episode_refs": refs.get(sid, []),
            "tag_basis": TAG_BASIS,
            "batch_id": "b-migration-20261128",
            "created_at": now,
            "migrated_at": now,
        }
        mp = os.path.join(dst, "meta.json")
        if os.path.isfile(mp):
            skipped += 1
        else:
            migrated += 1
        with open(mp, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=1)

    total = len([d for d in os.listdir(TARGET) if os.path.isdir(os.path.join(TARGET, d))])
    gt_ok = len([d for d in os.listdir(TARGET) if os.path.isfile(os.path.join(TARGET, d, "gt.txt"))])
    print(f"迁移完成: 新建 {migrated} · 更新 {skipped} · 库内共 {total} 样本（GT 齐 {gt_ok} / 缺 GT {total - gt_ok}）")
    if missing:
        print("缺图源(未迁):", missing)
        return 1
    # episode_refs 覆盖核对
    noref = [d for d in sorted(os.listdir(TARGET))
             if os.path.isdir(os.path.join(TARGET, d))
             and not json.load(open(os.path.join(TARGET, d, "meta.json"), encoding="utf-8")).get("episode_refs")]
    print("无期引用(新样本待跑测):", noref or "无")
    return 0


if __name__ == "__main__":
    sys.exit(main())
