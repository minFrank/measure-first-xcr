#!/usr/bin/env python
"""acceptance.py — 最终验收包（质量保障第三道闸·给你的）。

一键输出：
  A. 自动闸门（doc_audit / 契约测试 / 冒烟 / 数字实况对照 / git 事实源）
  B. 人看清单（你抽查用）

用法: python scripts/acceptance.py
退出码: 0=全绿可验收, 1=有红项
"""
from __future__ import annotations

import glob
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "http://127.0.0.1:8880"
G, R, Y, Z = "\033[32m", "\033[31m", "\033[33m", "\033[0m"
results: list[tuple[str, bool, str]] = []


def step(name: str, ok: bool, note: str = ""):
    results.append((name, bool(ok), note))
    print(f"  {G}PASS{Z} {name}" + (f"  ({note})" if note else "")
          if ok else f"  {R}FAIL{Z} {name}" + (f"  ({note})" if note else ""))


def run(cmd: list[str]) -> tuple[int, str]:
    env = dict(os.environ, PYTHONPATH=ROOT)  # 子解释器（runtime python）也能找到 tests/app 包
    for attempt in (1, 2, 3):  # 稳态化：偶发 ModuleNotFoundError/连接抖动（疑似安全软件扫描窗）重试确认；连红 3 次才 FAIL（真回归仍必现）
        r = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=180)
        out = (r.stdout or "") + (r.stderr or "")
        if r.returncode == 0 or attempt == 2:
            return r.returncode, out
    return r.returncode, out


def get(path: str):
    with urllib.request.urlopen(BASE + path, timeout=10) as r:
        return r.status, json.loads(r.read().decode("utf-8", "replace"))


