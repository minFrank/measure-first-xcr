#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""score_ep15.py — ep15 判分（逐张字错率 CER + 统计表）
口径 cer-v1：CER = (替换+删除+插入)/GT字数，池化统计。
对应 CRITICAL CONTEXT：merged_cer.json 是逐张，本脚本生成。"""
from __future__ import annotations
import json
import re
from pathlib import Path

ROOT = Path(r"D:/work/ocr-realtest")
RAW = ROOT / "data" / "ep15_raw"
SAMPLES = ROOT / "ocr-bench" / "samples"
REF = ROOT / "data" / "reference_samples"
OUT = ROOT / "data" / "ep15_results"
OUT.mkdir(exist_ok=True)


def normalize(text: str) -> str:
    """asr-tn-v1 简版：去空格/标点，保留中英数。竖线 | 也是标点（表格分隔符），两侧同规则去除。"""
    text = re.sub(r"\s+", "", text)
    text = re.sub(r"[，。、；：？！,.;:?!\u3000「」『』（）()【】\[\]<>《》\"'“”‘’·—…|\uff5c-]", "", text)
    return text.lower()


def html_table_to_text(html: str) -> str:
    """GT 同款规则（gt_v2_ep15.py）：单元格 ' | ' 分隔、行换行分隔，单元格内标签去除。"""
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", html, flags=re.S | re.I)
    out_rows = []
    for r in rows:
        cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, flags=re.S | re.I)
        vals = []
        for c in cells:
            c = re.sub(r"<br\s*/?>", " ", c, flags=re.I)
            c = re.sub(r"<[^>]+>", "", c)
            vals.append(re.sub(r"\s+", " ", c).strip())
        if vals:
            out_rows.append(" | ".join(vals))
    return "\n".join(out_rows)


def table_norm_pred(pred: str) -> str:
    """预测侧 html 表转文本（2026-12-02 拍板的实现修复，非口径变更）：
    HY 官方 prompt 输出 html 表，原实现把 <td>/<tr> 标签全算插入字符。"""
    if not re.search(r"<t[dhr]", pred, flags=re.I):
        return pred
    out, pos = [], 0
    for mt in re.finditer(r"<table[^>]*>(.*?)</table>", pred, flags=re.S | re.I):
        out.append(pred[pos:mt.start()])
        out.append(html_table_to_text(mt.group(1)))
        pos = mt.end()
    out.append(pred[pos:])
    return "".join(out)


def cer(gt: str, pred: str) -> float:
    """字错率：编辑距离/GT字数（归一化后）。"""
    gt, pred = normalize(gt), normalize(pred)
    if not gt:
        return 0.0 if not pred else 1.0
    m, n = len(gt), len(pred)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev, dp[0] = dp[0], i
        for j in range(1, n + 1):
            cur = dp[j]
            dp[j] = min(dp[j] + 1, dp[j-1] + 1, prev + (gt[i-1] != pred[j-1]))
            prev = cur
    return dp[n] / m


def find_gt(name: str) -> str:
    """找 GT（主库 gt.txt 或参考副本 gt.json）。"""
    # 主库 samples/<sid>/gt.txt
    sid = Path(name).stem
    gt_file = SAMPLES / sid / "gt.txt"
    if gt_file.exists():
        return gt_file.read_text(encoding="utf-8")
    # 参考副本不评 CER（口径不匹配：GT 摘要 vs 识别全文）——只评主库全文 GT
    return ""


def score_engine(engine: str) -> list:
    raw_dir = RAW / engine
    if not raw_dir.exists():
        return []
    rows = []
    for txt in sorted(raw_dir.glob("*.txt")):
        name = txt.name[:-4]  # 去 .txt
        pred = table_norm_pred(txt.read_text(encoding="utf-8", errors="ignore"))
        gt = find_gt(name)
        if not gt:
            continue
        rows.append({"sample": name, "cer": round(cer(gt, pred), 4),
                     "gt_len": len(normalize(gt))})
    return rows


def stats(rows: list) -> dict:
    if not rows:
        return {"n": 0}
    cers = [r["cer"] for r in rows]
    total_gt = sum(r["gt_len"] for r in rows)
    total_err = sum(r["cer"] * r["gt_len"] for r in rows)
    return {
        "n": len(rows),
        "cer_mean": round(sum(cers) / len(cers), 4),
        "cer_pooled": round(total_err / total_gt if total_gt else 0, 4),
        "cer_median": round(sorted(cers)[len(cers)//2], 4),
        "bad_cases": sum(1 for c in cers if c > 0.2),
    }


def main():
    merged = {}
    summary = {}
    for eng in ("deepseek", "hunyuan"):
        rows = score_engine(eng)
        merged[eng] = {r["sample"]: r for r in rows}
        summary[eng] = stats(rows)
        print(f"{eng}: {summary[eng]}")
    (OUT / "merged_cer.json").write_text(json.dumps(merged, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n判分完成 → {OUT}/merged_cer.json, summary.json")


if __name__ == "__main__":
    main()
