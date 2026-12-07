"""Unit tests for repository branch, commit message, and artifact guards."""

import subprocess
import unittest
from pathlib import Path

from check_repository import check_message, check_paths

ROOT = Path(__file__).resolve().parents[1]


class CheckRepositoryTests(unittest.TestCase):
    def test_valid_chinese_commit_messages(self):
        check_message('fix: 修正校园道路对齐')
        check_message(
            'feat: 增加 Q/E 绕枢轴旋转视角\n\n- 支持单击和按住连续旋转。\n\nCo-authored-by: Test <test@example.com>'
        )

    def test_rejects_english_or_malformed_commit_messages(self):
        for bad in [
            '',
            'fix: fix campus road alignment',
            '修正校园道路对齐',
            'Fix: 修正校园道路对齐',
            'fix: 修正校园道路对齐\n\nEnglish body paragraph.',
        ]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    check_message(bad)

    def test_rejects_work_and_output_paths(self):
        for path in ['work/report.md', 'output/out.png', 'outputs/check.log']:
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    check_paths([path])

    def test_requires_models_manifest_when_committing_glb(self):
        with self.assertRaises(ValueError):
            check_paths(['public/models/library.glb'])
        check_paths(['public/models/library.glb', 'public/data/models.json'])

    def test_repository_has_no_tracked_artifact_or_output_dirs(self):
        for forbidden in ('output', 'outputs'):
            self.assertFalse((ROOT / forbidden).exists(), forbidden)
        tracked = subprocess.check_output(
            ['git', 'ls-files', 'work', 'output', 'outputs'],
            cwd=ROOT,
            text=True,
        ).strip()
        self.assertEqual(tracked, '')


if __name__ == '__main__':
    unittest.main()
