---
name: RapidOCR
owner: RapidAI
license: Apache-2.0
license_evidence: kb/engines/_evidence/rapidocr-repo-license.txt (sha256:010c48558e75)
weights_ref: ep12 manifest_rapidocrlite.json（同族清单）；ep11 走 pip 包
star_at: （见仓库，建卡时未记录）
lineage: PaddleOCR 模型 + ONNXRuntime 推理（RapidOCR 家族）
first_tested: 2026-10-23
last_tested: 2026-10-23
version: 5.0.0a15（ep12 manifest_rapidocrlite.json 登记）
upstream_kind: pypi
upstream_url: https://pypi.org/project/rapidocr/
---

# RapidOCR

> 本档案由 `scripts/kb_init_engines.py` 从各期 cells 聚合生成。
> **成绩表是聚合值，不是手抄**；许可与权重等未核实项一律标 TODO。

## 历期成绩（聚合自 cells）

| 期 | 样本数 | CER 中位 | wall 中位(s) | 峰值内存(MB) |
|---|---|---|---|---|
| ep11 | 56 | 0.0889 | 4.3 | 368 |

累计样本：14 个

## 待核清单

- [ ] LICENSE 正文与 `license_evidence` 路径
- [ ] `weights_ref`（MANIFEST 路径 + sha256）
- [ ] `star_at`（建卡时 GitHub 星数）
- [ ] `lineage`（技术路线：检测器/识别器/是否 VLM）

## 引用纪律

稿内提到本引擎时，必须链到本档案；本档案未核实的字段不得在正文当已知事实使用。
