---
name: PaddleOCR
owner: PaddlePaddle
license: Apache-2.0
license_evidence: kb/engines/_evidence/paddleocr-repo-license.txt (sha256:0082c9fd16a1)
weights_ref: ep12 manifest_paddleocr.json（引擎与权重清单）+ site-packages
star_at: 93081（2026-11-24 GitHub API）
lineage: PP-OCR 流水线（DB 检测 + CRNN/SVTR 识别），非 VLM
first_tested: 2026-10-23
last_tested: 2026-10-26
version: 3.7.0（ep12 manifest_paddleocr.json 登记）
upstream_kind: pypi
upstream_url: https://pypi.org/project/paddleocr/
---

# PaddleOCR

> 本档案由 `scripts/kb_init_engines.py` 从各期 cells 聚合生成。
> **成绩表是聚合值，不是手抄**；许可与权重等未核实项一律标 TODO。

## 历期成绩（聚合自 cells）

| 期 | 样本数 | CER 中位 | wall 中位(s) | 峰值内存(MB) |
|---|---|---|---|---|
| ep11 | 26 | 0.0137 | 45.3 | 1406 |
| ep12 | 26 | 0.0352 | 22.5 | 1844 |

累计样本：26 个

## 待核清单

- [ ] LICENSE 正文与 `license_evidence` 路径
- [ ] `weights_ref`（MANIFEST 路径 + sha256）
- [ ] `star_at`（建卡时 GitHub 星数）
- [ ] `lineage`（技术路线：检测器/识别器/是否 VLM）

## 引用纪律

稿内提到本引擎时，必须链到本档案；本档案未核实的字段不得在正文当已知事实使用。
