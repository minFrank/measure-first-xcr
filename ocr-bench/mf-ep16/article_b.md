---
title: OCR 表格识别实测：PaddleOCR-VL、HunyuanOCR、DeepSeek-OCR 等七引擎，合并单元格谁还原得最好
digest: 七引擎 TEDS 实测：PaddleOCR-VL、HunyuanOCR、DeepSeek-OCR、GLM-OCR、RapidTable、StructEqTable、PaddleOCR
cover: ./cover.png
series: OCR 实测
brand: 先测
author: 先测
---

# OCR 表格识别实测：七个引擎，一张图看懂谁在哪一档

七个本地引擎、62 张中文/英文表格测完。

最该说的不是谁第一，而是**我们第一版的标准答案是错的**——七个引擎论文表全部「满分」，判分器根本没在比结构。

下面七张图，看完就够。

### 先说清楚这个分数怎么读

| | |
|---|---|
| **指标** | **TEDS**（Tree-Edit-Distance-based Similarity，树编辑距离相似度） |
| **怎么算** | 把表格结构看成树，比「识别结果」和「标准答案」两棵树的编辑距离 |
| **怎么读** | **1.0 = 完全还原　0 = 完全对不上　越高越好** |
| **为什么不用字错率** | 表格难点在结构（哪格跨几行几列）；结构错了，字全对也没用 |
| **它不测什么** | 视觉样式（边框粗细、底色、字体）——不代表排版好不好看 |

下面所有分数都是 TEDS，不再重复解释。

---

## 图 1｜总榜：第一名只领先 1.1 个百分点

![七引擎 TEDS 总均值](./ranking.png)

中位 0.930 vs 0.919，差距在噪声量级。**排名不重要，往后看。**

---

## 图 2｜换成场景看，排名全变了

![七个引擎五个场景的 TEDS 热力图](./charts/heatmap.png)

同一批引擎，换一个场景就是另一套排名：

- **GLM-OCR** 结构类 0.962、内容类 0.974，两个场景第一；论文表却只有 0.779
- **PaddleOCR-VL / Hunyuan** 形态类（无边框、跨页、倾斜、超宽）直接满分
- **StructEqTable** 论文大表掉到 0.495，控制组还能打
- **RapidTable** 形态类只有 0.481

总榜第 4 的 GLM，在这里是两科第一。

---

## 图 3｜分数稳不稳，看区间不看均值

![七引擎 TEDS 离散度区间](./charts/spread.png)

浅色是「最差到最好」，蓝色块是「中间 50% 的样本」。

**PaddleOCR-VL / Hunyuan / DeepSeek 的中间 50% 都在 0.79 以上**；RapidTable 的中间段从 0.57 起——同一引擎在不同表上差得极远。

DeepSeek 中位只有 0.867（第三），但标准差 0.139 最小，是所有引擎里最可预测的。

---

## 图 4｜最该看的一张：它会崩多少张

![七引擎失败率](./charts/failrate.png)

TEDS < 0.3 基本等于「这张表没还原出来」。

- **PaddleOCR-VL / Hunyuan / DeepSeek：62 张里只崩 1 张（1.6%）**
- GLM：崩 2 张（3.2%）
- **StructEqTable：崩 12 张（19.4%）**
- **PaddleOCR 3.x：崩 21 张（33.9%）**

选型时，这个数字比中位分数更能决定你敢不敢上线。

---

## 图 5｜同一张表，三种结果

![同一张表三个引擎的输出对比](./charts/compare.png)

取一张论文表（原图 486×438），三个引擎的原始输出摆在一起：

- **PaddleOCR-VL（0.965）**：行列、合并单元格都对，文字干净
- **HunyuanOCR（0.873）**：结构对，但专名识别错——`Actively` 变 `Racially`、`Drakin` 变 `Dreakin`
- **StructEqTable（0.008）**：把 LaTeX 的 `\begin{tabular}`、`\hline`、`\multirow` 直接塞进 `<td>` 里，每个格子内容错位到别的列

