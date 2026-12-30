#!/usr/bin/env python3
"""등록된 배지를 검색하거나 전체 Markdown 색인을 갱신합니다."""

import argparse
from html import escape
import json
import sys
from unicodedata import normalize

from generate import COLOR_THEMES, ROOT, STYLES, load_universities

INDEX = ROOT / 'docs/index.md'
RAW_ROOT = 'https://raw.githubusercontent.com/leejongyoung/korea-univ-badge'
DEFAULT = 'brand'


def entries(records=None):
    if records is None:
        records = load_universities()
    for r in sorted(records, key=lambda item: item['name']):
        kind = f"{r['region']} · {r['type']}"
        symbol = '공통 심벌' if r['logo'] == 'univ' else '학교별 이미지'
        yield r, kind, symbol


def render_index(rows):
    lines = [
        '# 대학 배지 전체 색인', '',
        '[사용법과 유형별 미리보기](../README.md) · [심벌 이용 안내](../CONTRIBUTING.md#심벌과-이용-조건) · [로고 출처 기록](logo-attribution.md)', '',
        f'총 {len(rows)}개 항목(캠퍼스 포함). 이름을 누르면 기본 SVG가 열립니다. '
        '공통 심벌은 학교 로고가 아니며, 학교별 이미지에는 합성 도형도 있습니다.', '',
        '<!-- python3 scripts/catalog.py --write-index -->', '',
        '| 학교명 | ID | 약칭 | 영문명 · 약칭 | 지역·분류 | 표시 |',
        '| --- | --- | --- | --- | --- | --- |',
    ]
    for r, kind, symbol in rows:
        slug = r['id']
        lines.append(f"| [{r['name']}](../badges/{slug}/flat.svg) | `{slug}` | {r['short_name']} "
                     f"| {r['en_name']} · {r['en_short']} | {kind} | {symbol} |")
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='전체 색인 일치 검사')
    mode.add_argument('--write-index', action='store_true', help='전체 색인 갱신')
    parser.add_argument('query', nargs='*', help='이름, 약칭, 지역, 분류 또는 ID')
    parser.add_argument('--style', choices=STYLES, default='flat')
    parser.add_argument('--color', choices=(DEFAULT, *COLOR_THEMES), default=DEFAULT)
    parser.add_argument('--format', choices=('list', 'url', 'markdown', 'html', 'json'), default='list')
    parser.add_argument('--list-colors', action='store_true', help='사용 가능한 색상 테마와 HEX 값')
    parser.add_argument('--list-styles', action='store_true', help='사용 가능한 스타일 목록')
    args = parser.parse_args()
    if args.list_colors:
        print(f"{DEFAULT}\t(기본)")
        for name, theme in COLOR_THEMES.items():
            print(f"{name}\t{theme['message_color']}")
        return
    if args.list_styles:
        for name in STYLES:
            print(name)
        return
    if args.check or args.write_index:
        if args.query:
            parser.error('전체 색인에는 검색어를 지정할 수 없습니다.')
        rows = list(entries())
        content = render_index(rows)
        if args.write_index:
            INDEX.write_text(content, encoding='utf-8')
        elif not INDEX.is_file() or INDEX.read_text(encoding='utf-8') != content:
            sys.exit('docs/index.md 불일치: python3 scripts/catalog.py --write-index')
        print(f'docs/index.md: {len(rows)}개')
        return

    terms = normalize('NFC', ' '.join(args.query)).casefold().split()
    suffix = '' if args.color == DEFAULT else '-' + args.color
    found = False
    for r, kind, symbol in entries():
        label = f"{r['name']} {r['en_short']}"
        details = f"{r['id']}\t{label}\t{r['short_name']}\t{r['en_name']}\t{kind}\t{symbol}"
        fields = normalize('NFC', details).casefold()
        if not all(term in fields for term in terms):
            continue
        found = True
        url = f"{RAW_ROOT}/main/badges/{r['id']}/{args.style}{suffix}.svg"
        if args.format == 'json':
            print(json.dumps({'id': r['id'], 'name': r['name'], 'label': label,
                              'short_name': r['short_name'], 'en_name': r['en_name'],
                              'kind': kind, 'symbol': symbol, 'url': url}, ensure_ascii=False))
        elif args.format == 'markdown':
            print(f'![{label}]({url})')
        elif args.format == 'html':
            print(f'<img src="{url}" alt="{escape(label)}">')
        elif args.format == 'url':
            print(url)
        else:
            print(details)
    if not found:
        sys.exit('검색 결과가 없습니다. 이름 또는 ID를 확인하세요.')


if __name__ == '__main__':
    main()
