# ep12 数据来源

- 源文件：`D:\study\ai-jms\ai-jms-small-llm-builder\ep12-ocr2\result_ep12.json`
- sha256：`8b86d49a897bcfdb4756ae159ddb58f745ff1e7f714201d6c99ab2f4cb589854`
- 迁移脚本：`scripts/migrate_ep11_ep12.py`
- 迁移时间：2026-11-24 08:35:15

## 搬运规则

| ep12 字段 | 规范字段 | 说明 |
|---|---|---|
| `median` | `wall_median` | 单位秒（源即秒），原样 |
| `cer` | `cer_median` | 原样 |
| `peak` | `peak_rss_mb` | 原样（MB） |
| `n_lines` `gt_len` `hyp_len` | 同名保留 | 便于复核 CER 分母 |
| `err` | `status` | true -> `error` |

**未搬运**：无逐次 reps、无 sample 哈希、无 layer —— 源头没有，不补。
**源标注排除**：`excluded_gt_incomplete`（见 EPISODE.json）。
