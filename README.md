# measure-first-xcr

**OCR 实测代码仓**：每期 OCR 实测的代码、数据与可复现三件套（样本 · 逐格 · 代码）。

> 边界：测试平台代码（后端/前端/平台设计文档）在 **[measure-first-open-ocr](https://github.com/minFrank/measure-first-open-ocr)** 仓，本仓不含。

## 目录职责

| 目录 | 内容 | 性质 |
|---|---|---|
| `scripts/` | 抓取（fetch_*）· 跑测（smoke_*）· 验收（acceptance/doc_audit/env_snapshot）· 知识库管理（kb_*） | 实测工具链 |
| `kb/` | 引擎档案 · 候选池 · 抓取源登记 · 版本基线 · 榜单 · 判分口径（criteria/cer-v1） | 知识库事实源 |
| `ocr-bench/` | `samples/` 样本库（图+GT+meta 三件套）· `ep*/cells/` 逐格实测结果 · `sources/` 许可存证 | 事实源（只读） |
| `docs/` | 测试章程（TEST-CHARTER） | 实测规范 |
| `plans/` | 实测文档（样本来源说明 · 环境锁定 · 许可清单） | 实测文档 |

## 可复现三件套

1. **样本**：`ocr-bench/samples/`（463 个，图+GT 成对，许可分区）
2. **逐格**：`ocr-bench/ep*/cells/*.json`（每张 × 每配置 × 每重复）
3. **代码**：`scripts/`（抓取/跑测/判分，可复跑对上数字）

## 许可纪律

- 图+GT 成对才入库；缺 GT 标 `gt_missing` 不进榜
- 无许可不入库（红线）；非商用/付费源只引用不入仓
- 样本许可分区：`publishable`（自产/MIT/CC BY-SA/Apache/生成）与隔离区（`publishable: false`）
- 许可清单见 `plans/LICENSES.md`，原文存证见 `ocr-bench/sources/evidence/`

## 跨仓依赖

- **一键接入**：平台仓 `scripts/sync_data.py --from <本仓路径>` 从本仓拉取 `ocr-bench/` 与 `kb/` 后即可运行平台（数据不进平台仓 git）
- `scripts/acceptance.py` 十项验收会调用平台仓的 `tests/`（test_contract/test_admin）——完整验收需同级克隆 measure-first-open-ocr
- `scripts/smoke_platform.py` 是**验收工具**（验证平台可启动），非平台代码，故随实测仓

## 存证

ep11-ep13 逐格存证 · 样本 SHA-256 去重 · 环境指纹 `plans/env-lock.json`
