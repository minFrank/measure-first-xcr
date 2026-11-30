---
name: SimdPaddleOCR（default 档）
owner: PaddlePaddle（上游模型）/ 本机 SIMD 构建
license: Apache-2.0（继承上游）
license_evidence: kb/engines/_evidence/simdpaddleocr-default-repo-license.txt (sha256:06b2d8c77f61)
weights_ref: ep12 simd-test 默认档构建 + PaddleOCR 权重
star_at: （同 PaddleOCR 93081）
lineage: PaddleOCR 模型的 SIMD 默认档构建（非独立模型）
first_tested: 2026-10-26
last_tested: 2026-10-26
version: 本地构建（simd-test 产物，无上游版本）
upstream_kind: local
upstream_url: 
---

# SimdPaddleOCR（default 档）

> 本档案由 `scripts/kb_init_engines.py` 从各期 cells 聚合生成。
> **成绩表是聚合值，不是手抄**；许可与权重等未核实项一律标 TODO。

## 历期成绩（聚合自 cells）

| 期 | 样本数 | CER 中位 | wall 中位(s) | 峰值内存(MB) |
|---|---|---|---|---|
| ep12 | 26 | 0.0391 | 2.8 | 745 |

累计样本：26 个

## 待核清单

- [ ] LICENSE 正文与 `license_evidence` 路径
- [ ] `weights_ref`（MANIFEST 路径 + sha256）
- [ ] `star_at`（建卡时 GitHub 星数）
- [ ] `lineage`（技术路线：检测器/识别器/是否 VLM）

## 引用纪律

稿内提到本引擎时，必须链到本档案；本档案未核实的字段不得在正文当已知事实使用。
