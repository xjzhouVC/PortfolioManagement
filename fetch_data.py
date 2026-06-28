import json, urllib.request, datetime as dt, ssl, time

ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
UA = {"User-Agent":"Mozilla/5.0","Referer":"https://www.csindex.com.cn/"}

def get(url, headers=UA, tries=3):
    for i in range(tries):
        try:
            req=urllib.request.Request(url, headers=headers)
            return urllib.request.urlopen(req, timeout=40, context=ctx).read()
        except Exception as e:
            print("retry",i,e); time.sleep(2)
    raise RuntimeError("fail "+url)

def month_end(series):
    """series: list of (date 'YYYY-MM-DD', value). keep last obs per month."""
    out={}
    for d,v in series:
        ym=d[:7]
        out[ym]=(d,v)  # later overwrites earlier -> last in month (series must be chronological)
    return out  # ym -> (date, value)

# ---- CSI total return (daily) ----
def csindex(code):
    url=f"https://www.csindex.com.cn/csindex-home/perf/index-perf?indexCode={code}&startDate=20050101&endDate=20260630"
    data=json.loads(get(url))["data"]
    s=[]
    for r in data:
        c=r.get("close")
        if c is None: continue
        td=r["tradeDate"]; d=f"{td[:4]}-{td[4:6]}-{td[6:8]}"
        s.append((d,float(c)))
    s.sort()
    return month_end(s)

# ---- Yahoo monthly ----
def yahoo(sym, field="close"):
    url=f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=max&interval=1mo"
    r=json.loads(get(url,{"User-Agent":"Mozilla/5.0"}))["chart"]["result"][0]
    ts=r["timestamp"]
    if field=="adjclose":
        vals=r["indicators"]["adjclose"][0]["adjclose"]
    else:
        vals=r["indicators"]["quote"][0]["close"]
    s=[]
    for t,v in zip(ts,vals):
        if v is None: continue
        d=dt.date.fromtimestamp(t).isoformat()
        s.append((d,float(v)))
    s.sort()
    return month_end(s)

print("fetching HS300 TR..."); hs300=csindex("H00300")
print("fetching ZZ500 TR..."); zz500=csindex("H00905")
print("fetching SP500 TR...");  sp500=yahoo("SPY","adjclose")
print("fetching Nasdaq100 TR (QQQ adj)..."); ndx=yahoo("QQQ","adjclose")

print("months:", len(hs300), len(zz500), len(sp500), len(ndx))

series={"hs300":hs300,"zz500":zz500,"sp500":sp500,"ndx":ndx}
# common monthly axis from 2005-01 onward, only months present in ALL
allmonths=sorted(set.intersection(*[set(v.keys()) for v in series.values()]))
allmonths=[m for m in allmonths if m>="2005-01"]
print("common months:", len(allmonths), allmonths[0], "->", allmonths[-1])

out={"months":allmonths, "series":{}}
for k,v in series.items():
    out["series"][k]=[round(v[m][1],4) for m in allmonths]

with open("data.json","w") as f:
    json.dump(out,f,ensure_ascii=False)
print("written data.json", len(json.dumps(out)), "bytes")
# sanity
for k in series:
    a=out["series"][k][0]; b=out["series"][k][-1]
    yrs=(int(allmonths[-1][:4])+int(allmonths[-1][5:7])/12)-(int(allmonths[0][:4])+int(allmonths[0][5:7])/12)
    cagr=(b/a)**(1/yrs)-1
    print(f"{k}: {a} -> {b}  CAGR {cagr*100:.2f}%")
