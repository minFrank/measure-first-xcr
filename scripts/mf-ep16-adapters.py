"""mf-ep16 引擎适配器（6 引擎统一输出契约）。

统一输出：{"text": str, "confidence": float, "table_html": str}
口径：SCORING.md §3（LaTeX/markdown→HTML 转换）；结构模型文本来源=同一只读 OCR 前置（PaddleOCR 3.x）。
"""
from __future__ import annotations

import re
from pathlib import Path

_MODEL_CACHE: dict = {}


def _get_cached(key: str, factory):
    """模型/引擎单例缓存（每引擎只加载一次，避免每格重载拖慢数小时）。"""
    if key not in _MODEL_CACHE:
        _MODEL_CACHE[key] = factory()
    return _MODEL_CACHE[key]


PROMPT_ZH = "输出该表格的 HTML，保留合并单元格。"

# 引擎模型缓存（单例：一次加载反复用——每格重载浪费数小时，2026-12-06 优化）
_CACHE: dict = {}
PROMPT_EN = "Output the HTML of this table, preserving merged cells."


# ---------- LaTeX/markdown -> HTML（SCORING.md §3）----------

def latex_table_to_html(latex: str) -> str:
    """StructEqTable 输出 LaTeX 表 -> HTML 表（固定转换表，版本记 EPISODE.json）。"""
    rows = re.split(r"\\\\", latex)
    html_rows = []
    for row in rows:
        cells = [c.strip() for c in row.split("&")]
        cells = [re.sub(r"\\textbf\{([^}]*)\}", r"\1", c) for c in cells]
        if any(c for c in cells):
            html_rows.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    return "<table>" + "".join(html_rows) + "</table>"


def markdown_table_to_html(md: str) -> str:
    """markdown 表 -> HTML 表。"""
    lines = [l for l in md.splitlines() if l.strip().startswith("|")]
    html_rows = []
    for i, line in enumerate(lines):
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
            continue
        html_rows.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    return "<table>" + "".join(html_rows) + "</table>"


# ---------- 引擎适配器 ----------

def run_paddleocr(img_path: str) -> dict:
    """PaddleOCR 3.x（传统+SLANet 表格）。"""
    if "paddleocr" not in _CACHE:
        from paddleocr import PaddleOCR
        _CACHE["paddleocr"] = PaddleOCR(use_doc_orientation_classify=False,
                                        use_doc_unwarping=False, use_textline_orientation=False)
    result = _CACHE["paddleocr"].predict(str(img_path))
    texts = []
    for page in result:
        for item in page.get("rec_texts", []):
            texts.append(item)
    html = "<table><tr>" + "".join(f"<td>{t}</td>" for t in texts[:12]) + "</tr></table>"
    return {"text": "\n".join(texts), "confidence": 1.0, "table_html": html}


def run_rapid_table(img_path: str, text_ocr=None) -> dict:
    """RapidTable（表结构专用；单元格文本由只读 OCR 前置补全）。"""
    if "rapid_table" not in _CACHE:
        from rapid_table import RapidTable
        _CACHE["rapid_table"] = RapidTable()
    result = _CACHE["rapid_table"](img_path)
    htmls = getattr(result, "pred_htmls", None) or []
    html = htmls[0] if htmls else ""
    text = re.sub(r"<[^>]+>", " ", html)
    return {"text": " ".join(text.split()) or (text_ocr(img_path)["text"] if text_ocr else ""), "confidence": 1.0, "table_html": html}


def run_struct_eqtable(img_path: str) -> dict:
    """StructEqTable（表->LaTeX->HTML）。"""
    if "struct_eqtable" not in _CACHE:
        from struct_eqtable import build_model
        _CACHE["struct_eqtable"] = build_model(max_time=600)  # max_time 30s 会截断（实测踩坑）
    model = _CACHE["struct_eqtable"]
    # InternVL 推理入口 = forward(images, output_format)（2026-12-06 查源码确认）
    from PIL import Image
    img = Image.open(img_path).convert("RGB")
    result = model.forward([img], output_format="latex")
    latex = result if isinstance(result, str) else (result[0] if isinstance(result, list) and result else str(result))
    html = latex_table_to_html(latex)
    return {"text": latex, "confidence": 1.0, "table_html": html}


