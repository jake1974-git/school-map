# 경기 남부 초등학교 지도

수원시·화성시·오산시·경기도 광주시의 초등학교를 지도에 표시하고, 학교별 학생수·학급수·교원수를 보여주는 정적 웹페이지입니다.

## 구성

| 파일 | 설명 |
|---|---|
| `index.html` | 웹페이지 (HTML/CSS/JavaScript, Leaflet 1.9.4) |
| `schools.json` | 학교 데이터 (학교알리미 공시정보) |
| `geo.json` | 시군구·읍면동 경계 (GeoJSON) |
| `fetch_schools.py` | 학교알리미 Open API에서 `schools.json`을 만드는 스크립트 |

## 실행

`fetch()`로 JSON을 불러오므로 파일을 직접 열지 말고 정적 서버로 여세요.

```bash
python3 -m http.server 8000
```

그다음 브라우저에서 http://localhost:8000 을 엽니다. GitHub Pages 등 정적 호스팅에 그대로 올려도 동작합니다.

## 데이터 갱신

학교알리미(https://www.schoolinfo.go.kr) Open API 인증키가 필요합니다.

```bash
export SCHOOLINFO_API_KEY=발급받은키
python3 fetch_schools.py schools.json 2026
```

- 사용 API: 학교기본정보(`apiType=0`, 위치), 학년별·학급별 학생수(`09`), 직위별 교원 현황(`64`)
- 대상 시군구 코드: 수원(41111·41113·41115·41117), 화성(41590·41591·41593·41595·41597), 오산(41370), 광주(41610)

참고: 현재 `schools.json`은 2026년 공시 기준입니다. 2026년 통계가 없는 화성시 6개교는 2025년 공시값으로 채웠고(`statYear` 필드), 분교장 2곳과 신설 1곳은 위치만 있습니다(`note` 필드). 이 보정은 스크립트 실행 후 별도로 적용한 것이라, 스크립트만 다시 실행하면 해당 학교는 통계가 비어 있게 됩니다.

## 출처·라이선스

- 학교 데이터: 학교알리미 공시정보 Open API
- 바탕 지도: © OpenStreetMap 기여자 (타일을 불러올 수 없는 환경에서는 경계선만 그린 벡터 지도로 자동 전환)
- 경계 데이터: [vuski/admdongkor](https://github.com/vuski/admdongkor) 기반 `korea-drilldown-svg-map` (MIT)
