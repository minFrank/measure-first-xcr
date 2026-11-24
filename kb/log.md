# KB Log

- 2026-11-17 建仓：目录规划 + SCHEMA + 测试章程（决策 1A + 其余全推荐已批）

## 2026-11-22

- 迁移：ep11（98 cells）、ep12（156 cells）→ `ocr-bench/`，脚本 `scripts/migrate_ep11_ep12.py`
  - 只搬运既有数字；无逐次 reps、无 sample 哈希、无 layer 的字段一律留 null
- 新建：`kb/criteria/cer-v1.md`（判据 v1，适用三期）
- 补齐：`ep13-docparse/EPISODE.json` 增加 `criteria_ref: cer-v1@1`（原缺，属 schema 合规补齐，未动测量数据）
- 新建：14 个引擎档案 `kb/engines/*.md`，成绩聚合自 cells，未核实字段标 TODO
- 新建：`kb/leaderboard.json`，按期分榜（跨期样本集不同，不做总排名）
- 新建：`scripts/kb_lint.py`、`scripts/kb_init_engines.py`、`scripts/kb_leaderboard.py`
- lint：通过 7 / 警告 14 / 失败 0；警告全部是待核的许可与权重字段
## 2026-11-24（K1 许可核实）

- 14 个引擎档案补齐 owner / license / license_evidence / weights_ref / star_at / lineage
- 证据落盘 `kb/engines/_evidence/`（含来源、获取时间、正文摘录、摘录 sha256）
- 新增 `scripts/kb_fill_licenses.py`（只写有证据的值）
- 新增 `kb/engines/_evidence/SUMMARY.md`：许可分布 + 三个风险点
- 关键发现：
  - gotocr（GOT-OCR2.0）上游无 LICENSE（raw 404 + API null），按"未声明"处理
  - surya_2_5 权重为 AI PUBS OPEN RAIL-M（代码才是 Apache-2.0）
  - oxr 仓库 GitHub 标记 Other/NOASSERTION，以权重 LICENSE 正文（Apache-2.0）为准
- lint：21 通过 / 0 警告 / 0 失败