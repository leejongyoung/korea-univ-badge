#!/usr/bin/env python3
"""universities.json에서 유형별 배지 카탈로그를 생성하거나 검사합니다."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = ROOT / "docs"

# Each source type belongs to exactly one catalog, regardless of school name.
CATALOGS = {
    "national-univ.md": ("국공립대", ("거점국립대", "국공립대", "공립대")),
    "tech-institutes.md": ("과학기술특성화대학·특수목적대학", ("과학기술특성화대학", "특별법국립")),
    "education-univ.md": ("교육대학", ("교육대학",)),
    "private-univ.md": ("사립대", ("사립대",)),
    "vocational-colleges.md": ("전문대학·기능대학", ("전문대학", "기능대학")),
}


def private_regions(records):
    groups = {"서울": [], "경기·인천": [], "그 외 지역": []}
    for record in records:
        region = record["region"]
        if region == "서울":
            groups["서울"].append(record)
        elif region in ("경기", "인천"):
            groups["경기·인천"].append(record)
        else:
            groups["그 외 지역"].append(record)
    return groups


def row(record, styles):
    name = record["name"]
    university_id = record["id"]
    abbr = record["en_short"]
    key = record.get("logo", "univ")
    common = key == "univ"
    symbol = "공통" if common else "개별"
    columns = [
        f"**{name}**" + (" †" if common else ""),
        f"`{abbr}`",
        record["region"],
        f"{symbol} [`{key}`](../assets/logos/{key}.svg)",
        f"`{record['brand_color']}`",
    ]
    for style in styles:
        alt = f"{name} {abbr} {style} 배지"
        columns.append(f"![{alt}](../badges/{university_id}/{style}.svg)")
    columns.append(f"[{name}]({record['homepage']})")
    return "| " + " | ".join(columns) + " |"


def render(title, groups):
    total = sum(map(len, groups.values()))
    common = sum(r.get("logo", "univ") == "univ" for group in groups.values() for r in group)
    lines = [
        f"# {title} 배지 카탈로그",
        "",
        "[사용 안내](../README.md) · [전체 배지 색인](index.md)",
        "",
        f"등록 항목 **{total}개** · 공통 심벌 {common}개 · 개별 심벌 {total - common}개",
        "",
        "[등록 데이터](../universities.json)의 유형에 따라 분류한 목록으로, 학위 과정이나 현재 운영 여부를 나타내지 않습니다.",
    ]
    if "공립대" in groups or "전문대학" in groups:
        lines.append("유형이 `공립대`인 도립대학은 [국공립대 목록](national-univ.md#공립대)에 있습니다.")
    lines.extend([
        "",
        "**공통(†)** 은 공통 대학 심벌(`univ`), **개별**은 그 외 심벌 파일을 사용합니다. "
        "개별 심벌도 여러 항목에서 공유하거나 직접 그린 합성 도형일 수 있습니다. "
        "이 분류는 대학의 공식 로고·색상이나 배지 승인을 뜻하지 않습니다.",
    ])
    for heading, group in groups.items():
        if not group:
            continue
        third = "for-the-badge" if heading in ("거점국립대", "과학기술특성화대학", "서울", "전문대학") else "outline"
        styles = ("flat", "flat-square", third)
        lines.extend([
            "",
            f"## {heading}",
            "",
            f"{len(group)}개 항목",
            "",
            f"| 대학명 | 영문 약칭 | 지역 | 심벌 | 배지 색상 | flat | flat-square | {third} | 홈페이지 |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ])
        lines.extend(row(record, styles) for record in group)
    return "\n".join(lines) + "\n"


def build_docs(records):
    by_type = {}
    for _, types in CATALOGS.values():
        for kind in types:
            if kind in by_type:
                raise ValueError(f"중복된 카탈로그 유형: {kind}")
            by_type[kind] = []
    for record in records:
        kind = record["type"]
        if kind not in by_type:
            raise ValueError(f"카탈로그에 없는 유형: {kind} ({record['id']})")
        by_type[kind].append(record)
    docs = {}
    for filename, (title, types) in CATALOGS.items():
        groups = {kind: by_type[kind] for kind in types}
        if types == ("사립대",):
            groups = private_regions(by_type["사립대"])
        docs[filename] = render(title, groups)
    return docs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="파일을 쓰지 않고 누락과 변경 사항을 검사합니다.")
    args = parser.parse_args()
    try:
        docs = build_docs(json.loads((ROOT / "universities.json").read_text(encoding="utf-8")))
    except (KeyError, ValueError) as error:
        parser.error(str(error))

    if not args.check:
        DOCS_DIR.mkdir(parents=True, exist_ok=True)
    stale = False
    for filename, body in docs.items():
        path = DOCS_DIR / filename
        content = body.encode("utf-8")
        if path.is_file() and path.read_bytes() == content:
            continue
        if args.check:
            print(f"카탈로그 갱신 필요: docs/{filename}", file=sys.stderr)
            stale = True
        else:
            path.write_bytes(content)
    return int(stale)


if __name__ == "__main__":
    raise SystemExit(main())
