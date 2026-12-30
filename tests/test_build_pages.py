import unittest
from unittest.mock import patch
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, 'path', [str(ROOT / 'scripts'), *sys.path]):
    import build_pages


class SearchCatalogTests(unittest.TestCase):
    def test_shared_rows_keep_version_membership_and_order(self):
        records = {
            'main': [
                {'id': 'a', 'name': '가나', 'kind': '기관', 'symbol': '심벌'},
                {'id': 'b', 'name': '다라', 'kind': '기관', 'symbol': '심벌'},
                {'id': 'c', 'name': '마바', 'kind': '기관', 'symbol': '심벌'},
            ],
            'v1.0.0': [
                {'id': 'a', 'name': '가나', 'kind': '기관', 'symbol': '심벌'},
                {'id': 'b', 'name': '다라', 'kind': '기관', 'symbol': '심벌'},
            ],
            'v1.1.0': [
                {'id': 'c', 'name': '마바', 'kind': '기관', 'symbol': '심벌'},
                {'id': 'a', 'name': '가나', 'kind': '기관', 'symbol': '심벌'},
            ],
        }
        versions = ['v1.0.0', 'v1.1.0']

        with patch.object(build_pages, 'records', lambda tag=None: records[tag or 'main']):
            items, indexes = build_pages.search_catalog(versions)

        self.assertEqual(len(items), 3)
        self.assertEqual(indexes['main'], [0, 1, 2])
        self.assertEqual(indexes['v1.0.0'], [0, 1])
        self.assertEqual(indexes['v1.1.0'], [2, 0])

    def test_distinct_rows_are_not_shared(self):
        records = {
            'main': [
                {'id': 'a', 'name': '가나', 'kind': '기관', 'symbol': '심벌'},
            ],
            'v1.0.0': [
                {'id': 'a', 'name': '가나', 'kind': '기관', 'symbol': '기타'},
            ],
        }
        versions = ['v1.0.0']

        with patch.object(build_pages, 'records', lambda tag=None: records[tag or 'main']):
            items, indexes = build_pages.search_catalog(versions)

        self.assertEqual(len(items), 2)
        self.assertNotEqual(indexes['main'], indexes['v1.0.0'])


if __name__ == '__main__':
    unittest.main()
