# ep11 数据来源

- 源文件：`D:\study\ai-jms\ai-jms-small-llm-builder\ep11-ocr\result.json`
- sha256：`03d48e366e447310de4610b576247f245ed85552bcd689fbe9d1031c373aa5ef`
- 迁移脚本：`scripts/migrate_ep11_ep12.py`
- 迁移时间：2026-11-24 08:35:15

## 搬运规则

| ep11 字段 | 规范字段 | 说明 |
|---|---|---|
| `median` | `wall_median` | 单位秒，原样搬运 |
| `min` / `max` | `wall_min` / `wall_max` | 新增字段，保留离散度 |
| `spread_pct` | `wall_spread_pct` | 原样 |
| `cer_main` | `cer_median` | 原样 |
| `cer_ws` | `cer_ws` | 保留 |
| `n` | `n_valid` / `n_attempt` | 源为重复次数，无逐次记录 |
| `status` | `status` | `ok` -> `complete` |

**未搬运**：无逐次 reps、无 sample 哈希、无 layer —— 源头没有，不补。
