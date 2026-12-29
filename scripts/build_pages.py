#!/usr/bin/env python3
"""Build a project-relative GitHub Pages site from the verified badge files."""

import json
import shutil

from catalog import DEFAULT, RAW_ROOT, entries
from generate import COLOR_THEMES, OUTPUT, ROOT, STYLES

WEB = ROOT / 'web'
SITE = ROOT / '_site'
FEATURED = ['snu', 'kaist', 'yonsei', 'korea', 'postech', 'pnu', 'skku']


def records():
    for r, kind, symbol in entries():
        yield dict(id=r['id'], name=r['name'], short=r['short_name'], en=r['en_name'],
                   abbr=r['en_short'], kind=kind, symbol=symbol, group=r['type'],
                   region=r['region'], brand=r['brand_color'])


def build():
    items = list(records())
    colors = {DEFAULT: None}
    colors.update({key: theme['message_color'] for key, theme in COLOR_THEMES.items()})
    data = dict(items=items, featured=FEATURED, styles=STYLES, colors=colors,
                defaultColor=DEFAULT, rawRoot=RAW_ROOT)
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    template = (WEB / 'index.html').read_text(encoding='utf-8')
    if template.count('@@CATALOG@@') != 1:
        raise ValueError('missing or duplicate catalog slot')
    SITE.mkdir(exist_ok=True)
    for name in ('app.js', 'site.css', 'city.svg', 'icon.svg'):
        shutil.copyfile(WEB / name, SITE / name)
    # Include only canonical IDs and selectable variants, not every alias.
    filenames = [f'{style}{"" if color == DEFAULT else "-" + color}.svg'
                 for style in STYLES for color in colors]
    for item in items:
        destination = SITE / 'badges' / item['id']
        destination.mkdir(parents=True, exist_ok=True)
        for filename in filenames:
            shutil.copyfile(OUTPUT / item['id'] / filename, destination / filename)
    (SITE / 'index.html').write_text(template.replace('@@CATALOG@@', payload), encoding='utf-8')
    print(f'_site: {len(items)} entries, {len(items) * len(filenames)} previews')


if __name__ == '__main__':
    build()
