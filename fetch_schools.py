"""학교알리미 Open API에서 대상 지역 초등학교 데이터를 받아 schools.json을 만든다.

사용법:
    export SCHOOLINFO_API_KEY=발급받은키
    python3 fetch_schools.py 2027                  # schools.json 덮어쓰기
    python3 fetch_schools.py 2027 --out new.json   # 다른 파일로 저장
    python3 fetch_schools.py 2027 --compare schools.json --out new.json

처리 내용:
1. 대상 시군구별로 학교기본정보(0), 학년별·학급별 학생수(09), 직위별 교원 현황(64)을 받아 학교코드로 합친다.
2. 올해 통계가 없는 학교는 이전 연도 값으로 채우고 statYear를 남긴다.
3. 그래도 없으면 note에 사유를 남긴다(분교장 / 공시 자료 없음).
4. 일반구가 있는 시에서 gu가 비면 주소로 채운다.
5. 요약과 점검 결과를 출력한다. 문제가 있으면 저장하지 않고 종료 코드 1(--force로 강제 저장).
   올해 통계가 하나도 없으면(공시 전) 아무것도 저장하지 않고 종료 코드 2.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter

API = "https://www.schoolinfo.go.kr/openApi.do"
SCHOOL_KIND = "02"  # 초등학교
SIDO = "41"  # 경기도
SGG = {
    "수원시": ["41111", "41113", "41115", "41117"],
    "화성시": ["41590", "41591", "41593", "41595", "41597"],  # 시 전체 + 2026년 신설 일반구
    "오산시": ["41370"],
    "광주시": ["41610"],
}
CITIES_WITH_GU = {"수원시", "화성시"}
# 주소만으로 구를 알 수 없을 때 쓰는 도로명 키워드 (화성시 2026년 일반구)
GU_KEYWORDS = {"화성시": {"동탄": "동탄구"}}
STAT_KEYS = ("students", "classes", "perClass", "teachersTotal", "teachersBase", "perTeacher")


def get(key, api_type, year, sgg):
    q = urllib.parse.urlencode(dict(apiKey=key, apiType=api_type, pbanYr=year,
                                    schulKndCode=SCHOOL_KIND, sidoCode=SIDO, sggCode=sgg))
    for attempt in range(4):
        try:
            with urllib.request.urlopen(f"{API}?{q}", timeout=120) as r:
                d = json.load(r)
            break
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    if d.get("resultCode") != "success":
        msg = d.get("resultMsg", "")
        if "apiKey" in msg:
            sys.exit(f"API 키 오류: {msg}")
        return []  # 해당 연도·지역 자료 없음
    return d.get("list") or []


def num(v):
    try:
        return float(str(v).split("(")[0].replace(",", ""))
    except (TypeError, ValueError):
        return None


def fetch_year(key, year):
    bases, st, tc = {}, {}, {}
    for city, codes in SGG.items():
        for s in codes:
            bases[(city, s)] = {r["SCHUL_CODE"]: r for r in get(key, "0", year, s)}
            st.update({r["SCHUL_CODE"]: r for r in get(key, "09", year, s)})
            tc.update({r["SCHUL_CODE"]: r for r in get(key, "64", year, s)})
    schools = {}
    for (city, s), base in bases.items():
        for c, r in base.items():
            if r.get("CLOSE_YN") == "Y" or not r.get("LTTUD"):
                continue
            a, t = st.get(c, {}), tc.get(c, {})
            rec = dict(
                code=c, name=r["SCHUL_NM"], city=city,
                gu=r.get("ADRCD_NM", "").replace("경기도 ", "").replace(city, "").strip(),
                fond=r.get("FOND_SC_CODE"), addr=r.get("SCHUL_RDNMA"), tel=r.get("USER_TELNO"),
                url=r.get("HMPG_ADRES"), lat=round(r["LTTUD"], 6), lng=round(r["LGTUD"], 6),
                students=num(a.get("COL_S_SUM")), classes=num(a.get("COL_C_SUM")), perClass=num(a.get("COL_SUM")),
                teachersTotal=num(t.get("COL_S")), teachersBase=num(a.get("TEACH_CNT")), perTeacher=num(a.get("TEACH_CAL")),
            )
            prev = schools.get(c, {})
            for k, v in prev.items():  # 시 코드와 구 코드에서 겹친 학교는 채워진 값을 유지
                if rec.get(k) in (None, "") and v not in (None, ""):
                    rec[k] = v
            schools[c] = rec
    for r in schools.values():
        for k in ("students", "classes", "teachersTotal", "teachersBase"):
            if r[k] is not None:
                r[k] = int(r[k])
    return schools


def correct(schools, prev_year_schools, prev_year):
    for r in schools.values():
        if r["city"] in CITIES_WITH_GU and not r["gu"]:
            m = re.search(r"(\S+구)\s", r["addr"] or "")
            if m:
                r["gu"] = m.group(1)
            else:
                for kw, gu in GU_KEYWORDS.get(r["city"], {}).items():
                    if kw in (r["addr"] or ""):
                        r["gu"] = gu
        if r["students"] is None:
            o = (prev_year_schools or {}).get(r["code"])
            if o and o["students"] is not None:
                for k in STAT_KEYS:
                    r[k] = o[k]
                r["statYear"] = str(prev_year)
            else:
                r["note"] = "분교장 — 본교 통계에 포함" if "분교장" in r["name"] else "공시 자료 없음 (신설 학교 등)"


def names(xs, limit=20):
    return ", ".join(xs[:limit]) + (f" 외 {len(xs) - limit}개" if len(xs) > limit else "") if xs else "없음"


def report(rows, year, compare):
    problems = []
    cnt = Counter(r["city"] for r in rows)
    print(f"\n{year}년 기준 {len(rows)}개교")
    for city in SGG:
        a = [r for r in rows if r["city"] == city]
        print(f"  {city}: {len(a)}개교, 학생 {sum(r['students'] or 0 for r in a):,}명")
        if not a:
            problems.append(f"{city} 학교가 0개")
    print(f"  합계 학생 {sum(r['students'] or 0 for r in rows):,}명, "
          f"학급 {sum(r['classes'] or 0 for r in rows):,}, 교원 {sum(r['teachersTotal'] or 0 for r in rows):,}명")
    filled = [r["name"] for r in rows if r.get("statYear")]
    noted = [f"{r['name']} ({r['note']})" for r in rows if r.get("note")]
    nogu = [r["name"] for r in rows if r["city"] in CITIES_WITH_GU and not r["gu"]]
    print(f"\n이전 연도 값으로 채움 {len(filled)}개교: {names(filled)}")
    print(f"통계 없음 {len(noted)}개교: {names(noted)}")
    if nogu:
        problems.append(f"구 정보 없음: {', '.join(nogu)}")
    missing_ratio = (len(filled) + len(noted)) / max(len(rows), 1)
    if missing_ratio > 0.1:
        problems.append(f"통계가 빠진 학교 비율이 {missing_ratio:.0%}로 높음 (올해 공시가 아직 덜 올라왔을 수 있음)")
    if compare:
        old = {r["code"]: r for r in json.load(open(compare, encoding="utf-8"))["schools"]}
        new = {r["code"]: r for r in rows}
        added = [new[c]["name"] for c in new.keys() - old.keys()]
        removed = [old[c]["name"] for c in old.keys() - new.keys()]
        print(f"\n{compare} 대비: 추가 {len(added)}개교({names(added)}), 제외 {len(removed)}개교({names(removed)})")
        big = [f"{new[c]['name']} {old[c]['students']}→{new[c]['students']}" for c in new.keys() & old.keys()
               if old[c]["students"] and new[c]["students"] and abs(new[c]["students"] - old[c]["students"]) / old[c]["students"] > 0.3]
        if big:
            print(f"학생수 30% 이상 변동 {len(big)}개교: {names(big)}")
    if problems:
        print("\n확인 필요:\n  - " + "\n  - ".join(problems))
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("year", help="공시 연도, 예: 2027")
    ap.add_argument("--out", default="schools.json")
    ap.add_argument("--compare", help="비교할 기존 schools.json")
    ap.add_argument("--force", action="store_true", help="점검에서 문제가 나와도 저장")
    args = ap.parse_args()
    key = os.environ.get("SCHOOLINFO_API_KEY")
    if not key:
        sys.exit("환경 변수 SCHOOLINFO_API_KEY가 없습니다.")
    year, prev = int(args.year), int(args.year) - 1
    print(f"{year}년 자료 받는 중…", flush=True)
    schools = fetch_year(key, year)
    if not any(r["students"] is not None for r in schools.values()):
        print(f"{year}년 학생수 통계가 아직 없습니다(공시 전). 아무것도 저장하지 않았습니다.")
        sys.exit(2)
    print(f"{prev}년 자료 받는 중(빈 통계 보정용)…", flush=True)
    correct(schools, fetch_year(key, prev), prev)
    rows = sorted(schools.values(), key=lambda x: (x["city"], x["name"]))
    problems = report(rows, year, args.compare)
    if problems and not args.force:
        print(f"\n문제가 있어 저장하지 않았습니다. 내용을 확인한 뒤 저장하려면 --force를 붙이세요.")
        sys.exit(1)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(dict(year=str(year), schools=rows), f, ensure_ascii=False, separators=(",", ":"))
    print(f"\n저장: {args.out}")


if __name__ == "__main__":
    main()
