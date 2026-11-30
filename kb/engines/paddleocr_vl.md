---
name: PaddleOCR-VL
owner: PaddlePaddle
license: Apache-2.0
license_evidence: kb/engines/_evidence/paddleocr_vl-weights-license.txt (sha256:42c37932204b)
weights_ref: D:\models\models\ocr\ep13-docparse\PaddleOCR-VL-1.6
star_at: PaddleOCR-VL 无独立仓库；同族 PaddleOCR 93081（2026-11-24）
lineage: VLM（PaddleOCR-VL）
first_tested: 2026-11-10
last_tested: 2026-11-10
version: 1.6 · commit c5630abae1d9（HF 下载件）
upstream_kind: hf
upstream_url: https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.6
---

# PaddleOCR-VL

> 本档案由 `scripts/kb_init_engines.py` 从各期 cells 聚合生成。
> **成绩表是聚合值，不是手抄**；许可与权重等未核实项一律标 TODO。

## 历期成绩（聚合自 cells）

| 期 | 样本数 | CER 中位 | wall 中位(s) | 峰值内存(MB) |
|---|---|---|---|---|
| ep13 | 33 | 0.0455 | 48.7 | — |

累计样本：33 个

## 待核清单

- [ ] LICENSE 正文与 `license_evidence` 路径
- [ ] `weights_ref`（MANIFEST 路径 + sha256）
- [ ] `star_at`（建卡时 GitHub 星数）
- [ ] `lineage`（技术路线：检测器/识别器/是否 VLM）

## 引用纪律

稿内提到本引擎时，必须链到本档案；本档案未核实的字段不得在正文当已知事实使用。
