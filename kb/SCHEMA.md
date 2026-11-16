# KB Schema（实体定义与可断言规则）

> 单源原则：本目录是跨期事实的唯一权威；写稿取数必须回指本目录条目。

## 实体

### engines/（K1 引擎档案）
- 路径：`kb/engines/<slug>.md`
- frontmatter 必填：`name / owner / license / license_evidence / weights_ref / star_at / lineage / first_tested / last_tested`
- **可断言**：
  - `license_evidence` 必须指向**读过的 LICENSE 正文摘录路径**（lint 校验存在）
  - `weights_ref` 必须指向 MANIFEST 条目（路径 + sha256）
  - 正文含：技术路线、在册状态、历期成绩表（聚合自 cells，不手抄）
  - 稿内引用引擎名时必须能链到档案

### criteria/（K2 判据版本）
- 路径：`kb/criteria/<slug>.md`
- 字段：`version / definition / caliber / basis(出处) / changed_at / supersedes`
- **可断言**：
  - `EPISODE.json` 必须有 `criteria_ref: {slug}@version`，**缺字段不得开跑**
  - 判据变更不升 `version` → lint FAIL

### trends/（K3 动向卡）
- 路径：`kb/trends/YYYY-MM-<slug>.md`
- 字段：`type(new_engine|major_release|license_change) / source_url / ingested / sha256 / verdict(必测|选测|观察) / engine_ref`
- **可断言**：新引擎入库必须有评估卡；评估卡必须指到 `engines/`（或显式标「未建档」）

### samples/（K5 样本母本）
- 路径：`kb/samples/<id>/{image, gt.txt, SOURCES.md}`
- **可断言**：母本缺 `SOURCES.md` 行 → 禁止被任何期引用

### leaderboard.json（K4 跨期总榜）
- 字段：`engine / criteria_version / episodes[] / metrics / rank`
- **可断言**：
  - 只聚合 `criteria_version` 相同的期
  - 榜内引擎必须有 `engines/` 档案；出现的期必须有 `criteria_ref`

### episodes.json（期索引）
- 每期一行：`ep / title / criteria_ref / published / article_url`

## 治理
- `index.md`：实体清单与状态
- `log.md`：每次变更一行（日期、实体、动作、原因）
- **lint（K6，周跑）**：断链 / 孤儿 / frontmatter 缺字段 / stale / 判据未升版 / 榜单引用无档案 / 期缺 criteria_ref → 结果进平台 W 卡
