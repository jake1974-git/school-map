# CLAUDE.md

이 저장소에서 일하는 Claude를 위한 안내입니다. 사용자와는 한국어로 대화합니다.

## 프로젝트 개요

수원시·화성시·오산시·경기도 광주시의 초등학교를 지도에 표시하고, 학교별 학생수·학급수·교원수를 보여주는 정적 웹페이지입니다. 빌드 도구나 서버 코드가 없습니다.

- 배포: GitHub Pages (`main` 브랜치 루트) → https://jake1974-git.github.io/school-map/
- 같은 페이지가 claude.ai 아티팩트로도 발행되어 있습니다. 그곳에서는 외부 이미지가 막혀 OSM 타일이 뜨지 않고 벡터 지도로 표시됩니다.

## 브랜치 규칙

- 작업은 `develop` 브랜치에서 하고 `origin/develop`에 푸시합니다.
- `main`은 GitHub Pages 배포용입니다. `develop`을 `main`에 합치는 것은 사용자에게 확인을 받은 뒤에만 합니다(`git switch main && git merge --ff-only develop && git push`). 합친 뒤 1~2분 지나면 사이트에 반영됩니다.
- 작업을 시작할 때 `git switch develop && git pull`로 최신 상태인지 확인합니다.

## 파일

| 파일 | 역할 |
|---|---|
| `index.html` | 페이지 전체(HTML/CSS/JS). Leaflet 1.9.4를 cdnjs에서 로드 |
| `schools.json` | `{year, schools:[...]}` 학교 데이터 |
| `geo.json` | 경계 GeoJSON. `properties.k`: `t`=대상 시군구, `n`=주변 경기도 시군구, `d`=대상 지역 읍면동 |
| `fetch_schools.py` | 학교알리미 API로 `schools.json` 생성 |

## 로컬 실행

`fetch()`로 JSON을 읽으므로 파일을 직접 열면 안 되고 정적 서버가 필요합니다. 저장소 폴더에서 `python3 -m http.server 8765` 실행 또는 VS Code Live Server를 씁니다.

## 데이터 (학교알리미 Open API)

- 엔드포인트: `https://www.schoolinfo.go.kr/openApi.do?apiKey=...&apiType=...&pbanYr=연도&schulKndCode=02&sidoCode=41&sggCode=...`
- API 키는 환경 변수 `SCHOOLINFO_API_KEY`로만 받습니다. **키를 파일에 쓰거나 커밋하지 마세요.**
- 사용하는 apiType
  - `0` 학교기본정보: 이름, 주소, 위도(`LTTUD`)·경도(`LGTUD`), 설립구분 등
  - `09` 학년별·학급별 학생수: `COL_S_SUM` 학생수(특수학급 포함), `COL_C_SUM` 학급수, `COL_SUM` 학급당 학생수, `TEACH_CNT` 수업 담당 교원수, `TEACH_CAL` 교원 1인당 학생수
  - `64` 직위별 교원 현황: `COL_S` 전체 교원수(교장·교감·보건·영양·기간제 포함)
- 시군구 코드
  - 수원 `41111` `41113` `41115` `41117`
  - 화성 `41590`(시 전체) + 2026년 신설 일반구 `41591` 만세 `41593` 효행 `41595` 병점 `41597` 동탄
  - 오산 `41370`, 광주 `41610`
- 화성은 시 코드와 구 코드에 같은 학교가 겹쳐 나오므로 `SCHUL_CODE`로 중복을 제거합니다.

### schools.json 레코드 필드

`code name city gu fond addr tel url lat lng students classes perClass teachersTotal teachersBase perTeacher`, 그리고 선택 필드 `statYear`(이전 연도 값으로 채운 경우), `note`(통계 없음 사유).

- 화면의 "교원수" = `teachersTotal`(apiType 64), "교원 1인당 학생수" = 공시값 `perTeacher`(수업 담당 교원 기준). 두 기준이 달라 `students/teachersTotal`과 일치하지 않는 것이 정상입니다. 페이지 하단 주석에 설명되어 있습니다.

### 연간 갱신 절차

스킬 `/update-school-data <연도>`(`.claude/skills/update-school-data/SKILL.md`)를 따릅니다. 핵심은 다음 한 줄입니다.

```bash
python3 fetch_schools.py <연도> --out schools.new.json --compare schools.json
```

