"""test_contract.py — 契约测试（质量闸门第二层）。

零依赖（unittest），对照 plans/api-contract.yaml 的冻结字段。
跑法: python -m unittest tests.test_contract -v
前提: 平台在 8880 运行（python serve.py）。
"""
from __future__ import annotations

import json
import unittest
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8880"


def get(path: str):
    req = urllib.request.Request(BASE + path)
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.status, r.headers, json.loads(r.read().decode("utf-8", "replace"))


def get_err(path: str):
    try:
        get(path)
        return None
    except urllib.error.HTTPError as e:
        return e.code


class TestEnvelope(unittest.TestCase):
    """所有 200 响应套统一 envelope（契约 components.envelope）。"""

    ENVELOPE = {"items", "errors", "degraded", "source"}

    def test_summary_envelope(self):
        st, _, d = get("/api/summary")
        self.assertEqual(st, 200)
        self.assertTrue(self.ENVELOPE.issubset(d.keys()), d.keys())

    def test_engines_envelope(self):
        st, _, d = get("/api/engines")
        self.assertEqual(st, 200)
        self.assertTrue(self.ENVELOPE.issubset(d.keys()))

    def test_episodes_envelope(self):
        st, _, d = get("/api/episodes")
        self.assertEqual(st, 200)
        self.assertTrue(self.ENVELOPE.issubset(d.keys()))

    def test_health(self):
        st, _, d = get("/api/health")
        self.assertTrue(d.get("ok"))


class TestFactsMatchRepo(unittest.TestCase):
    """动态断言：数字与文件实况一致，不写死常量（P1-10）。"""

    def test_samples_endpoints_present(self):
        """P1-02（复评）：样本库 3 端点入契约并可用；公开清单无隔离样本（P0 读取隔离）。"""
        import urllib.request as u
        with u.urlopen(BASE + "/api/samples", timeout=10) as r:
            self.assertEqual(r.status, 200)
            d = json.loads(r.read())
            self.assertIn("items", d)
        iso = [x for x in d["items"] if not x.get("publishable", True)]
        self.assertEqual(iso, [], f"公开清单漏出隔离样本: {[x.get('sample_id') for x in iso]}")

    def test_samples_isolated_preview_hidden(self):
        """P0：隔离样本的 img/gt 预览走 404（不进公开预览）。"""
        import urllib.request as u
        import urllib.error as ue
        with u.urlopen(BASE + "/api/samples?include_isolated=1", timeout=10) as r:
            d = json.loads(r.read())
        iso = [x["sample_id"] for x in d["items"] if not x.get("publishable", True)]
        if not iso:
            self.skipTest("无隔离样本")
        for path in (f"/api/samples/{iso[0]}/img", f"/api/samples/{iso[0]}/gt"):
            with self.assertRaises(ue.HTTPError) as cm:
                u.urlopen(BASE + path, timeout=10)
            self.assertEqual(cm.exception.code, 404)

    def test_summary_matches_disk(self):
        import glob
        import os
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cells = (len(glob.glob(os.path.join(root, "ocr-bench", "*", "cells", "*", "*.json")))
                 + len(glob.glob(os.path.join(root, "ocr-bench", "*", "cells", "*.json"))))
        engines = len(glob.glob(os.path.join(root, "kb", "engines", "*.md")))
        _, _, d = get("/api/summary")
        item = d["items"][0]
        self.assertEqual(item["cells_on_disk"], cells)
        self.assertEqual(item["engine_files"], engines)
        self.assertGreaterEqual(item["episodes"], 1)


class TestLeaderboard(unittest.TestCase):
    def test_two_dimensions(self):
        st, h, d = get("/api/leaderboard")
        self.assertEqual(st, 200)
        self.assertIn("boards", d)
        self.assertIn("by_engine", d)
        self.assertTrue(d["boards"], "boards empty")
        # model view has cross-episode entries for engines seen in >1 episode
        multi = [e for e in d["by_engine"] if len(e.get("episodes", {})) > 1]
        self.assertTrue(multi, "no cross-episode engine in model view")

    def test_source_commit_header(self):
        _, h, _ = get("/api/leaderboard")
        # X-Source-Commit present (may be empty until scripts write it)
        self.assertIn("x-source-commit", {k.lower() for k in h.keys()})


class TestMaterialsContract(unittest.TestCase):
    """素材包字段冻结（破坏性变更=升 ?v=2）。"""

    REQUIRED_TOP = {"source", "boards", "engines", "episodes"}
    REQUIRED_ROW = {"engine", "cer_median"}

    def test_top_fields(self):
        _, _, d = get("/api/materials?episode=ep13")
        self.assertTrue(self.REQUIRED_TOP.issubset(d.keys()), d.keys())

    def test_row_fields(self):
        _, _, d = get("/api/materials?episode=ep13")
        rows = d["boards"][0]["rows"]
        self.assertTrue(rows)
        for r in rows:
            self.assertTrue(self.REQUIRED_ROW.issubset(r.keys()), r.keys())

    def test_degraded_engines_excluded(self):
        _, _, d = get("/api/materials")
        self.assertTrue(all(not e.get("degraded") for e in d["engines"]))

    def test_badcases_are_paths_only(self):
        _, _, d = get("/api/materials?episode=ep13")
        for ep in d["episodes"]:
            for b in ep.get("badcases", []):
                self.assertIn("image_path", b)
                # no inline gt/image content
                self.assertNotIn("gt_text", b)


class TestSafety(unittest.TestCase):
    def test_path_traversal_rejected(self):
        code = get_err("/api/episode/..%2F..%2Fetc/cells")
        self.assertIn(code, (400, 404))

    def test_bad_engine_filter(self):
        code = get_err("/api/episode/ep13-docparse/cells?engine=../../x")
        self.assertIn(code, (400, 404))

    def test_get_only(self):
        req = urllib.request.Request(BASE + "/api/summary", method="POST",
                                     data=b"{}", headers={"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req, timeout=5)
            self.fail("POST should not be allowed")
        except urllib.error.HTTPError as e:
            self.assertIn(e.code, (404, 405))


class TestDbSchema(unittest.TestCase):
    """E5: 一期全部表已建。"""

    TABLES = ["schema_meta", "episode_state", "run_task", "run_record",
              "gate_record", "app_setting"]

    def test_tables_exist(self):
        import sqlite3
        import os
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        db = os.environ.get("OCR_PLATFORM_DB", os.path.join(root, "data", "platform.db"))
        if not os.path.exists(db):
            self.skipTest("db not created yet (server startup creates it)")
        con = sqlite3.connect(db)
        try:
            names = {r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
        finally:
            con.close()
        for t in self.TABLES:
            self.assertIn(t, names, f"missing table {t}")


if __name__ == "__main__":
    unittest.main()
