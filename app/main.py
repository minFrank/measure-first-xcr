"""main.py — 本地 OCR 测试平台（8880）API 层。GET-only、只读事实源、统一 envelope。

契约真源: plans/api-contract.yaml（破坏性变更升 ?v=2 并同步 8879）。
"""
from __future__ import annotations

import os
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import db, readers

ROOT = Path(os.environ.get("OCR_REPO_ROOT", Path(__file__).resolve().parent.parent))
STATIC = ROOT / "web" / "dist"  # E6: dist 提交进仓，由 FastAPI 挂载
START = time.time()
DB_PATH = Path(os.environ.get("OCR_PLATFORM_DB", ROOT / "data" / "platform.db"))
THEME_DEFAULT = os.environ.get("OCR_THEME_DEFAULT", "a")

app = FastAPI(title="ocr-realtest 本地测试平台", version="0.1.0")
# CORS: 本机 8879 跨端口调素材 API（精确到 origin）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8879", "http://localhost:8879"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

# web/dist assets (E6: dist committed; index references /assets/*)
_assets = ROOT / "web" / "dist" / "assets"
if _assets.is_dir():
    app.mount("/assets", StaticFiles(directory=str(_assets)), name="assets")


def envelope(items, errors=None, source=None):
    errors = errors or []
    return {
        "items": items,
        "errors": errors,
        "degraded": bool(errors),
        "source": source or {},
    }


@app.on_event("startup")
def _startup():
    # E5: build all tables at phase 1, zero writes to content
    con = db.connect(DB_PATH)
    con.close()


# ---------------------------------------------------------------- pages
@app.get("/")
def index():
    idx = STATIC / "index.html"
    if idx.exists():
        # index.html 不缓存（assets 走内容 hash 文件名可长缓存）——否则改版后用户端看旧页
        return FileResponse(idx, headers={"Cache-Control": "no-cache, must-revalidate"})
    return JSONResponse({"detail": "frontend not built (web/dist)"}, status_code=503)


# ---------------------------------------------------------------- APIs
@app.get("/api/health")
def health():
    from . import db as _db
    return {
        "ok": True,
        "root": str(ROOT),
        "kb": (ROOT / "kb").is_dir(),
        "bench": (ROOT / "ocr-bench").is_dir(),
        "db": str(_db.db_path()),
        "uptime_s": round(time.time() - START, 1),
    }


@app.get("/api/summary")
def api_summary():
    s = readers.summary(ROOT)
    return envelope([s], source={"commit": s.get("source_commit", "")})


@app.get("/api/leaderboard")
def api_leaderboard():
    lb, err = readers.load_leaderboard(ROOT)
    if err:
        raise HTTPException(500, err)
    lb = lb or {}
    src = {"commit": lb.get("source_commit", ""), "generated_at": lb.get("generated_at", "")}
    # two dimensions: boards (per-episode) + model view (engine x episode)
    boards = lb.get("boards", [])
    by_engine: dict[str, dict] = {}
    for b in boards:
        ep = str(b.get("episode", ""))
        for r in b.get("rows", []):
            eng = str(r.get("engine", ""))
            by_engine.setdefault(eng, {"engine": eng, "episodes": {}})
            by_engine[eng]["episodes"][ep] = {
                "cer_median": r.get("cer_median"),
                "wall_median_s": r.get("wall_median_s"),
                "cells_ok": r.get("cells_ok"),
                "weights_sha": str(r.get("weights_sha", "")),
                "criteria_version": str(r.get("criteria_version", "")),
            }
    payload = {"boards": boards, "by_engine": list(by_engine.values()),
               "notes": lb.get("notes", []), "criteria_note": lb.get("criteria_note", "")}
    return JSONResponse(payload, headers={"X-Source-Commit": src["commit"]})


@app.get("/api/engines")
def api_engines():
    items = readers.load_engines(ROOT)
    errs = [f"{e['file']}: degraded (missing weights_ref)" for e in items if e.get("degraded")]
    return envelope(items, errors=errs)


@app.get("/api/episodes")
def api_episodes():
    out, errs = [], []
    for d in readers.episode_dirs(ROOT):
        ep, err = readers.load_episode(d)
        if err:
            errs.append(err); ep = {}
        dig = readers.cells_digest(d)
        out.append({
            "dir": d.name,
            "episode": str(ep.get("episode", d.name)),
            "date": str(ep.get("date", "")),
            "criteria_ref": str(ep.get("criteria_ref", "")),
            "title": str(ep.get("title", "")),
            "cells": dig["total"],
            "status": dig["status"],
            "fails_total": dig["fails_total"],
        })
    return envelope(out, errors=errs)


