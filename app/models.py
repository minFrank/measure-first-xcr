"""models.py — 数据类。字段名与 kb 源文件同名（下游零翻译）；不做单位换算。"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class BoardRow:
    engine: str
    cer_median: float | None = None
    wall_median_s: float | None = None
    peak_mem_mb: float | None = None
    cells: int | None = None
    cells_ok: int | None = None
    # P0-3 four-tuple identity (present when kb provides)
    weights_sha: str = ""
    criteria_version: str = ""
    gt_version: str = ""
    env_fingerprint: str = ""
    cer_p90: float | None = None
    success_rate: float | None = None
    tie_group: str = ""
    extra: dict = field(default_factory=dict)


@dataclass
class Board:
    episode: str
    date: str = ""
    criteria_ref: str = ""
    ranked_by: str = ""
    rows: list[BoardRow] = field(default_factory=list)


def board_from_dict(d: dict) -> Board:
    rows = []
    for r in d.get("rows", []):
        known = {"engine", "cer_median", "wall_median_s", "peak_mem_mb", "peak_mem",
                 "cells", "cells_ok", "weights_sha", "criteria_version", "gt_version",
                 "env_fingerprint", "cer_p90", "success_rate", "tie_group"}
        rows.append(BoardRow(
            engine=str(r.get("engine", "")),
            cer_median=r.get("cer_median"),
            wall_median_s=r.get("wall_median_s"),
            peak_mem_mb=r.get("peak_mem_mb", r.get("peak_mem")),
            cells=r.get("cells"),
            cells_ok=r.get("cells_ok"),
            weights_sha=str(r.get("weights_sha", "")),
            criteria_version=str(r.get("criteria_version", "")),
            gt_version=str(r.get("gt_version", "")),
            env_fingerprint=str(r.get("env_fingerprint", "")),
            cer_p90=r.get("cer_p90"),
            success_rate=r.get("success_rate"),
            tie_group=str(r.get("tie_group", "")),
            extra={k: v for k, v in r.items() if k not in known},
        ))
    return Board(
        episode=str(d.get("episode", "")),
        date=str(d.get("date", "")),
        criteria_ref=str(d.get("criteria_ref", "")),
        ranked_by=str(d.get("ranked_by", "")),
        rows=rows,
    )
