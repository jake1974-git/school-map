import json, os, sys, urllib.request, urllib.parse
KEY=os.environ['SCHOOLINFO_API_KEY']; OUT=sys.argv[1]; YEAR=sys.argv[2] if len(sys.argv)>2 else '2026'
SGG={'수원시':['41111','41113','41115','41117'],'화성시':['41590','41591','41593','41595','41597'],'오산시':['41370'],'광주시':['41610']}
def get(t,s):
    q=urllib.parse.urlencode(dict(apiKey=KEY,apiType=t,pbanYr=YEAR,schulKndCode='02',sidoCode='41',sggCode=s))
    d=json.load(urllib.request.urlopen('https://www.schoolinfo.go.kr/openApi.do?'+q,timeout=120))
    return d.get('list') or []
def num(v):
    try: return float(str(v).split('(')[0].replace(',',''))
    except: return None
schools={}; st={}; tc={}; bases={}
for city,codes in SGG.items():
    for s in codes:
        bases[(city,s)]={r['SCHUL_CODE']:r for r in get('0',s)}
        st.update({r['SCHUL_CODE']:r for r in get('09',s)})
        tc.update({r['SCHUL_CODE']:r for r in get('64',s)})
for (city,s),base in bases.items():
        for c,r in base.items():
            if r.get('CLOSE_YN')=='Y' or not r.get('LTTUD'): continue
            a=st.get(c,{}); t=tc.get(c,{})
            prev=schools.get(c,{})
            rec=dict(code=c,name=r['SCHUL_NM'],city=city,gu=r['ADRCD_NM'].replace('경기도 ','').replace(city,'').strip(),
                fond=r.get('FOND_SC_CODE'),addr=r.get('SCHUL_RDNMA'),tel=r.get('USER_TELNO'),url=r.get('HMPG_ADRES'),
                lat=round(r['LTTUD'],6),lng=round(r['LGTUD'],6),
                students=num(a.get('COL_S_SUM')),classes=num(a.get('COL_C_SUM')),perClass=num(a.get('COL_SUM')),
                teachersTotal=num(t.get('COL_S')),teachersBase=num(a.get('TEACH_CNT')),perTeacher=num(a.get('TEACH_CAL')))
            # keep the record with more specific district / filled values
            if prev and (prev['gu'] and not rec['gu']): rec['gu']=prev['gu']
            for k,v in prev.items():
                if rec.get(k) in (None,'') and v not in (None,''): rec[k]=v
            schools[c]=rec
L=sorted(schools.values(),key=lambda x:(x['city'],x['name']))
for r in L:
    for k in ('students','classes','teachersTotal','teachersBase'):
        if r[k] is not None: r[k]=int(r[k])
json.dump(dict(year=YEAR,schools=L),open(OUT,'w'),ensure_ascii=False)
from collections import Counter
print(len(L),Counter(r['city'] for r in L),'missing stats:',sum(r['students'] is None for r in L),'missing teachers:',sum(r['teachersTotal'] is None for r in L))