@app.get("/api/episode/{dir}/cells")
def api_episode_cells(dir: str, engine: str | None = Query(None)):
    if not readers.safe_segment(dir):
        raise HTTPException(400, "invalid dir segment")
    if engine and not re_fullmatch_engine(engine):
        raise HTTPException(400, "invalid engine filter")
    d = ROOT / "ocr-bench" / dir
    if not d.is_dir() or not (d / "EPISODE.json").exists():
        raise HTTPException(404, f"episode not found: {dir}")
    dig = readers.cells_digest(d)
    if engine:
        dig["fails"] = [f for f in dig["fails"] if f["engine"] == engine]
    return envelope([dig])


def re_fullmatch_engine(e: str) -> bool:
    return bool(re_engine.fullmatch(e))


import re as _re
re_engine = _re.compile(r"[A-Za-z0-9_.-]+")


@app.get("/api/materials")
def api_materials(episode: str | None = Query(None), v: int | None = Query(None)):
    """素材包：榜行(含四元组字段) + 档案 + badcase 路径。契约 plans/api-contract.yaml。"""
    lb, err = readers.load_leaderboard(ROOT)
    if err:
        raise HTTPException(500, err)
    lb = lb or {}
    boards = lb.get("boards", [])
    if episode:
        if not readers.safe_segment(episode.replace("ep", "ep")) or not _re.fullmatch(r"[A-Za-z0-9_-]+", episode):
            raise HTTPException(400, "invalid episode")
        boards = [b for b in boards if str(b.get("episode")) == episode]
        if not boards:
            raise HTTPException(404, f"not in leaderboard: {episode}")
    engines = [e for e in readers.load_engines(ROOT) if not e.get("degraded")]
    eps = []
    for d in readers.episode_dirs(ROOT):
        ep, e2 = readers.load_episode(d)
        ep = ep or {}
        if episode and str(ep.get("episode")) != episode:
            continue
        dig = readers.cells_digest(d)
        eps.append({
            "episode": str(ep.get("episode", d.name)),
            "date": str(ep.get("date", "")),
            "criteria_ref": str(ep.get("criteria_ref", "")),
            "cells": dig,
            "badcases": [{"cell": f["cell"], "engine": f["engine"], "image_path": f["image_path"]}
                         for f in dig["fails"][:20]],
        })
    payload = {
        "source": "ocr-realtest (kb/ + ocr-bench/)",
        "boards": boards,
        "engines": engines,
        "episodes": eps,
        "notes": lb.get("notes", []),
        "criteria_note": lb.get("criteria_note", ""),
    }
    return JSONResponse(payload)


