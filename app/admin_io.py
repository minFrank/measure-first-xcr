"""admin_io.py — 数据管理写路径（v1.3 · 系统设计 8.1 W2–W5）。

平台唯一的写模块：入库四校验、SHA-256 去重、审计、批次回滚。
写范围只允许 ocr-bench/samples/ 与 data/（audit 库）；
kb/、ep*/cells、判据文件零写入（W5）。
readers.py 保持纯读，本模块不被它 import。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get("OCR_REPO_ROOT", Path(__file__).resolve().parent.parent))
SAMPLES_DIR = ROOT / "ocr-bench" / "samples"

SCENES = {
    "book", "doc", "contract", "invoice", "form", "table", "menu", "poster",
    "paper", "resume", "mixed", "shot", "formula", "hand",
}
ATTRS = {
    "rotation", "lowres", "seal", "vertical", "lowcontrast",
    "mixedlang", "hardcase", "handwriting",
}
SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
SAFE_TEXT = re.compile(r"^.{0,200}$", re.S)


class Reject(Exception):
    """四校验拒收（W2）——消息直接回给调用方。"""


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _audit(con: sqlite3.Connection, action: str, batch_id: str,
           sample_ids: list[str], detail: dict) -> int:
    cur = con.execute(
        "INSERT INTO audit_log(action, batch_id, sample_ids, detail, created_at)"
        " VALUES(?,?,?,?,?)",
        (action, batch_id, json.dumps(sample_ids, ensure_ascii=False),
         json.dumps(detail, ensure_ascii=False), _now()),
    )
    con.commit()
    return cur.lastrowid


def validate(img: bytes, gt: bytes | None, scene: str, attrs: list[str],
             license_: str, sample_id: str) -> None:
    """入库四校验（W2）：图 GT 成对 · 哈希去重 · 许可必填 · 场景必填。"""
    if not img:
        raise Reject("图为空")
    if not gt:
        raise Reject("缺 GT：图 GT 成对，缺 GT 不入库（GT 纪律）")
    if not scene or scene not in SCENES:
        raise Reject(f"场景必填且须在字典内（PRD 17.2）：got={scene!r}")
    for a in attrs or []:
        if a not in ATTRS:
            raise Reject(f"属性不在字典内：{a!r}")
    if not license_ or not SAFE_TEXT.match(license_):
        raise Reject("许可必填（自产标 synthetic/自产；三方须带许可文本）")
    if license_.strip().casefold() in ("待核", "unknown", "unk", "tbd", "n/a", "none", "无"):
        raise Reject(f"许可不可为「{license_.strip()}」：无许可不入库（P0-01 红线）")
    if not SAFE_ID.match(sample_id or ""):
        raise Reject(f"sample_id 不合法：{sample_id!r}")
    # 去重：同哈希的图已入库则拒（W2）
    h = _sha(img)
    if SAMPLES_DIR.is_dir():
        for d in SAMPLES_DIR.iterdir():
            m = d / "meta.json"
            if m.is_file():
                try:
                    if json.loads(m.read_text(encoding="utf-8")).get("sha256") == h:
                        raise Reject(f"重复样本（sha256 已在库）：{d.name}")
                except json.JSONDecodeError:
                    continue


def ingest(sample_id: str, img: bytes, gt: bytes | None, scene: str,
           attrs: list[str], license_: str, pipeline: str,
           source_detail: str = "", gen_params: dict | None = None,
           note: str = "", batch_id: str | None = None,
           source: str | None = None, license_evidence: str | None = None) -> dict:
    """入库一条样本（校验过才落盘），返回 {batch_id, audit_id, sample_id}。
    batch_id 可选复用：同一次批量抓取共享一个批次号（W4 整批回滚）。"""
    validate(img, gt, scene, attrs, license_, sample_id)
    if pipeline not in ("upload", "import", "generate"):
        raise Reject(f"pipeline 须为 upload/import/generate：{pipeline!r}")
    if pipeline == "import" and not (license_evidence or "").strip():
        raise Reject("三方抓取须登记许可证据（license_evidence）：无证据不入库")
    if batch_id is None:
        batch_id = f"b-{uuid.uuid4().hex[:10]}"
    dst = SAMPLES_DIR / sample_id
    try:
        dst.mkdir(parents=True, exist_ok=False)  # 原子占位（P1-08：并发撞名拒收不 500）
    except FileExistsError:
        raise Reject(f"sample_id 已存在：{sample_id}")
    (dst / "img.png").write_bytes(img)
    gt_missing = gt is None
    if gt is not None:
        (dst / "gt.txt").write_bytes(gt)
    src = source or {"upload": "upload", "import": "external", "generate": "synthetic"}[pipeline]
    if src not in ("synthetic", "external", "upload"):
        raise Reject(f"source 须为 synthetic/external/upload：{src!r}")
    meta = {
        "sample_id": sample_id,
        "orig_id": sample_id,
        "img": "img.png",
        "gt": "gt.txt" if gt is not None else None,
        "gt_missing": gt_missing,
        "sha256": _sha(img),
        "gt_sha256": _sha(gt) if gt is not None else None,
        "scene": scene,
        "attrs": attrs or [],
        "note": note,
        "source": src,
        "source_detail": source_detail,
        "license": license_,
        "license_evidence": (license_evidence or "").strip() or None,
        "publishable": license_.strip().casefold() != "待核",
        "episode_refs": [],
        "tag_basis": {"pipeline": pipeline},
        "gen_params": gen_params or {},
        "batch_id": batch_id,
        "created_at": _now(),
        "migrated_at": _now(),
    }
    (dst / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    # audit + batch（W3/W4）；DB 失败补偿删文件（P1-07：不落无 audit 的样本）
    from . import db as _db
    try:
        con = _db.connect(_db.db_path())
        con.execute(
            "INSERT OR IGNORE INTO ingest_batch(batch_id, pipeline, note, created_at)"
            " VALUES(?,?,?,?)",
            (batch_id, pipeline, note[:200], _now()),
        )
        audit_id = _audit(con, "ingest", batch_id, [sample_id],
                          {"pipeline": pipeline, "scene": scene, "source": src,
                           "license": license_, "source_detail": source_detail})
        con.close()
    except Exception:
        shutil.rmtree(dst, ignore_errors=True)
        raise
    return {"batch_id": batch_id, "audit_id": audit_id, "sample_id": sample_id}


def rollback(batch_id: str) -> dict:
    """批次回滚（W4）：移除该批次入库的样本目录 + audit 标注。"""
    if not SAFE_ID.match(batch_id or ""):
        raise Reject(f"batch_id 不合法：{batch_id!r}")
    from . import db as _db
    con = _db.connect(_db.db_path())
    row = con.execute(
        "SELECT state FROM ingest_batch WHERE batch_id=?", (batch_id,)).fetchone()
    if not row:
        con.close()
        raise Reject(f"批次不存在：{batch_id}")
    if row[0] == "rolled_back":
        con.close()
        raise Reject(f"批次已回滚过：{batch_id}")
    rows = con.execute(
        "SELECT sample_ids FROM audit_log WHERE batch_id=? AND action='ingest'",
        (batch_id,)).fetchall()
    ids: list[str] = []
    for r in rows:
        ids += json.loads(r[0])
    removed, skipped = [], []
    for sid in set(ids):
        d = SAMPLES_DIR / sid
        if not (d.is_dir() and SAFE_ID.match(sid)):
            continue
        # 归属校验（P2-08）：meta.batch_id 不是本批次的不动（防误删重入样本）
        mp = d / "meta.json"
        owner = None
        if mp.is_file():
            try:
                owner = json.loads(mp.read_text(encoding="utf-8")).get("batch_id")
            except Exception:  # noqa: BLE001
                owner = None
        if owner is not None and owner != batch_id:
            skipped.append(sid)
            continue
        shutil.rmtree(d)
        removed.append(sid)
    con.execute("UPDATE ingest_batch SET state='rolled_back' WHERE batch_id=?", (batch_id,))
    audit_id = _audit(con, "rollback", batch_id, removed, {"removed": removed, "skipped_other_batch": skipped})
    con.close()
    return {"batch_id": batch_id, "removed": removed, "skipped": skipped, "audit_id": audit_id}


def queue() -> list[dict]:
    """入库队列：批次 + 审计视图（管理页用）。"""
    from . import db as _db
    con = _db.connect(_db.db_path())
    out = []
    for bid, pipeline, note, state, created in con.execute(
            "SELECT batch_id, pipeline, note, state, created_at"
            " FROM ingest_batch ORDER BY created_at DESC LIMIT 50"):
        ids = []
        for r in con.execute(
                "SELECT sample_ids FROM audit_log WHERE batch_id=? AND action='ingest'",
                (bid,)):
            ids += json.loads(r[0])
        out.append({"batch_id": bid, "pipeline": pipeline, "note": note,
                    "state": state, "created_at": created, "sample_ids": ids})
    con.close()
    return out