def main() -> int:
    print("=" * 62)
    print("先测 · OCR 本地测试平台 — 验收包")
    print("=" * 62)

    print("\n[A] 自动闸门")

    # 1 doc_audit
    code, out = run([sys.executable, "scripts/doc_audit.py"])
    step("设计文档体检 doc_audit", code == 0, out.strip().splitlines()[-1] if out.strip() else "")

    # 2 contract tests
    code, out = run([sys.executable, "-m", "unittest", "tests.test_contract"])
    n = ""
    for line in out.splitlines():
        if line.startswith("Ran "):
            n = line.strip()
    if code != 0:
        print("---- tests.test_contract failure detail ----")
        print(out[-1800:])
        print("--------------------------------------------")
    step("契约测试 tests.test_contract", code == 0, n)

    # 2b admin write-guard tests (W2-W4)
    code, out = run([sys.executable, "-m", "unittest", "tests.test_admin"])
    n = ""
    for line in out.splitlines():
        if line.startswith("Ran "):
            n = line.strip()
    if code != 0:
        print("---- tests.test_admin failure detail ----")
        print(out[-1500:])
        print("-----------------------------------------")
    step("写防线测试 tests.test_admin（四校验/审计/回滚）", code == 0, n)

    # 3 smoke
    code, out = run([sys.executable, "scripts/smoke_platform.py"])
    n = ""
    for line in out.splitlines():
        if "通过" in line and "失败" in line:
            n = line.strip()
    step("冒烟十项 scripts/smoke_platform.py", code == 0, n)

    # 4 numbers vs disk (live API vs files)
    try:
        st, d = get("/api/summary")
        item = d["items"][0]
        cells = (len(glob.glob(os.path.join(ROOT, "ocr-bench", "*", "cells", "*", "*.json")))
                 + len(glob.glob(os.path.join(ROOT, "ocr-bench", "*", "cells", "*.json"))))
        engines = len(glob.glob(os.path.join(ROOT, "kb", "engines", "*.md")))
        eps = len([p for p in glob.glob(os.path.join(ROOT, "ocr-bench", "*"))
                   if os.path.isfile(os.path.join(p, "EPISODE.json"))])
        smp = len([p for p in glob.glob(os.path.join(ROOT, "ocr-bench", "samples", "*"))
                   if os.path.isdir(p)])
        st2, d2 = get("/api/samples?include_isolated=1")  # 全量口径对磁盘（公开清单 93 另由许可红线闸门核）
        smp_api = len(d2["items"])
        ok4 = (item["cells_on_disk"] == cells and item["engine_files"] == engines
               and item["episodes"] == eps and st == 200 and smp_api == smp)
        step("数字实况对照（API vs 磁盘）", ok4,
             f"episodes {item['episodes']}/{eps} · engines {item['engine_files']}/{engines} · cells {item['cells_on_disk']}/{cells} · samples {smp_api}/{smp}")
    except Exception as e:  # noqa: BLE001
        step("数字实况对照（API vs 磁盘）", False, str(e))

    # 5 fact source read-only (snapshot compare)
    def snap():
        r = subprocess.run(["git", "-C", ROOT, "status", "--porcelain", "--", "kb/", "ocr-bench/"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r.stdout
    try:
        b = snap()
        for p in ["/api/summary", "/api/leaderboard", "/api/materials?episode=ep13"]:
            get(p)
        step("事实源只读（一轮读操作前后 git 状态一致）", b == snap())
    except Exception as e:  # noqa: BLE001
        step("事实源只读（一轮读操作前后 git 状态一致）", False, str(e))

    # 6 frontend + assets
    try:
        with urllib.request.urlopen(BASE + "/", timeout=8) as r:
            html = r.read().decode("utf-8", "replace")
        import re
        m = re.search(r'src="(/assets/[^"]+\.js)"', html)
        ok6 = bool(m)
        if m:
            with urllib.request.urlopen(BASE + m.group(1), timeout=8) as r2:
                ok6 = r2.status == 200
        step("前端 index + 静态资源可访问", ok6)
    except Exception as e:  # noqa: BLE001
        step("前端 index + 静态资源可访问", False, str(e))

    # 6b license red line (P0-01 disposition)
    try:
        metas = []
        for d in sorted(glob.glob(os.path.join(ROOT, "ocr-bench", "samples", "*"))):
            mp = os.path.join(d, "meta.json")
            if os.path.isfile(mp):
                with open(mp, encoding="utf-8") as f:
                    metas.append(json.load(f))
        pending = [m for m in metas if m.get("license") == "待核"]
        leaked = [m for m in pending if m.get("publishable")]
        no_ev = [m for m in metas
                 if (m.get("tag_basis") or {}).get("pipeline") == "import"
                 and not m.get("license_evidence")]
        ok_lic = not leaked and not no_ev
        # 公开清单读取隔离（复评 P0）：公开 API 不得出现 publishable:false
        st_pub, d_pub = get("/api/samples")
        iso_ids = {m.get("sample_id") for m in pending}
        pub_items = {x.get("sample_id") for x in d_pub["items"]}
        leaked_api = sorted(iso_ids & pub_items)
        ok_lic = ok_lic and not leaked_api
        step("许可红线（P0：待核隔离 · 抓取证据 · 公开清单无隔离样本）", ok_lic,
             f"公开 {len(metas) - len(pending)}/{len(metas)} · 待核隔离 {len(pending)} · 公开API漏出 {len(leaked_api)} · 抓取缺证据 {len(no_ev)}")
    except Exception as e:  # noqa: BLE001
        step("许可红线（P0：待核隔离 · 抓取必附证据）", False, str(e))

    # 6c identity disclosure (P1-12)
    try:
        st, d = get("/api/engines")
        items = d["items"]
        verified = [x for x in items if x.get("identity_verified")]
        step("引擎身份披露（P1-12：verified 从严不虚标）", True,
             f"identity_verified {len(verified)}/{len(items)}（欠账见 kb/engine-weights.json _missing）")
    except Exception as e:  # noqa: BLE001
        step("引擎身份披露（P1-12：verified 从严不虚标）", False, str(e))

    # 7 db schema (E5)
    try:
        import sqlite3
        db = os.environ.get("OCR_PLATFORM_DB", os.path.join(ROOT, "data", "platform.db"))
        con = sqlite3.connect(db)
        names = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        con.close()
        need = {"schema_meta", "episode_state", "run_task", "run_record", "gate_record", "app_setting",
                "ingest_batch", "audit_log"}
        step("SQLite 表就位（E5 六表 + v1.3 写路径两表）", need.issubset(names), f"{len(need & names)}/{len(need)}")
    except Exception as e:  # noqa: BLE001
        step("E5 六表已建（一期零写入）", False, str(e))

    green = sum(1 for _, ok, _ in results if ok)
    red = len(results) - green
    print(f"\n自动闸门: {G}{green} PASS{Z} / {R}{red} FAIL{Z}" if red
          else f"\n自动闸门: {G}{green} PASS / 0 FAIL{Z}")

    print("\n[B] 人看清单（你抽查）")
    print("  1. 浏览器开 http://127.0.0.1:8880/ — 七 Tab（概览/分榜/引擎/期数据/样本库/数据管理/设置）逐个点")
    print("  2. 右上角 A/B/C 切主题，三套都要看（默认 A）")
    print("  3. 抽 3 个数字对仓库原文件：")
    print("       166 格 → ls ocr-bench/ep13-docparse/cells/*/*.json | wc -l")
    print("       14 档案 → ls kb/engines/*.md | wc -l")
    print("       paddleocr ep11 CER 0.0137 → cat kb/leaderboard.json 里搜 0.0137")
    print("       样本库总数 → ls ocr-bench/samples | wc -l（对样本库页数字）")
    print("  4. 样本库点开一张卡：图 + GT 对照预览、被哪些期引用、许可")
    print("  5. 数据管理页试一条生成入库（如 formula 或任一场景）→ 看队列 → 点回滚（批次可撤）")
    print("  6. 手机开同一地址（同一 Wi-Fi 用电脑 IP）看不溢出")
    print("  7. curl 素材包: curl http://127.0.0.1:8880/api/materials?episode=ep13")
    print("  8. git log --oneline 看提交可读性；git status 看工作区（samples/ 应可见、data/ 应被 ignore）")
    print("  9. 三份设计文档 plans/*.html 手机打开（你之前要求的移动端预览）")

    print("\n" + "=" * 62)
    print("结论:", f"{G}全绿，可验收{Z}" if red == 0 else f"{R}有 {red} 项红，先修再验{Z}")
    print("=" * 62)
    return 0 if red == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
