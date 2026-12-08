"""readers.py — 读取适配层：4 类文件解析成 models，纯函数、只读、坏文件不崩整站。

只用 Path.read_text / glob；全模块无写模式打开（只读防线第 2 道）。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import models


def _frontmatter(md: Path) -> dict:
    """引擎档案 md 的 --- 块 → dict；块缺失只给 file+h1，不抛错。"""
    try:
        txt = md.read_text(encoding="utf-8", errors="replace")
    except Exception as e:  # noqa: BLE001
        return {"file": md.name, "error": str(e)[:120], "degraded": True}
    out: dict = {"file": md.name}
    m = re.match(r"^---\n([\s\S]*?)\n---", txt)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip()
    h = re.search(r"^# (.+)$", txt, re.M)
    if h:
        out["h1"] = h.group(1).strip()
    # P0-8: identity fields — missing weights_ref → degraded（残缺，不入榜）
    # v1.3 修正（P1-12）：identity_verified 从严——weights_ref + manifest_sha(64hex) 齐备才置真，
    # 不再「字段存在即核验」。历史欠账（kb/engine-weights.json _missing）如实标注 identity_note，
    # 不借欠账打 degraded（degraded=残缺不可用；身份未核验是另一维度，显式字段交下游判断）。
    w = str(out.get("weights_ref") or "")
    msha = str(out.get("manifest_sha") or "")
    sha_ok = bool(re.fullmatch(r"[0-9a-f]{64}", msha))
    out["identity_verified"] = bool(w and sha_ok)
    out["degraded"] = not bool(w)  # 旧语义：weights_ref 缺失才是残缺
    if w and not sha_ok:
        out["identity_note"] = "manifest_sha 未登记（见 kb/engine-weights.json _missing 欠账清单）"
    return out


def _load_json(p: Path) -> tuple[object | None, str | None]:
    try:
        return json.loads(p.read_text(encoding="utf-8")), None
    except Exception as e:  # noqa: BLE001
        return None, f"{p.name}: {str(e)[:160]}"


def load_leaderboard(root: Path) -> tuple[dict | None, str | None]:
    return _load_json(root / "kb" / "leaderboard.json")


def load_engines(root: Path) -> list[dict]:
    d = root / "kb" / "engines"
    if not d.is_dir():
        return []
    return [_frontmatter(f) for f in sorted(d.glob("*.md"))]


def episode_dirs(root: Path) -> list[Path]:
    b = root / "ocr-bench"
    if not b.is_dir():
        return []
    return sorted(p for p in b.iterdir() if p.is_dir() and (p / "EPISODE.json").exists())


def load_episode(ep_dir: Path) -> tuple[dict | None, str | None]:
    return _load_json(ep_dir / "EPISODE.json")


def cells_digest(ep_dir: Path) -> dict:
    """cells 聚合：total/status 分布/引擎计数/失败清单(截断50)。
    兼容两种落盘结构：ep13 子目录 cells/<engine>/*.json 与 ep11/12 平铺 cells/*.json。"""
    cells_dir = ep_dir / "cells"
    if cells_dir.is_dir():
        files = list(cells_dir.glob("*/*.json")) + list(cells_dir.glob("*.json"))
    else:
        files = []
    status: dict[str, int] = {}
    engines: dict[str, int] = {}
    fails: list[dict] = []
    detail: list[dict] = []
    unparsable = 0
    for f in files:
        data, err = _load_json(f)
        if err or not isinstance(data, dict):
            unparsable += 1
            continue
        st = str(data.get("status", "?"))
        status[st] = status.get(st, 0) + 1
        eng = str(data.get("engine", "?"))
        engines[eng] = engines.get(eng, 0) + 1
        detail.append({
            "cell": str(data.get("cell_key", f.stem))[:80],
            "sample_id": str(data.get("sample_id") or data.get("sample") or "")[:64],
            "engine": eng,
            "cer_median": data.get("cer_median"),
            "status": st,
            "err": str(data.get("err") or "")[:120],
        })
        if st != "complete" or data.get("err"):
            fails.append({
                "cell": str(data.get("cell_key", f.stem))[:80],
                "engine": eng,
                "status": st,
                "err": str(data.get("err") or "")[:120],
                "image_path": f"ocr-bench/{ep_dir.name}/{f.relative_to(ep_dir).as_posix()}",
            })
    if unparsable:
        status["_unparsable"] = unparsable
        # P2-01：坏 JSON 也进失败清单（此前漏出 badcase）
        fails.append({
            "cell": f"_unparsable x{unparsable}",
            "engine": "?",
            "status": "_unparsable",
            "err": f"{unparsable} 个 cell JSON 解析失败",
            "image_path": f"ocr-bench/{ep_dir.name}/cells/",
        })
    return {
        "total": len(files),
        "status": status,
        "engines": engines,
        "fails": fails[:50],
        "fails_total": len(fails),
        "cells": detail,
    }


def summary(root: Path) -> dict:
    lb, _ = load_leaderboard(root)
    boards = (lb or {}).get("boards", [])
    engines = load_engines(root)
    eps = episode_dirs(root)
    cells_total = sum(cells_digest(d)["total"] for d in eps)
    criteria = sorted({b.get("criteria_ref", "") for b in boards if b.get("criteria_ref")})
    # source_commit lives in leaderboard.json (E2 decision)
    return {
        "episodes": len(boards),
        "engine_files": len(engines),
        "episode_dirs": len(eps),
        "cells_on_disk": cells_total,
        "criteria": criteria,
        "source_commit": (lb or {}).get("source_commit", ""),
    }


def safe_segment(s: str) -> bool:
    """路径段白名单：拒绝 .. 与斜杠（P1-9）。"""
    return bool(re.fullmatch(r"[A-Za-z0-9_-]+", s))


def load_samples(root: Path) -> tuple[list[dict], list[str]]:
    """全局样本库（v1.3）：ocr-bench/samples/<id>/meta.json → 列表。
    meta 坏 → 该样本降级条目（degraded=true），不崩不造。"""
    base = root / "ocr-bench" / "samples"
    items: list[dict] = []
    errs: list[str] = []
    if not base.is_dir():
        return items, errs
    for d in sorted(base.iterdir()):
        if not d.is_dir():
            continue
        meta_p = d / "meta.json"
        if not meta_p.is_file():
            items.append({"sample_id": d.name, "degraded": True, "error": "meta.json 缺失"})
            errs.append(f"{d.name}: meta.json 缺失")
            continue
        data, err = _load_json(meta_p)
        if err or not isinstance(data, dict):
            items.append({"sample_id": d.name, "degraded": True, "error": err or "meta 坏"})
            errs.append(err or f"{d.name}: meta 坏")
            continue
        data.setdefault("sample_id", d.name)
        data["img_exists"] = (d / "img.png").is_file()
        data["gt_exists"] = (d / "gt.txt").is_file()
        items.append(data)
    return items, errs
