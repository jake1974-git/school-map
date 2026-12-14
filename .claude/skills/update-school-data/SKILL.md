---
name: update-school-data
description: 학교알리미 새 공시 연도로 schools.json(수원·화성·오산·광주 초등학교 데이터)을 갱신한다. 이전 연도 값 보정, 결과 점검, 커밋·푸시까지 진행. "데이터 갱신", "올해 자료로 업데이트", "새 공시 반영" 같은 요청이나 /update-school-data에 사용.
argument-hint: "[공시 연도, 예: 2027]"
---

# 학교 데이터 갱신

대상 연도: `$ARGUMENTS` (비어 있으면 올해 연도를 쓰되, 사용자에게 한 번 확인한다.)

사용자와는 한국어로 대화한다. API 키 값은 출력하거나 파일에 쓰거나 커밋하지 않는다.

## 1. 준비

1. 저장소 루트에서 `develop` 브랜치로 작업한다(`git switch develop && git pull`). 커밋되지 않은 변경이 있으면 먼저 사용자에게 알린다.
2. 환경 변수 `SCHOOLINFO_API_KEY`가 있는지 값을 출력하지 않고 확인한다(`[ -n "$SCHOOLINFO_API_KEY" ]`).
   - 없으면 멈추고 안내한다. 내 컴퓨터라면 터미널에서 `export SCHOOLINFO_API_KEY=키`(Windows PowerShell은 `$env:SCHOOLINFO_API_KEY="키"`) 후 다시 실행, 클라우드 세션이라면 환경 설정의 환경 변수에 등록 후 새 세션. 키를 채팅에 붙여넣지 말라고 안내한다.

## 2. 데이터 받기

기존 파일을 바로 덮어쓰지 않고 새 파일로 받아 비교한다. 수 분 걸릴 수 있으니 시간 제한을 넉넉히 둔다.

```bash
python3 fetch_schools.py <연도> --out schools.new.json --compare schools.json
```

종료 코드별 처리:

- `0`: 저장됨. 3단계로.
- `2`: 그 연도 학생수 통계가 아직 공시 전. 아무것도 바꾸지 않고 사용자에게 알린다. 학교알리미 공시는 보통 봄(4~5월) 이후 순차적으로 올라온다.
- `1`: 점검에서 문제 발견, 저장 안 됨. 출력의 "확인 필요" 항목을 사용자에게 그대로 보여주고 판단을 묻는다. 사용자가 받아들이면 `--force`를 붙여 다시 실행한다.
- `API 키 오류`: 키가 틀렸거나 만료. 사용자에게 학교알리미에서 키 상태를 확인하라고 안내한다.

## 3. 결과 점검

스크립트 출력에서 다음을 사용자에게 요약한다.

- 시별 학교 수와 학생수, 합계(학생·학급·교원)와 이전 파일 대비 변화
- 이전 연도 값으로 채운 학교, 통계 없는 학교(분교장·신설)
- 추가·제외된 학교, 학생수 30% 이상 변동 학교

추가로 확인할 것:

- 시군구 코드가 바뀌지 않았는지. 어떤 시의 학교 수가 크게 줄었으면 행정구역 개편(일반구 신설 등) 가능성이 있다. 학교기본정보(apiType 0)의 `ADRCD_NM`으로 새 코드를 찾아 `fetch_schools.py`의 `SGG`에 추가한다.
- 수원·화성 학교에 구 정보가 비면 스크립트가 "구 정보 없음"으로 알린다. 주소로 판단 가능한 키워드를 `GU_KEYWORDS`에 추가한다.

## 4. 반영

1. 사용자가 결과를 확인하면 `schools.new.json`을 `schools.json`으로 바꾼다.
2. `CLAUDE.md`의 "공시 기준 현황" 문단(연도, 학교 수, 학생수, 보정 학교 수)을 새 값으로 고친다.
3. 페이지가 뜨는지 확인한다: `python3 -m http.server 8765`로 띄우고 브라우저(또는 사용 가능한 브라우저 도구)에서 `http://localhost:8765`를 열어 상단 문구의 연도·학교 수와 지도 표시를 확인한다. 확인 후 서버를 끈다.
4. `develop`에 커밋하고 푸시한다. 메시지 예: `Update school data to 2027 공시`.
5. 사이트에 반영하려면 `main`에 합쳐야 한다. 사용자에게 합칠지 묻고, 동의하면 `git switch main && git pull && git merge --ff-only develop && git push` 후 `develop`으로 돌아온다.
   - 합친 뒤 1~2분 뒤 GitHub Pages(https://jake1974-git.github.io/school-map/)에 반영된다고 알린다.
   - claude.ai에 발행된 아티팩트 페이지는 자동으로 바뀌지 않는다. 필요하면 별도로 다시 발행해야 한다고 알린다.

## 참고

- API 필드 의미, 교원수 두 기준(`teachersTotal` vs `perTeacher`)은 `CLAUDE.md`의 데이터 절을 따른다.
- `index.html`은 `schools.json`의 `year`와 각 학교의 `statYear`·`note`를 읽어 화면 문구를 만든다. 데이터 형식을 바꾸지 않는 한 페이지 수정은 필요 없다.
