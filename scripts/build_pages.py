#!/usr/bin/env python3
"""Build a project-relative GitHub Pages site from the verified badge files."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from catalog import DEFAULT, RAW_ROOT, entries
from generate import COLOR_THEMES, OUTPUT, ROOT, STYLES

WEB = ROOT / 'web'
SITE = ROOT / '_site'
FEATURED = ['snu', 'kaist', 'yonsei', 'korea', 'postech', 'pnu', 'skku']


def tagged_text(tag, path):
    return subprocess.check_output(
        ['git', 'cat-file', 'blob', f'refs/tags/{tag}:{path}'], cwd=ROOT, encoding='utf-8')


def changes(history, heading):
    """Extract the dated bullet list, not the navigation or compatibility footer."""
    active = False
    date = ''
    lines = []
    for line in history.splitlines():
        if line.startswith('## '):
            if active:
                break
            active = line[3:].strip() == heading
        elif active:
            if match := re.match(r'^\d{4}-\d{2}-\d{2}\b', line):
                date = match[0]
            elif line.startswith('- '):
                lines.append(line[2:].strip())
            elif lines and line.startswith('  ') and line.strip():
                lines[-1] += ' ' + line.strip()
    items = [re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', line).replace('**', '').replace('`', '')
             for line in lines]
    return dict(date=date, items=items)


def records(tag=None):
    for r, kind, symbol in entries(json.loads(tagged_text(tag, 'universities.json')) if tag else None):
        yield dict(id=r['id'], name=r['name'], short=r['short_name'], en=r['en_name'],
                   abbr=r['en_short'], kind=kind, symbol=symbol, group=r['type'],
                   region=r['region'], brand=r['brand_color'])


def release_versions(releases_path):
    if releases_path:
        # gh api --paginate --slurp returns one array per page.
        pages = json.loads(Path(releases_path).read_text(encoding='utf-8'))
        tags = (item['tag_name'] for page in pages for item in page
                if not item['draft'] and not item['prerelease'])
    else:
        # Local builds only offer changelog versions whose data is available offline.
        history = (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8')
        tags = re.findall(r'^## (v\S+)$', history, re.MULTILINE)
    stable = {tag for tag in tags if re.fullmatch(r'v(?:0|[1-9][0-9]*)(?:[.](?:0|[1-9][0-9]*)){2}', tag)}
    return sorted(stable, key=lambda tag: tuple(map(int, tag[1:].split('.'))), reverse=True)


def search_catalog(versions):
    # Share unchanged rows, but keep each version's own membership and name order.
    items = []
    positions = {}
    indexes = {}
    for ref in ['main', *versions]:
        indexes[ref] = []
        for item in records(None if ref == 'main' else ref):
            key = tuple(item.values())
            if key not in positions:
                positions[key] = len(items)
                items.append(item)
            indexes[ref].append(positions[key])
    return items, indexes


def changed_svg_ids(previous, ref):
    revisions = [f'refs/tags/{previous}']
    if ref != 'main':
        revisions.append(f'refs/tags/{ref}')
    paths = subprocess.check_output(
        ['git', 'diff', '--name-only', '--no-renames', '-z', *revisions, '--', 'badges/'], cwd=ROOT)
    return {match[1].decode('ascii') for path in paths.split(b'\0')
            if (match := re.fullmatch(rb'badges/([a-z0-9_-]+)/[^/]+\.svg', path))}


def badge_changes(before, after, svg_ids):
    # Catalog indexes share a row only when all displayed and searchable fields match.
    return dict(
        added=[index for key, index in after.items() if key not in before],
        changed=[dict(before=before[key], after=index, svg=key in svg_ids)
                 for key, index in after.items()
                 if key in before and (before[key] != index or key in svg_ids)],
        removed=[index for key, index in before.items() if key not in after],
    )


def compare_badges(items, indexes):
    comparisons = {}
    previous = None
    before = {}
    # indexes is ordered main, newest release, ..., oldest release.
    for ref in reversed(indexes):
        after = {items[i]['id']: i for i in indexes[ref]}
        svg_ids = changed_svg_ids(previous, ref) if previous else set()
        comparisons[ref] = dict(previous=previous, **badge_changes(before, after, svg_ids))
        previous, before = ref, after
    return comparisons


def build():
    releases = os.environ.get('PAGES_RELEASES')
    versions = release_versions(releases)
    if not releases:
        tags = set()
        if (ROOT / '.git').exists():
            tags.update(subprocess.check_output(['git', 'tag', '--list'], cwd=ROOT, text=True).splitlines())
        versions = [tag for tag in versions if tag in tags]
    items, indexes = search_catalog(versions)
    notes = {'main': changes((ROOT / 'CHANGELOG.md').read_text(encoding='utf-8'), '미출시')}
    for tag in versions:
        notes[tag] = changes(tagged_text(tag, 'CHANGELOG.md'), tag)
    colors = {DEFAULT: None}
    colors.update({key: theme['message_color'] for key, theme in COLOR_THEMES.items()})
    data = dict(items=items, featured=FEATURED, styles=STYLES, colors=colors,
                defaultColor=DEFAULT, rawRoot=RAW_ROOT,
                versions=versions, indexes=indexes, notes=notes,
                comparisons=compare_badges(items, indexes))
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
    for index in indexes['main']:
        item = items[index]
        destination = SITE / 'badges' / item['id']
        destination.mkdir(parents=True, exist_ok=True)
        for filename in filenames:
            shutil.copyfile(OUTPUT / item['id'] / filename, destination / filename)
    (SITE / 'index.html').write_text(template.replace('@@CATALOG@@', payload), encoding='utf-8')
    count = len(indexes['main'])
    print(f'_site: {count} entries, {count * len(filenames)} previews, {len(versions)} releases')


if __name__ == '__main__':
    build()
