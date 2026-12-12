---
title: OCR 表格识别实测：PaddleOCR-VL、HunyuanOCR、DeepSeek-OCR 等七引擎，合并单元格谁还原得更准
digest: 七引擎 TEDS 实测：PaddleOCR-VL、HunyuanOCR、DeepSeek-OCR、GLM-OCR、RapidTable、StructEqTable、PaddleOCR
cover: ./cover.png
series: OCR 实测
brand: 先测
author: 先测
---

# OCR 表格识别实测：七个引擎，一张图看懂谁在哪一档

大家好，这里是AI积木师。

七个本地引擎、62 张中英文表格测完。最该说的不是谁第一，而是**七个引擎一度全被判「满分」——判分基准（标准答案）没结构，判分器（算分程序）无从比起、根本没在比结构**。

把标准答案换成重建出真结构的那版再跑，才发现真正的差异藏在两个看起来平平无奇的数字里：**前两名中位只差 1.1%**，但**失效比例从 1.6% 到 33.9%、相差约 21 倍（本样本内）**。

## 速览

**综合第一名** PaddleOCR-VL（TEDS 中位 0.930），**但只领先第二名 1.1%**；真正拉开差距的是**失效比例**——1.6% 到 33.9%，相差约 21 倍。

**换个场景**就变天：总榜第 4 的 GLM，在结构/内容两个小分桶反而领先——**综合看 PaddleOCR-VL，特定场景看 GLM，选型看场景**。

## 术语说明

先统一几个关键词（定义取自行业标准出处，见「参考资料¹」，不自造）：

- **TEDS**（Tree-Edit-Distance-based Similarity，树编辑距离相似度）：表格识别的行业标准评测指标，出自 PubTabNet。它把一张表看成一棵树（格子、行列、谁跟谁合并都是节点），对比「识别结果」和「标准答案」两棵树的**树编辑距离**（要加/删/改多少个节点才能对上），再用大树的节点数归一化：**TEDS = 1 − 树编辑距离 / 两棵树里较大的节点数**。**1.000 = 完全还原，0.000 = 完全对不上，越高越好**。它同时计**结构**（哪格跨几行几列）和**单元格文本**（字错也扣分）；只比结构请用 TEDS-Struct。它**不测**视觉样式（边框粗细、底色、字体）。
- **CER**（字错率）：(替换 S + 删除 D + 插入 I) ÷ 标准答案字数 N，越小越好。表格难点在结构（字全对、结构错也没用），所以本期主指标是 TEDS、不用 CER。
- **中位**（中位数，不是平均）：把分数从低到高排、取中间那个，少数极端值不容易把它带偏。
- **失效**：TEDS 低于 0.300（本期经验阈值，非唯一标准；阈值一动，下面的倍数也会变）就算「这张表没还原出来」。

## 测试样本与方法

**测什么**：七个引擎、62 张真实表格——

![样本构成脑图：62 张怎么来](./charts/v5-samplemap.png)

PubTabNet 论文表 34（**CDLA-Sharing-1.0**，筛含合并单元格）＋自造控制组 24（结构 9 / 形态 10 / 内容 5）＋中文表单 4，覆盖从「极简小表」到「三层嵌套、双向合并、倾斜拍照」的难例。

**怎么测**：把每张表裁成表图，七个引擎各自转成 HTML，统一用 TEDS 判分——

![实测逻辑](./charts/v5-method.png)

七个引擎分三类架构——**端到端 VLM**（Vision-Language Model，视觉语言模型）、**表格结构专用**、**传统 OCR 工具**：

![七引擎三类架构脑图](./charts/v5-engines.png)

**判分从严**：运行失败（崩溃无输出）计 0，低分（TEDS<0.300，即「崩／失效」）保留原值，不剔除。

## 一、1.1% 差距：排名说明不了什么

七个引擎在 62 张真实表上的 TEDS 中位（中位数，非平均）：

![七引擎 TEDS 总中位](./charts/v5-ranking.png)

中位 0.930 vs 0.919，差距很小（1.1%）。**单看总分排名不重要，往后看。**

## 二、但换个场景就变天

![七个引擎五个场景的 TEDS 分组条形图](./charts/v5-heatmap.png)

同一批引擎，换一个场景就是另一套排名（分桶样本少：结构 9 / 形态 10 / 内容 5，小分桶排名仅供参考）：

- **GLM-OCR** 结构类（合并单元格等结构还原）0.962、内容类（密集文字数字）0.974，两个场景第一；论文表却只有 0.779
- **PaddleOCR-VL / Hunyuan** 形态类（无边框、跨页、倾斜、超宽）直接满分
- **StructEqTable** 论文大表掉到 0.495，控制组（自造对照样本）还能打
- **RapidTable** 形态类只有 0.481

总榜第 4 的 GLM，恰恰在这两个小分桶里领先。

## 三、真正的分水岭：崩不崩

![七引擎失败率](./charts/v5-failrate.png)

TEDS 低于 0.300，基本等于「这张表没还原出来」：

