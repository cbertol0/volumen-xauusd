"""Datos minuto a minuto de XAUUSDT (Binance Futuros) para probar el modelo contexto + lugar + agresión.
min.csv.gz: OHLC, volumen, compras agresivas y volumen de órdenes grandes (>= percentil 99 del día anterior).
niv.csv.gz: volumen por minuto y por nivel de precio de 0,50 USD."""
import io, os, time, zipfile, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import numpy as np, pandas as pd
URL="https://data.binance.vision/data/futures/um/daily/aggTrades/XAUUSDT/XAUUSDT-aggTrades-{}.zip"
def fetch(d):
    for k in range(4):
        try: return d, urllib.request.urlopen(URL.format(d),timeout=180).read()
        except urllib.error.HTTPError as e:
            if e.code==404: return d,None
        except Exception: pass
        time.sleep(3*(k+1))
    print("FALLÓ",d,flush=True); return d,None
def main():
    ini=date(2025,12,10); days=[ini+timedelta(i) for i in range((date.today()-ini).days+1)]
    M,N=[],[]; thr=None
    with ThreadPoolExecutor(3) as ex:
        for i in range(0,len(days),12):
            for d,raw in ex.map(fetch,days[i:i+12]):
                if raw is None: continue
                z=zipfile.ZipFile(io.BytesIO(raw)); b=z.read(z.namelist()[0])
                df=pd.read_csv(io.BytesIO(b),header=0 if not b[:1].isdigit() else None,names=["id","p","q","f","l","t","m"],usecols=[0,1,2,5,6]).sort_values("id",kind="stable")
                p=df.p.to_numpy(float); q=df.q.to_numpy(float); t=df.t.to_numpy(np.int64)//60000*60
                sell=df.m.astype(str).str.lower().eq("true").to_numpy(); th=thr if thr else np.quantile(q,.99); big=q>=th; thr=float(np.quantile(q,.99))
                g=pd.DataFrame(dict(t=t,p=p,q=q,buy=np.where(sell,0,q),bb=np.where(big&~sell,q,0),bs=np.where(big&sell,q,0)))
                M.append(g.groupby("t").agg(o=("p","first"),h=("p","max"),l=("p","min"),c=("p","last"),v=("q","sum"),buy=("buy","sum"),bb=("bb","sum"),bs=("bs","sum")))
                g["k"]=np.floor(p*2+1e-6).astype(int); N.append(g.groupby(["t","k"]).q.sum())
                print(d,len(df),flush=True)
    os.makedirs("backtest/resultados",exist_ok=True)
    pd.concat(M).round(3).to_csv("backtest/resultados/min.csv.gz")
    n=pd.concat(N).reset_index(); n["t"]=n.t.diff().fillna(n.t.iloc[0]).astype(int); n.round(2).to_csv("backtest/resultados/niv.csv.gz",index=False)   # t en diferencias
main()
