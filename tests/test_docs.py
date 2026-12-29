"""Regression tests for category membership and read-only catalog checks."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CatalogTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.script = self.root / "scripts" / "create_docs.py"
        self.script.parent.mkdir()
        shutil.copyfile(ROOT / "scripts" / "create_docs.py", self.script)
        self.source = self.root / "universities.json"
        shutil.copyfile(ROOT / "universities.json", self.source)
        self.docs = self.root / "docs"

    def run_script(self, *args):
        return subprocess.run([sys.executable, str(self.script), *args], capture_output=True, text=True)

    def test_each_entry_appears_once_even_for_public_colleges(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        ids = []
        for doc in self.docs.glob("*.md"):
            ids.extend(re.findall(r"\.\./badges/([^/]+)/flat\.svg", doc.read_text(encoding="utf-8")))
        records = json.loads(self.source.read_text(encoding="utf-8"))
        self.assertCountEqual(ids, [record["id"] for record in records])

    def test_check_does_not_create_or_repair_files(self):
        self.assertNotEqual(self.run_script("--check").returncode, 0)
        self.assertFalse(self.docs.exists())
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.run_script("--check").returncode, 0)
        stale = self.docs / "national-univ.md"
        stale.write_bytes(b"out of date")
        result = self.run_script("--check")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(stale.name, result.stderr)
        self.assertEqual(stale.read_bytes(), b"out of date")

    def test_new_type_cannot_be_silently_omitted(self):
        records = json.loads(self.source.read_text(encoding="utf-8"))
        records[0]["type"] = "새 유형"
        self.source.write_text(json.dumps(records), encoding="utf-8")
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("새 유형", result.stderr)
        self.assertFalse(self.docs.exists())
