import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, 'path', [str(ROOT / 'scripts'), *sys.path]):
    import build_pages


class ReleaseVersionsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name) / 'releases.json'

    def versions(self, pages):
        self.source.write_text(json.dumps(pages), encoding='utf-8')
        return build_pages.release_versions(self.source)

    def test_new_stable_release_appears_before_older_pages(self):
        def release(tag, draft=False, prerelease=False):
            return dict(tag_name=tag, draft=draft, prerelease=prerelease)

        pages = [[release('v1.2.1'), release('v9.0.0', draft=True), release('v2.0.0', prerelease=True)],
                 [release('v1.2.0'), release('v1.2.1'), release('v1.01.0'), release('v3.0.0-rc.1'),
                  release('latest'), release('v1x2x3'), release('v1.2.3/other')]]
        self.assertEqual(self.versions(pages), ['v1.2.1', 'v1.2.0'])
        pages[0].append(release('v1.10.0'))
        self.assertEqual(self.versions(pages), ['v1.10.0', 'v1.2.1', 'v1.2.0'])
        pages[0][2]['prerelease'] = False
        self.assertEqual(self.versions(pages)[0], 'v2.0.0')

    def test_empty_remote_list_does_not_restore_unpublished_versions(self):
        with patch.object(build_pages, 'ROOT', self.source.parent):
            (self.source.parent / 'CHANGELOG.md').write_text('## v4.5.6\n## v1.0.0\n', encoding='utf-8')
            self.assertEqual(build_pages.release_versions(None), ['v4.5.6', 'v1.0.0'])
            self.assertEqual(self.versions([[]]), [])

    def test_changes_only_include_the_selected_version(self):
        history = """## 미출시

## v1.2.0
2026-12-29 · [웹 검색](https://example.org/)
- **배지 버전**에 맞춰 `SVG`를 저장합니다.
  [사용법](README.md)을 확인하세요.

기존 경로 안내
## v1.1.0
- 이전 변경 사항
"""
        self.assertEqual(build_pages.changes(history, '미출시'), {'date': '', 'items': []})
        self.assertEqual(build_pages.changes(history, 'v1.2.0'), {
            'date': '2026-12-29', 'items': ['배지 버전에 맞춰 SVG를 저장합니다. 사용법을 확인하세요.']})
        self.assertEqual(build_pages.changes(history, 'v1.2.1')['items'], [])

    def test_badge_changes_use_id_and_count_each_badge_once(self):
        before = {'old': 0, 'renamed': 1, 'image': 2, 'both': 3, 'same': 4}
        after = {'image': 2, 'new': 5, 'both': 6, 'renamed': 7, 'same': 4}
        diff = build_pages.badge_changes(before, after, {'old', 'new', 'image', 'both', 'alias'})
        self.assertEqual(diff['added'], [5])
        self.assertEqual(diff['removed'], [0])
        self.assertEqual(diff['changed'], [
            {'before': 2, 'after': 2, 'svg': True},
            {'before': 3, 'after': 6, 'svg': True},
            {'before': 1, 'after': 7, 'svg': False},
        ])

    def test_first_catalog_and_unchanged_catalog(self):
        rows = {'a': 2, 'b': 0}
        self.assertEqual(build_pages.badge_changes({}, rows, set()),
                         {'added': [2, 0], 'changed': [], 'removed': []})
        self.assertEqual(build_pages.badge_changes(rows, rows, set()),
                         {'added': [], 'changed': [], 'removed': []})

    def test_corrupt_remote_response_stops_build(self):
        self.source.write_text('[', encoding='utf-8')
        with self.assertRaises(json.JSONDecodeError):
            build_pages.release_versions(self.source)