@app.get("/api/candidates")
def api_candidates(status: str | None = Query(None)):
    """候选池（动向登记第一版）：kb/candidates.json（调研登记，非实测数据）。"""
    p = ROOT / "kb" / "candidates.json"
    if not p.is_file():
        return envelope([], errors=["candidates.json 未登记"])
    try:
        import json as _j
        d = _j.loads(p.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(500, f"candidates.json 坏: {e}")
    items = d.get("candidates", [])
    if status:
        items = [x for x in items if x.get("status") == status]
    return envelope(items, source={"registered_at": d.get("registered_at", ""),
                                   "note": d.get("note", "")})


@app.get("/api/engine-updates")
def api_engine_updates():
    """引擎版本状态（方案 A）：读 kb/engine-updates.json（scripts/check_engine_updates.py 产出快照）。"""
    p = ROOT / "kb" / "engine-updates.json"
    if not p.is_file():
        return envelope([{"summary": {}, "engines": [],
                          "note": "快照未生成：python scripts/check_engine_updates.py"}])
    try:
        import json as _j
        d = _j.loads(p.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(500, f"engine-updates.json 坏: {e}")
    return envelope([{"summary": d.get("summary", {}), "engines": d.get("engines", []),
                      "generated_at": d.get("generated_at", "")}])


@app.get("/api/theme")
def api_theme():
    return envelope([{"themes": ["a", "b", "c"], "default": THEME_DEFAULT}])


@app.get("/api/samples")
def api_samples(scene: str | None = Query(None), attr: str | None = Query(None),
                source: str | None = Query(None), episode: str | None = Query(None),
                include_isolated: str | None = Query(None)):
    """全局样本库（v1.3）：卡片墙数据 + 过滤（场景/属性/来源/期引用）。
    P0-01 读取隔离（复评）：publishable:false 默认不出现在公开清单，本地看需 include_isolated=1。"""
    items, errs = readers.load_samples(ROOT)
    if (include_isolated or "").lower() not in ("1", "true", "yes"):
        items = [x for x in items if x.get("publishable", True)]
    if scene:
        items = [x for x in items if x.get("scene") == scene]
    if attr:
        items = [x for x in items if attr in (x.get("attrs") or [])]
    if source:
        # P2-09：按 meta.source 管线字段过滤（synthetic/external/upload），不再子串猜
        items = [x for x in items if x.get("source") == source or x.get("license") == source]
    if episode:
        items = [x for x in items if episode in (x.get("episode_refs") or [])]
    return envelope(items, errors=errs)


def _isolated(sample_id: str) -> bool:
    """publishable:false 的样本不走公开预览（P0-01 读取隔离）。"""
    import json as _j
    mp = ROOT / "ocr-bench" / "samples" / sample_id / "meta.json"
    if not mp.is_file():
        return False
    try:
        return not _j.loads(mp.read_text(encoding="utf-8")).get("publishable", True)
    except Exception:  # noqa: BLE001
        return True


@app.get("/api/samples/{sample_id}/img")
def api_sample_img(sample_id: str):
    if not readers.safe_segment(sample_id):
        raise HTTPException(400, "invalid sample_id")
    if _isolated(sample_id):
        raise HTTPException(404, f"sample not found: {sample_id}")
    p = ROOT / "ocr-bench" / "samples" / sample_id / "img.png"
    if not p.is_file():
        raise HTTPException(404, f"sample img not found: {sample_id}")
    return FileResponse(p, media_type="image/png")


@app.get("/api/samples/{sample_id}/gt")
def api_sample_gt(sample_id: str):
    if not readers.safe_segment(sample_id):
        raise HTTPException(400, "invalid sample_id")
    if _isolated(sample_id):
        raise HTTPException(404, f"sample not found: {sample_id}")
    p = ROOT / "ocr-bench" / "samples" / sample_id / "gt.txt"
    if not p.is_file():
        raise HTTPException(404, f"sample GT not found: {sample_id}")
    return FileResponse(p, media_type="text/plain; charset=utf-8")


# ---------------------------------------------------------------- admin 组（v1.3 唯一写路径 · 系统设计 8.1）
from fastapi import Body  # noqa: E402
from . import admin_io  # noqa: E402


@app.post("/api/admin/samples/upload")
def admin_upload(payload: dict = Body(...)):
    """手动上传入库：{sample_id, img_b64, gt_b64, scene, attrs, license, note}。
    四校验（W2）一条不过 → 400。"""
    import base64
    try:
        img = base64.b64decode(payload.get("img_b64") or "")
        gt_b64 = payload.get("gt_b64") or ""
        gt = base64.b64decode(gt_b64) if gt_b64 else None
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"base64 解码失败: {e}")
    try:
        r = admin_io.ingest(
            sample_id=str(payload.get("sample_id") or ""),
            img=img, gt=gt,
            scene=str(payload.get("scene") or ""),
            attrs=list(payload.get("attrs") or []),
            license_=str(payload.get("license") or ""),
            pipeline="upload",
            source_detail=str(payload.get("source_detail") or "手动上传"),
            note=str(payload.get("note") or ""),
            source="upload",
            license_evidence=str(payload.get("license_evidence") or ""),
        )
    except admin_io.Reject as e:
        raise HTTPException(400, str(e))
    return envelope([r])


@app.post("/api/admin/samples/import")
def admin_import(payload: dict = Body(...)):
    """三方抓取登记入库：{sample_id, img_b64, gt_b64, source_url, license, license_evidence, scene, attrs}。
    无许可文本 → 400（许可登记，无许可不入库）。"""
    import base64
    lic = str(payload.get("license") or "")
    if not lic or lic.strip().casefold() in ("待核", "unknown", "unk", "tbd", "n/a", "none", "无"):
        raise HTTPException(400, "许可必填且不可为「待核」：无许可不入库")
    evidence = str(payload.get("license_evidence") or "").strip()
    if not evidence:
        raise HTTPException(400, "三方抓取须登记许可证据（license_evidence）：无证据不入库")
    try:
        img = base64.b64decode(payload.get("img_b64") or "")
        gt = base64.b64decode(payload["gt_b64"]) if payload.get("gt_b64") else None
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"base64 解码失败: {e}")
    detail = f"source_url={payload.get('source_url', '')} evidence={payload.get('license_evidence', '')}"
    try:
        r = admin_io.ingest(
            sample_id=str(payload.get("sample_id") or ""),
            img=img, gt=gt,
            scene=str(payload.get("scene") or ""),
            attrs=list(payload.get("attrs") or []),
            license_=lic, pipeline="import", source_detail=detail,
            note=str(payload.get("note") or ""),
            source="external", license_evidence=evidence,
        )
    except admin_io.Reject as e:
        raise HTTPException(400, str(e))
    return envelope([r])


