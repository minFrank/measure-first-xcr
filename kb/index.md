# KB 索引

> 单源原则：跨期事实唯一权威在本目录。写稿取数必须回指条目。

## 期数据（ocr-bench/）

| 期 | 状态 | cells | 引擎 | 样本 | criteria_ref | 来源 |
|---|---|---|---|---|---|---|
| ep11-ocr | 迁移完成 | 98 | 3 | 14 | cer-v1@1 | `ai-jms-small-llm-builder/ep11-ocr/result.json` |
| ep12-ocr2 | 迁移完成 | 156 | 6 | 26 | cer-v1@1 | 同上 `/ep12-ocr2/result_ep12.json` |
| ep13-docparse | 原生 V6d | 166 | 6 | 26 | cer-v1@1 | 期自包含 |

## 实体

| 实体 | 目录 | 数量 | 状态 |
|---|---|---|---|
| K1 引擎档案 | `kb/engines/` | 14 | 成绩已聚合；许可/权重/星数**已核实**（见 `_evidence/SUMMARY.md`） |
| K2 判据版本 | `kb/criteria/` | 1（cer-v1@1） | 已建档；`cer_main`/`cer_ws` 定义待补 |
| K3 动向卡 | `kb/trends/` | 0 | 待建 |
| K4 榜单 | `kb/leaderboard.json` | 3 期分榜 | 按期分榜，不做跨期总排名 |
| K5 样本母本 | `kb/samples/` | 0 | 先引用各期自带 samples，母本库待建 |
| **K6 品牌封面模板** | `kb/brand/` | **6 套** | 按专题固定（OCR/ASR/克隆/趋势/财经/精选）；`render.py` 传参出图，期内只留 cover.png |

## 工具

| 脚本 | 作用 |
|---|---|
| `scripts/migrate_ep11_ep12.py` | ep11/ep12 → 规范 cell（只搬运，不重算） |
| `scripts/kb_init_engines.py` | 从 cells 聚合引擎档案骨架 |
| `scripts/kb_leaderboard.py` | 按期分榜，数字现算 |
| `scripts/kb_lint.py` | 结构校验（criteria_ref / 引擎档案 / 样本来源 / 榜单一致性） |

## 当前 lint

```
通过 21 · 警告 0 · 失败 0
```

14 条警告均为"待核字段"（owner/license/license_evidence/weights_ref/star_at/lineage），
按章程 §2 红线二「登记没有的版本号 = 编的」，**未核实就不填**。