这就是「崩」的具体样子——不是分数低一点，是**输出格式已经不是表格了**。

---

## 图 6｜测的是这些表

![四张代表样本与七引擎分数跨度](./charts/samples.png)

挑 4 张代表：**2×3 极简表、行列双向合并、三层嵌套表头、倾斜拍照**。

每张右边是「七个引擎在这张表上的最高分与最低分」——2×3 极简表跨度 **0.22–1.00**，说明连最简单的表都有人做不对；三层嵌套 0.24–0.98，倾斜拍照 0.38–0.98。

**同一张表，七个引擎能差 0.78。** 这也是为什么总榜中位差 1.1 个百分点时，不能只看排名。

---

## 图 7｜所以按场景选

| 你的场景 | 选谁 | 关键数字 |
|---|---|---|
| 合并单元格多的大表（论文/财报） | **PaddleOCR-VL** | 论文中位 0.930，失败率 1.6% |
| 简单表单、结构化卡片 | **GLM-OCR** | 控制组 0.963，结构类 0.962 |
| 要稳不要高 | **DeepSeek-OCR 2** | 标准差 0.139（最小） |
| 只要文字不要结构 | PaddleOCR 3.x | 论文 0.266，失败率 33.9% |
| 中小表 + 要结构 | StructEqTable | 控制组 0.790，大表 0.495 |

**没有全能冠军，只有场景冠军。**

---

## 怎么测的（放最后，需要的人看）

![实测逻辑](./method.png)

七个引擎、三类架构：端到端 VLM 四个（PaddleOCR-VL 1.8 / HunyuanOCR 1.5 / DeepSeek-OCR 2 / GLM-OCR），表格结构专用两个（RapidTable / StructEqTable），传统工具链一个（PaddleOCR 3.x）。

判分从严：失败计 0、不剔除（跑不出来也是能力的一部分）。

62 张样本：34 张 PubTabNet 论文表（**CDLA-Sharing-1.0**，筛含合并单元格）+ 24 张自造控制组（结构 9 / 形态 10 / 内容 5）+ 4 张中文表单。

**GT 坑**：PubTabNet 的拼接文本字段没有结构信息，用它判分时七个引擎全 1.0；换成 `html_restored` 重建真 HTML 后掉到 0.3-0.95。先验证判分器，再比引擎。

**这份榜单不能证明的事**：TEDS 不看视觉样式；样本 62 张不够做统计显著性；只对测过的版本负责；没测整页找表。

复现：`mf-ep16-score.py` / `mf-ep16-batch.py` / 样本清单 `samples_registry.json`。

## 参考资料

**数据与判据**
- PubTabNet 官方仓库（含 TEDS 判分实现 `src/metric.py`）：https://github.com/ibm-aur-nlp/PubTabNet
- 本期使用的数据集版本（OTSL 格式）：https://huggingface.co/datasets/docling-project/PubTabNet_OTSL

**七个引擎**
- PaddleOCR-VL 1.8：https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8
- PaddleOCR 3.x：https://github.com/PaddlePaddle/PaddleOCR
- HunyuanOCR：https://github.com/Tencent-Hunyuan/HunyuanOCR
- DeepSeek-OCR：https://huggingface.co/deepseek-ai/DeepSeek-OCR
- GLM-OCR：https://huggingface.co/zai-org/GLM-OCR
- StructEqTable：https://github.com/InternScience/StructEqTable-Deploy
- RapidTable：`rapid-table` 3.0.2（PyPI 包）

**本期产物**
- 样本清单：`samples_registry.json`（62 条，含 ID / 图片 / GT / 许可 / 裁切）
- 判分脚本：`mf-ep16-score.py`　　批跑脚本：`mf-ep16-batch.py`

> 本文数据由 AI 辅助采集整理，经人工审校后发布。
