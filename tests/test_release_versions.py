import json
from pathlib import Path
import subprocess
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

    def test_svg_comparison_recognizes_reverts_and_ignores_aliases(self):
        root = self.source.parent

        def git(*args):
            return subprocess.check_output(['git', *args], cwd=root, text=True).strip()

        git('init', '-q')
        folder = root / 'badges' / 'sample-id'
        folder.mkdir(parents=True)
        alias = root / 'badges' / '한글'
        alias.mkdir()
        (folder / 'flat.svg').write_text('flat')
        tags = ['v1.0.0', 'v1.1.0', 'v1.2.0', 'v1.3.0']
        for tag, color in zip(tags, ['blue', 'red', 'blue', 'green']):
            (folder / 'outline-navy.svg').write_text(color)
            (alias / 'flat.svg').write_text(tag)
            git('update-index', '--add', 'badges/sample-id/flat.svg',
                'badges/sample-id/outline-navy.svg', 'badges/한글/flat.svg')
            git('tag', tag, git('write-tree'))
        with patch.object(build_pages, 'ROOT', root):
            revisions = build_pages.svg_revisions(tags)
        self.assertEqual(revisions[tags[0]], revisions[tags[2]])
        self.assertNotEqual(revisions[tags[0]]['sample-id'], revisions[tags[1]]['sample-id'])
        self.assertEqual(revisions[tags[3]], revisions['main'])
        self.assertEqual(set(revisions[tags[0]]), {'sample-id'})
        self.assertEqual(set(revisions[tags[0]]['sample-id']), {'outline-navy.svg'})

    def test_changed_variants_distinguish_absent_files_and_shared_images(self):
        root = self.source.parent
        folder = root / 'badges' / 'example'
        folder.mkdir(parents=True)
        subprocess.run(['git', 'init', '-q'], cwd=root, check=True)
        for name in ('flat.svg', 'outline.svg'):
            (folder / name).write_text('original')
        subprocess.run(['git', 'update-index', '--add', 'badges/example/flat.svg',
                        'badges/example/outline.svg'], cwd=root, check=True)
        tree = subprocess.check_output(['git', 'write-tree'], cwd=root, text=True).strip()
        subprocess.run(['git', 'tag', 'v1.0.0', tree], cwd=root, check=True)
        for name in ('flat.svg', 'outline.svg', 'flat-red.svg'):
            (folder / name).write_text('new')
        subprocess.run(['git', 'update-index', '--add', 'badges/example/flat-red.svg'], cwd=root, check=True)
        with patch.object(build_pages, 'ROOT', root):
            files = build_pages.svg_revisions(['v1.0.0'])['v1.0.0']['example']
        self.assertIsNone(files['flat-red.svg'])
        self.assertIsNotNone(files['flat.svg'])
        self.assertEqual(files['flat.svg'], files['outline.svg'])

    def test_corrupt_remote_response_stops_build(self):
        self.source.write_text('[', encoding='utf-8')
        with self.assertRaises(json.JSONDecodeError):
            build_pages.release_versions(self.source)

    def test_build_stops_when_catalog_slot_is_missing_or_duplicated(self):
        # The build writes index.html only after the slot check, so a broken
        # template must not leave a stale site behind.
        self.source.write_text('[]', encoding='utf-8')
        (self.source.parent / 'CHANGELOG.md').write_text('## 미출시\n', encoding='utf-8')
        web = self.source.parent / 'web'
        web.mkdir()
        for name in ('app.js', 'site.css', 'city.svg', 'icon.svg'):
            (web / name).write_text('', encoding='utf-8')
        with patch.object(build_pages, 'WEB', web), patch.object(build_pages, 'ROOT', self.source.parent), \
                patch.object(build_pages, 'records', lambda tag=None: []), \
                patch.object(build_pages, 'svg_revisions', lambda versions: {}), \
                patch.object(build_pages, 'search_catalog', lambda versions: ([], {'main': []})), \
                patch.object(build_pages, 'COLOR_THEMES', {'blue': {'message_color': 'blue'}}), \
                patch.object(build_pages, 'STYLES', ['flat']), \
                patch.object(build_pages, 'OUTPUT', self.source.parent / 'badges'), \
                patch.object(build_pages.os, 'environ', {'PAGES_RELEASES': str(self.source)}):
            for template in ('<p>no slot</p>', '@@CATALOG@@ @@CATALOG@@'):
                (web / 'index.html').write_text(template, encoding='utf-8')
                with self.assertRaises(ValueError):
                    build_pages.build()
                self.assertFalse((self.source.parent / '_site' / 'index.html').exists())
