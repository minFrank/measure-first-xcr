---
title: 国产双旗舰 OCR 实测对比：DeepSeek-OCR 2 vs HunyuanOCR 1.5
cover: http://mmbiz.qpic.cn/sz_mmbiz_png/ZVH4PNxwqDLEn1ueYibibpRicS9MOSRr4YyGnot4HMMcaQymqk5nnbiaJViaq61qIdfNfAKBfZtBDgic7P33W0bxGwpLnHKb1mzOXch7ibXah1muuA/0?from=appmsg
---

# 国产双旗舰 OCR 实测对比：DeepSeek-OCR 2 vs HunyuanOCR 1.5

> 实测口径（本期）：分层抽样 150 张 ×2 引擎，主库全文 GT 114 张（剔除 GT<20 字极端小样本 6 张），字错率（CER）口径 cer-v1。

## 一、为什么要测国产双旗舰

DeepSeek-OCR 2 与 HunyuanOCR 1.5 是近期国产开源 OCR 的两个代表。宣传很热闹，但**真实复杂版面上谁更强、强多少，没有可复跑的对比**。我们用自建样本库实测。

## 二、术语说明

**字错率（CER, Character Error Rate）**＝（替换＋删除＋插入）÷ 真值字数，衡量识别文本与真值的差异，越低越好。

**中位**：把所有样本的字错率排序后取中间值，比均值更抗极端值干扰。

## 三、本期测的两个引擎

**DeepSeek-OCR 2**（DeepSeek 出品）：

![DeepSeek-OCR 官网](http://mmbiz.qpic.cn/mmbiz_png/ZVH4PNxwqDK2K0lI64T1Nj6QClJibdPzXia9PBM7b3vBmrCiaXVaWxDux9v5pyfpFQhpF3sXnIufSaEJsdjRlO487oicTbQ3886JXbFuXxvQDrA/0?from=appmsg)

**HunyuanOCR 1.5**（腾讯混元）：

![HunyuanOCR 官网](http://mmbiz.qpic.cn/mmbiz_png/ZVH4PNxwqDLNNYfGkicvmvy0xqFy5xJicLsGaS5icpia7L9iaSS2hrrD4sowsRI2thAltObicQvw0ic2fuyMibeh3g2g9Vfg6WNt01nVuodiaIbPk6f4/0?from=appmsg)

**模型差异对比**：

| 维度 | DeepSeek-OCR 2 | HunyuanOCR 1.5 |
|---|---|---|
| 出品 | DeepSeek | 腾讯混元 |
| 定位 | 文档/表格识别 | 多场景 OCR |
| 特点 | 版面还原 | 多语种/复杂版面 |

两个都测真实复杂版面（财报表格/研报多栏/泰语）。

## 四、测试方法

**样本**（典型场景，1:1 原图）：

![ep15 样本](http://mmbiz.qpic.cn/sz_mmbiz_png/ZVH4PNxwqDJZDumRAkric4bkHnjkGjIHXD0x0GP6sauISibTUZWzRdtytwic2p4MgNJuics0Zafy6z8OEsHx2bmObzYnR6emRn27LmgGCOId9Jc/0?from=appmsg)

**实测逻辑**（一张图说清）：

![ep15 实测逻辑](http://mmbiz.qpic.cn/sz_mmbiz_png/ZVH4PNxwqDIUqDeeIyMSwTNh1MYyusib48aIxEDVndicbLUD7Q52q6kABl1goLrItWJQw4KbZkYdO5wSmgdUZXZOuKCmw2cInDgPKcYJZjnKQ/0?from=appmsg)

**代码出处**：实测与判分代码已开源，见仓库 `minFrank/measure-first-xcr` 的 `scripts/`：
- `run_ep15_batch.py` — 分层抽样批量跑测
- `score_ep15.py` — 字错率判分（cer-v1）+ 统计

**样本来源**：
- **主库**（全文真值）：自建样本库 114 张（发票/手写/表格/菜单/简历/泰语），逐张人工真值。
- **口径**：分层抽样 150 张，剔除真值<20 字极端 6 张（字错率分母过小失真）。
- **判分**：字错率 cer-v1（归一化：去空格标点，保留中英数）。
- **可复跑**：`minFrank/measure-first-xcr` 的 `score_ep15.py` 一键复现。

## 五、结论速览

**HunyuanOCR 1.5 整体更强**——中位字错率、稳定性、胜率全面领先。

| 指标 | DeepSeek-OCR 2 | HunyuanOCR 1.5 |
|---|---|---|
| 样本（主库全文 GT） | 114 | 114 |
| 字错率（CER）中位 | 25.4% | **16.7%** |
| 字错率（CER）均值 | 48.4% | **42.0%** |
| 败例（CER>20%） | 66 | **49** |
| 逐张胜率 | 46 | **68**（60%） |

**简单版面两引擎接近满分**：发票 0% / 简历 0% / 菜单 0-1% / 手写 0-27%。

## 六、写在最后

- **混元（HunyuanOCR）**：综合更强，优先。
- **DeepSeek-OCR 2**：也不错，简单样本打平。
- **复杂表格/泰语**：别指望太高，建议人工复核。

实测可复跑，样本在库。数据口径：cer-v1，2026-12-04。

---
