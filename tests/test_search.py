import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unicodedata import normalize

ROOT = Path(__file__).resolve().parents[1]


def search(*args, root=ROOT):
    return subprocess.run([sys.executable, str(root / 'scripts/catalog.py'), *args],
                          text=True, capture_output=True)


class SearchTests(unittest.TestCase):
    def test_short_name_and_region(self):
        result = search(normalize('NFD', '인천 인하공전'), '--color', 'blue', '--format', 'markdown')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), '![인하공업전문대학 ITC](https://raw.githubusercontent.com/'
                         'leejongyoung/korea-univ-badge/main/badges/inha-tc/flat-blue.svg)')
        self.assertIn('공통 심벌', search('인하공전').stdout)

    def test_shared_initials_and_region_filter(self):
        rows = search('kNu').stdout
        self.assertIn('강원대학교', rows)
        self.assertIn('경북대학교', rows)
        result = search('강원', 'kNu', '--format', 'url')
        self.assertEqual(result.stdout.strip(), 'https://raw.githubusercontent.com/leejongyoung/'
                         'korea-univ-badge/main/badges/kangwon/flat.svg')

    def test_english_words_and_html(self):
        result = search('advanced science', '--style', 'outline', '--format', 'html')
        self.assertIn('/kaist/outline.svg" alt="한국과학기술원 KAIST"', result.stdout)

    def test_json_format_prints_machine_readable_row(self):
        result = search('서울대학교', '--format', 'json', '--style', 'outline', '--color', 'navy')
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        row = next(r for r in rows if r['id'] == 'snu')
        self.assertEqual(row['name'], '서울대학교')
        self.assertEqual(row['url'], 'https://raw.githubusercontent.com/leejongyoung/'
                         'korea-univ-badge/main/badges/snu/outline-navy.svg')
        rows = [json.loads(line) for line in search('--format', 'json').stdout.splitlines()]
        self.assertTrue(any(r['id'] == 'snu' for r in rows))
        self.assertEqual(len(rows), 169)

    def test_metadata_flags_list_colors_and_styles(self):
        colors = search('--list-colors').stdout.splitlines()
        self.assertEqual(colors[0], 'brand\t(기본)')
        self.assertIn('blue\t#134f8c', colors)
        self.assertEqual(len(colors), 7)
        styles = search('--list-styles').stdout.splitlines()
        self.assertEqual(styles, ['flat', 'flat-square', 'plastic', 'for-the-badge', 'outline'])

    def test_no_match_is_not_successful_empty_output(self):
        result = search('no-such-id-999', '--format', 'url')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertIn('검색 결과', result.stderr)

    def test_cross_field_alias_collision_and_invalid_hex(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'scripts').mkdir()
            for script in ('catalog.py', 'generate.py'):
                shutil.copy(ROOT / 'scripts' / script, root / 'scripts')
            path = ROOT / 'universities.json'
            records = json.loads(path.read_text(encoding='utf-8'))
            for field, value, error in [('short_name', normalize('NFD', records[1]['name']), 'duplicate badge path'),
                                        ('brand_color', '#00g000', 'invalid brand_color')]:
                invalid = [dict(records[0], **{field: value}), records[1]]
                (root / path.name).write_text(json.dumps(invalid), encoding='utf-8')
                result = search('--write-index', root=root)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(error, result.stderr)
