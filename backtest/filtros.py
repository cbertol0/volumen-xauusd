"""
Prueba de filtros para hacer más asertiva la señal (Binance Futuros XAUUSDT, M15).

Para cada vela M15 calcula lo mismo que la página (▲/▼, patrón P/b/D, Bien/Cuidado)
y además los filtros que se propusieron en la auditoría:

  delta    (compras agresivas − ventas agresivas) / volumen de la vela, de -1 a 1
  clv      dónde cerró la vela dentro de su rango (0 = mínimo, 1 = máximo)
  rvol     volumen de la vela / promedio de las 20 anteriores
  atr      rango de la vela / promedio del rango de las 14 anteriores
  prom     volumen del POC / volumen promedio por nivel de precio
  sesión   hora UTC (Londres + Nueva York = 7 a 16 UTC)

Simula la operatoria real: entra en la apertura de la vela siguiente a la señal,
cierra en +TP o en -SL (lo que toque primero, segundo a segundo; si en el mismo
segundo tocó los dos, cuenta como pérdida) o a las 4 horas. Descuenta COSTO por
operación. Lote 0,01 → 1 USD de precio = 1 USD.

Para no engañarse, los datos se parten en dos: los primeros 2/3 de los días
("elección") y el último 1/3 ("confirmación"). Un filtro sirve solo si mejora
en las dos partes.

Uso:  python backtest/filtros.py      (variables: DAYS, COSTO, OUT)
"""
import io, math, os, random, sys, time, zipfile, urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import backtest as bt                                     # mismo cálculo que la página

DAYS = int(os.environ.get("DAYS", "60"))
COSTO = float(os.environ.get("COSTO", "0.40"))
OUT = bt.OUT
BAR = 900
NOW = int(time.time())
START = NOW - DAYS * 86400
TIMEOUT = 4 * 3600
log = bt.log


