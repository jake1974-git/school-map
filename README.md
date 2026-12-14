# 경기 남부 초등학교 지도

수원시·화성시·오산시·경기도 광주시의 초등학교를 지도에 표시하고, 학교별 학생수·학급수·교원수를 보여주는 정적 웹페이지입니다.

## 구성

| 파일 | 설명 |
|---|---|
| `index.html` | 웹페이지 (HTML/CSS/JavaScript). 카카오맵, 안 되면 Leaflet 1.9.4 + OpenStreetMap |
| `schools.json` | 학교 데이터 (학교알리미 공시정보) |
| `geo.json` | 시군구·읍면동 경계 (GeoJSON) |
| `fetch_schools.py` | 학교알리미 Open API에서 `schools.json`을 만드는 스크립트 |

## 실행

`fetch()`로 JSON을 불러오므로 파일을 직접 열지 말고 정적 서버로 여세요.

```bash
python3 -m http.server 8765
```

그다음 브라우저에서 http://localhost:8765 를 엽니다. GitHub Pages 등 정적 호스팅에 그대로 올려도 동작합니다.

## 데이터 갱신

학교알리미(https://www.schoolinfo.go.kr) Open API 인증키가 필요합니다. 키는 환경 변수로만 설정하고 파일에 적지 마세요.

```bash
export SCHOOLINFO_API_KEY=발급받은키
python3 fetch_schools.py 2027 --out schools.new.json --compare schools.json
```

- 이전 연도 값 보정, 분교장·신설 학교 표시, 구 이름 채우기, 결과 점검까지 스크립트가 처리합니다.
- 그 연도 통계가 아직 공시 전이면 아무것도 저장하지 않습니다. 점검에서 문제가 나오면 저장하지 않으니 내용을 확인한 뒤 `--force`로 저장하세요.
- 결과를 확인한 뒤 `schools.new.json`을 `schools.json`으로 바꿔 커밋하면 됩니다.
- Claude Code에서는 `/update-school-data 2027`로 이 과정을 한 번에 진행할 수 있습니다.
- 사용 API: 학교기본정보(`apiType=0`, 위치), 학년별·학급별 학생수(`09`), 직위별 교원 현황(`64`)

## 출처·라이선스

- 학교 데이터: 학교알리미 공시정보 Open API
- 바탕 지도: 카카오맵(카카오 개발자 콘솔에 등록한 도메인에서만 동작). 그 외 환경에서는 © OpenStreetMap 기여자 타일, 그것도 안 되면 경계선만 그린 벡터 지도로 자동 전환
- 카카오맵 JavaScript 키는 `index.html`의 `KAKAO_KEY`에 있습니다. 도메인 제한이 걸린 공개용 키입니다. 로컬 확인은 등록해 둔 `http://localhost:8765`로 여세요.
- 경계 데이터: [vuski/admdongkor](https://github.com/vuski/admdongkor) 기반 `korea-drilldown-svg-map` (MIT)
