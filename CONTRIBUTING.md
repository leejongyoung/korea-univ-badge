# 대학 배지 기여 가이드

[사용법](README.md) · [전체 색인](docs/index.md) · [변경 이력과 버전](CHANGELOG.md)

## 누락·오류 신고

[이슈](https://github.com/leejongyoung/korea-univ-badge/issues)에 학교명·캠퍼스, ID 또는 기존 URL, 현재 표시와 기대 표시, 학교 공식 페이지와 확인일을 적어 주세요. 개교·교명 변경·통합은 적용 시점과 기존 명칭도 필요합니다. 허락을 받지 않은 원본이나 개인정보는 첨부하지 마세요.

## 심벌과 이용 조건

- `logo: univ`는 학사모와 책을 그린 **공통 심벌**입니다. 학교 로고를 확인하지 못했다면 다른 학교의 로고를 빌리지 말고 이 값을 사용하세요.
- 학교별 이미지는 수집 원고와 합성 도형이 섞여 있습니다. [수집 스크립트](scripts/fetch_official_logos.py)의 Wikimedia 주소는 수집 후보이지 현재 파일의 출처나 허락 증명이 아닙니다. 이 스크립트는 네트워크에 접속하고 기존 파일을 덮어쓰므로 일반 빌드에서는 실행하지 않습니다.
- [합성 스크립트](scripts/create_logos.py)는 직접 그린 도형을 만듭니다. 기존 파일은 기본적으로 건너뛰며 `--force`는 덮어씁니다. 합성 이미지를 공식 교표라고 표시하지 마세요.
- 학교별 SVG 추가·교체 시 학교의 상징 안내, 원본 URL, 확인일, 권리자, 변경·재배포 조건, 변환 내역을 PR과 SVG의 `desc`에 남겨 주세요. 필요한 허락이 없으면 원고를 첨부하지 마세요. [코드 라이선스](LICENSE)가 교명·교표의 사용권을 부여하지 않습니다.
- 출처 기록은 [감사 스크립트](scripts/audit_logo_sources.py)로 검증합니다. `python3 scripts/audit_logo_sources.py`를 실행하면 [수집 스크립트](scripts/fetch_official_logos.py)의 URL을 따라가 원본 해시를 대조하고 [출처 기록](docs/logo-sources.json)을 갱신합니다. 원본이 404를 반환하면 Commons 제목 검색으로 새 경로를 찾아 교체합니다. 새 경로를 확보했다면 스크립트 안 `SEARCH_TERMS`에 매핑을 추가해 다음 감사부터 자동 교체되게 하세요.

## 수정 순서

1. [대학 원본](scripts/create_universities.py)의 `universities`를 수정합니다. `universities.json`은 생성물입니다. `id`, `name`, `short_name`은 서로 다른 공개 경로이므로 기존 값을 재사용하거나 조용히 바꾸지 마세요. `en_name`, `en_short`, `region`, `type`, `homepage`는 공식 안내와 대조합니다. `brand_color`는 `#RRGGBB` 형식입니다. 새 분류라면 [유형별 문서 생성기](scripts/create_docs.py)에도 배정합니다.
2. `assets/logos/`에 심벌을 넣을 때는 `viewBox`를 유지하고 스크립트·외부 리소스를 넣지 마세요. `logo`에는 확장자 없는 파일명을 적습니다.
3. 저장소 루트에서 Python 3.12 표준 라이브러리로 다음을 실행합니다. 일괄 생성은 원본에 없는 SVG를 정리하므로 개인용 배지는 `badges/` 밖에 두세요.

```sh
python3 scripts/create_universities.py
python3 scripts/generate.py
python3 scripts/create_docs.py
python3 scripts/catalog.py --write-index
```

## 웹 검색과 GitHub Pages

`web/`의 HTML·CSS·JavaScript와 일러스트를 수정합니다. 배지 데이터는 CLI와 같은 원본에서 읽으며 검색용 목록을 별도로 관리하지 않습니다. SVG를 생성한 뒤 다음 명령으로 확인합니다.

```sh
node --check web/app.js
python3 scripts/build_pages.py
python3 -m http.server 8001 --bind 127.0.0.1 --directory _site
```

[로컬 페이지](http://127.0.0.1:8001/)에서 검색·분류·지역, 빈 결과 초기화, 학교 기본색·스타일 변경과 모바일 설정 창을 확인합니다. `main`은 로컬 빌드 파일을, 정식판은 GitHub 태그의 SVG를 표시하고 저장합니다. 각 버전에서 미리보기와 저장 파일을 비교하고 Markdown·HTML·URL 복사 및 새로고침 후 버전 복원을 확인하세요. 정식판 파일을 불러오지 못하면 이전 파일을 저장할 수 없어야 합니다. 자동 복사가 차단되면 선택된 코드를 직접 복사하세요.

저장소 관리자는 첫 게시 전에 **Settings → Pages → Build and deployment → Source → GitHub Actions**를 선택합니다. PR에서는 검증과 빌드만 합니다. `main`에 푸시하거나 **Actions → Verify badges → Run workflow**에서 `main`을 선택하면 검증 성공 후 `_site/`만 게시합니다. `_site/`는 커밋하지 않습니다.

### 정식판 목록 갱신

**배지 변동**은 선택한 두 버전의 ID별 차이만 집계합니다. 같은 ID의 검색·표시 정보나 `badges/<ID>/` 안의 SVG가 하나라도 다르면 변경 1건입니다. 한글 별칭이나 중간에 바뀌었다가 복원된 항목은 따로 세지 않습니다. ID 교체는 기존 ID 삭제와 새 ID 추가로 표시합니다.

웹의 **변경 사항**은 `main`의 `## 미출시`와 각 태그의 `CHANGELOG.md`에서 해당 버전 제목 아래의 `- ` 목록을 표시합니다. 정식판은 `## v1.3.0`처럼 제목을 쓰고 다음 문단 첫머리에 `YYYY-MM-DD` 날짜를 적으세요. 링크는 설명만 표시하므로 주요 변경 내용을 목록에 직접 적습니다.

GitHub Release를 정식으로 게시하거나 수정·공개 취소·삭제하면 `main`에서 **Verify badges**를 다시 실행합니다. 공개된 `vMAJOR.MINOR.PATCH`만 높은 버전순으로 표시하며 초안, 사전 출시판, Release 없는 태그는 제외합니다. 목록 조회에 실패하면 기존 사이트를 유지합니다. 방문자 브라우저는 GitHub API를 호출하지 않습니다.

검색에는 각 태그의 `universities.json`을 사용합니다. 로컬·PR 미리보기는 `CHANGELOG.md`에 기록된 로컬 태그만 표시합니다. 태그가 없는 소스 압축 파일에서는 `main`만 표시합니다. 실제 게시 목록으로 빌드하려면 먼저 `git fetch --tags`로 태그를 받고 다음을 실행하세요. 공개 버전의 데이터가 누락되면 배포를 중단합니다.

```sh
releases=$(mktemp)
gh api --paginate --slurp 'repos/leejongyoung/korea-univ-badge/releases?per_page=100' > "$releases" &&
  PAGES_RELEASES="$releases" python3 scripts/build_pages.py
rm "$releases"
```

저장소의 `GITHUB_TOKEN`으로 만든 Release는 후속 이벤트가 발생하지 않을 수 있습니다. 이때는 **Verify badges → Run workflow → main**을 실행하세요.

## 테스트 작성

테스트는 `tests/`에 둡니다. 표준 라이브러리 `unittest`만 사용합니다. 파일 이름은 `test_*.py`, 클래스는 `unittest.TestCase`를 상속합니다. 외부 의존성이나 네트워크를 필요로 하지 않습니다.

빌드 스크립트를 테스트하려면 `sys.path`에 `scripts/`를 추가합니다.

```python
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, 'path', [str(ROOT / 'scripts'), *sys.path]):
    import build_pages
```

데이터 변경을 목업하려면 `patch.object()`로 모듈 변수를 교체합니다. 임시 파일이 필요하면 `tempfile.TemporaryDirectory()`와 `addCleanup()`을 씁니다.

```python
with patch.object(build_pages, 'records', lambda tag=None: records[tag or 'main']):
    items, indexes = build_pages.search_catalog(versions)
```

CLI 동작을 검사하려면 `subprocess.run()`으로 스크립트를 실행하고 반환 코드와 출력을 확인합니다.

실행은 `python3 -m unittest discover -s tests -v` 또는 특정 파일 `python3 -m unittest tests.test_build_pages`로 합니다.

## 제출 전 검사

```sh
python3 scripts/create_universities.py --check
python3 scripts/create_docs.py --check
python3 scripts/catalog.py --check
python3 -m unittest discover -s tests -v
python3 scripts/generate.py --check
```

ID·학교명·약칭으로 같은 배지가 열리는지 확인하세요. 기본형·테두리형과 작은 화면에서 글자 잘림, 왜곡, 글자와 배경의 명암비(일반 텍스트 4.5:1 이상)를 살펴보세요. SVG의 `role="img"`, `aria-label`, `title`과 삽입 문서의 대체 텍스트를 유지합니다. PR에 원본과 생성물, 변경 근거, 기존 URL 호환 여부, 검사 결과를 포함하고 사용자에게 보이는 변화는 [미출시 항목](CHANGELOG.md#미출시)에 적어 주세요.