@app.post("/api/admin/samples/generate")
def admin_generate(payload: dict = Body(...)):
    """自动生成入库：{scene, count, params{}}——PIL 场景模板出图（GT=源文本逐字）。"""
    from . import generator
    scene = str(payload.get("scene") or "")
    try:
        count = int(payload.get("count") or 1)
    except (TypeError, ValueError):
        raise HTTPException(400, "count 须为整数")
    params = dict(payload.get("params") or {})
    if count < 1 or count > 50:
        raise HTTPException(400, "count 须在 1..50")
    out = []
    import uuid as _uuid
    batch_id = f"b-{_uuid.uuid4().hex[:10]}"
    attrs = list(payload.get("attrs") or [])
    base_id = str(payload.get("sample_id") or f"gen_{scene}_{generator.next_seq(scene):02d}")  # 循环外算一次（P1-07 统一编号）
    try:
        for i in range(count):
            sample_id = base_id if count == 1 else f"{base_id}_{i + 1:02d}"
            p_i = dict(params)
            p_i["seed"] = int(params.get("seed", 0)) + i  # 每张不同种子（确定性渲染防同图）
            p_i["attrs"] = list(dict.fromkeys((params.get("attrs") or []) + attrs))  # attrs 进渲染（P1-05）
            img, gt = generator.render(scene, p_i)
            r = admin_io.ingest(
                sample_id=sample_id, img=img, gt=gt, scene=scene,
                attrs=p_i["attrs"],
                license_=str(payload.get("license") or "自产"),
                pipeline="generate",
                source_detail=f"PIL 场景模板生成（{scene} · seed={p_i['seed']}）",
                gen_params=p_i,
                note=str(payload.get("note") or ""),
                batch_id=batch_id,
                source="synthetic",
            )
            out.append(r)
    except admin_io.Reject as e:
        raise HTTPException(400, f"{e}（本批 batch_id={batch_id}，已入部分可整批回滚）")  # 失败带 batch（P1-07）
    except generator.GenError as e:
        raise HTTPException(400, f"{e}（本批 batch_id={batch_id}）")
    return envelope(out)


@app.get("/api/admin/queue")
def admin_queue():
    return envelope(admin_io.queue())


@app.get("/api/admin/coverage")
def admin_coverage():
    items, _ = readers.load_samples(ROOT)
    scenes: dict[str, dict] = {}
    for s in sorted(admin_io.SCENES):  # 字典全场景含 0 张（缺口一目了然）
        scenes[s] = {"scene": s, "total": 0, "gt_missing": 0, "sources": {}}
    for x in items:
        s = x.get("scene", "?")
        scenes.setdefault(s, {"scene": s, "total": 0, "gt_missing": 0, "sources": {}})
        scenes[s]["total"] += 1
        if x.get("gt_missing"):
            scenes[s]["gt_missing"] += 1
        lic = x.get("license", "?")
        scenes[s]["sources"][lic] = scenes[s]["sources"].get(lic, 0) + 1
    return envelope([{"scenes": sorted(scenes.values(), key=lambda d: (-d["total"], d["scene"])),
                      "total": len(items)}])


@app.post("/api/admin/batch/{batch_id}/rollback")
def admin_rollback(batch_id: str):
    try:
        r = admin_io.rollback(batch_id)
    except admin_io.Reject as e:
        raise HTTPException(400, str(e))
    return envelope([r])


# ---------------------------------------------------------------- errors
@app.exception_handler(HTTPException)
async def _he(request: Request, exc: HTTPException):
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
