---
slug: cer-v1
version: 1
definition: "CER = (S + D + I) / N，S=替换、D=删除、I=插入，N=GT 归一化后长度"
caliber: "同一台机器（Ryzen 7 5700G，CPU 推理）实测值；跨机不可直接比；速度取稳态（丢弃首次冷启动），wall 与 CER 分开记录"
basis: "docs/TEST-CHARTER.md §2 判据原文"
changed_at: 2026-11-22
supersedes: none
---

# 判据 cer-v1

## 适用期次

| 期 | criteria_ref | 主判据字段 |
|---|---|---|
| ep11-ocr | `cer-v1@1` | `cer_main`（同时保留 `cer_ws`） |
| ep12-ocr2 | `cer-v1@1` | `cer` |
| ep13-docparse | `cer-v1@1` | `cer_median` |

## 已知口径差异（不得忽略）

1. **ep11 同时记录 `cer_main` 与 `cer_ws`**：同一期内的两种归一化口径。
   迁移时 `cer_main → cer_median`，`cer_ws` 原样保留；**主判据统一用 `cer_main`**。
   两者的精确定义在源头脚本里没有写死注释 → 见 TODO。
2. **ep12 只有单一 `cer`**，无去空白版本。
3. 三期都缺逐次 CER 分布（ep11/ep12 无 `reps`），
   跨期比较只能用中位数，**不得报置信区间**。

## 变更纪律

- 改判据必须升 `version`，`supersedes` 写明被替代版本。
- 期次通过 `EPISODE.json.criteria_ref` 锁定，**缺该字段不得开跑**（`docs/TEST-CHARTER.md` §2）。
- 不同 `criteria_version` 的期不得进同一张榜（`kb/SCHEMA.md` → leaderboard.json）。

## TODO（待核，勿在稿内当作已知）

- [ ] 补齐 `cer_main` / `cer_ws` 的精确定义（归一化范围、空白处理规则）
- [ ] 确认 ep13 是否也记录了去空白版本
