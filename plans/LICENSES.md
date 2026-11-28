# LICENSES · 许可清单（P1-12）

> 分层开源的可执行规则：目录级声明 + lint 逐项校验（每个样本/引擎带 license 字段）。

| 范围 | 许可 | 证据 | 状态 |
|---|---|---|---|
| 平台代码 app/ web/ scripts/ | 仓库 LICENSE（既有） | LICENSE 文件 | ✅ |
| kb/ 引擎档案 | 各引擎 license 字段 + license_evidence（sha256） | kb/engines/*.md | lint 校验中 |
| 已发布期数据（ep11–13 cells/GT） | 逐样本 SOURCES 行 | 期目录 SOURCES.md | lint 校验中 |
| 样本图片 | 自产（零版权）+ 第三方逐项来源 | samples/ manifest | 待补第三方项 |
| OmniDocBench 引用 | Apache-2.0 · 引用卡注明出处 | 其 README | ✅ 引用不复制 |
| 备用题库/判据细则 | 不公开（分层开源 §8.4） | — | ⏸ 缓开 |

待办：weights 许可与代码许可分离核查（CC-BY-NC 类非商用权重单独列）、字体/编译依赖许可（LaTeX 样本）、逐格数据再分发条款。
