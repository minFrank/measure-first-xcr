"""test_admin.py — 写防线 W2 单测：入库四校验每条一个拒收用例 + 入库/回滚端到端。

跑法: python -m unittest tests.test_admin -v   （不需要平台运行）
不污染真实库：SAMPLES_DIR 与 db_path 均 patch 到临时目录。
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app import admin_io

PNG = b"\x89PNG\r\n\x1a\n" + b"fakeimg" * 20
GT = "样例文本\n第二行".encode("utf-8")


class TestFourChecks(unittest.TestCase):
    """W2：图 GT 成对 · 哈希去重 · 许可必填 · 场景必填。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self._old_samples = admin_io.SAMPLES_DIR
        admin_io.SAMPLES_DIR = root / "samples"
        admin_io.SAMPLES_DIR.mkdir(parents=True)
        from app import db as _db
        self._old_db = _db.db_path
        _db.db_path = lambda: root / "platform.db"

    def tearDown(self):
        admin_io.SAMPLES_DIR = self._old_samples
        from app import db as _db
        _db.db_path = self._old_db
        self.tmp.cleanup()

    def test_reject_missing_gt(self):
        with self.assertRaises(admin_io.Reject):
            admin_io.validate(PNG, None, "book", [], "自产", "s1")

    def test_reject_empty_img(self):
        with self.assertRaises(admin_io.Reject):
            admin_io.validate(b"", GT, "book", [], "自产", "s1")

    def test_reject_scene_missing_or_unknown(self):
        with self.assertRaises(admin_io.Reject):
            admin_io.validate(PNG, GT, "", [], "自产", "s1")
        with self.assertRaises(admin_io.Reject):
            admin_io.validate(PNG, GT, "not_in_dict", [], "自产", "s1")

    def test_reject_license_missing(self):
        with self.assertRaises(admin_io.Reject):
            admin_io.validate(PNG, GT, "book", [], "", "s1")

    def test_reject_bad_sample_id(self):
        with self.assertRaises(admin_io.Reject):
            admin_io.validate(PNG, GT, "book", [], "自产", "../evil")

    def test_reject_bad_attr(self):
        with self.assertRaises(admin_io.Reject):
            admin_io.validate(PNG, GT, "book", ["nope"], "自产", "s1")

    def test_reject_pending_license(self):
        """P0-01：许可「待核」硬拒（无许可不入库红线）。"""
        for lic in ("待核", "unknown", "TBD"):
            with self.assertRaises(admin_io.Reject):
                admin_io.validate(PNG, GT, "book", [], lic, "s1")

    def test_reject_import_without_evidence(self):
        """P0-01：三方抓取无许可证据拒收。"""
        with self.assertRaises(admin_io.Reject):
            admin_io.ingest("imp_01", PNG, GT, "book", [], "CC-BY-4.0", "import",
                            source_detail="url", license_evidence="")

    def test_meta_source_and_publishable(self):
        """P1-04：meta 带 source/created_at/publishable/batch_id。"""
        r = admin_io.ingest("meta_01", b"\x89PNG\r\n\x1a\n" + b"z" * 50, GT, "book", [],
                            "自产", "generate", source="synthetic")
        import json as _j
        m = _j.loads((admin_io.SAMPLES_DIR / "meta_01" / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual(m["source"], "synthetic")
        self.assertTrue(m["publishable"])
        self.assertEqual(m["batch_id"], r["batch_id"])
        self.assertTrue(m["created_at"])


    def test_reject_duplicate_sha(self):
        admin_io.ingest("dup_a", PNG, GT, "book", [], "自产", "upload")
        with self.assertRaises(admin_io.Reject):
            admin_io.ingest("dup_b", PNG, GT, "book", [], "自产", "upload")

class TestGenerator(unittest.TestCase):
    """生成器：确定性、内容变体、attrs 校验。依赖 PIL——环境无 PIL 时显式跳过（不算回归）。"""

    @classmethod
    def setUpClass(cls):
        try:
            import PIL  # noqa: F401
        except ImportError:
            raise unittest.SkipTest("环境无 PIL（生成器渲染依赖）——用平台 venv 运行可覆盖此项")

    def test_deterministic_same_seed(self):
        from app import generator
        img1, gt1 = generator.render("table", {"seed": 42})
        img2, gt2 = generator.render("table", {"seed": 42})
        self.assertEqual(img1, img2)
        self.assertEqual(gt1, gt2)

    def test_seed_varies_content(self):
        from app import generator
        img1, gt1 = generator.render("table", {"seed": 1})
        img2, gt2 = generator.render("table", {"seed": 2})
        self.assertNotEqual(gt1, gt2)  # 内容变体生效（同场景不同 seed 不同图）

    def test_bad_attr_rejected(self):
        from app import generator
        with self.assertRaises(generator.GenError):
            generator.render("book", {"attrs": ["nope"]})

    def test_bad_scene_rejected(self):
        from app import generator
        with self.assertRaises(generator.GenError):
            generator.render("not_a_scene", {})


class TestIngestRollback(unittest.TestCase):
    """W3/W4：入库记 audit、批次可整批回滚。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self._old_samples = admin_io.SAMPLES_DIR
        admin_io.SAMPLES_DIR = root / "samples"
        admin_io.SAMPLES_DIR.mkdir(parents=True)
        from app import db as _db
        self._old_db = _db.db_path
        _db.db_path = lambda: root / "platform.db"

    def tearDown(self):
        admin_io.SAMPLES_DIR = self._old_samples
        from app import db as _db
        _db.db_path = self._old_db
        self.tmp.cleanup()

    def test_ingest_then_rollback(self):
        img1 = b"\x89PNG\r\n\x1a\n" + b"img-1" * 30
        img2 = b"\x89PNG\r\n\x1a\n" + b"img-2" * 30
        r1 = admin_io.ingest("t_01", img1, GT, "table", ["rotation"], "自产", "upload")
        r2 = admin_io.ingest("t_02", img2, GT, "book", [], "自产", "upload")
        self.assertTrue((admin_io.SAMPLES_DIR / "t_01").is_dir())
        self.assertTrue((admin_io.SAMPLES_DIR / "t_02").is_dir())
        # 两个独立批次 → 只回滚 r1 的批次，t_02 不受影响
        rb = admin_io.rollback(r1["batch_id"])
        self.assertEqual(rb["removed"], ["t_01"])
        self.assertFalse((admin_io.SAMPLES_DIR / "t_01").exists())
        self.assertTrue((admin_io.SAMPLES_DIR / "t_02").is_dir())
        # 重复回滚拒
        with self.assertRaises(admin_io.Reject):
            admin_io.rollback(r1["batch_id"])

    def test_queue_lists_batches(self):
        admin_io.ingest("q_01", b"\x89PNG\r\n\x1a\n" + b"q" * 40, GT, "menu", [], "自产", "generate")
        q = admin_io.queue()
        self.assertTrue(any(x["pipeline"] == "generate" and "q_01" in x["sample_ids"] for x in q))


if __name__ == "__main__":
    unittest.main()