- **PaddleOCR-VL / Hunyuan / DeepSeek：62 张里只崩 1 张（1.6%）**
- GLM：崩 2 张（3.2%）
- RapidTable：崩 4 张（6.5%）
- **StructEqTable：崩 12 张（19.4%）**
- **PaddleOCR 3.x：崩 21 张（33.9%）**

前两名中位差 1.1%，失效比例却从 1.6% 到 33.9%、相差约 21 倍（本样本内）。**选型时，失效比例比中位分数更能决定你敢不敢上线。**

顺带看一眼**稳定性**——看「分数跨度」：同一引擎在 62 张表上的**最高分减最低分**，跨度越大、忽高忽低越不稳。

![七引擎 TEDS 分数跨度](./charts/v4-spread.png)

每行一个引擎，从左到右是**最低分 → 中位 → 最高分**，橙色线段的长度就是跨度、末尾数字是跨度值。各引擎最高分都摸到 1.000，**差别在最低分**——最低分越低、跨度越大，越容易在某张表上翻车。

## 四、崩了长什么样

![同一张表三个引擎的输出对比](./charts/v4-compare.png)

取一张论文表（原图 486×438），三个引擎的原始输出摆在一起：

- **PaddleOCR-VL（0.965）**：行列、合并单元格都对，文字干净
- **HunyuanOCR（0.873）**：结构对，但专名识别错（文本拉了分）——`Actively` 变 `Racially`、`Drakin` 变 `Dreakin`
- **StructEqTable（0.008）**：把表格排版代码（LaTeX 命令 `\begin{tabular}`、`\hline`、`\multirow`）原样塞进网页表格的单元格 `<td>` 里，每个格子内容错位到别的列

这就是「崩」的具体样子——不是分数低一点，是**输出格式已经不是表格了**。

## 五、遇到的问题（bad case）

测下来踩到一个最大的坑，也遇到几张把引擎差距彻底拉开的难例。

**① 标准答案是错的（最大的坑）**：PubTabNet 拼接文本没结构（结构字段空）→ TEDS 只比文本、不比结构了 → 七引擎全 1.000 假满分；换 `html_restored` 重建真结构后掉到 0.300–0.950（重建与校验见代码库 `mf-ep16`）——**先验标准答案（GT），再比引擎**。

**② 难例样本（分数跨度越大，越能拉开引擎差距）**：

![四张代表样本与七引擎分数跨度](./charts/v5-samples.png)

**2×3 极简表、行列双向合并、三层嵌套表头、倾斜拍照**各一张。每张右边是「七个引擎在这张表上的最高分与最低分」——2×3 极简表跨度 **0.220–1.000**，连最简单的表都有人做不对；行列双向合并 0.390–0.960，三层嵌套 0.240–0.980，倾斜拍照 0.380–0.980。**同一张表，七个引擎能差 0.780**——这就是为什么不能只看总榜排名。

## 六、你怎么选

| 你的场景 | 选谁 | 关键数字 |
|---|---|---|
| 合并单元格多的大表（论文大表） | **PaddleOCR-VL** | 综合中位 0.930，失败率 1.6% |
| 简单表单、结构化卡片 | **GLM-OCR** | 控制组 0.963，结构类 0.962 |
| 要稳不要高 | **DeepSeek-OCR 2** | 标准差 0.139（分数波动最小，越小越稳） |
| 只要文字不要结构 | PaddleOCR 3.x | 论文 0.266、失败率 33.9%（本期未测字错率，仅从结构角度） |
| 中小表 + 要结构 | StructEqTable | 控制组 0.790，大表 0.495 |

**回到开头那句：综合更稳的是 PaddleOCR-VL，特定场景看 GLM——没有一招通吃。**

## 参考资料

**数据与判据**
- PubTabNet 官方仓库（含 TEDS 判分实现 `src/metric.py`，TEDS 定义出处）：https://github.com/ibm-aur-nlp/PubTabNet<sup>1</sup>
- 本期使用的数据集版本（OTSL 格式）：https://huggingface.co/datasets/docling-project/PubTabNet_OTSL<sup>2</sup>

**七个引擎**
- PaddleOCR-VL 1.8：https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8<sup>3</sup>
- PaddleOCR 3.x：https://github.com/PaddlePaddle/PaddleOCR<sup>4</sup>
- HunyuanOCR：https://github.com/Tencent-Hunyuan/HunyuanOCR<sup>5</sup>
- DeepSeek-OCR：https://huggingface.co/deepseek-ai/DeepSeek-OCR<sup>6</sup>
- GLM-OCR：https://huggingface.co/zai-org/GLM-OCR<sup>7</sup>
- StructEqTable：https://github.com/InternScience/StructEqTable-Deploy<sup>8</sup>
- RapidTable：`rapid-table` 3.0.2（PyPI 包）

**实测代码**
- 代码库：https://github.com/minFrank/measure-first-xcr/tree/main/ocr-bench/mf-ep16
- 样本清单：`samples_registry.json`（62 条，含 ID / 图片 / GT / 许可 / 裁切）
- 判分脚本：`mf-ep16-score.py`　　批跑脚本：`mf-ep16-batch.py`
