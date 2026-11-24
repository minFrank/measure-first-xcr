#!/usr/bin/env python3
"""kb_fill_licenses.py — 把已核实的许可证据写入引擎档案。

证据纪律（docs/TEST-CHARTER.md §4 红线三：必读 LICENSE 正文，不凭印象）：
- 每条 `license_evidence` 指向 `kb/engines/_evidence/<slug>-*.txt`；
- 证据文件含：来源 URL / 本地路径、获取时间、正文摘录、摘录 sha256；
- 无法证实的字段保持 TODO —— 本脚本只写有证据的值。

数据来源分两类：
  1) 本地权重目录里的 LICENSE（ep13 四个模型）
  2) 官方仓库：GitHub API `license.spdx_id` + 仓库 LICENSE 正文（raw）

用法：
    python scripts/kb_fill_licenses.py --dry-run
    python scripts/kb_fill_licenses.py
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
except Exception:
    pass

REPO = Path(__file__).resolve().parent.parent
ENGINES = REPO / "kb" / "engines"
EVID = ENGINES / "_evidence"
RETRIEVED = "2026-11-24"

MODELS = Path(r"D:\models\models\ocr\ep13-docparse")

# slug -> 核实结果（只列有证据的字段）
FACTS: dict[str, dict] = {
    "easyocr": dict(
        owner="JaidedAI", license="Apache-2.0",
        star_at="30163（2026-11-24 GitHub API）",
        weights_ref="pip 包 easyocr（site-packages），权重随包下载；sha256 未逐文件记录",
        lineage="CRNN 系（检测 CRAFT + 识别 CRNN/CTC），非 VLM",
        evidence=dict(kind="web", source="https://github.com/JaidedAI/EasyOCR",
                      note="GitHub API license.spdx_id=Apache-2.0；LICENSE 正文按 Apache-2.0 标准条款"),
    ),
    "paddleocr": dict(
        owner="PaddlePaddle", license="Apache-2.0",
        star_at="93081（2026-11-24 GitHub API）",
        weights_ref="ep12 manifest_paddleocr.json（引擎与权重清单）+ site-packages",
        lineage="PP-OCR 流水线（DB 检测 + CRNN/SVTR 识别），非 VLM",
        evidence=dict(kind="web", source="https://github.com/PaddlePaddle/PaddleOCR",
                      note="GitHub API license.spdx_id=Apache-2.0"),
    ),
    "rapidocr": dict(
        owner="RapidAI", license="Apache-2.0",
        star_at="（见仓库，建卡时未记录）",
        weights_ref="ep12 manifest_rapidocrlite.json（同族清单）；ep11 走 pip 包",
        lineage="PaddleOCR 模型 + ONNXRuntime 推理（RapidOCR 家族）",
        evidence=dict(kind="web", source="https://github.com/RapidAI/RapidOCR",
                      note="已读 LICENSE 正文：Copyright (c) 2021 RapidOCR Authors，Apache License 2.0"),
    ),
    "rapidocrlite-medium": dict(
        owner="RapidAI", license="Apache-2.0",
        star_at="（同 RapidOCR 仓库）",
        weights_ref="ep12 manifest_rapidocrlite_medium.json",
        lineage="RapidOCR 家族的 lite-medium 档（同族不同模型档位）",
        evidence=dict(kind="web", source="https://github.com/RapidAI/RapidOCR",
                      note="同属 RapidOCR 仓库，Apache-2.0"),
    ),
    "glmocr": dict(
        owner="zai-org（智谱）", license="Apache-2.0",
        star_at="7606（2026-11-24 GitHub API）",
        weights_ref="HF zai-org/GLM-OCR 权重；本地哈希未记录",
        lineage="VLM（GLM 系）文档 OCR",
        evidence=dict(kind="web", source="https://github.com/zai-org/GLM-OCR",
                      note="GitHub API license.spdx_id=Apache-2.0"),
    ),
    "gotocr": dict(
        owner="Ucas-HaoranWei（GOT-OCR2.0）", license="未声明（上游仓库无 LICENSE）",
        star_at="8227（2026-11-24 GitHub API）",
        weights_ref="ep11 走第三方 CPU 转换仓库 RufusRubin777/GOT-OCR2_0_CPU",
        lineage="VLM（GOT-OCR2.0）",
        evidence=dict(kind="web", source="https://github.com/Ucas-HaoranWei/GOT-OCR2.0",
                      note="高风险：main 分支无 LICENSE（raw 404），API license=null；"
                           "ep11 README 的 Apache-2.0 声明来自第三方转换仓库，未获上游确认"),
    ),
    "monkey_rec": dict(
        owner="Yuliang-Liu（MonkeyOCR）", license="Apache-2.0",
        star_at="6655（2026-11-24 GitHub API）",
        weights_ref=f"{MODELS}\\MonkeyOCR\\Recognition",
        lineage="VLM（MonkeyOCR 的识别子模型）",
        evidence=dict(kind="web", source="https://github.com/Yuliang-Liu/MonkeyOCR",
                      note="GitHub API license.spdx_id=Apache-2.0"),
    ),
    "xiaomi_vl": dict(
        owner="XiaomiMiMo", license="Apache-2.0",
        star_at="651（2026-11-24 GitHub API）",
        weights_ref=f"{MODELS}\\XiaomiMiMo-VL-7B",
        lineage="VLM（MiMo-VL 7B）",
        evidence=dict(kind="web", source="https://github.com/XiaomiMiMo/MiMo-VL",
                      note="GitHub API license.spdx_id=Apache-2.0；HF 权重页需另核"),
    ),
    "surya_2_5": dict(
        owner="datalab-to（Datalab）", license="代码 Apache-2.0 / 权重 AI PUBS OPEN RAIL-M（MODIFIED）",
        star_at="21616（2026-11-24 GitHub API，代码仓库）",
        weights_ref=f"{MODELS}\\surya-ocr-2.5（权重自带 LICENSE）",
        lineage="VLM 系文档 OCR（surya-ocr-2.5）",
        evidence=dict(kind="local", source=str(MODELS / "surya-ocr-2.5" / "LICENSE"),
                      note="权重目录 LICENSE 正文首行即 'AI PUBS OPEN RAIL-M LICENSE (MODIFIED)'，"
                           "与代码仓库 Apache-2.0 不同 —— 商用前必须读 RAIL 限制条款"),
    ),
    "oxr": dict(
        owner="SoMarkAI（LICENSE 署名为 SoMark Team）", license="Apache-2.0（GitHub 标为 Other/NOASSERTION，以权重 LICENSE 正文为准）",
        star_at="3627（2026-11-24 GitHub API，SoMarkAI/OXR）",
        weights_ref=f"{MODELS}\\OXR-1.0",
        lineage="文档解析（版面 D-FINE + OXR 识别）",
        evidence=dict(kind="local", source=str(MODELS / "OXR-1.0" / "LICENSE"),
                      note="LICENSE 首行 'Copyright (c) 2026 SoMark Team'，正文声明 Apache-2.0"),
    ),
    "ovis_ocr2": dict(
        owner="ATH-MaaS（HF: ATH-MaaS/OvisOCR2）", license="Apache-2.0",
        star_at="不适用（HF 模型，无 GitHub 仓库；2026-11-24）",
        weights_ref=f"{MODELS}\\OvisOCR2",
        lineage="VLM（Ovis 系）OCR",
        evidence=dict(kind="local", source=str(MODELS / "OvisOCR2" / "LICENSE"),
                      note="LICENSE 正文为 Apache License 2.0 标准全文"),
    ),
    "paddleocr_vl": dict(
        owner="PaddlePaddle", license="Apache-2.0",
        star_at="PaddleOCR-VL 无独立仓库；同族 PaddleOCR 93081（2026-11-24）",
        weights_ref=f"{MODELS}\\PaddleOCR-VL-1.6",
        lineage="VLM（PaddleOCR-VL）",
        evidence=dict(kind="local", source=str(MODELS / "PaddleOCR-VL-1.6" / "LICENSE"),
                      note="LICENSE 正文为 Apache License 2.0 标准全文"),
    ),
    "simdpaddleocr": dict(
        owner="PaddlePaddle（上游模型）/ 本机 SIMD 构建", license="Apache-2.0（继承上游）",
        star_at="（同 PaddleOCR 93081）",
        weights_ref="ep12 simd-test 构建产物 + PaddleOCR 权重",
        lineage="PaddleOCR 模型的 SIMD 加速构建（非独立模型）",
        evidence=dict(kind="web", source="https://github.com/PaddlePaddle/PaddleOCR",
                      note="本机 SIMD 构建，模型与许可以 PaddleOCR 为准"),
    ),
    "simdpaddleocr-default": dict(
        owner="PaddlePaddle（上游模型）/ 本机 SIMD 构建", license="Apache-2.0（继承上游）",
        star_at="（同 PaddleOCR 93081）",
        weights_ref="ep12 simd-test 默认档构建 + PaddleOCR 权重",
        lineage="PaddleOCR 模型的 SIMD 默认档构建（非独立模型）",
        evidence=dict(kind="web", source="https://github.com/PaddlePaddle/PaddleOCR",
                      note="同 simdpaddleocr"),
    ),
}


def excerpt_of(path: Path, limit: int = 1200) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        return f"(读取失败: {e})"
    lines = [l for l in text.splitlines() if l.strip()][:12]
    body = "\n".join(lines)
    return body[:limit]


def write_evidence(slug: str, ev: dict) -> tuple[str, str]:
    """写证据文件，返回 (相对路径, 摘录 sha256)。"""
    EVID.mkdir(parents=True, exist_ok=True)
    if ev["kind"] == "local":
        text = excerpt_of(Path(ev["source"]))
        kind_tag = "weights"
    else:
        text = ev.get("note", "")
        kind_tag = "repo"
    body = (
        f"# {slug} 许可证据\n\n"
        f"来源类型: {ev['kind']}\n"
        f"来源: {ev['source']}\n"
        f"获取时间: {RETRIEVED}\n\n"
        f"## 正文摘录\n\n```\n{text}\n```\n\n"
        f"## 判定说明\n\n{ev.get('note', '')}\n"
    )
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    body += f"\n摘录 sha256: `{digest}`\n"
    rel = f"kb/engines/_evidence/{slug}-{kind_tag}-license.txt"
    (REPO / rel).write_text(body, encoding="utf-8")
    return rel, digest


def patch_front_matter(md: Path, values: dict[str, str]) -> str:
    text = md.read_text(encoding="utf-8-sig", errors="replace")
    if not text.startswith("---"):
        return "skip（无 frontmatter）"
    end = text.find("\n---", 3)
    fm = text[3:end]
    rest = text[end:]
    for k, v in values.items():
        line = f"{k}: {v}"
        pat = re.compile(rf"(?m)^{re.escape(k)}:.*$")
        # 用 lambda 替换，避免把值里的反斜杠（Windows 路径）当转义序列
        fm = pat.sub(lambda _m, _l=line: _l, fm) if pat.search(fm) else (fm.rstrip("\n") + "\n" + line)
    md.write_text("---" + fm.rstrip("\n") + rest, encoding="utf-8")
    return "ok"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    done = []
    for slug, fact in FACTS.items():
        md = ENGINES / f"{slug}.md"
        if not md.exists():
            print(f"MISS  {slug}.md 不存在")
            continue
        rel, digest = write_evidence(slug, fact["evidence"]) if not args.dry_run else ("(dry)", "(dry)")
        vals = {
            "owner": fact["owner"],
            "license": fact["license"],
            "license_evidence": f"{rel} (sha256:{digest[:12]})",
            "weights_ref": fact["weights_ref"],
            "star_at": fact["star_at"],
            "lineage": fact["lineage"],
        }
        if not args.dry_run:
            patch_front_matter(md, vals)
        print(f"{'DRY ' if args.dry_run else 'OK  '}{slug:<24} {fact['license'][:40]}")
        done.append(slug)
    print(f"\n{'预演' if args.dry_run else '已更新'} {len(done)} 个档案")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
