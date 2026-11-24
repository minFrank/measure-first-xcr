# 许可核实摘要（K1 引擎档案）

- 取证时间：2026-11-24
- 方法：本地权重目录 LICENSE 正文 + GitHub API `license.spdx_id` + 仓库 LICENSE 原文
- 每条证据在 `_evidence/<slug>-*.txt`，含来源、获取时间、正文摘录与摘录 sha256
- 复核脚本：`scripts/kb_fill_licenses.py`（只写有证据的值，其余留 TODO）

## 分布

| 许可 | 引擎 | 数量 |
|---|---|---|
| Apache-2.0 | easyocr、paddleocr、paddleocr_vl、rapidocr、rapidocrlite-medium、glmocr、monkey_rec、xiaomi_vl、oxr、ovis_ocr2、simdpaddleocr、simdpaddleocr-default | 12 |
| 代码 Apache-2.0 / 权重 RAIL-M | surya_2_5 | 1 |
| **上游未声明** | gotocr（GOT-OCR2.0） | 1 |

## 三个必须写进稿子的风险点

### 1. GOT-OCR2.0 上游没有 LICENSE（最高风险）

- `raw.githubusercontent.com/Ucas-HaoranWei/GOT-OCR2.0/main/LICENSE` → **404**
- GitHub API `license` 字段 → **null**
- ep11 README 里的 "Apache-2.0" 来自第三方 CPU 转换仓库（`RufusRubin777/GOT-OCR2_0_CPU`），**未获上游确认**
- 结论：**默认按"未声明"处理**。写稿时不得写"Apache-2.0"；商用前须联系作者或替换引擎。

### 2. Surya 权重是 AI PUBS OPEN RAIL-M（不是 Apache）

- 代码仓库 `datalab-to/surya` 是 Apache-2.0（21616 星）
- **权重目录 LICENSE 首行：`AI PUBS OPEN RAIL-M LICENSE (MODIFIED)`**
- RAIL 系列通常带用途限制条款（如不得用于特定场景），**商用与转售前必须逐条读**
- 写稿表述：代码 Apache-2.0，权重 RAIL-M，两者不可混说

### 3. OXR 的 GitHub 许可标记是 Other/NOASSERTION

- 仓库 `SoMarkAI/OXR`（3627 星）API 返回 `spdx_id: NOASSERTION`
- 但权重目录 LICENSE 正文写的是 Apache-2.0，且带自定义头部（`Copyright (c) 2026 SoMark Team`）
- 结论：以**正文**为准判为 Apache-2.0，但自定义头部可能有附加说明，对外引用时注明"以仓库 LICENSE 正文为准"

## 其它需要注意的

- **simdpaddleocr / simdpaddleocr-default 不是独立模型**：是本机对 PaddleOCR 的 SIMD 加速构建，许可继承 PaddleOCR（Apache-2.0），不能作为独立引擎对外比较排名
- **paddleocr_vl 无独立仓库**：星数引用同族 PaddleOCR（93081），已在档案中注明
- **ovis_ocr2 是 HF 模型**，无 GitHub 仓库，星数不适用

## 数据边界

所有成绩仍是**同机（Ryzen 7 5700G CPU）**实测；迁移自 ep11/ep12 的数据无逐次明细，
只能报中位数，**不得报置信区间**（见 `kb/criteria/cer-v1.md`）。
