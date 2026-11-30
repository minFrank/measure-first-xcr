"""smoke.py — 平台冒烟十项（质量闸门第三层）。全绿才算可用。

跑法: python scripts/smoke.py   （前提: python serve.py 已起 8880）
"""
from __future__ import annotations

import json
import subprocess
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8880"
ok = fail = 0


def step(name, fn):
    global ok, fail
    try:
        fn()
        ok += 1
        print(f"PASS {name}")
    except Exception as e:  # noqa: BLE001
        fail += 1
        print(f"FAIL {name} -> {e}")


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=10) as r:
        return r.status, json.loads(r.read().decode("utf-8", "replace"))


def s_health():
    st, d = get("/api/health")
    assert st == 200 and d.get("ok"), d
    assert d.get("kb") and d.get("bench"), d


def s_summary():
    st, d = get("/api/summary")
    item = d["items"][0]
    assert item["episodes"] >= 1 and item["engine_files"] >= 1, item
    assert item["cells_on_disk"] >= 1, item


def s_leaderboard():
    st, d = get("/api/leaderboard")
    assert d["boards"], "no boards"
    assert d["by_engine"], "no model view"


def s_engines():
    st, d = get("/api/engines")
    assert len(d["items"]) >= 10, len(d["items"])


def s_episodes():
    st, d = get("/api/episodes")
    assert len(d["items"]) >= 1, d


def s_cells():
    st, d = get("/api/episode/ep13-docparse/cells")
    dig = d["items"][0]
    assert dig["total"] > 0 and "status" in dig, dig


def s_materials():
    st, d = get("/api/materials?episode=ep13")
    assert d["boards"] and d["engines"] and d["episodes"], d.keys()


def s_theme():
    st, d = get("/api/theme")
    assert d["items"][0]["default"] in ("a", "b", "c"), d


def s_frontend():
    with urllib.request.urlopen(BASE + "/", timeout=10) as r:
        html = r.read().decode("utf-8", "replace")
    assert "<div id=\"app\">" in html, "index not served"
    # assets mount works
    import re
    m = re.search(r'src="(/assets/[^"]+\.js)"', html)
    assert m, "no asset js ref"
    with urllib.request.urlopen(BASE + m.group(1), timeout=10) as r2:
        assert r2.status == 200, "assets 404"


def _snapshot(root):
    r = subprocess.run(["git", "-C", root, "status", "--porcelain", "--", "kb/", "ocr-bench/"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout

def s_git_clean():
    """事实源零写入：一轮读操作前后 kb/ ocr-bench/ 的 git 状态快照必须一致。

    （不与 HEAD 比——数据侧的正常改动是合法的；这里抓的是运行时污染。）
    """
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    before = _snapshot(root)
    # one full read round over every endpoint
    for path in ["/api/summary", "/api/leaderboard", "/api/engines", "/api/episodes",
                 "/api/episode/ep13-docparse/cells", "/api/materials?episode=ep13",
                 "/api/theme", "/api/samples"]:
        try:
            get(path)
        except Exception:  # noqa: BLE001
            pass
    after = _snapshot(root)
    assert before == after, f"fact source modified during read round:\n--- before\n{before}\n--- after\n{after}"


def main() -> int:
    step("健康检查", s_health)
    step("摘要与实况一致", s_summary)
    step("双维度榜单", s_leaderboard)
    step("引擎档案", s_engines)
    step("期列表", s_episodes)
    step("期格摘要", s_cells)
    step("素材包契约", s_materials)
    step("主题清单", s_theme)
    step("前端与静态资源", s_frontend)
    step("事实源零写入(git diff)", s_git_clean)
    print(f"\n冒烟: {ok} 通过 / {fail} 失败")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
