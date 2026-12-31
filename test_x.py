import json,time,urllib.request,urllib.parse
def g(p,**q):
    r=urllib.request.Request("https://api.kraken.com/0/public/"+p+"?"+urllib.parse.urlencode(q),headers={"User-Agent":"Mozilla/5.0"})
    return json.load(urllib.request.urlopen(r,timeout=20))
app=dict(MSTR=63.83,TSLA=385.65,GME=20.83,COIN=93.75,CRCL=43.46,RIVN=12.62,COST=1043.9,BABA=81.49,ZM=87.08,AAPL=335.49,GOOGL=278.19,NOW=80.01,LLY=1325.15,BB=14.29,DELL=353.81,TSM=336.94,HOOD=69.47,META=693.43,NFLX=61.63,AMZN=267.52,ASML=1343.95,MSFT=452.96,RKLB=51.38,NVDA=134.07,PLTR=207.22,DKNG=16.99,NOK=8.06,AVGO=385.73,QCOM=156.73,IBM=278.08,BX=110.54,LITE=603.56,BE=202.13,INTC=55.07,MRVL=153.8,MU=678.76,SNDK=83.41,ARM=170.12,MRNA=250.21,AMD=459.33,ORCL=109.61,NBIS=85.42,HIMS=11.8,CBRS=109.22,USAR=6.3,CRWV=51.22,IREN=12.55,SPCX=149.69,SKHY=114.19)
d=g("AssetPairs",aclass_base="tokenized_asset");print(d.get("error"),len(d.get("result",{})))
P={p.get("wsname","").split("/")[0]:(k,p) for k,p in d["result"].items() if p.get("wsname","").endswith("/USD")}
print(list(d["result"].items())[:1]);print(sorted(P))
ref=1798739040 # 18:44 Bruxelles
for s,a in app.items():
    if s+"x" not in P: print(s,"ABSENT");continue
    k=P[s+"x"][0]
    try:
        t=g("Ticker",pair=k,asset_class="tokenized_asset");e=t.get("error");t=list(t["result"].values())[0]
        time.sleep(1.1)
        o=g("OHLC",pair=k,interval=15,asset_class="tokenized_asset");c=[v for q,v in o["result"].items() if q!="last"][0]
        time.sleep(1.1)
        at=[x for x in c if int(x[0])<=ref][-1];b,q=float(t["b"][0]),float(t["a"][0]);l=float(t["c"][0])
        n=[x for x in c if int(x[0])>ref-86400 and float(x[6])>0]
        print(s,"app",a,"kr@18:44",at[4],"ecart%.2f%%"%((float(at[4])/a-1)*100),"age_min",(ref-int(at[0]))//60,"spread%.2f%%"%((q-b)/l*100),"vol24k$ %.0f"%(float(t["v"][1])*float(t["p"][1])/1e3),"bougies24h",len(n))
    except Exception as x: print(s,"ERR",repr(x)[:200])
