import pandas as pd, numpy as np, itertools, sys
D="backtest/resultados/"
m=pd.read_csv(D+"min.csv.gz"); t0,t1=m.t.iloc[0],m.t.iloc[-1]
g=pd.DataFrame({"t":np.arange(t0,t1+60,60)}).merge(m,on="t",how="left"); g["c"]=g.c.ffill()
for x in "ohl": g[x]=g[x].fillna(g.c)
g=g.fillna(0); T=g.t.to_numpy(); O,H,L,Cl,V,BU,BB,BS=[g[x].to_numpy(float) for x in("o","h","l","c","v","buy","bb","bs")]; DL=2*BU-V; N=len(g)
ny=pd.to_datetime(T,unit="s",utc=True).tz_convert("America/New_York"); mm=np.asarray(ny.hour*60+ny.minute); wd=np.asarray(ny.dayofweek)
opn=~((wd==5)|((wd==6)&(mm<1080))|((wd==4)&(mm>=1020)))&~((mm>=1020)&(mm<1080))
day=np.asarray((ny+pd.Timedelta(hours=6)).normalize().tz_localize(None).values.astype("datetime64[D]").astype(int))
NYS=opn&(mm>=570)&(mm<960); LON=opn&(mm>=180)&(mm<570); YM=np.asarray(ny.strftime("%Y-%m")); IS=YM<"2026-09"
n=pd.read_csv(D+"niv.csv.gz"); n["t"]=n.t.cumsum(); i=((n.t-t0)//60).to_numpy(); K=n.k.to_numpy(); Q=n.q.to_numpy(float); I0=np.searchsorted(i,np.arange(N+1))
def prof(a,b,mask=None):
    s=slice(I0[a],I0[b]); k=K[s]; q=Q[s]
    if mask is not None: z=mask[i[s]]; k=k[z];q=q[z]
    lo=k.min(); return lo,np.bincount(k-lo,weights=q)
def va(lo,p):
    j=p.argmax(); a=b=j; tot=p.sum()*.7; s=p[j]
    while s<tot:
        u=p[b+1] if b+1<len(p) else -1; d=p[a-1] if a>0 else -1
        if u>=d: b+=1; s+=u
        else: a-=1; s+=d
    return (lo+a)/2,(lo+j)/2+.25,(lo+b+1)/2
# ATR 15m (promedio de 14 rangos) alineado por minuto
r15=pd.DataFrame(dict(b=T//900,h=H,l=L)).groupby("b").agg(h=("h","max"),l=("l","min")); a15=(r15.h-r15.l).rolling(14).mean().shift(1); ATR=a15.reindex(T//900).to_numpy()
bbq=pd.Series(BB+BS).rolling(1440,min_periods=300).quantile(.9).to_numpy()
# perfil del día anterior
VA={}; prev=None
for d in np.unique(day):
    z=np.flatnonzero((day==d)&opn)
    if len(z)<300 or I0[z[-1]+1]==I0[z[0]]: continue
    if prev is not None: VA[d]=prev
    lo,p=prof(z[0],z[-1]+1,opn); prev=va(lo,p)+(H[z].max(),L[z].min())
COST=.40
def sim(k,d,sl,tp,end):
    """entra en la apertura del minuto k; stop primero si toca ambos en el mismo minuto; cierra en end"""
    e=O[k]; h=H[k:end]; l=L[k:end]
    a=np.flatnonzero(l<=sl) if d>0 else np.flatnonzero(h>=sl); b=np.flatnonzero(h>=tp) if d>0 else np.flatnonzero(l<=tp)
    a=a[0] if len(a) else 10**9; b=b[0] if len(b) else 10**9
    if a==b==10**9: return d*(Cl[end-1]-e)-COST,abs(e-sl),end
    if a<=b: return -abs(e-sl)-COST,abs(e-sl),k+a
    return abs(tp-e)-COST,abs(e-sl),k+b
def send(k,ses):
    j=k
    while j<N and ses[j]: j+=1
    return j
def out(name,tr,verbose=True):
    if len(tr)<30: return None
    x=np.array([(a,b,c) for a,b,c in tr]); s=IS[x[:,0].astype(int)]; o=[]
    for z in(s,~s):
        u=x[z,1]; r=u/x[z,2]
        o+=[len(u),(u>0).mean()*100 if len(u) else np.nan,u.mean() if len(u) else np.nan,1.96*u.std()/max(len(u),1)**.5,r.mean() if len(u) else np.nan]
    if verbose: print(f"{name:52s}| n={o[0]:4d} gan={o[1]:4.1f}% neto={o[2]:+.2f}±{o[3]:.2f} R={o[4]:+.2f} | n={o[5]:4d} gan={o[6]:4.1f}% neto={o[7]:+.2f}±{o[8]:.2f} R={o[9]:+.2f}")
    return o
def agg(k,d): # agresión: órdenes grandes netas a favor, delta a favor, y cantidad inusual
    return d*(BB[k]-BS[k])>0 and d*DL[k]>0 and BB[k]+BS[k]>=bbq[k] and d*(Cl[k]-O[k])>0
def tendencia(kz,ses,conf,obj,bos=True,rng=None):
    """impulso (zigzag de kz ATR) -> retroceso al nodo de bajo volumen -> agresión -> entrada a favor"""
    tr=[]; di=1; ext=0; piv=0; ph=pl=None; used=-1; busy=0; armed=None
    lastpiv={1:None,-1:None}
    for k in range(1500,N-2):
        # extremo del impulso en curso
        if (H[k]>=H[ext]) if di>0 else (L[k]<=L[ext]): ext=k; armed=None
        a=ATR[k]
        if not a==a: continue
        back=(H[ext]-L[k]) if di>0 else (H[k]-L[ext]); size=di*((H[ext] if di>0 else L[ext])-(L[piv] if di>0 else H[piv]))
        if armed is None and ext!=used and back>=.5*a and size>=kz*a and ext-piv>=5:
            used=ext; ok=True
            if bos: q=lastpiv[di]; ok=q is not None and di*((H[ext] if di>0 else L[ext])-q)>0
            if ok:
                lo,p=prof(piv,ext+1)
                if len(p)>=10:
                    w=np.convolve(p,[.25,.5,.25],"same"); x0,x1=int(len(p)*.2),max(int(len(p)*.8),int(len(p)*.2)+1); j=x0+w[x0:x1].argmin()
                    if w[j]<.6*w.mean(): armed=dict(lv=(lo+j)/2+.25,touch=None)
        if armed and k>=busy:
            lv=armed["lv"]
            if armed["touch"] is None and ((L[k]<=lv) if di>0 else (H[k]>=lv)): armed["touch"]=k; armed["x"]=L[k] if di>0 else H[k]
            if armed and armed["touch"] is not None:
                armed["x"]=min(armed["x"],L[k]) if di>0 else max(armed["x"],H[k])
                if k-armed["touch"]>30: armed=None
                elif ses[k] and ses[k+1] and (not conf or (agg(k,di) and di*(Cl[k]-lv)>0)):
                    e=O[k+1]; sl=armed["x"]-di*max(.15*a,.5); R=di*(e-sl)
                    if not conf: sl=lv-di*.75*a; R=di*(e-sl)
                    tp=(H[ext] if di>0 else L[ext]) if obj=="ext" else e+di*obj*R
                    if R>0.5 and di*(tp-e)>COST*2:
                        r,rk,f=sim(k+1,di,sl,tp,send(k+1,ses)); tr.append((k,r,rk)); busy=f
                    armed=None
        if back>=max(kz*.7,1)*a and ext!=k: # giro
            lastpiv[di]=H[ext] if di>0 else L[ext]; piv=ext; di=-di; ext=k; armed=None
            z=slice(piv,k+1); ext=piv+(H[z].argmax() if di>0 else L[z].argmin())
    return tr
def falla(ses,conf,obj,niv,minb=.25,maxm=60):
    """rompe VAL/VAH (o mínimo/máximo) del día anterior, no sigue y vuelve a entrar -> en contra de la ruptura"""
    tr=[]; 
    for di in(1,-1):
        st=None; cur=None
        for k in range(1500,N-2):
            if day[k]!=cur: cur=day[k]; st=None
            v=VA.get(cur); a=ATR[k]
            if v is None or not a==a: continue
            lv={"va":v[0] if di>0 else v[2],"ext":v[4] if di>0 else v[3]}[niv]
            if st is None:
                if di*(lv-Cl[k])>0 and di*(lv-Cl[k-1])<=0: st=[k,L[k] if di>0 else H[k]]
            else:
                st[1]=min(st[1],L[k]) if di>0 else max(st[1],H[k])
                if k-st[0]>maxm: st=None if di*(Cl[k]-lv)>0 else st
                elif (T[k]//60)%5==4 and di*(Cl[k]-lv)>0:
                    if di*(lv-st[1])>=minb*a and ses[k] and ses[k+1] and (not conf or any(agg(q,di) for q in range(k-4,k+1))):
                        e=O[k+1]; sl=st[1]-di*max(.15*a,.5); R=di*(e-sl); tp=v[1] if obj=="poc" else e+di*obj*R
                        if R>.5 and di*(tp-e)>max(COST*2,.5*R if obj=="poc" else 0): r,rk,f=sim(k+1,di,sl,tp,send(k+1,ses)); tr.append((k,r,rk))
                    st=None
    return sorted(tr)
if __name__=="__main__":
    print("minutos",N,"días con perfil",len(VA)); print(f"{'':52s}| ELECCIÓN dic25-ago26 | CONFIRMACIÓN sep-dic26")
    al=[]
    for sn,ses in(("NY",NYS),("Londres",LON),("todo",opn)):
        print("\n== TENDENCIA",sn)
        for kz,conf,obj in itertools.product((2,3,4),(True,False),("ext",2.5,5)): 
            nm=f"T {sn} impulso{kz}ATR {'c/agresión' if conf else 's/confirmar'} obj={obj}"; o=out(nm,tendencia(kz,ses,conf,obj)); al.append((nm,o))
        print("== RUPTURA FALLIDA",sn)
        for niv,conf,obj in itertools.product(("va","ext"),(True,False),("poc",1,2.5)):
            nm=f"F {sn} {niv} {'c/agresión' if conf else 's/confirmar'} obj={obj}"; o=out(nm,falla(ses,conf,obj,niv)); al.append((nm,o))
    al=[(a,o) for a,o in al if o and o[0]>=30 and o[5]>=15]
    print("\nvariantes",len(al),"positivas elección",sum(o[2]>0 for _,o in al),"positivas en ambas",sum(o[2]>0 and o[7]>0 for _,o in al))
