"""감사 스크립트의 검색어 매핑과 대조 동작 검증."""

import ast
import contextlib
import hashlib
import importlib.util
import io
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "audit_logo_sources.py"
SOURCES = ROOT / "docs" / "logo-sources.json"

spec = importlib.util.spec_from_file_location("audit_logo_sources", SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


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

    def test_unresolved_ids_reference_known_items(self):
        ids = {item["id"] for item in self.load_sources()["items"]}
        unresolved = self.load_sources().get("unresolved", [])
        self.assertIsInstance(unresolved, list)
        for entry in unresolved:
            self.assertIn(entry["id"], ids, f"{entry['id']}가 출처 기록에 없습니다")
            self.assertTrue(entry.get("note", "").strip(), f"{entry['id']} 설명이 비어 있습니다")

    def test_unresolved_ids_are_unique(self):
        ids = [entry["id"] for entry in self.load_sources().get("unresolved", [])]
        self.assertEqual(len(ids), len(set(ids)))


class FetchUrlsTests(unittest.TestCase):
    def test_parses_url_map_from_fetch_script(self):
        urls = audit.fetch_urls()
        self.assertIn("snu", urls)
        self.assertTrue(urls["snu"].startswith("https://upload.wikimedia.org/"))
        self.assertTrue(all(v.startswith("https://") for v in urls.values()))

    def test_matches_local_logo_files(self):
        urls = audit.fetch_urls()
        for univ_id in urls:
            path = audit.LOGOS_DIR / f"{univ_id}.svg"
            self.assertTrue(path.exists(), f"{univ_id} 로고 파일이 없습니다")


class SearchCommonsTests(unittest.TestCase):
    def test_returns_titles_for_matching_keyword(self):
        with patch.object(audit, "fetch", return_value=json.dumps({
            "query": {"search": [{"title": "File:Logo of Test.svg"}]},
        }).encode()):
            self.assertEqual(audit.search_commons("Test"), ["File:Logo of Test.svg"])

    def test_returns_empty_on_no_results(self):
        with patch.object(audit, "fetch", return_value=json.dumps({"query": {}}).encode()):
            self.assertEqual(audit.search_commons("없는 학교"), [])

    def test_file_url_extracts_upload_url(self):
        with patch.object(audit, "fetch", return_value=json.dumps({
            "query": {"pages": {"1": {"imageinfo": [{"url": "https://upload.wikimedia.org/x.svg"}]}}},
        }).encode()):
            self.assertEqual(audit.file_url("File:X.svg"), "https://upload.wikimedia.org/x.svg")

    def test_file_url_returns_none_when_missing(self):
        with patch.object(audit, "fetch", return_value=json.dumps({
            "query": {"pages": {"-1": {"title": "없음"}}},
        }).encode()):
            self.assertIsNone(audit.file_url("File:없음.svg"))


class AuditBehaviorTests(unittest.TestCase):
    def run_audit(self, tmp, fetch_map, logo_hash):
        sources = {"items": [
            {"id": "testu", "original_sha256": logo_hash,
             "source_url": "https://upload.wikimedia.org/w/test.svg",
             "note": "원본이 로고와 다름(검사일 기준)."},
            {"id": "testb", "original_sha256": logo_hash,
             "source_url": "https://upload.wikimedia.org/w/testb.svg"},
        ]}
        path = Path(tmp) / "logo-sources.json"
        path.write_text(json.dumps(sources))
        logo_dir = Path(tmp) / "logos"
        logo_dir.mkdir()
        (logo_dir / "testu.svg").write_bytes(b"logo-bytes")
        (logo_dir / "testb.svg").write_bytes(b"logo-bytes")

        def fetch(url, timeout=20):
            response = fetch_map[url]
            if isinstance(response, Exception):
                raise response
            return response

        argv = ["audit_logo_sources.py", "--delay", "0"]
        with patch.object(audit, "SOURCES", path), \
             patch.object(audit, "LOGOS_DIR", logo_dir), \
             patch.object(audit, "fetch_urls", return_value={
                 "testu": "https://upload.wikimedia.org/w/test.svg",
                 "testb": "https://upload.wikimedia.org/w/testb.svg",
             }), \
             patch.object(audit, "fetch", side_effect=fetch), \
             patch.object(sys, "argv", argv), \
             contextlib.redirect_stdout(io.StringIO()) as out:
            code = audit.main()
        return code, json.loads(path.read_text())

    def test_same_hash_clears_previous_memo(self):
        logo_hash = hashlib.sha256(b"logo-bytes").hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            code, data = self.run_audit(tmp, {
                "https://upload.wikimedia.org/w/test.svg": b"logo-bytes",
                "https://upload.wikimedia.org/w/testb.svg": b"logo-bytes",
            }, logo_hash)
            items = {item["id"]: item for item in data["items"]}
            self.assertEqual(code, 0)
            self.assertNotIn("note", items["testu"])

    def test_changed_original_sets_memo(self):
        logo_hash = hashlib.sha256(b"logo-bytes").hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            code, data = self.run_audit(tmp, {
                "https://upload.wikimedia.org/w/test.svg": b"changed-original",
                "https://upload.wikimedia.org/w/testb.svg": b"logo-bytes",
            }, logo_hash)
            items = {item["id"]: item for item in data["items"]}
            self.assertEqual(code, 0)
            self.assertEqual(items["testu"]["note"], "원본이 로고와 다름(검사일 기준).")
            self.assertNotIn("note", items["testb"])

    def test_fetch_failure_falls_through_to_search(self):
        logo_hash = hashlib.sha256(b"logo-bytes").hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            responses = {
                "https://upload.wikimedia.org/w/test.svg": urllib.error.HTTPError(
                    "u", 404, "x", {}, None),
                "https://upload.wikimedia.org/w/testb.svg": b"logo-bytes",
                "https://commons.wikimedia.org/w/api.php?action=query&format=json"
                "&list=search&srnamespace=6&srsearch=intitle%3A%22Testu%22&srlimit=5":
                    json.dumps({"query": {"search": []}}).encode(),
                "https://commons.wikimedia.org/w/api.php?action=query&list=search"
                "&srsearch=intitle%3A%22Testu%22&srnamespace=6&srlimit=5&format=json":
                    json.dumps({"query": {"search": []}}).encode(),
            }
            code, data = self.run_audit(tmp, responses, logo_hash)
            items = {item["id"]: item for item in data["items"]}
            self.assertEqual(code, 0)
            # 검색 실패 시에도 기존 항목이 유지되고 메모가 붙지 않는다.
            self.assertEqual(items["testu"]["source_url"],
                             "https://upload.wikimedia.org/w/test.svg")

    def test_replacement_clears_failure_note(self):
        logo_hash = hashlib.sha256(b"logo-bytes").hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            responses = {
                "https://upload.wikimedia.org/w/test.svg": urllib.error.HTTPError(
                    "u", 404, "x", {}, None),
                "https://upload.wikimedia.org/w/testb.svg": b"logo-bytes",
                "https://commons.wikimedia.org/w/api.php?action=query&list=search"
                "&srsearch=intitle%3A%22Testu%22&srnamespace=6&srlimit=5&format=json":
                    json.dumps({"query": {"search": [{"title": "Testu logo.svg"}]}}).encode(),
                "https://commons.wikimedia.org/w/api.php?action=query&titles=Testu+logo.svg"
                "&prop=imageinfo&iiprop=url&format=json":
                    json.dumps({"query": {"pages": {"Testu logo.svg": {"imageinfo": [
                        {"url": "https://upload.wikimedia.org/w/new.svg"}]}}}}).encode(),
                "https://upload.wikimedia.org/w/new.svg": b"logo-bytes",
            }
            sources_path = Path(tmp) / "logo-sources.json"
            sources_path.write_text(json.dumps({"items": [
                {"id": "testu", "original_sha256": logo_hash,
                 "source_url": "https://upload.wikimedia.org/w/test.svg",
                 "note": "원본 404"},
                {"id": "testb", "original_sha256": logo_hash,
                 "source_url": "https://upload.wikimedia.org/w/testb.svg"},
            ]}))
            logo_dir = Path(tmp) / "logos"
            logo_dir.mkdir()
            (logo_dir / "testu.svg").write_bytes(b"logo-bytes")
            (logo_dir / "testb.svg").write_bytes(b"logo-bytes")

            def fetch(url, timeout=20):
                if url in responses:
                    response = responses[url]
                    if isinstance(response, Exception):
                        raise response
                    return response
                raise KeyError(url)

            argv = ["audit_logo_sources.py", "--delay", "0"]
            with patch.object(audit, "SOURCES", sources_path), \
                 patch.object(audit, "LOGOS_DIR", logo_dir), \
                 patch.object(audit, "fetch_urls", return_value={
                     "testu": "https://upload.wikimedia.org/w/test.svg",
                     "testb": "https://upload.wikimedia.org/w/testb.svg",
                 }), \
                 patch.object(audit, "search_commons", return_value=["Testu logo.svg"]), \
                 patch.object(audit, "fetch", side_effect=fetch), \
                 patch.object(sys, "argv", argv), \
                 contextlib.redirect_stdout(io.StringIO()):
                code = audit.main()
            items = {item["id"]: item for item in json.loads(sources_path.read_text())["items"]}
            self.assertEqual(code, 0)
            self.assertEqual(items["testu"]["source_url"], "https://upload.wikimedia.org/w/new.svg")
            self.assertNotIn("note", items["testu"])
            self.assertEqual(items["testu"]["source_title"], "Testu logo.svg")

    def test_failure_appends_to_existing_note(self):
        logo_hash = hashlib.sha256(b"logo-bytes").hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            sources_path = Path(tmp) / "logo-sources.json"
            sources_path.write_text(json.dumps({"items": [
                {"id": "testu", "original_sha256": logo_hash,
                 "source_url": "https://upload.wikimedia.org/w/test.svg",
                 "note": "공식 사이트 헤더 로고."},
                {"id": "testb", "original_sha256": logo_hash,
                 "source_url": "https://upload.wikimedia.org/w/testb.svg"},
            ]}))
            logo_dir = Path(tmp) / "logos"
            logo_dir.mkdir()
            (logo_dir / "testu.svg").write_bytes(b"logo-bytes")
            (logo_dir / "testb.svg").write_bytes(b"logo-bytes")
            responses = {
                "https://upload.wikimedia.org/w/test.svg": urllib.error.HTTPError(
                    "u", 404, "x", {}, None),
                "https://commons.wikimedia.org/w/api.php?action=query&format=json"
                "&list=search&srnamespace=6&srsearch=intitle%3A%22Testu%22&srlimit=5":
                    json.dumps({"query": {"search": []}}).encode(),
            }

            def fetch(url, timeout=20):
                if url in responses:
                    response = responses[url]
                    if isinstance(response, Exception):
                        raise response
                    return response
                raise KeyError(url)

            argv = ["audit_logo_sources.py", "--delay", "0"]
            with patch.object(audit, "SOURCES", sources_path), \
                 patch.object(audit, "LOGOS_DIR", logo_dir), \
                 patch.object(audit, "fetch_urls", return_value={
                     "testu": "https://upload.wikimedia.org/w/test.svg",
                     "testb": "https://upload.wikimedia.org/w/testb.svg",
                 }), \
                 patch.object(audit, "fetch", side_effect=fetch), \
                 patch.object(sys, "argv", argv), \
                 contextlib.redirect_stdout(io.StringIO()):
                code = audit.main()
            items = {item["id"]: item for item in json.loads(sources_path.read_text())["items"]}
            self.assertEqual(code, 0)
            self.assertEqual(items["testu"]["note"], "공식 사이트 헤더 로고. 원본 404")
            self.assertEqual(items["testb"]["note"], "요청 실패")


if __name__ == "__main__":
    unittest.main()
