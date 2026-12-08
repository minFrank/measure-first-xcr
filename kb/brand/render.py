"""品牌封面出图：模板 + 参数 → 900×383 PNG（2x = 1800×766）。

用法：
  python render.py --template cover-ocr \
      --title "OCR 表格识别实测" \
      --sub "合并单元格上谁还原得最好" \
      --line1 "PaddleOCR-VL · HunyuanOCR · DeepSeek-OCR · GLM-OCR · RapidTable · StructEqTable · PaddleOCR" \
      --note "62 张中文/英文表格 · TEDS 结构判分 · 全部本地跑" \
      --out D:/work/ocr-realtest/ocr-bench/mf-ep16/cover.png

模板占位符：{{TITLE}} {{SUB}} {{LINE1}} {{NOTE}} {{COLOR}} {{TITLE_SIZE}} {{SUB_SIZE}}
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHROME_CANDIDATES = [
    Path(r"C:/Users/Frank/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe"),
]

# 专题 → (模板文件, 主题色, 主标字号, 结论字号)
# 三个品牌：先测（ocr/asr/clone）· 码上趋势 · 小特研究社
TOPICS = {
    "ocr": ("cover-ocr.html", "#3b82f6", 52, 30),
    "asr": ("cover-asr.html", "#0891b2", 52, 30),
    "clone": ("cover-clone.html", "#7c3aed", 52, 30),
    "trend": ("cover-trend.html", "#059669", 52, 30),
    "tesla": ("cover-tesla.html", "#c8102e", 52, 30),
}


def normalize_path(p: str | Path) -> Path:
    """把 MSYS 风格路径（/d/work/...）转成 Windows 原生（D:/work/...）。

    在 git-bash 里传 --out /d/... 时，Windows Python 会当成没有盘符的相对路径，
    Chrome 写不进去 → 截图静默失败。这里统一兜住。
    """
    s = str(p)
    m = re.match(r"^/([a-zA-Z])/(.*)$", s)
    if m:
        return Path(f"{m.group(1).upper()}:/{m.group(2)}")
    return Path(s)


def find_chrome() -> Path | None:
    for p in CHROME_CANDIDATES:
        if p.exists():
            return p
    return None


def auto_size(text: str, base: int = 52, max_width: int = 760) -> int:
    """按字符数估字号，防主标题截断（中文按 1.0，英文按 0.55 估算）。"""
    def est(t: str) -> float:
        w = 0.0
        for ch in t:
            w += 1.0 if ord(ch) > 127 else 0.55
        return w
    size = base
    while size > 24 and est(text) * size > max_width:
        size -= 2
    return size


def render(template: str, title: str, sub: str, line1: str, note: str,
           out: Path, color: str | None = None) -> tuple[bool, str]:
    # 容错：--template 可写 ocr / cover-ocr / cover-ocr.html
    key = template.lower().replace("cover-", "").replace(".html", "").strip()
    tpl_name, c, tsize, ssize = TOPICS.get(key, (f"cover-{key}.html", "#3b82f6", 52, 30))
    tpl = HERE / tpl_name
    if not tpl.is_file():
        return False, f"模板不存在：{tpl}"

    html = tpl.read_text(encoding="utf-8")
    vals = {
        "TITLE": title, "SUB": sub, "LINE1": line1, "NOTE": note,
        "COLOR": color or c,
        "TITLE_SIZE": str(auto_size(title, tsize)),
        "SUB_SIZE": str(auto_size(sub, ssize, 760)),
    }
    for k, v in vals.items():
        html = html.replace("{{" + k + "}}", v)

    left = re.findall(r"\{\{([A-Z_]+)\}\}", html)
    if left:
        return False, f"模板有未替换占位符：{set(left)}"

    chrome = find_chrome()
    if not chrome:
        return False, "找不到 Chrome"

    out = normalize_path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(html)
        tmp = Path(f.name)
    try:
        subprocess.run([
            str(chrome), "--headless", "--disable-gpu", "--hide-scrollbars",
            "--force-device-scale-factor=2", "--window-size=900,383",
            f"--screenshot={out}", tmp.as_uri(),
        ], capture_output=True, timeout=120)
    finally:
        tmp.unlink(missing_ok=True)

    if not out.is_file():
        return False, "截图失败"
    return True, f"{out} ({out.stat().st_size // 1024}KB)"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True, help="专题名：ocr/asr/clone/trend/finance/daily")
    ap.add_argument("--title", required=True)
    ap.add_argument("--sub", default="")
    ap.add_argument("--line1", default="")
    ap.add_argument("--note", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--color", default=None, help="覆盖主题色（不传用专题默认）")
    a = ap.parse_args()

    ok, msg = render(a.template, a.title, a.sub, a.line1, a.note, Path(a.out), a.color)
    print(("✅ " if ok else "❌ ") + msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
