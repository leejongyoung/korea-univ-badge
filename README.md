# Korea Univ Badge · 대한민국 대학 배지

[전체 목록에서 찾기](docs/index.md) · [기여 가이드](CONTRIBUTING.md) · [변경 이력과 버전](CHANGELOG.md) · [자동 검사](https://github.com/leejongyoung/korea-univ-badge/actions/workflows/verify.yml)

동아리, 연구실, 수업 프로젝트의 소속을 표시하는 정적 SVG입니다. 서버나 JavaScript 없이 쓸 수 있습니다. **학교의 인증이나 후원을 나타내지 않습니다.** 공통 심벌은 학교 로고가 아니며 학교별 이미지에도 직접 그린 도형이 포함됩니다.

## 바로 붙여 넣기

![서울대학교 SNU](badges/snu/flat.svg) ![한국과학기술원 KAIST](badges/kaist/flat-navy.svg)

```md
[![서울대학교 SNU](https://raw.githubusercontent.com/leejongyoung/korea-univ-badge/main/badges/snu/flat.svg)](https://www.snu.ac.kr)
![한국과학기술원 KAIST](https://raw.githubusercontent.com/leejongyoung/korea-univ-badge/main/badges/kaist/flat-navy.svg)
```

```html
<img src="https://raw.githubusercontent.com/leejongyoung/korea-univ-badge/main/badges/인하공전/outline.svg" alt="인하공업전문대학 ITC">
```

`main`은 최신판을 따라갑니다. 같은 모양을 유지하려면 `main`을 해당 파일이 있는 커밋의 전체 SHA로 바꾸세요. 배지를 복사해서 쓸 때도 학교의 이용 조건을 확인하세요. 이미지 대신 읽을 수 있도록 대체 텍스트에는 학교명과 약칭을 적고, 링크라면 목적지도 분명히 하세요.

## 학교 찾기

[웹에서 배지 찾기](https://leejongyoung.github.io/korea-univ-badge/) · [로컬 실행과 Pages 게시 방법](CONTRIBUTING.md#웹-검색과-github-pages)

분류와 지역으로 범위를 좁힌 다음 결과를 누르세요. **배지 버전**에서 `main`(최신, 기본값) 또는 공개된 정식판을 선택하면 검색 결과 이미지, 미리보기, SVG 저장과 Markdown·HTML·URL 복사에 같은 버전이 적용됩니다. [첫 정식판으로 고정하기](https://leejongyoung.github.io/korea-univ-badge/?version=v1.0.0)

검색 결과 위에서 버전을 바꾸면 해당 시점의 학교명·약칭·분류·지역으로 다시 검색합니다. 검색어와 정렬은 유지하고, 해당 버전에 없는 필터는 해제합니다. 결과가 없어도 버전을 다시 바꿀 수 있습니다.

버전 선택기 아래의 **변경 사항**을 펼치면 `main`의 미출시 항목이나 선택한 정식판의 날짜와 주요 변경 내용을 볼 수 있습니다. 펼친 채 버전을 바꿔 비교하거나 GitHub 릴리스와 전체 변경 이력을 열어 보세요.

**배지 변동**에서 **기준 버전**과 **대상 버전**을 고르면 검색 결과는 그대로 두고 두 버전을 비교합니다. 가운데 버튼으로 방향을 바꾸거나 주소를 복사해 비교 결과를 공유할 수 있습니다. 추가·변경·삭제 건수를 누르면 학교명과 ID가 표시됩니다. 추가된 배지는 대상 버전에서, 삭제된 배지는 기준 버전에서 열립니다.

**변경**을 누르면 기준 배지는 왼쪽, 대상 배지는 오른쪽에 표시됩니다. 바뀐 SVG가 여러 개면 파일을 골라 같은 스타일과 색상으로 비교하세요. 두 버전에 변동이 없을 때는 **선택한 배지 비교**에서 검색한 배지의 기본형을 비교할 수 있습니다.

**전체 화면**을 누르면 해당 배지의 비교 화면만 크게 열립니다. 브라우저가 전체 화면을 지원하지 않거나 허용하지 않으면 탭 안을 가득 채웁니다. **닫기** 또는 `Esc`로 돌아오면 선택한 SVG 파일, 확대 위치와 배율, 슬라이더 상태가 유지됩니다.

**확대**에서 2배·3배·4배를 선택한 뒤 **확대 위치**를 좌우로 움직이면 두 원본과 빗금 표시에서 같은 구간을 볼 수 있습니다. 키보드로는 방향키로 이동하거나 `Home`과 `End`로 양 끝을 확인하세요. 나란히 보기와 슬라이더를 전환하거나 같은 배지의 파일·비교 방향을 바꿔도 배율과 위치가 유지됩니다. **1배**를 누르면 전체가 다시 보입니다.

**슬라이더 비교**를 누르면 두 배지를 겹쳐 봅니다. 경계선을 오른쪽으로 끌면 기준 버전이, 왼쪽으로 끌면 대상 버전이 더 많이 보입니다. 키보드로는 슬라이더에 초점을 맞추고 좌우 방향키로 조절하거나 `Home`과 `End`로 한쪽 전체를 볼 수 있습니다. **나란히 보기**로 돌아가 이미지를 누르면 해당 원본이 새 탭에서 열립니다.

**깜빡임 비교**를 누르면 같은 자리에 기준과 대상 배지가 번갈아 나타납니다. 현재 보이는 버전은 배경색과 밑줄로 표시합니다. 간격은 0.5초·1초·2초 중에서 고를 수 있습니다. **직접 전환**은 자동 재생을 멈추고 한 번만 바꿉니다. 동작 줄이기 설정이 켜져 있으면 정지 상태로 열립니다. 탭을 떠나거나 전체 화면을 닫으면 자동 재생이 멈춥니다.

두 원본 아래에서 **분홍색 빗금**은 색상·모양·투명도가 달라진 부분, 회색은 같은 부분입니다. 이름과 약칭 등은 달라진 글자를 강조합니다. SVG 파일 내용만 바뀌고 화면에 차이가 없으면 별도로 안내합니다. 강조 표시는 원본이나 다운로드에 포함되지 않습니다.

**기본 비교**를 누르거나 검색할 버전을 바꾸면 해당 버전과 직전 정식판을 비교합니다. `main`의 기준은 최신 정식판입니다. 첫 정식판은 모든 배지를 추가로 집계합니다.

새 정식판은 배포 후 `main` 아래에 높은 버전순으로 나타납니다. 이미지를 불러오지 못하면 다른 버전으로 대체하지 않고 SVG 저장을 중지합니다. 다시 시도하거나 버전을 바꾸세요.

`/`로 검색창에 이동하고, 휴대폰에서는 결과를 눌러 설정을 엽니다. 주소를 공유하면 검색 조건, 배지, 스타일, 색상, 배지 버전과 복사 형식이 복원됩니다.

[가나다순 색인](docs/index.md)에서 `Ctrl+F` / `⌘F`로 이름, 영문명, 약칭, 지역 또는 ID를 찾으세요. 이름 링크는 SVG를 엽니다. URL에는 **ID·등록된 이름·한글 약칭** 중 하나를 사용합니다. 예: `snu`, `서울대학교`, `서울대`. 영문 약칭이 같은 학교가 있으므로 지역과 이름을 확인하세요.

| 미리보기 | 분류 기준 |
| --- | --- |
| [국공립대](docs/national-univ.md) | 거점국립대·국공립대·공립대 |
| [과학기술·특수대](docs/tech-institutes.md) | 과학기술특성화대학·특별법국립 |
| [교육대](docs/education-univ.md) | 교육대학 |
| [사립대](docs/private-univ.md) | 사립대 |
| [전문·기능대](docs/vocational-colleges.md) | 전문대학·기능대학 |

클론한 저장소에서 Python 3.12 표준 라이브러리만으로 검색하고 복사할 코드를 만들 수 있습니다.

```sh
python3 scripts/catalog.py 카이스트
python3 scripts/catalog.py '인천 인하공전' --format markdown --color navy
python3 scripts/catalog.py SNU --style outline --format html
python3 scripts/catalog.py --list-colors
python3 scripts/catalog.py --list-styles
```

검색어를 생략하면 전체 목록을 출력합니다. 공백으로 나눈 단어를 모두 포함하는 항목을 찾으며 영문 대소문자를 구분하지 않습니다. 여러 건이면 각 결과가 한 줄씩 나옵니다. `--format url`로 주소만 출력할 수도 있습니다. `--format json`은 각 결과를 한 줄짜리 JSON 객체로 출력합니다.

## 스타일과 색상

| 파일 이름 | 미리보기 |
| --- | --- |
| `flat.svg` | ![서울대학교 기본형](badges/snu/flat.svg) |
| `flat-square.svg` | ![서울대학교 직각형](badges/snu/flat-square.svg) |
| `plastic.svg` | ![서울대학교 광택형](badges/snu/plastic.svg) |
| `for-the-badge.svg` | ![서울대학교 큰 글자형](badges/snu/for-the-badge.svg) |
| `outline.svg` | ![서울대학교 테두리형](badges/snu/outline.svg) |

접미사가 없으면 데이터에 등록된 학교별 기본색입니다. 공통 색상은 `.svg` 앞에 `-blue`, `-navy`, `-black`, `-green`, `-red`, `-gray` 중 하나를 붙입니다. `outline`은 테두리와 약칭에 색을 적용합니다. 직접 색을 지정하려면:

```sh
python3 scripts/generate.py --univ kaist --style flat --color '#8250df' --label-color '#ffffff' --text-color '#1f2328' --out custom-kaist.svg
```

## 데이터와 이용 조건

[universities.json](universities.json)은 캠퍼스와 기존 경로를 포함한 배지 목록입니다. 전국 학교의 최신 인가 현황이나 공식 색상표가 아닙니다. 학교 정보는 [대학알리미](https://www.academyinfo.go.kr/)와 각 학교 안내를 확인하세요.

[MIT 라이선스](LICENSE)는 코드에 적용됩니다. 교명·교표·상표 사용권이나 로고 재배포 허락을 부여하지 않습니다. [심벌 출처와 검토 기준](CONTRIBUTING.md#심벌과-이용-조건)과 [로고 출처 기록](docs/logo-attribution.md)을 확인하고 필요한 경우 학교에 먼저 허락을 받으세요.