스크립트가 보정(이전 연도 값 채우기 + `statYear`, 분교장·신설 `note`, 수원·화성 빈 `gu` 채우기)과 점검까지 합니다. 종료 코드: `0` 저장, `1` 점검 문제로 저장 안 함(`--force`로 강제), `2` 그 연도 통계 공시 전. 학교기본정보는 공시 전 연도에도 응답이 오므로, 학생수 통계 유무로 공시 여부를 판단합니다.

2026년 공시 기준 현황: 277개교(수원 103, 화성 112, 오산 27, 광주 35), 학생 151,284명. 화성 6개교는 2025년 값, 3개교(분교장 2, 다올초)는 위치만 있음.

## 지도 구조 (index.html)

지도는 두 엔진 중 하나로 그립니다. 공통 함수(`match`, `colorOf`, `radius`, `popup`, `legend`, 표)는 엔진과 무관하고, 엔진은 `zk()`, `drawMarkers()`, `focus(s)`, `retheme()`만 제공합니다.

1. **카카오맵** (`kakaoEngine`): `KAKAO_KEY`(JavaScript 키, 공개용)로 SDK를 `autoload=false`로 동적 로드. 카카오 개발자 콘솔의 JavaScript SDK 도메인에 등록된 곳(`https://jake1974-git.github.io`, `http://localhost:8765`)에서만 동작. 학교는 `CustomOverlay`의 `.kdot` div, 경계는 `Polygon`, 팝업은 `CustomOverlay`(`.kpop`). 줌 계수는 `getLevel()` 기준. 카카오 타일은 다크 모드가 없어 바탕은 항상 밝음
2. **Leaflet** (`leafletEngine`): 카카오 SDK가 실패하거나 8초 안에 안 뜨면 사용(claude.ai 아티팩트는 CSP로 카카오가 막혀 항상 이쪽). OSM 타일을 시도하고, 타일이 하나라도 뜨면 경계를 선만 그리는 오버레이 스타일로 다시 그림. 타일이 연속 실패하면 채운 벡터 지도 유지. 다크 모드는 `#map.dk`에서 타일에 invert 필터
- 다른 도메인에서 쓰려면 카카오 콘솔에 그 도메인을 추가해야 합니다. 등록 안 된 도메인에서는 카카오 SDK가 실패해 Leaflet으로 넘어가거나 빈 지도가 될 수 있습니다.
- OSM 출처 표기(attribution)는 이용 조건상 필수이므로 지우지 마세요.
- 캔버스·SVG는 CSS 변수(`light-dark()`)를 해석하지 못하므로 지도 색은 JS의 `PAL`, `CC`, `RAMP`에 직접 정의
- 색 구간 `breaks`(학급당 16/20/22/24, 교원 1인당 12/15/17/19)는 2026년 분포의 대략 5분위로 정한 값입니다. 지도 색과 표의 색 칩이 함께 씁니다. 데이터를 갱신하면 분포를 보고 다시 맞추세요.
- 표: `cityTable()`은 시·구별 합계(규모/교육 여건 2단 머리글, 구별 소계, 학생 비중 막대), `allTable()`은 학교별 현황(시별로 묶기/전체 순위 전환, 정렬, 색 칩). 시 머리줄의 고정 위치는 `--th`(머리글 높이)로 계산합니다.
- 상태(켜진 시, 색 구분, 정렬, 표 보기 방식)는 `localStorage['schoolmap']`에 저장
- 외부에서 온 값은 `esc()`로 이스케이프한 뒤 HTML에 넣습니다.

## 디자인 원칙

- 측량 지도 느낌: 육지 `#fbfbf2`, 바다·헤더 `#bfe3ee`, 잉크 `#13242e`, 경계 갈색 `#a8551b`, 선택 마젠타
- 시 색: 수원 파랑, 화성 마젠타, 오산 주황, 광주 청록 (라이트·다크 각각 정의)
- 글꼴: Overpass(Google Fonts)
- 400px 폭에서도 가로 스크롤이 생기지 않아야 하고, 900px 이하에서는 지도와 사이드 패널이 세로로 쌓입니다.

## 출처·라이선스

- 학교 데이터: 학교알리미 공시정보
- 바탕 지도: 카카오맵(등록 도메인), 그 외 © OpenStreetMap 기여자
- 경계: vuski/admdongkor 기반 `korea-drilldown-svg-map` (MIT). 경계 원본 TopoJSON은 이 npm 패키지의 `data/boundaries/`에 있으며, 대상 시군구 코드로 필터해 `geo.json`을 만들었습니다(좌표 소수점 4자리).
