#!/usr/bin/env python
"""check_engine_updates.py — 引擎版本检查与提醒（方案 A · 2026-11-28）。

按 kb/engines/*.md 的 upstream_kind/upstream_url 查上游最新状态，与实测版本基线对比：
  hf     → https://huggingface.co/api/models/{repo}（lastModified/sha/tags）
  pypi   → https://pypi.org/pypi/{name}/json（info.version）
  github → https://api.github.com/repos/{id}/releases/latest（tag_name）
  local  → 跳过（本地构建无上游）

判定口径：
  - version 基线「未登记」→ 状态 baseline_missing（无法对比，如实列出 latest_seen 供人工登记）
  - HF 类：上游 lastModified 晚于 last_tested → upstream_newer（权重动过）；否则 up_to_date
  - pypi/github 类：上游版本字符串与基线中的版本号不同 → version_differs（列出两边字符串）
输出：
  - 终端报告（有人看的清单）
  - kb/engine-updates.json 快照（平台 /api/engine-updates 读它）
用法: python scripts/check_engine_updates.py [--timeout 20]
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINES = os.path.join(ROOT, "kb", "engines")
OUT = os.path.join(ROOT, "kb", "engine-updates.json")
UA = {"User-Agent": "ocr-realtest-version-check/1.0"}


def frontmatter(path: str) -> dict:
    s = open(path, encoding="utf-8").read()
    m = re.match(r"^---\n([\s\S]*?)\n---", s)
    out = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip()
    return out


def fetch_json(url: str, timeout: int):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def check_one(name: str, fm: dict, timeout: int) -> dict:
    kind = fm.get("upstream_kind", "")
    url = fm.get("upstream_url", "")
    base_ver = fm.get("version", "")
    last_tested = fm.get("last_tested", "")
    rec = {"engine": name, "name": fm.get("name", name), "kind": kind, "upstream_url": url,
           "baseline_version": base_ver, "last_tested": last_tested,
           "status": "unknown", "latest_seen": "", "detail": "", "checked_at": datetime.datetime.now().isoformat(timespec="seconds")}

    if kind == "local" or not url or url.startswith("待核"):
        rec["status"] = "skipped" if kind == "local" else "baseline_missing"
        rec["detail"] = "本地构建无上游" if kind == "local" else "上游 URL 待核，无法检查"
        return rec

    try:
        if kind == "hf":
            m = re.search(r"huggingface\.co/([^/\s]+/[^/\s?#]+)", url)
            if not m:
                rec["status"] = "unknown"; rec["detail"] = "upstream_url 非 HF 链接"
                return rec
            repo = m.group(1)
            d = fetch_json(f"https://huggingface.co/api/models/{repo}", timeout)
            last_mod = (d.get("lastModified") or "")[:10]
            sha = (d.get("sha") or "")[:12]
            rec["latest_seen"] = f"sha {sha} · updated {last_mod}"
            if "未登记" in base_ver:
                rec["status"] = "baseline_missing"
                rec["detail"] = f"上游快照已取（{last_mod}），实测基线未登记——请人工登记后才可对比"
            elif last_tested and last_mod > last_tested:
                rec["status"] = "upstream_newer"
                rec["detail"] = f"上游权重在实测（{last_tested}）之后有更新（{last_mod}）——榜单数字基于旧件，建议排复测"
            else:
                rec["status"] = "up_to_date"
                rec["detail"] = f"上游无晚于实测日（{last_tested}）的更新"
        elif kind == "pypi":
            pkg = re.search(r"pypi\.org/project/([^/\s]+)", url)
            pkg = pkg.group(1) if pkg else url.rstrip("/").split("/")[-1]
            d = fetch_json(f"https://pypi.org/pypi/{pkg}/json", timeout)
            latest = (d.get("info") or {}).get("version", "")
            rec["latest_seen"] = f"PyPI {latest}"
            m2 = re.search(r"(\d+\.\d+(?:\.\d+)?(?:a\d+|b\d+|rc\d+)?)", base_ver)
            if "未登记" in base_ver:
                rec["status"] = "baseline_missing"
                rec["detail"] = f"上游最新 {latest}，实测基线未登记——请人工登记后才可对比"
            elif m2 and m2.group(1) != latest:
                rec["status"] = "version_differs"
                rec["detail"] = f"实测基线 {m2.group(1)} → 上游最新 {latest}（是否升级需评估）"
            else:
                rec["status"] = "up_to_date"
                rec["detail"] = f"与上游最新 {latest} 一致"
        elif kind == "github":
            m = re.search(r"github\.com/([^/\s]+/[^/\s?#]+)", url)
            if not m:
                rec["status"] = "unknown"; rec["detail"] = "upstream_url 非 GitHub 链接"
                return rec
            repo = m.group(1)
            try:
                d = fetch_json(f"https://api.github.com/repos/{repo}/releases/latest", timeout)
                tag = d.get("tag_name", "")
                rec["latest_seen"] = f"release {tag}"
                if "未登记" in base_ver:
                    rec["status"] = "baseline_missing"
                    rec["detail"] = f"上游最新 release {tag}，实测基线未登记"
                elif tag and tag.lstrip("vV") not in base_ver:
                    rec["status"] = "version_differs"
                    rec["detail"] = f"实测基线 {base_ver[:20]} → 上游 release {tag}"
                else:
                    rec["status"] = "up_to_date"
                    rec["detail"] = f"与上游 release {tag} 一致"
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    rec["status"] = "no_release"
                    rec["detail"] = "上游无 release（仓库无版本标签）"
                else:
                    raise
        else:
            rec["status"] = "unknown"
            rec["detail"] = f"未知 upstream_kind：{kind}"
    except Exception as e:  # noqa: BLE001
        rec["status"] = "check_failed"
        rec["detail"] = f"检查失败（网络/接口）：{str(e)[:100]}"
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--timeout", type=int, default=20)
    args = ap.parse_args()

    records = []
    for f in sorted(os.listdir(ENGINES)):
        if not f.endswith(".md"):
            continue
        fm = frontmatter(os.path.join(ENGINES, f))
        records.append(check_one(f[:-3], fm, args.timeout))

    out = {
        "schema": 1,
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "summary": {},
        "engines": records,
    }
    for r in records:
        out["summary"][r["status"]] = out["summary"].get(r["status"], 0) + 1
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    # terminal report
    print("引擎版本检查（对比实测基线）：")
    alert = []
    for r in records:
        mark = {"upstream_newer": "▲ 有更新", "version_differs": "▲ 版本不同", "up_to_date": "✓",
                "baseline_missing": "○ 基线未登记", "skipped": "－", "no_release": "○",
                "check_failed": "✗", "unknown": "?"}.get(r["status"], "?")
        print(f"  {mark} {r['name']:22s} {r['detail'][:72]}")
        if r["status"] in ("upstream_newer", "version_differs"):
            alert.append(r["name"])
    print(f"\n快照已写 {os.path.relpath(OUT, ROOT)}（summary: {out['summary']}）")
    if alert:
        print(f"提醒：{len(alert)} 个引擎上游有变化（{'、'.join(alert)}）——榜单数字时效请评估复测")
    return 0


if __name__ == "__main__":
    sys.exit(main())