# ---------------------------------------------------------------- datos
def load():
    """Velas M15 con perfil por precio y delta, y camino de precio segundo a segundo."""
    cs = {}
    secs, his, los, lasts = [], [], [], []
    day = datetime.fromtimestamp(START, timezone.utc).date()
    last = datetime.fromtimestamp(NOW, timezone.utc).date()
    while day <= last:
        url = f"https://data.binance.vision/data/futures/um/daily/aggTrades/XAUUSDT/XAUUSDT-aggTrades-{day:%Y-%m-%d}.zip"
        try:
            raw = urllib.request.urlopen(url, timeout=180).read()
        except Exception as e:
            log(f"{day}: sin archivo ({e.__class__.__name__})")
            day += timedelta(days=1)
            continue
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            data = z.read(z.namelist()[0]).decode()
        sec = {}
        n = 0
        for line in data.splitlines():
            f = line.split(",")
            if len(f) < 7 or not f[0].strip().isdigit():
                continue
            # agg_trade_id, price, quantity, first_trade_id, last_trade_id, transact_time, is_buyer_maker
            t = int(f[5]) / 1000.0
            if t < START or t > NOW:
                continue
            p, q = float(f[1]), float(f[2])
            seller = f[6].strip().lower() == "true"          # el comprador era pasivo → venta agresiva
            b = int(t // BAR) * BAR
            c = cs.get(b)
            if c is None:
                c = cs[b] = {"t": b, "o": p, "h": p, "l": p, "c": p, "n": 0, "vol": 0.0, "buy": 0.0, "sell": 0.0,
                             "lv": defaultdict(float)}
            if p > c["h"]: c["h"] = p
            if p < c["l"]: c["l"] = p
            c["c"] = p; c["n"] += 1; c["vol"] += q; c["lv"][p] += q
            if seller: c["sell"] += q
            else: c["buy"] += q
            s = int(t)
            v = sec.get(s)
            if v is None: sec[s] = [p, p, p]
            else:
                if p > v[0]: v[0] = p
                if p < v[1]: v[1] = p
                v[2] = p
            n += 1
        for s in sorted(sec):
            v = sec[s]; secs.append(s); his.append(v[0]); los.append(v[1]); lasts.append(v[2])
        log(f"{day}: {n} operaciones")
        day += timedelta(days=1)

    out = []
    for b in sorted(cs):
        c = cs[b]
        if c["n"] < 50:
            continue
        lv = sorted(c["lv"].items(), key=lambda x: -x[0])
        mx, idx = 0.0, 0
        for i, (_, v) in enumerate(lv):
            if v >= mx:
                mx, idx = v, i
        c.update(nl=len(lv), poc=lv[idx][0], idx=idx, pocv=mx, avgv=c["vol"] / len(lv))
        del c["lv"]
        out.append(bt.enrich(c))
    order = np.argsort(secs)
    path = (np.asarray(secs)[order], np.asarray(his)[order], np.asarray(los)[order], np.asarray(lasts)[order])
    return out, path


def features(cs):
    for i, c in enumerate(cs):
        rng = c["h"] - c["l"]
        c["delta"] = (c["buy"] - c["sell"]) / c["vol"] if c["vol"] else 0.0
        c["clv"] = (c["c"] - c["l"]) / rng if rng > 0 else 0.5
        c["prom"] = c["pocv"] / c["avgv"] if c["avgv"] else 0.0
        prev = [x for x in cs[max(0, i - 20):i] if c["t"] - x["t"] <= 40 * BAR]
        c["rvol"] = c["vol"] / (sum(x["vol"] for x in prev) / len(prev)) if len(prev) >= 10 else float("nan")
        prev14 = prev[-14:]
        ar = sum(x["h"] - x["l"] for x in prev14) / len(prev14) if len(prev14) >= 10 else 0
        c["atr"] = rng / ar if ar > 0 else float("nan")
        c["hour"] = datetime.fromtimestamp(c["t"], timezone.utc).hour
        c["big"] = max(c["up"], c["down"])
        c["d_arrow"] = 1 if c["up"] >= c["down"] else -1
        c["d_color"] = 1 if c["color"] == "up" else -1 if c["color"] == "down" else 0
        c["d_pat"] = 1 if c["side"] == "buy" else -1 if c["side"] == "sell" else 0


# ---------------------------------------------------------------- simulación
class Sim:
    def __init__(self, path, cs):
        self.s, self.hi, self.lo, self.last = path
        self.byt = {c["t"]: c for c in cs}

    def trade(self, c, d, tp, sl):
        """Resultado en USD (sin costo) de entrar en la apertura de la vela siguiente, dirección d."""
        nxt = self.byt.get(c["t"] + BAR)
        if nxt is None or d == 0:
            return None
        e = nxt["o"]
        t0 = c["t"] + BAR
        i0 = int(np.searchsorted(self.s, t0))
        i1 = int(np.searchsorted(self.s, t0 + TIMEOUT))
        if i1 <= i0:
            return None
        hi, lo = self.hi[i0:i1], self.lo[i0:i1]
        if d > 0:
            win, loss = hi - e >= tp, e - lo >= sl
        else:
            win, loss = e - lo >= tp, hi - e >= sl
        iw = int(np.argmax(win)) if win.any() else 10 ** 9
        il = int(np.argmax(loss)) if loss.any() else 10 ** 9
        if il <= iw and il < 10 ** 9:
            return -sl
        if iw < 10 ** 9:
            return tp
        return d * (self.last[i1 - 1] - e)


# ---------------------------------------------------------------- filtros y estrategias
FILTERS = {
    "flecha = patrón": lambda c, d: c["d_pat"] != 0 and c["d_arrow"] == c["d_pat"],
    "delta a favor": lambda c, d: c["delta"] * d > 0,
    "delta a favor ≥ 0,08": lambda c, d: c["delta"] * d >= 0.08,
    "delta a favor ≥ 0,15": lambda c, d: c["delta"] * d >= 0.15,
    "cierre fuerte (CLV)": lambda c, d: (c["clv"] >= 0.7) if d > 0 else (c["clv"] <= 0.3),
    "volumen relativo ≥ 1,3": lambda c, d: c["rvol"] >= 1.3,
    "rango normal (0,6–2,2 ATR)": lambda c, d: 0.6 <= c["atr"] <= 2.2,
    "POC marcado (≥ 2× promedio)": lambda c, d: c["prom"] >= 2,
    "sesión Londres/NY (7–16 UTC)": lambda c, d: 7 <= c["hour"] < 16,
}

BASES = {
    "A · flecha ≥90 %, a favor de la flecha": (lambda c: c["big"] >= 90, lambda c: c["d_arrow"]),
    "B · flecha ≥90 % + Bien, a favor de la vela": (lambda c: c["big"] >= 90 and c["verdict"] == "Bien", lambda c: c["d_color"]),
    "C · flecha ≥80 %, a favor de la flecha": (lambda c: c["big"] >= 80, lambda c: c["d_arrow"]),
    "D · todas las «Bien», a favor de la vela": (lambda c: c["verdict"] == "Bien", lambda c: c["d_color"]),
    "E · solo delta (|delta| ≥ 0,10), a favor del delta": (lambda c: abs(c["delta"]) >= 0.10, lambda c: 1 if c["delta"] > 0 else -1),
}


def evaluate(sim, cs, split_t, tp, sl):
    rows = []
    cache = {}

    def res(c, d):
        k = (c["t"], d)
        if k not in cache:
            cache[k] = sim.trade(c, d, tp, sl)
        return cache[k]

    def summarize(sel):
        part = {"IS": [], "OOS": []}
        for c, d in sel:
            r = res(c, d)
            if r is None:
                continue
            part["IS" if c["t"] < split_t else "OOS"].append(r - COSTO)
        out = {}
        for k, v in part.items():
            n = len(v)
            out[k] = {"n": n, "win": sum(1 for x in v if x > 0) / n if n else float("nan"),
                      "exp": sum(v) / n if n else float("nan"), "tot": sum(v)}
        return out

    # referencia: velas al azar con dirección al azar (promedio de ambas direcciones)
    allc = [c for c in cs]
    ref = summarize([(c, 1) for c in allc] + [(c, -1) for c in allc])
    rows.append(("Azar: cualquier vela, cualquier dirección", "", ref))

    for bname, (bf, bd) in BASES.items():
        base = [(c, bd(c)) for c in cs if bf(c) and bd(c) != 0]
        rows.append((bname, "(sin filtro)", summarize(base)))
        for fname, ff in FILTERS.items():
            rows.append((bname, "+ " + fname, summarize([(c, d) for c, d in base if ff(c, d)])))
        if bname.startswith(("A", "B")):
            names = list(FILTERS)
            for i in range(len(names)):
                for j in range(i + 1, len(names)):
                    f1, f2 = FILTERS[names[i]], FILTERS[names[j]]
                    rows.append((bname, "+ " + names[i] + " + " + names[j],
                                 summarize([(c, d) for c, d in base if f1(c, d) and f2(c, d)])))
    return rows


def fmt(r):
    def cell(p):
        if not p["n"]:
            return "—", "—", "—"
        return str(p["n"]), f"{p['win'] * 100:.0f} %", f"{p['exp']:+.2f}"
    a, b = cell(r["IS"]), cell(r["OOS"])
    return a + b


def table(rows, only=None):
    h = ["| Señal | Filtro | Casos (elección) | Ganadoras | USD por operación | Casos (confirmación) | Ganadoras | USD por operación |",
         "|---|---|---:|---:|---:|---:|---:|---:|"]
    for b, f, r in rows:
        if only and not only(b, f, r):
            continue
        h.append(f"| {b} | {f} | " + " | ".join(fmt(r)) + " |")
    return "\n".join(h)


def main():
    os.makedirs(OUT, exist_ok=True)
    cs, path = load()
    features(cs)
    sim = Sim(path, cs)
    t0, t1 = cs[0]["t"], cs[-1]["t"]
    split_t = t0 + (t1 - t0) * 2 // 3
    md = [f"# Prueba de filtros · Binance XAUUSDT · M15 · últimos {DAYS} días", "",
          f"Generado: {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} · {len(cs)} velas · "
          f"elección: {datetime.fromtimestamp(t0, timezone.utc):%d/%m} a {datetime.fromtimestamp(split_t, timezone.utc):%d/%m} · "
          f"confirmación: {datetime.fromtimestamp(split_t, timezone.utc):%d/%m} a {datetime.fromtimestamp(t1, timezone.utc):%d/%m} · costo {COSTO:.2f} USD por operación", "",
          "Entra en la apertura de la vela siguiente a la señal y cierra en el objetivo o en el stop, lo que toque primero "
          "(segundo a segundo), o a las 4 horas. Lote 0,01. **USD por operación** ya descuenta el costo. "
          "Con +10/−10 y costo 0,40 hace falta ganar más del 52 % para no perder. "
          "Un filtro vale la pena solo si mejora **en las dos columnas**: la de elección y la de confirmación (datos que no se usaron para elegir). "
          "Las operaciones pueden superponerse (no se respeta \"una a la vez\").", ""]
    csv_cols = ["t", "o", "h", "l", "c", "vol", "delta", "clv", "rvol", "atr", "prom", "hour", "up", "down", "shape", "side", "verdict"]
    with open(f"{OUT}/velas_filtros.csv", "w", encoding="utf-8") as f:
        f.write(",".join(csv_cols) + "\n")
        for c in cs:
            f.write(",".join(f"{c[k]:.4f}" if isinstance(c[k], float) else str(c[k]) for k in csv_cols) + "\n")

    for tp, sl in ((10, 10), (20, 10)):
        rows = evaluate(sim, cs, split_t, tp, sl)
        md += [f"## Objetivo +{tp} / stop −{sl}", "", "### Cada señal con un filtro", "",
               table(rows, lambda b, f, r: f == "" or f == "(sin filtro)" or f.count(" + ") == 0), ""]
        combos = [x for x in rows if x[1].count(" + ") == 1 and x[2]["IS"]["n"] >= 25]
        combos.sort(key=lambda x: -x[2]["IS"]["exp"])
        md += ["### Las 12 mejores combinaciones de dos filtros (elegidas por la columna de elección, con al menos 25 casos)", "",
               table(combos[:12]), ""]
        log(f"listo +{tp}/-{sl}")
    with open(f"{OUT}/filtros.md", "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    log("\n".join(md))


if __name__ == "__main__":
    main()