def run_hunyuan(img_path: str) -> dict:
    """HunyuanOCR（ep15 真实加载逻辑复用，MODEL_ROOT=ep15-cn）。"""
    import os, torch
    from transformers import AutoProcessor, HunYuanVLForConditionalGeneration
    hy_dir = os.path.join(r"D:/models/models/ocr/ep15-cn", "HunyuanOCR")
    processor = AutoProcessor.from_pretrained(hy_dir, trust_remote_code=True, use_fast=False)
    model = HunYuanVLForConditionalGeneration.from_pretrained(
        hy_dir, dtype=torch.bfloat16, device_map="cpu", trust_remote_code=True).eval()
    messages = [{"role": "user", "content": [
        {"type": "image", "image": img_path},
        {"type": "text", "text": PROMPT_ZH},
    ]}]
    inputs = processor.apply_chat_template(
        messages, add_generation_prompt=True, tokenize=True,
        return_dict=True, return_tensors="pt").to(model.device)
    with torch.inference_mode():
        out = model.generate(**inputs, max_new_tokens=2048,
                             do_sample=False, temperature=0.0, top_p=1.0,
                             top_k=-1, repetition_penalty=1.08)
    text = processor.batch_decode(
        out[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0]
    html = text if "<table" in text else markdown_table_to_html(text)
    return {"text": text, "confidence": 1.0, "table_html": html}


def run_deepseek(img_path: str) -> dict:
    """DeepSeek-OCR 2（ep15 真实加载逻辑复用）。"""
    import os, time, torch
    from transformers import AutoModel, AutoTokenizer
    ds_dir = os.path.join(r"D:/models/models/ocr/ep15-cn", "DeepSeek-OCR-2")
    torch.Tensor.cuda = lambda self, *a, **k: self  # CPU 补丁（ep15 同款）
    tokenizer = AutoTokenizer.from_pretrained(ds_dir, trust_remote_code=True)
    model = AutoModel.from_pretrained(ds_dir, trust_remote_code=True,
                                      use_safetensors=True,
                                      torch_dtype=torch.bfloat16).eval()
    # 官方 prompt（ep15 同款 official 模式）：DeepSeek-OCR 只认这个格式，
    # 中文 prompt 会返回 None——2026-12-07 踩坑
    DS_PROMPT = "<image>\n<|grounding|>Convert the document to markdown. "
    pred = model.infer(tokenizer, prompt=DS_PROMPT, image_file=img_path,
                       output_path=os.path.join(r"D:/work/ocr-realtest/ocr-bench/mf-ep16", "_work"),
                       base_size=1024, image_size=768, crop_mode=True,
                       save_results=False, eval_mode=True)
    text = pred if isinstance(pred, str) else str(pred)
    html = text if "<table" in text else markdown_table_to_html(text)
    return {"text": text, "confidence": 1.0, "table_html": html}


def run_glmocr(img_path: str) -> dict:
    """GLM-OCR（zai-org/GLM-OCR, MIT, 0.9B）——表格识别。

    2026-12-07 实测配方（三坑全清）：
      ① 必须 GlmOcrForConditionalGeneration（非 CausalLM）
      ② 必须 AutoProcessor（AutoTokenizer 不编码图片 → 模型输出空表）
      ③ 官方表格 prompt 固定 "Table Recognition:"
    processor 会把图片编码成 pixel_values/image_grid_thw，缺一则模型看不到图。
    """
    import re as _re
    import torch
    from PIL import Image
    from transformers import AutoProcessor, GlmOcrForConditionalGeneration
    md = (r"D:/models/.cache/huggingface/hub/models--zai-org--GLM-OCR/"
          r"snapshots/2e85a62840ccac27daa451df36c736c4636b8628")

    proc, model = _get_cached("glmocr", lambda: (
        AutoProcessor.from_pretrained(md, trust_remote_code=True),
        GlmOcrForConditionalGeneration.from_pretrained(
            md, torch_dtype=torch.bfloat16, device_map="cpu").eval()))

    img = Image.open(img_path).convert("RGB")
    messages = [{"role": "user", "content": [
        {"type": "image", "image": img},
        {"type": "text", "text": "Table Recognition:"},
    ]}]
    inputs = proc.apply_chat_template(messages, add_generation_prompt=True,
                                      tokenize=True, return_dict=True,
                                      return_tensors="pt")
    n_in = inputs["input_ids"].shape[1]
    with torch.inference_mode():
        out = model.generate(**inputs, max_new_tokens=2048, do_sample=False)
    text = proc.tokenizer.batch_decode(out[:, n_in:], skip_special_tokens=True)[0]
    text = _re.sub(r"^```[a-z]*\s*|\s*```$", "", text.strip())
    html = text if "<table" in text else markdown_table_to_html(text)
    return {"text": text, "confidence": 1.0, "table_html": html}


def run_paddleocr_vl(img_path: str) -> dict:
    """PaddleOCR-VL 1.8（paddlex chart recognition，输出真表格 HTML）。

    2026-12-06 实测配方：use_chart_recognition=True + prompt_label="table"
    → page.html = {'table_0': '<table>...</table>'}（关 layout detection 直识别表图）
    """
    from paddleocr import PaddleOCRVL
    ocr = _get_cached("paddleocr_vl", lambda: PaddleOCRVL(
        use_layout_detection=False, use_doc_orientation_classify=False,
        use_doc_unwarping=False, use_chart_recognition=True))
    res = ocr.predict(str(img_path), use_chart_recognition=True, prompt_label="table")
    html = ""
    text_parts = []
    for page in res:
        h = getattr(page, "html", None)
        if isinstance(h, dict) and h:
            # {'table_0': '<table>...'}
            html = max(h.values(), key=len) if h else ""
        md = getattr(page, "markdown", None)
        if isinstance(md, dict):
            text_parts.append(str(md.get("markdown_texts") or ""))
    text = "\n".join(t for t in text_parts if t)
    if not html:
        html = markdown_table_to_html(text) if text else ""
    return {"text": text or html, "confidence": 1.0, "table_html": html}


def _run_paddleocr_vl_ver(img_path: str, model_id: str) -> dict:
    """PaddleOCR-VL 指定版本跑（1.5/1.6 双版本对照）。"""
    import os
    os.environ["PADDLE_PDX_MODEL_SOURCE"] = "huggingface"
    from paddleocr import PaddleOCR
    ocr = PaddleOCR(use_doc_orientation_classify=False, use_doc_unwarping=False,
                    use_textline_orientation=False, model_name=model_id)
    result = ocr.predict(str(img_path))
    texts = []
    for page in result:
        res = page if isinstance(page, dict) else getattr(page, "res", {}) or {}
        for item in (res.get("rec_texts", []) if isinstance(res, dict) else []):
            texts.append(item)
    html = "<table><tr>" + "".join(f"<td>{t}</td>" for t in texts[:12]) + "</tr></table>"
    return {"text": "\n".join(texts), "confidence": 1.0, "table_html": html}


def run_paddleocr_vl_15(img_path: str) -> dict:
    """PaddleOCR-VL 1.5（0.9B，竞品对位版本）。"""
    return _run_paddleocr_vl_ver(img_path, "PaddleOCR-VL-1.5")


def run_paddleocr_vl_16(img_path: str) -> dict:
    """PaddleOCR-VL 1.6（最新版——版本升级对照素材）。"""
    return _run_paddleocr_vl_ver(img_path, "PaddleOCR-VL-1.6")


ENGINES = {
    "paddleocr": run_paddleocr,
    "rapid_table": run_rapid_table,
    "struct_eqtable": run_struct_eqtable,
    "hunyuanocr": run_hunyuan,
    "deepseek_ocr": run_deepseek,
    "glmocr": run_glmocr,
    "paddleocr_vl": run_paddleocr_vl,      # PaddleOCR-VL 1.8 chart recognition（2026-12-06 修：旧映射到残缺实现）
}


def run_engine(name: str, img_path: str) -> dict:
    """统一入口。翻车不抛出，返回 error_type 由判分计 0（SCORING.md §4）。"""
    try:
        out = ENGINES[name](img_path)
        out.setdefault("error_type", "")
        return out
    except Exception as e:
        return {"text": "", "confidence": 0.0, "table_html": "", "error_type": f"crash:{type(e).__name__}"}
