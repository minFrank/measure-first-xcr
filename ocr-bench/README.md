# ocr-bench/（期数据，期自包含）

每期一个目录（V6d 规格）：`EPISODE.json`（含 `criteria_ref`）、`cells/`、`runs/`、`samples/`、`gt/`、`outputs/`。

期内只存快照与指针（`sample_sha`、`criteria_ref`）；跨期事实一律在 `../kb/`。
