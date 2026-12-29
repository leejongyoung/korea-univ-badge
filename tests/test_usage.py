"""Check user-facing links against local assets, including raw URL examples."""

import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
RAW = 'https://raw.githubusercontent.com/leejongyoung/korea-univ-badge/main/'


class UsageTests(unittest.TestCase):
    def test_guide_links_and_badge_examples(self):
        for filename in ('README.md', 'CONTRIBUTING.md', 'CHANGELOG.md', 'docs/index.md'):
            doc = ROOT / filename
            text = doc.read_text(encoding='utf-8')
            links = re.findall(r'\]\(([^)]+)\)|<img src="([^"]+)"', text)
            for markdown, html in links:
                href = markdown or html
                url = urlsplit(href)
                if url.hostname == 'raw.githubusercontent.com':
                    self.assertTrue(href.startswith(RAW), href)
                    path = ROOT / unquote(href.removeprefix(RAW))
                elif url.scheme:
                    continue
                else:
                    path = doc.parent / unquote(url.path)
                self.assertTrue(path.is_file(), f'{filename}: {href}')
                if path.suffix == '.svg':
                    svg = ET.parse(path).getroot()
                    self.assertEqual(svg.get('role'), 'img', href)
                    label = svg.get('aria-label')
                    self.assertTrue(label, href)
                    self.assertIn(label, svg.findtext('{http://www.w3.org/2000/svg}title'), href)
