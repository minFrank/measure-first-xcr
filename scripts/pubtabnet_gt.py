"""PubTabNet_OTSL → 真 HTML GT（用官方 html_restored 结构 + cells 文本）。

2026-12-06 修：旧抓取把 GT 拍平成纯文本行，导致 TEDS 判分失效（论文表全 1.0）。
现在：结构来自 html_restored，文本来自 cells（按出现顺序填充）。
"""
import html as _html
import json
import re
import urllib.parse
import urllib.request


def fetch_rows(offset: int, length: int) -> list[dict]:
    url = ("https://datasets-server.huggingface.co/rows?"
           + urllib.parse.urlencode({"dataset": "docling-project/PubTabNet_OTSL",
                                     "config": "default", "split": "train",
                                     "offset": offset, "length": length}))
    with urllib.request.urlopen(url, timeout=60) as r:
        return [x["row"] for x in json.loads(r.read())["rows"]]


def cell_texts(row: dict) -> list[str]:
    """按阅读顺序取出所有单元格文本（去标签）。"""
    out = []
    for group in (row.get("cells") or []):
        items = group if isinstance(group, list) else [group]
        for cell in items:
            if not isinstance(cell, dict):
                continue
            txt = "".join(cell.get("tokens") or [])
            txt = re.sub(r"<[^>]+>", "", txt).strip()
            out.append(txt)
    return out


def rebuild_html(row: dict) -> str:
    """html_restored 结构 + cells 文本 → 完整 HTML。"""
    tokens = row.get("html_restored") or row.get("html") or []
    struct = "".join(tokens)
    texts = cell_texts(row)

    # 逐个单元格开标签填入文本
    idx = 0
    def repl(m):
        nonlocal idx
        open_tag = m.group(0)
        txt = texts[idx] if idx < len(texts) else ""
        idx += 1
        return open_tag + _html.escape(txt)

    body = re.sub(r"<(?:td|th)(?:\s[^>]*)?>", repl, struct)
    has_span = ("rowspan" in body or "colspan" in body)
    html = f'<table>{"<thead>" if "<thead>" not in body else ""}{body}</table>'
    # 去掉已有 thead 包裹导致的重复
    html = html.replace("<table><thead><thead>", "<table><thead>")
    if "<thead>" not in body:
        html = html.replace("<table><thead></thead>", "<table><thead>")
    return html if has_span or "<tr>" in html else html


def has_merge(row: dict) -> bool:
    """是否含合并单元格（难样本筛选）。"""
    s = "".join(row.get("html_restored") or [])
    return ("rowspan" in s) or ("colspan" in s)


if __name__ == "__main__":
    rows = fetch_rows(3, 2)
    for r in rows:
        print("file:", r["filename"], "merges:", has_merge(r), "cols:", r.get("cols"))
        h = rebuild_html(r)
        print("html[:300]:", h[:300])
        print("cells:", len(cell_texts(r)))
        print("---")
