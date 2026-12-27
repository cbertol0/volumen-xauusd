import pandas as pd, numpy as np, itertools
e=pd.read_csv("backtest/resultados/estudio.csv.gz")   # está en la rama "estudio"; e=e.reset_index(drop=True); C=.40
dt=pd.to_datetime(e.t,unit="s"); e["ym"]=dt.dt.strftime("%Y-%m"); h=dt.dt.hour; wd=dt.dt.dayofweek
e["hab"]=~((wd==5)|((wd==6)&(h<23))|((wd==4)&(h>=22)))&(h!=22)      # oro abierto en el bróker
e["ldn"]=(h>=7)&(h<16); e["ny"]=(h>=12)&(h<20); e["asia"]=(h<7)|(h>=23)
e["val"]=e[["up","down"]].max(axis=1); e["arr"]=np.where(e.up>=e.down,1,-1)
e["bien"]=(e.side!=0)&(e.side==e.col); e["ag"]=e.side==e.arr
e["delta"]=(2*e.buy-e.vol)/e.vol; e["clv"]=(e.c-e.l)/(e.h-e.l).replace(0,np.nan)
e["rvol"]=e.vol/e.vol.shift(1).rolling(20).mean(); e["rng"]=(e.h-e.l)/e.atr
for n,sp in(("t1h",16),("t4h",64),("t1d",384)): e[n]=np.sign(e.c-e.c.ewm(span=sp).mean())
def res(d,tp,sl,a=False):
    """USD netos por operación en dirección d (vector ±1)"""
    k="a" if a else ""; f=lambda s,v:e[f"{s}{k}{v}"].to_numpy()
    big=10**9; g=lambda x:np.where(x<0,big,x)
    w=np.where(d>0,g(f("U",tp)),g(f("D",tp))); l=np.where(d>0,g(f("D",sl)),g(f("U",sl)))
    m=e.atr.to_numpy() if a else 1
    r=np.where((l<=w)&(l<big),-sl*m,np.where(w<big,tp*m,d*(e.end-e.ent)))-C
    r[e.ent.isna()]=np.nan; return r, np.where((l>=big)&(w>=big),np.nan,(w<l)*1.)
IS=(e.ym<"2026-09").to_numpy()
def show(mask,d,tp,sl,a,name):
    r,w=res(d,tp,sl,a); o=[]
    for part in(IS,~IS):
        k=mask&part&~np.isnan(r); x=r[k]; o.append(f"n={k.sum():5d} acierto={np.nanmean(w[k])*100:4.1f}% neto={x.mean():+.2f}±{1.96*x.std()/max(len(x),1)**.5:.2f}")
    print(f"{name:42s}| {o[0]} | {o[1]}")
if __name__=="__main__":
    S=(e.bien&e.ag).to_numpy(); d=e.side.to_numpy(); H=e.hab.to_numpy(); one=np.ones(len(e),bool)
    print("ELECCIÓN dic25-ago26 | CONFIRMACIÓN sep-dic26")
    show(H,np.ones(len(e)),10,10,0,"azar: siempre compra"); show(H,-np.ones(len(e)),10,10,0,"azar: siempre venta")
    print("\n-- umbral, Bien+flecha, ±10"); 
    for u in(50,60,67,70,72,75,80,85,90,95,98): show(S&(e.val>=u)&H,d,10,10,0,f"umbral>={u}")
    print("\n-- mismas, objetivo/stop en ATR 1/1")
    for u in(67,75,80,85,90,95): show(S&(e.val>=u)&H,d,1,1,1,f"umbral>={u} 1ATR")
    print("\n-- objetivos con umbral 75")
    for tp,sl in((5,5),(7,7),(10,10),(15,15),(20,20),(10,5),(20,10),(30,10),(10,20),(5,15),(40,20)): show(S&(e.val>=75)&H,d,tp,sl,0,f"+{tp}/-{sl}")
    print("\n-- filtros (umbral 75, 1 ATR)"); B=S&(e.val>=75)&H
    for n,f in {"Londres 7-16":e.ldn,"NY 12-20":e.ny,"Asia":e.asia,"delta a favor":e.delta*d>0,"delta>=.1":e.delta*d>=.1,"delta en contra":e.delta*d<0,"clv fuerte":np.where(d>0,e.clv,1-e.clv)>=.7,"rvol>=1.3":e.rvol>=1.3,"rvol>=2":e.rvol>=2,"rvol<.7":e.rvol<.7,"rango>=1.5ATR":e.rng>=1.5,"tend 1h":e.t1h==d,"tend 4h":e.t4h==d,"tend 1d":e.t1d==d,"contra 4h":e.t4h==-d,"contra 1d":e.t1d==-d,"4h y 1d":(e.t4h==d)&(e.t1d==d)}.items(): show(B&np.asarray(f),d,1,1,1,n)
    print("\n-- Cuidado (señal contra vela) y sentido inverso")
    Q=((e.side!=0)&(e.side==-e.col)).to_numpy()&H
    for u in(75,85,95): show(Q&(e.val>=u)&e.ag,d,1,1,1,f"Cuidado >={u}, según señal"); show(S&(e.val>=u)&H,-d,1,1,1,f"INVERSA Bien >={u}")
