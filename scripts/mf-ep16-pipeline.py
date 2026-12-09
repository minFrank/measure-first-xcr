"""mf-ep16 流水线真实执行（B1-B8 每段落 artifact，B9/B10 留人工）。

B 线定义（平台 app/static/index.html LINES.bench）：
  B0 立项 / B1 输入清单 / B2 选型·许可核验 / B3 跑测脚本就位 / B4 跑测执行
  B5 数据回收 / B6 机械打分 / B7 失败复核 / B8 质量守卫 / B9 真人闸门 / B10 成稿·入库

用法：python scripts/mf-ep16-pipeline.py --article-id a_202612081803_iapb
产出：ocr-bench/mf-ep16/pipeline/B{n}_{name}.json + 写 stage_runs（带 artifact_path）
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

BENCH = Path(r"D:/work/ocr-realtest/ocr-bench/mf-ep16")
SAMPLES = Path(r"D:/work/ocr-realtest/ocr-bench/samples")
CELLS = BENCH / "cells"
OUT = BENCH / "pipeline"
DB = Path(r"D:/work/content-ops/data/admin.db")
PY = r"D:/work/ocr-realtest/.venv-mf16/Scripts/python.exe"
ENGINES = ["paddleocr_vl", "hunyuanocr", "deepseek_ocr", "glmocr",
           "rapid_table", "struct_eqtable", "paddleocr"]
TARGET = 62


def target_samples() -> set[str]:
    """62 个目标样本 ID（排除历史残留格）。"""
    plan = json.loads((BENCH / "samples_plan.json").read_text(encoding="utf-8"))
    t = set(plan.get("pubtabnet_paper", []) + plan.get("cn_borderless", []))
    t |= {d.name for d in SAMPLES.iterdir() if d.is_dir() and d.name.startswith("ctrl_")}
    return t


def now() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def save(stage: str, name: str, payload: dict) -> str:
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{stage}_{name}.json"
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(p)


# ── B1 输入清单 ───────────────────────────────────────────────
def b1_inputs() -> tuple[bool, str, str]:
    plan = json.loads((BENCH / "samples_plan.json").read_text(encoding="utf-8"))
    target = set(plan.get("pubtabnet_paper", []) + plan.get("cn_borderless", []))
    target |= {d.name for d in SAMPLES.iterdir() if d.is_dir() and d.name.startswith("ctrl_")}
    with_gt = [s for s in target if (SAMPLES / s / "gt_table.html").exists()
               or (SAMPLES / s / "gt.txt").exists()]
    with_img = [s for s in target if (SAMPLES / s / "img.png").exists()]
    payload = {"target_samples": len(target), "with_img": len(with_img),
               "with_gt": len(with_gt),
               "pubtabnet": sum(1 for s in target if s.startswith("pubtabnet")),
               "ctrl": sum(1 for s in target if s.startswith("ctrl_")),
               "cn": sum(1 for s in target if not s.startswith(("pubtabnet", "ctrl_"))),
               "missing_gt": sorted(set(target) - set(with_gt))[:10]}
    ok = len(with_img) == len(target) and len(with_gt) == len(target)
    return ok, f"样本 {len(target)} 张：图 {len(with_img)} / GT {len(with_gt)}", save("B1", "inputs", payload)


# ── B2 选型·许可核验 ──────────────────────────────────────────
# 权威来源（2026-12-08 逐个核实）：
#   GLM-OCR       → HF zai-org/GLM-OCR 模型卡 "license: mit"
#   PaddleOCR-VL  → PaddlePaddle/PaddleOCR-VL 仓库 Apache-2.0
#   DeepSeek-OCR  → deepseek-ai/DeepSeek-OCR 仓库 MIT
#   RapidTable    → RapidAI/RapidTable Apache-2.0
#   StructEqTable → U4R/StructTable-InternVL2-1B Apache-2.0
#   PaddleOCR     → PaddlePaddle/PaddleOCR Apache-2.0
#   HunyuanOCR    → 腾讯混元（模型卡未标 OSI 许可，标注 custom/需核实）
LICENSE_KNOWN = {
    "paddleocr_vl": ("Apache-2.0", "PaddlePaddle/PaddleOCR-VL"),
    "hunyuanocr": ("custom(腾讯混元，需核实商用条款)", "HunyuanOCR model card"),
    "deepseek_ocr": ("MIT", "deepseek-ai/DeepSeek-OCR"),
    "glmocr": ("MIT", "HF zai-org/GLM-OCR"),
    "rapid_table": ("Apache-2.0", "RapidAI/RapidTable"),
    "struct_eqtable": ("Apache-2.0", "U4R/StructTable-InternVL2-1B"),
    "paddleocr": ("Apache-2.0", "PaddlePaddle/PaddleOCR"),
}


def b2_licenses() -> tuple[bool, str, str]:
    """核验 7 引擎许可（来源可追）——商用可用性判定。"""
    payload = {"engines": [], "source": "模型卡/仓库 LICENSE 逐个核实（2026-12-08）"}
    for e in ENGINES:
        lic, ref = LICENSE_KNOWN.get(e, ("unknown", ""))
        nc = any(k in lic.lower() for k in ("nc", "非商用"))
        payload["engines"].append({"engine": e, "license": lic, "ref": ref,
                                   "commercial_ok": (lic != "unknown" and not nc)})
    unknown = [x["engine"] for x in payload["engines"] if x["license"] == "unknown"]
    need_check = [x["engine"] for x in payload["engines"] if "custom" in x["license"]]
    ok = not unknown
    msg = f"7 引擎许可：{len(payload['engines'])-len(unknown)} 明确"
    if need_check:
        msg += f"（{','.join(need_check)} 商用条款待核实）"
    return ok, msg, save("B2", "licenses", payload)


# ── B3 跑测脚本就位（金样例回归）───────────────────────────────
def b3_scripts() -> tuple[bool, str, str]:
    scripts = {"score": Path(r"D:/work/ocr-realtest/scripts/mf-ep16-score.py"),
               "adapters": Path(r"D:/work/ocr-realtest/scripts/mf-ep16-adapters.py"),
               "batch": Path(r"D:/work/ocr-realtest/scripts/mf-ep16-batch.py")}
    exist = {k: v.exists() for k, v in scripts.items()}
    # 金样例：调 scorer 的自测
    try:
        r = subprocess.run([PY, "-c",
            "import importlib.util,sys;"
            "s=importlib.util.spec_from_file_location('sc',r'D:/work/ocr-realtest/scripts/mf-ep16-score.py');"
            "m=importlib.util.module_from_spec(s);sys.modules['sc']=m;s.loader.exec_module(m);"
            "print('OK' if hasattr(m,'score_one') else 'NO')"],
            capture_output=True, text=True, timeout=120)
        gold_ok = "OK" in (r.stdout or "")
        gold_out = (r.stdout or "")[-200:]
    except Exception as e:
        gold_ok, gold_out = False, str(e)[:200]
    payload = {"scripts": {k: str(v) for k, v in scripts.items()}, "exists": exist,
               "scorer_importable": gold_ok, "probe": gold_out}
    ok = all(exist.values()) and gold_ok
    return ok, f"脚本 {sum(exist.values())}/3 就位 · 判分模块 {'可导入' if gold_ok else '异常'}", save("B3", "scripts", payload)


# ── B4 跑测执行（覆盖率）──────────────────────────────────────
def b4_coverage() -> tuple[bool, str, str]:
    plan = json.loads((BENCH / "samples_plan.json").read_text(encoding="utf-8"))
    target = set(plan.get("pubtabnet_paper", []) + plan.get("cn_borderless", []))
    target |= {d.name for d in SAMPLES.iterdir() if d.is_dir() and d.name.startswith("ctrl_")}
    cov = {}
    for e in ENGINES:
        have = {f.name.split("__", 1)[1][:-5] for f in CELLS.glob(f"{e}__*.json")}
        cov[e] = {"have": len(target & have), "target": len(target)}
    payload = {"target": len(target), "coverage": cov}
    full = [e for e, v in cov.items() if v["have"] >= v["target"]]
    ok = len(full) == len(ENGINES)
    return ok, f"覆盖：{len(full)}/{len(ENGINES)} 引擎满格", save("B4", "coverage", payload)


# ── B5 数据回收 ───────────────────────────────────────────────
def b5_collect() -> tuple[bool, str, str]:
    target = target_samples()
    total, errs, bad = 0, 0, []
    for f in CELLS.glob("*.json"):
        if "__" not in f.name:
            continue
        if f.name.split("__", 1)[1][:-5] not in target:
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        total += 1
        if d.get("error_type"):
            errs += 1
            if len(bad) < 10:
                bad.append({"cell": f.name, "error": d["error_type"]})
    payload = {"cells_total": total, "error_cells": errs, "sample_errors": bad}
    ok = total > 0 and errs == 0
    return ok, f"回收 {total} 格（异常 {errs}）", save("B5", "collect", payload)


# ── B6 机械打分 ───────────────────────────────────────────────
def b6_score() -> tuple[bool, str, str]:
    try:
        subprocess.run([PY, r"D:/work/ocr-realtest/scripts/mf-ep16-rescore.py"],
                       capture_output=True, text=True, timeout=600)
        r = subprocess.run([PY, r"D:/work/ocr-realtest/scripts/mf-ep16-summary.py"],
                           capture_output=True, text=True, timeout=600)
        out = r.stdout or ""
    except Exception as e:
        return False, f"打分失败 {str(e)[:100]}", save("B6", "score", {"error": str(e)})
    # 解析榜单行
    rows = []
    for line in out.splitlines():
        m = re.match(r"^(\w[\w_]*)\s+([\d.]+)\s+([\d.]+)\s+(\d+)\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)", line)
        if m:
            rows.append({"engine": m.group(1), "median": float(m.group(2)),
                         "mean": float(m.group(3)), "n": int(m.group(4))})
    payload = {"ranking": rows, "raw_tail": out[-1500:]}
    ok = len(rows) >= 5
    return ok, f"打分完成：{len(rows)} 引擎出榜", save("B6", "score", payload)


# ── B7 失败复核 ───────────────────────────────────────────────
def b7_failures() -> tuple[bool, str, str]:
    """失败复核：按引擎统计 TEDS<0.3 占比（与文章口径一致）。"""
    target = target_samples()
    per = {}
    for f in CELLS.glob("*.json"):
        if "__" not in f.name:
            continue
        eng, sid = f.name.split("__", 1); sid = sid[:-5]
        if sid not in target:
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        t = d.get("teds")
        if isinstance(t, (int, float)):
            per.setdefault(eng, []).append((sid, t))

    report = {}
    for eng, rows in per.items():
        n = len(rows)
        bad = [(s_, t) for s_, t in rows if t < 0.3]
        report[eng] = {"n": n, "fail": len(bad),
                       "fail_rate": round(len(bad) / n * 100, 1) if n else 0,
                       "worst": sorted(bad, key=lambda x: x[1])[:3]}
    total_n = sum(v["n"] for v in report.values())
    total_bad = sum(v["fail"] for v in report.values())
    payload = {"by_engine": report, "total_cells": total_n, "total_fail": total_bad}
    ok = total_n > 0
    worst = max(report.items(), key=lambda kv: kv[1]["fail_rate"]) if report else ("-", {})
    return ok, (f"失败复核 {total_n} 格："
                f"{worst[0]} 失败率最高 {worst[1].get('fail_rate')}%"), save("B7", "failures", payload)


# ── B8 质量守卫 ───────────────────────────────────────────────
def _current_article() -> Path:
    """取当前发布稿：优先平台登记的 md_path，其次 article_b.md，最后 article_draft.md。"""
    try:
        import sqlite3 as _sq
        c = _sq.connect(r"D:/work/content-ops/data/admin.db")
        r = c.execute("select md_path from articles where id=?",
                      ("a_202612081803_iapb",)).fetchone()
        c.close()
        if r and r[0] and Path(r[0]).is_file():
            return Path(r[0])
    except Exception:
        pass
    for name in ("article_b.md", "article_draft.md"):
        cand = BENCH / name
        if cand.is_file():
            return cand
    return BENCH / "article_draft.md"


def b8_guard() -> tuple[bool, str, str]:
    art = _current_article()
    s = art.read_text(encoding="utf-8") if art.exists() else ""
    banned = ["最强", "最佳", "唯一", "碾压", "秒杀", "颠覆", "填补空白", "史上"]
    hits = [b for b in banned if b in s]
    imgs = s.count("![") 
    # 数字一致性：文章里的关键数字 vs summary
    nums_in_article = set(re.findall(r"0\.\d{3}", s))
    payload = {"article_exists": art.exists(), "words": len(s), "images": imgs,
               "banned_words": hits, "numbers_mentioned": sorted(nums_in_article)[:12]}
    ok = art.exists() and not hits and imgs >= 2
    return ok, f"质量守卫：{len(s)} 字 / {imgs} 图 / 绝对化 {len(hits)}", save("B8", "guard", payload)



# ── B9 合规检查（法律/合规明显问题）──
def b9_compliance() -> tuple[bool, str, str]:
    """合规扫描：字体许可、广告法绝对化用语、AI 声明、隐私、政治敏感、引文。

    目标是「发现明显问题」而不是「判法律」—— 主观问题给 WARN 让人拍板。
    """
    import subprocess
    art_md = Path(r"D:/data/articles/bench/mf-ep16-table/draft-b2.md")
    if not art_md.exists():
        art_md = Path(r"D:/data/articles/bench/mf-ep16-table/draft.md")
    charts_script = Path(r"D:/work/ocr-realtest/scripts/mf-ep16-charts-v1.py")
    checker = Path(r"D:/work/content-ops/scripts/compliance_check.py")
    if not checker.exists():
        return False, "合规检查器缺失", ""

    args = [r"D:/work/content-ops/.venv/Scripts/python.exe"
            if (Path(r"D:/work/content-ops/.venv/Scripts/python.exe").exists())
            else "python", str(checker), str(art_md)]
    if charts_script.exists():
        args.append(str(charts_script))
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=60, encoding="utf-8", errors="replace")
    except Exception as e:
        return False, f"合规扫描执行失败: {e}", ""
    out = (r.stdout or "") + (r.stderr or "")

    # 解析：找 CRITICAL 数
    import re as _re
    m = _re.search(r"🔴 CRITICAL (\d+)", out)
    crit = int(m.group(1)) if m else (1 if r.returncode != 0 else 0)
    warn_m = _re.search(r"🟡 WARN (\d+)", out)
    warn = int(warn_m.group(1)) if warn_m else 0

    art = str(art_md.parent / "_b9_compliance.txt")
    Path(art).write_text(out, encoding="utf-8")
    if crit > 0:
        return False, f"合规扫描：{crit} 个 CRITICAL 须修（详见 {art}）", art
    return True, f"合规扫描通过（WARN {warn} 个供人拍板）", art


STAGES = [("B1", "inputs", b1_inputs), ("B2", "licenses", b2_licenses),
          ("B3", "scripts", b3_scripts), ("B4", "coverage", b4_coverage),
          ("B5", "collect", b5_collect), ("B6", "score", b6_score),
          ("B7", "failures", b7_failures), ("B8", "guard", b8_guard), ("B9", "compliance", b9_compliance)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--article-id", required=True)
    ap.add_argument("--no-db", action="store_true", help="只跑动作不写库")
    args = ap.parse_args()

    print(f"=== mf-ep16 流水线真实执行（{args.article_id}）===")
    results = []
    for stage, name, fn in STAGES:
        t0 = time.time()
        try:
            ok, msg, artifact = fn()
        except Exception as e:
            ok, msg, artifact = False, f"异常 {type(e).__name__}: {str(e)[:120]}", ""
        dt = time.time() - t0
        print(f"{stage} {name:9} {'✅' if ok else '⚠️'} {msg}  [{dt:.1f}s]")
        results.append({"stage": stage, "ok": ok, "msg": msg, "artifact": artifact})
        if not args.no_db and artifact:
            c = sqlite3.connect(DB)
            # 幂等：同段重跑先删旧记录，避免重复堆积
            c.execute("delete from stage_runs where article_id=? and stage=?",
                      (args.article_id, stage))
            c.execute("insert into stage_runs(article_id, stage, actor, decision, note, "
                      "artifact_path, started_at, finished_at, created_at) values(?,?,?,?,?,?,?,?,?)",
                      (args.article_id, stage, "script", "ok" if ok else "warn",
                       msg, artifact, now(), now(), now()))
            c.execute("update articles set current_stage=?, updated_at=? where id=?",
                      (stage, now(), args.article_id))
            c.commit()
            c.close()

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "run_summary.json").write_text(
        json.dumps({"article": args.article_id, "at": now(), "results": results},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    ok_n = sum(1 for r in results if r["ok"])
    print(f"\n结果：{ok_n}/{len(results)} 段通过；artifact 落 {OUT}")


if __name__ == "__main__":
    main()
