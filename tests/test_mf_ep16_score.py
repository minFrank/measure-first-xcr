"""mf-ep16 判分金样例测试（SCORING.md §7 锁死口径）。

口径：cer-v1@2 / teds@1（2026-12-06 拍板冻结）。
每条测试锁一个口径点，改判分必须跑绿。
"""
import sys
import unicodedata
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import importlib.util
spec = importlib.util.spec_from_file_location("mf_ep16_score", Path(__file__).resolve().parent.parent / "scripts" / "mf-ep16-score.py")
score = importlib.util.module_from_spec(spec)
sys.modules["mf_ep16_score"] = score
spec.loader.exec_module(score)
teds = score.teds
has_table_gt = score.has_table_gt


def normalize(html: str) -> str:
    """双边同一 canonicalizer（SCORING.md §3）。"""
    s = unicodedata.normalize("NFC", html)
    return s


class TestScoringGolden(unittest.TestCase):
    def test_simple_table_identity(self):
        """样例1: 简单2x2 预测=GT -> TEDS=1.0（不误伤）。"""
        gt = "<table><tr><td>姓名</td><td>年龄</td></tr><tr><td>张三</td><td>28</td></tr></table>"
        self.assertEqual(teds(gt, gt), 1.0)

    def test_merged_cell_error_deducted(self):
        """样例2: 合并单元格丢 rowspan -> TEDS<1.0（结构错要扣分）。"""
        gt = "<table><tr><td rowspan='2'>语文</td><td>90</td></tr><tr><td>88</td></tr></table>"
        pred = "<table><tr><td>语文</td><td>90</td></tr><tr><td>语文</td><td>88</td></tr></table>"
        self.assertLess(teds(gt, pred), 1.0)

    def test_thai_nfc_no_harm(self):
        """样例3: 泰文 NFC 归一后同文 -> 1.0（组合符不误伤）。"""
        gt = unicodedata.normalize("NFC", "<table><tr><td>ราคา</td><td>๑๐๐</td></tr></table>")
        self.assertEqual(teds(gt, gt), 1.0)

    def test_illegal_html_scores_zero(self):
        """非法输出计 0 分不剔除（SCORING.md §4）。"""
        self.assertEqual(teds("<table><tr><td>x</td>", ""), 0.0)

    def test_sroie_excluded_from_teds(self):
        """SROIE 不进 TEDS（has_table_gt=False 排除）。"""
        self.assertFalse(has_table_gt("sroie_X00016469670"))


if __name__ == "__main__":
    unittest.main()
