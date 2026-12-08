"""mf-ep16 判分核心（口径冻结：cer-v1@2 / teds@1，2026-12-06 拍板）。

依据：SCORING.md（ocr-bench/mf-ep16/SCORING.md）
- TEDS 主指标（含文本），PubTabNet 官方口径（arXiv:1903.01949）
- CER 辅指标（沿用 ep15 口径：html 表转文本整表比）
- 翻车输出计 0 分不剔除；SROIE 不进 TEDS（has_table_gt 控制）
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher
from html.parser import HTMLParser

# 常量（SCORING.md §5）
EXCLUDE_MIN_GT = 20          # CER 聚合剔除阈值（只作用于 CER，不作用于 TEDS）
CRITERIA = "cer-v1@2 / teds@1"


@dataclass(frozen=True)
class TableScore:
    """单样本判分结果（SCORING.md §4/§5）。

    字段口径：teds=含文本 TEDS；cer=纯文本 CER（表转文本）；
    excluded=True 表示 GT<20 仅从 CER 聚合剔除（TEDS 仍计分）。
    """
    sample_id: str
    teds: float
    cer: float
    excluded: bool
    error_type: str = ""     # empty/parse/timeout/crash/""


def normalize(html: str) -> str:
    """双边同一 canonicalizer（SCORING.md §3）：NFC + 全角转半角 + 空白折叠。"""
    s = unicodedata.normalize("NFC", html)
    s = s.translate(str.maketrans("０１２３４５６７８９ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ",
                                   "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"))
    return " ".join(s.split())


def html_to_tree(html: str):
    """HTML 表 -> 树（验证解析；非法 HTML 返回 None）。"""
    class P(HTMLParser):
        def __init__(self):
            super().__init__()
            self.root = ("root", [])
            self.stack = [self.root]
            self.ok = True

        def handle_starttag(self, tag, attrs):
            node = (tag, [])
            self.stack[-1][1].append(node)
            self.stack.append(node)

        def handle_endtag(self, tag):
            if len(self.stack) > 1:
                self.stack.pop()
            else:
                self.ok = False

        def handle_data(self, data):
            if data.strip():
                self.stack[-1][1].append(("text:" + data.strip(), []))

    p = P()
    try:
        p.feed(html)
        p.close()
    except Exception:
        return None
    return p.root if p.ok else None


def _tree_nodes(t) -> list[str]:
    tag, children = t
    return [tag] + [x for c in children for x in _tree_nodes(c)]


def teds(gt_html: str, pred_html: str) -> float:
    """表格树相似度（TEDS 口径，arXiv:1903.01949）。

    本实现为金样例验证版（序列近似）；正式批跑换 PubTabNet 官方 apted 实现，
    实现 commit 记入 EPISODE.json。翻车输出（空/非法）按 SCORING.md §4 计 0。
    """
    if not pred_html.strip():
        return 0.0
    gt_tree, pred_tree = html_to_tree(normalize(gt_html)), html_to_tree(normalize(pred_html))
    if gt_tree is None or pred_tree is None:
        return 0.0
    a, b = _tree_nodes(gt_tree), _tree_nodes(pred_tree)
    return round(SequenceMatcher(None, a, b).ratio(), 4)


def table_html_to_text(html: str) -> str:
    """表 HTML 转纯文本（ep15 已拍板口径：单元格竖线分隔、行换行）。"""
    import re
    s = normalize(html)
    s = re.sub(r"</t[dh]>", "|", s, flags=re.I)
    s = re.sub(r"</tr>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    return s.strip()


def cer(gt_text: str, pred_text: str) -> float:
    """字错率（cer-v1@2 公式）：CER = (S+D+I)/N。"""
    a, b = normalize(gt_text), normalize(pred_text)
    n = max(len(a), 1)
    sm = SequenceMatcher(None, a, b)
    ops = sm.get_opcodes()
    s = d = i = 0
    for tag, i1, i2, j1, j2 in ops:
        if tag == "replace":
            s += max(i2 - i1, j2 - j1)
        elif tag == "delete":
            d += i2 - i1
        elif tag == "insert":
            i += j2 - j1
    return round((s + d + i) / n, 4)


def has_table_gt(sample_id: str) -> bool:
    """SROIE 不进 TEDS（SCORING.md §5·五）：登记表 has_table_gt 控制。"""
    return not (sample_id.startswith("sroie_") or sample_id.startswith("invoice_"))


def score_one(sample_id: str, gt_html: str, pred_html: str) -> TableScore:
    """单样本判分：TEDS + CER + 剔除标记 + 错误类型。"""
    error_type = ""
    if not pred_html.strip():
        error_type = "empty"
    elif html_to_tree(normalize(pred_html)) is None:
        error_type = "parse"

    t = teds(gt_html, pred_html) if has_table_gt(sample_id) else 0.0
    c = cer(table_html_to_text(gt_html), table_html_to_text(pred_html))
    excluded = len(normalize(table_html_to_text(gt_html))) < EXCLUDE_MIN_GT
    return TableScore(sample_id, t, c, excluded, error_type)
