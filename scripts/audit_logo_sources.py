#!/usr/bin/env python3
"""수집한 대학 로고의 Wikimedia 원본 URL을 대조해 출처 기록을 갱신합니다.

`fetch_official_logos.py`의 URL 목록을 따라가 각 로고의 원본 가용성과
해시를 확인하고 `docs/logo-sources.json`을 갱신합니다. 원본이 404를
반환하면 새 경로를 탐색해 같은 파일을 확인하고 목록을 교체합니다.
"""

import argparse
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOGOS_DIR = ROOT / "assets" / "logos"
SOURCES = ROOT / "docs" / "logo-sources.json"
FETCH_SCRIPT = ROOT / "scripts" / "fetch_official_logos.py"

# 원본 URL이 404가 된 학교의 Commons 검색어. 제목 검색이 실패하면
# 이 목록으로 새 경로를 탐색한다.
SEARCH_TERMS = {
    "yu": "Yeungnam University Logo",
    "gist": "GWANGJU INSTITUTE OF SCIENCE AND TECHNOLOGY",
    "kentech": "KOREA INSTITUTE OF ENERGY TECHNOLOGY",
    "kangwon": "kangwon national university",
    "kyonggi": "Kyonggi University",
    "inu": "INCHEON NATIONAL UNIVERSITY",
    "unist": "유니스트 로고",
    "gwnu": "Gangneung-Wonju",
    "hongik": "Hongik emblem",
    "knpu": "Korean National Police University",
    "uos": "University of Seoul",
    "jnu": "Chonnam National",
    "khu": "Kyung Hee",
    "konkuk": "Konkuk",
    "pnu": "Pusan National University",
    "kit": "Kumoh National Institute of Technology",
    "knue": "Korea National University of Education Logo",
    "tukorea": "Tokai University Logo",
    "wku": "Wonkwang University",
    "yonsei": "Yonsei",
}

HEADERS = {
    "User-Agent": (
        "KoreaUnivBadgeBot/1.0 (https://github.com/leejongyoung/korea-univ-badge; "
        "leejongyoung@icloud.com)"
    ),
    "Accept": "image/svg+xml,image/*,*/*;q=0.8",
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch_urls() -> dict:
    text = FETCH_SCRIPT.read_text()
    return dict(re.findall(r'"(\w+)":\s*"(https://upload\.wikimedia\.org/[^"]+)"', text))


def fetch(remote_url: str, timeout: int = 20):
    req = urllib.request.Request(remote_url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def search_commons(keyword: str, limit: int = 5):
    query = urllib.parse.urlencode({
        "action": "query",
        "list": "search",
        "srsearch": f'intitle:"{keyword}"',
        "srnamespace": "6",
        "srlimit": limit,
        "format": "json",
    })
    url = f"https://commons.wikimedia.org/w/api.php?{query}"
    data = json.loads(fetch(url).decode("utf-8"))
    return [page["title"] for page in data.get("query", {}).get("search", [])]


def file_url(title: str):
    query = urllib.parse.urlencode({
        "action": "query",
        "titles": title,
        "prop": "imageinfo",
        "iiprop": "url",
        "format": "json",
    })
    url = f"https://commons.wikimedia.org/w/api.php?{query}"
    data = json.loads(fetch(url).decode("utf-8"))
    pages = data.get("query", {}).get("pages", {})
    for page in pages.values():
        info = page.get("imageinfo", [{}])[0]
        if info.get("url"):
            # 추적 매개변수를 벗긴 원본 경로만 남긴다.
            clean = urllib.parse.urlsplit(info["url"])
            return urllib.parse.urlunsplit(clean._replace(query="", fragment=""))
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--delay", type=float, default=3.0,
                        help="원본 요청 간 대기(초)")
    args = parser.parse_args()

    urls = fetch_urls()
    sources = json.loads(SOURCES.read_text())
    entries = {item["id"]: item for item in sources["items"]}

    replaced = 0
    for univ_id, old_url in urls.items():
        path = LOGOS_DIR / f"{univ_id}.svg"
        if not path.exists():
            continue
        local_hash = sha256(path.read_bytes())
        entry = entries.setdefault(univ_id, {
            "id": univ_id,
            "license_as_listed": "Not established",
            "permission_status": "not_verified",
            "reuse_permission_confirmed": False,
        })
        try:
            content = fetch(old_url)
            if sha256(content) != local_hash:
                # 원본이 바뀌었으면 새 버전으로 교체하지 않고 표시만
                entry["note"] = "원본이 로고와 다름(검사일 기준)."
                entry["source_url"] = old_url
                continue
            if entry.get("note") == "원본이 로고와 다름(검사일 기준).":
                del entry["note"]
            entry["source_url"] = old_url
            continue
        except urllib.error.HTTPError as error:
            failure = "원본 404" if error.code == 404 else f"요청 실패 HTTP {error.code}"
            if failure not in entry.get("note", ""):
                note = entry.get("note", "")
                entry["note"] = f"{note} {failure}".strip() if note else failure
        except Exception:
            if "요청 실패" not in entry.get("note", ""):
                note = entry.get("note", "")
                entry["note"] = f"{note} 요청 실패".strip() if note else "요청 실패"

        # 새 경로 탐색 — 내장 검색어를 우선 사용
        keywords = ([SEARCH_TERMS[univ_id]] if univ_id in SEARCH_TERMS else []) + \
                   [univ_id.title(), univ_id.title().replace("Nu", " National University")]
        for keyword in keywords:
            try:
                titles = search_commons(keyword)
            except Exception:
                titles = []
            for title in titles:
                try:
                    time.sleep(args.delay)
                    new_url = file_url(title)
                    if not new_url:
                        continue
                    content = fetch(new_url)
                    if sha256(content) == local_hash:
                        entry["source_url"] = new_url
                        entry["source_title"] = title
                        note = entry.get("note", "")
                        if "원본 404" in note:
                            entry["note"] = note.replace("원본 404", "").strip()
                        if not entry["note"]:
                            del entry["note"]
                        replaced += 1
                        break
                except Exception:
                    continue
            if entry.get("source_url", "").startswith("https://upload.wikimedia.org"):
                break
        time.sleep(args.delay)

    for item in sources["items"]:
        item["checked_on"] = time.strftime("%Y-%m-%d")

    SOURCES.write_text(json.dumps(sources, ensure_ascii=False, indent=2) + "\n")
    print(f"출처 기록 갱신: {len(sources['items'])}건, 경로 교체 {replaced}건")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
