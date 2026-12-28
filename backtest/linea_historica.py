"""Prueba independiente de la proyección por línea de tendencia (Marci Silfrain), 2020 a nov-2025, anterior a los datos usados para elegirla."""
import io, sys, time, zipfile, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
def get(a):
    s,ym=a; u=f"https://data.binance.vision/data/spot/monthly/klines/{s}/1m/{s}-1m-{ym}.zip"
    for k in range(4):
        try:
            z=zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(u,timeout=120).read())); d=pd.read_csv(z.open(z.namelist()[0]),header=None,usecols=[0,1,2,3,4],names=list("tohlc")) 
            d=d[pd.to_numeric(d.t,errors="coerce").notna()].astype(float); d["t"]=np.where(d.t>1e14,d.t/1e6,d.t/1e3).astype(np.int64); return d
        except urllib.error.HTTPError as e:
            if e.code==404: return None
        except Exception as e: err=e
        time.sleep(3)
    print("FALLÓ",a); return None
def linea(g,kz):
    h,l,c,a=[g[x].to_numpy() for x in("h","l","c","atr")]; ev=[]
    for d in(1,-1):
        X=h if d>0 else -l; Y=l if d>0 else -h; Z=d*c; piv=[]; di=1; e=0; used=None
        for k in range(1,len(c)):
            if not a[k]==a[k]: e=k; continue
            if di>0:
                if X[k]>X[e]: e=k
                elif X[e]-Y[k]>=kz*a[k]: piv.append(e); di=-1; e=k
            else:
                if Y[k]<Y[e]: e=k
                elif X[k]-Y[e]>=kz*a[k]: di=1; e=k
            if len(piv)>=2:
                p,q=piv[-2],piv[-1]
                if q!=used and X[q]<X[p] and k>q:
                    s=(X[q]-X[p])/(q-p); ln=lambda z:X[q]+s*(z-q)
                    if Z[k]>ln(k):
                        used=q; m=p+Y[p:k+1].argmin(); ht=ln(m)-Y[m]
                        if ht>=a[k] and k+1<len(c): ev.append((k,d,ht))
    return ev
for S,ini in(("PAXGUSDT","2020-09"),("BTCUSDT","2018-01"),("ETHUSDT","2018-01")):
    ms=[str(x) for x in pd.period_range(ini,"2025-11",freq="M")]
    with ThreadPoolExecutor(6) as ex: D=pd.concat([x for x in ex.map(get,[(S,m) for m in ms]) if x is not None]).drop_duplicates("t").sort_values("t")
    T,O,H,L,C=[D[x].to_numpy() for x in "tohlc"]; ny=pd.to_datetime(T,unit="s",utc=True).tz_convert("America/New_York"); mm=np.asarray(ny.hour*60+ny.minute); wd=np.asarray(ny.dayofweek); yr=np.asarray(ny.year)
    W=~((wd==5)|((wd==6)&(mm<1080))|((wd==4)&(mm>=1020))) if S=="PAXGUSDT" else np.ones(len(T),bool)
    print(f"\n### {S} {len(T)} minutos {ny[0]:%Y-%m} a {ny[-1]:%Y-%m}",flush=True)
    for mi in(30,60,120,240):
        i=np.flatnonzero(W); g=pd.DataFrame(dict(b=T[i]//(mi*60),i=i,h=H[i],l=L[i],c=C[i])).groupby("b").agg(i0=("i","first"),i1=("i","last"),h=("h","max"),l=("l","min"),c=("c","last")).reset_index(drop=True)
        g["atr"]=(g.h-g.l).rolling(14).mean(); em=np.sign(g.c-g.c.ewm(span=100).mean()).to_numpy(); i0,i1=g.i0.to_numpy(),g.i1.to_numpy()
        for kz in(2,2.5,3,4):
            ev=linea(g,kz)
            for nm,E in(("todas",ev),("a favor",[x for x in ev if em[x[0]]==x[1]])):
                R=[]; Y=[]
                for k,d,ht in E:
                    s=i0[k+1]; e=O[s]; n=int(i1[min(k+200,len(g)-1)])+1; h,l=H[s:n],L[s:n]
                    a=(l<=e-ht/2) if d>0 else (h>=e+ht/2); b=(h>=e+ht) if d>0 else (l<=e-ht)
                    ia=a.argmax() if a.any() else 10**9; ib=b.argmax() if b.any() else 10**9
                    u=d*(C[n-1]-e) if ia==ib==10**9 else (-ht/2 if ia<=ib else ht)
                    R.append((u-1e-4*e)/(ht/2)); Y.append(yr[s])
                R=np.array(R); Y=np.array(Y)
                if len(R)<30: continue
                by=" ".join(f"{y}:{R[Y==y].mean():+.2f}({(Y==y).sum()})" for y in np.unique(Y)) if mi==60 and kz==3 else ""
                print(f"{'>>' if by and nm=='a favor' else '  '} {mi:3d}m zz{kz:<3} {nm:8s} n={len(R):5d} gan={(R>0).mean()*100:4.1f}% R={R.mean():+.3f}±{1.96*R.std()/len(R)**.5:.3f} {by}",flush=True)
