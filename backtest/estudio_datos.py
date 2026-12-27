"""
Datos para el estudio de umbrales (Binance Futuros XAUUSDT, M15), todo el historial disponible.

Por cada vela guarda la lectura de la página (▲/▼, forma, señal, Bien/Cuidado), datos extra y, desde la
apertura de la vela siguiente, a los cuántos segundos el precio tocó por primera vez cada distancia hacia
arriba y hacia abajo (hasta 4 h). Con eso se evalúa después cualquier objetivo/stop sin volver a bajar nada.
"""
import io, os, sys, time, zipfile, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import numpy as np, pandas as pd

BAR, WIN = 900, 4 * 3600
LV_USD = [3, 5, 7, 10, 12, 15, 20, 25, 30, 40]
LV_ATR = [0.5, 0.75, 1, 1.5, 2, 3]
URL = "https://data.binance.vision/data/futures/um/daily/aggTrades/XAUUSDT/XAUUSDT-aggTrades-{}.zip"
COLS = ["id", "p", "q", "f", "l", "t", "m"]

def fetch(d):
    for k in range(4):
        try:
            return d, urllib.request.urlopen(URL.format(d), timeout=180).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return d, None
        except Exception: pass
        time.sleep(3 * (k + 1))
    print("FALLÓ", d, flush=True); return d, None

def day(raw):
    z = zipfile.ZipFile(io.BytesIO(raw)); b = z.read(z.namelist()[0])
    df = pd.read_csv(io.BytesIO(b), header=0 if not b[:1].isdigit() else None, names=COLS, usecols=[0, 1, 2, 5, 6])
    df = df.sort_values("id", kind="stable")
    ms = df.t.to_numpy(np.int64); p = df.p.to_numpy(float); q = df.q.to_numpy(float)
    m = df.m.astype(str).str.lower().eq("true").to_numpy()
    s = ms // 1000; b = s // BAR * BAR
    g = pd.DataFrame(dict(b=b, p=p, q=q, bq=np.where(m, 0, q)))
    c = g.groupby("b").agg(o=("p", "first"), h=("p", "max"), l=("p", "min"), c=("p", "last"), n=("p", "size"), vol=("q", "sum"), buy=("bq", "sum"))
    pr = g.groupby(["b", "p"]).q.sum().reset_index().sort_values(["b", "p"], ascending=[True, False])
    pr["i"] = pr.groupby("b").cumcount()
    # máximo volumen; en empate gana el precio más bajo (el último en orden descendente)
    top = pr.sort_values(["b", "q", "i"]).groupby("b").tail(1).set_index("b")
    c["poc"], c["pocv"], c["idx"] = top.p, top.q, top.i
    c["nl"] = pr.groupby("b").size()
    sec = pd.DataFrame(dict(s=s, p=p)).groupby("s").p.agg(["max", "min", "last"])
    return c, sec

def main():
    ini = date(2025, 11, 1); fin = date.today()
    days = [ini + timedelta(i) for i in range((fin - ini).days + 1)]
    C, S = [], []
    with ThreadPoolExecutor(3) as ex:
        for i in range(0, len(days), 12):
            for d, raw in ex.map(fetch, days[i:i + 12]):
                if raw is None: continue
                c, s = day(raw); C.append(c); S.append(s)
                print(d, int(c.n.sum()), flush=True)
    c = pd.concat(C); s = pd.concat(S); del S
    c = c[c.n >= 50].copy()
    pct = np.floor(c.idx * 100 / c.nl + 0.5).astype(int)
    red, green = c.c < c.o, c.c > c.o
    p2 = np.where(red, 100 - pct, pct)
    down = red & (pct != 50)
    c["up"] = np.where(down, 100 - p2, p2); c["down"] = np.where(down, p2, np.where(green & (pct != 50), 100 - p2, p2))
    pos = np.where(c.nl > 1, c.idx / np.maximum(c.nl - 1, 1), 0.5)
    c["shape"] = np.where(pos < 1 / 3, "P", np.where(pos > 2 / 3, "b", "D"))
    side = np.where(c["shape"] == "D", 0, np.sign(c.c - c.poc)); c["side"] = side.astype(int)
    c["col"] = np.sign(c.c - c.o).astype(int)
    rng = c.h - c.l
    c["atr"] = rng.rolling(14).mean()
    ss = s.index.to_numpy(np.int64); hi = s["max"].to_numpy(); lo = s["min"].to_numpy(); la = s["last"].to_numpy()
    t = c.index.to_numpy(np.int64); nxt = c.o.shift(-1).to_numpy(); ok = np.r_[t[1:] == t[:-1] + BAR, False]
    nu, na = len(LV_USD), len(LV_ATR)
    out = np.full((len(c), 2 * (nu + na)), -1, np.int32); end = np.full(len(c), np.nan); ent = np.full(len(c), np.nan)
    atr = c.atr.to_numpy()
    for k in range(len(c)):
        if not ok[k]: continue
        t0 = t[k] + BAR; a, b = np.searchsorted(ss, [t0, t0 + WIN])
        if b <= a or ss[-1] < t0 + WIN: continue
        e = nxt[k]; ent[k] = e; end[k] = la[b - 1]
        U = np.maximum.accumulate(hi[a:b]) - e; D = e - np.minimum.accumulate(lo[a:b])
        lv = np.r_[LV_USD, np.array(LV_ATR) * (atr[k] if atr[k] == atr[k] else 1e9)] - 1e-9
        for j, X in enumerate((U, D)):
            ix = np.searchsorted(X, lv); good = ix < b - a
            out[k, j * (nu + na):(j + 1) * (nu + na)][good] = ss[a + ix[good]] - t0
    names = [f"{x}{v}" for x in "UD" for v in LV_USD + [f"a{w}" for w in LV_ATR]]
    c = pd.concat([c, pd.DataFrame(out, index=c.index, columns=names)], axis=1); c["ent"] = ent; c["end"] = end
    c.index.name = "t"
    os.makedirs("backtest/resultados", exist_ok=True)
    c.round(4).to_csv("backtest/resultados/estudio.csv.gz")
    print(len(c), "velas")
main()
