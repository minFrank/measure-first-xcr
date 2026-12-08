"""OTSL → HTML 表格转换（PubTabNet 标准格式）。

OTSL 标记（PubTabNet/OTSL 规范）：
  <fcel> 普通单元格   <ched> 表头单元格
  <rspan> 向下跨行     <lcel> 左侧跨列延续（合并到左格）
  <ucel> 向上跨行延续（合并到上格）  <xcel> 空占位
  <nl>   换行（行结束）
  <ecel> 空单元格（带内容为空）

输出标准 HTML <table>，含 rowspan/colspan。
"""
import re


def otsl_to_html(otsl_tokens: list[str]) -> str:
    """把 OTSL token 序列（如 ['<ched>Name', '<ched>Value', '<nl>', ...]）转 HTML。

    token 可以是 "标记+文本" 形式（如 '<lcel>' 或 '<fcel>abc'）。
    """
    # 拆 token：每个 token 形如 "<marker>text"
    cells: list[tuple[str, str]] = []
    for tok in otsl_tokens:
        m = re.match(r"^<(\w+)>(.*)$", tok, re.S)
        if m:
            cells.append((m.group(1), m.group(2)))
        else:
            cells.append(("fcel", tok))

    # 第一遍：按 <nl> 切成行（<nl> 是独立 token）
    rows: list[list[tuple[str, str]]] = [[]]
    for marker, text in cells:
        if marker == "nl":
            rows.append([])
        else:
            rows[-1].append((marker, text))
    rows = [r for r in rows if r]

    # 两遍扫描构造网格
    grid: dict[tuple[int, int], dict] = {}
    for r, row in enumerate(rows):
        c = 0
        for marker, text in row:
            while (r, c) in grid:
                c += 1
            if marker in ("lcel",):
                # 左跨：合并到左边最近的格
                left = c - 1
                while left >= 0 and (r, left) not in grid:
                    left -= 1
                if left >= 0:
                    grid[(r, left)].setdefault("colspan", 1)
                    grid[(r, left)]["colspan"] += 1
                    grid[(r, c)] = {"skip": True}
                c += 1
                continue
            if marker in ("ucel",):
                up = r - 1
                while up >= 0 and (up, c) not in grid:
                    up -= 1
                if up >= 0:
                    grid[(up, c)].setdefault("rowspan", 1)
                    grid[(up, c)]["rowspan"] += 1
                    grid[(r, c)] = {"skip": True}
                c += 1
                continue
            cell = {"text": text, "header": marker == "ched",
                    "rowspan": 1, "colspan": 1}
            if marker == "rspan":
                cell["rowspan_anchor"] = True   # 之后遇到 <ucel> 才真跨
            grid[(r, c)] = cell
            c += 1

    # 渲染
    ncols = max((c for (r, c) in grid), default=0) + 1
    out = ["<table>"]
    for r in range(len(rows)):
        out.append("<tr>")
        for c in range(ncols):
            cell = grid.get((r, c))
            if not cell or cell.get("skip"):
                continue
            tag = "th" if cell.get("header") else "td"
            attrs = ""
            if cell.get("rowspan", 1) > 1:
                attrs += f' rowspan="{cell["rowspan"]}"'
            if cell.get("colspan", 1) > 1:
                attrs += f' colspan="{cell["colspan"]}"'
            out.append(f"<{tag}{attrs}>{cell.get('text','')}</{tag}>")
        out.append("</tr>")
    out.append("</table>")
    return "".join(out)


def rows_api_to_html(row: dict) -> str:
    """从 HF dataset row（cells 结构）还原 OTSL token 序列再转 HTML。"""
    # rows API 的 cells：List[单元格]，每格 {"tokens": [...], "bbox": ...}，行分隔信息在 row["otsl"] 或分隔
    toks: list[str] = []
    for cell_group in (row.get("cells") or []):
        group = cell_group if isinstance(cell_group, list) else [cell_group]
        for cell in group:
            ctype = (cell.get("cell_type") or "fcel")
            text = "".join(cell.get("tokens") or [])
            toks.append(f"<{ctype}>{text}")
        toks.append("<nl>")
    return otsl_to_html(toks)
