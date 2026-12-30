"""감사 스크립트의 검색어 매핑과 출처 기록 일관성 검증."""

import ast
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "audit_logo_sources.py"
SOURCES = ROOT / "docs" / "logo-sources.json"


class SearchTermsTests(unittest.TestCase):
    def load_terms(self):
        tree = ast.parse(SCRIPT.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and node.targets[0].id == "SEARCH_TERMS":
                return ast.literal_eval(node.value)
        self.fail("SEARCH_TERMS를 찾지 못했습니다")

    def test_terms_are_nonempty_strings(self):
        terms = self.load_terms()
        self.assertTrue(terms)
        for key, value in terms.items():
            self.assertIsInstance(key, str)
            self.assertTrue(key.strip())
            self.assertIsInstance(value, str)
            self.assertTrue(value.strip(), f"{key} 검색어가 비어 있습니다")

    def test_terms_do_not_contain_urls(self):
        terms = self.load_terms()
        for key, value in terms.items():
            self.assertNotIn("http", value, f"{key} 검색어에 URL이 섞여 있습니다")


class SourcesConsistencyTests(unittest.TestCase):
    def load_sources(self):
        return json.loads(SOURCES.read_text())

    def test_ids_are_unique(self):
        ids = [item["id"] for item in self.load_sources()["items"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_items_have_required_fields(self):
        required = {"id", "source_url", "license_as_listed",
                    "permission_status", "reuse_permission_confirmed"}
        for item in self.load_sources()["items"]:
            missing = required - item.keys()
            self.assertFalse(missing, f"{item['id']} 누락 필드: {missing}")

    def test_public_domain_items_confirm_reuse(self):
        for item in self.load_sources()["items"]:
            if item.get("license_as_listed") == "Public domain":
                self.assertTrue(item["reuse_permission_confirmed"],
                                f"{item['id']} 퍼블릭 도메인인데 허락 미확인")


if __name__ == "__main__":
    unittest.main()
