"""
Señal "Tendencia" (EN PRUEBA): contexto + lugar + agresión, inspirada en Fabio Valentini.

  1. Contexto: impulso de 2 ATR (M15) o más que supera el extremo del impulso anterior del mismo lado.
  2. Lugar: nodo de menor volumen del perfil de ese impulso (entre el 20 y el 80 % del tramo).
  3. Agresión: el precio vuelve al nivel y, dentro de 30 minutos, un minuto cierra a favor con delta y
     órdenes grandes a favor, y con más órdenes grandes que el 90 % de los minutos del último día.
  4. Entrada en el minuto siguiente, stop detrás del retroceso, objetivo 2,5 veces el riesgo.

Reglas congeladas el 27/12/2026 (rama "estudio", backtest/modelo_tendencia.py): no cambiarlas, para que
lo que se registre desde esa fecha sirva como prueba con datos nuevos.
"""
import csv, json, math, os, threading, time
from datetime import datetime, timezone, timedelta

try:
    from zoneinfo import ZoneInfo
    NY = ZoneInfo("America/New_York")
except Exception:
    NY = timezone(timedelta(hours=-5))

KZ, OBJ, VENTANA, CUANTIL, GUARDA = 2, 2.5, 30, .9, 4 * 1440      # GUARDA: minutos que se conservan


def abierto(t):
    """Oro abierto en el bróker: domingo 18 h a viernes 17 h de Nueva York, con pausa diaria de 17 a 18."""
    d = datetime.fromtimestamp(t, NY); m, w = d.hour * 60 + d.minute, d.weekday()
    return not (w == 5 or (w == 6 and m < 1080) or (w == 4 and m >= 1020) or 1020 <= m < 1080)


def cuantil(v, q):
    s = sorted(v); x = (len(s) - 1) * q; i = int(x)
    return s[i] + (s[min(i + 1, len(s) - 1)] - s[i]) * (x - i)


class Tendencia:
    """Procesa minutos cerrados. al_senal(op) y al_resultado(op) se llaman con cada operación."""
    def __init__(self, al_senal=lambda op: None, al_resultado=lambda op: None):
        self.al_senal, self.al_resultado = al_senal, al_resultado
        self.min = {}            # t -> [o, h, l, c, bb+bs, {nivel: volumen}]
        self.t = None            # último minuto procesado
        self.barras, self.m15 = [], None         # rangos M15 cerrados y barra en curso [b, h, l]
        self.di, self.ext, self.piv = 1, None, None
        self.usado, self.ultimo = None, {1: None, -1: None}
        self.armado, self.pend, self.op, self.n = None, None, None, 0

    # ---- un minuto cerrado (en orden); rellena los minutos sin operaciones
    def minuto(self, t, o, h, l, c, v, buy, bb, bs, niv):
        if self.t is not None:
            if t <= self.t: return
            u = self.t + 60
            while u < t:
                p = self.min[self.t][3]; self._paso(u, p, p, p, p, 0, 0, 0, 0, {}); u += 60
        self._paso(t, o, h, l, c, v, buy, bb, bs, niv)

    def _paso(self, t, o, h, l, c, v, buy, bb, bs, niv):
        M = self.min; M[t] = [o, h, l, c, bb + bs, niv]; self.t = t; self.n += 1
        if self.n > GUARDA: M.pop(t - GUARDA * 60, None)
        b = t // 900
        if self.m15 is None: self.m15 = [b, h, l]
        elif b != self.m15[0]:
            self.barras = (self.barras + [self.m15[1] - self.m15[2]])[-14:]; self.m15 = [b, h, l]
        else: self.m15[1] = max(self.m15[1], h); self.m15[2] = min(self.m15[2], l)
        if self.ext is None: self.ext = self.piv = t
        self._seguir(t, o, h, l, c)
        di = self.di; H = lambda x: self._m(x)[1]; L = lambda x: self._m(x)[2]
        if (h >= H(self.ext)) if di > 0 else (l <= L(self.ext)): self.ext = t; self.armado = None
        if len(self.barras) < 14: return
        a = sum(self.barras) / 14; ext, piv = self.ext, self.piv
        back = (H(ext) - l) if di > 0 else (h - L(ext)); size = (H(ext) - L(piv)) if di > 0 else (H(piv) - L(ext))
        if self.armado is None and ext != self.usado and back >= .5 * a and size >= KZ * a and ext - piv >= 300:
            self.usado = ext; q = self.ultimo[di]
            if q is not None and ((H(ext) > q) if di > 0 else (L(ext) < q)):
                lv = self._nodo(piv, ext)
                if lv is not None: self.armado = {"lv": lv, "toque": None, "x": None}
        ar = self.armado
        if ar and self.op is None and self.pend is None:
            lv = ar["lv"]
            if ar["toque"] is None and ((l <= lv) if di > 0 else (h >= lv)): ar["toque"] = t; ar["x"] = l if di > 0 else h
            if ar["toque"] is not None:
                ar["x"] = min(ar["x"], l) if di > 0 else max(ar["x"], h)
                if t - ar["toque"] > VENTANA * 60: self.armado = None
                elif abierto(t) and abierto(t + 60) and di * (bb - bs) > 0 and di * (2 * buy - v) > 0 and di * (c - o) > 0 \
                        and di * (c - lv) > 0 and self._inusual(bb + bs):
                    sl = ar["x"] - di * max(.15 * a, .5); self.armado = None
                    if di * (c - sl) > .5:
                        self.pend = {"t": t, "dir": di, "nivel": round(lv, 2), "stop": round(sl, 2), "precio": c,
                                     "objetivo": round(c + OBJ * (c - sl), 2)}
                        self.al_senal(dict(self.pend))
        if back >= max(KZ * .7, 1) * a and self.ext != t:
            self.ultimo[di] = H(ext) if di > 0 else L(ext); self.piv = ext; self.di = di = -di; self.armado = None
            ts = [x for x in range(ext, t + 60, 60) if x in M]
            self.ext = max(ts, key=lambda x: (M[x][1], -x)) if di > 0 else min(ts, key=lambda x: (M[x][2], x))

    def _m(self, t): return self.min.get(t) or self.min[min(self.min)]

    def _inusual(self, x):
        d = [self.min[k][4] for k in range(self.t - 1439 * 60, self.t + 60, 60) if k in self.min]
        return len(d) >= 300 and x >= cuantil(d, CUANTIL)

    def _nodo(self, a, b):
        p = {}
        for t in range(a, b + 60, 60):
            for k, q in (self.min[t][5] if t in self.min else {}).items(): p[k] = p.get(k, 0) + q
        if not p: return None
        lo = min(p); n = max(p) - lo + 1
        if n < 10: return None
        v = [0.0] + [p.get(lo + i, 0) for i in range(n)] + [0.0]
        w = [.25 * v[i] + .5 * v[i + 1] + .25 * v[i + 2] for i in range(n)]
        x0 = int(n * .2); x1 = max(int(n * .8), x0 + 1); j = min(range(x0, x1), key=lambda i: w[i])
        return (lo + j) / 2 + .25 if w[j] < .6 * sum(w) / n else None

    # ---- seguimiento de la operación (stop primero si en el mismo minuto tocó los dos)
    def _seguir(self, t, o, h, l, c):
        if self.pend:
            e = self.pend; self.pend = None; d = e["dir"]; r = d * (o - e["stop"])
            if r <= .5: return
            self.op = {**e, "entrada": o, "objetivo": round(o + d * OBJ * r, 2), "riesgo": round(r, 2), "t0": t}
        e = self.op
        if not e: return
        d = e["dir"]; res = None
        if (l <= e["stop"]) if d > 0 else (h >= e["stop"]): res, p = "stop", e["stop"]
        elif (h >= e["objetivo"]) if d > 0 else (l <= e["objetivo"]): res, p = "objetivo", e["objetivo"]
        elif not abierto(t + 60): res, p = "cierre", c
        if res:
            e.update(resultado=res, salida=p, usd=round(d * (p - e["entrada"]) - .4, 2), minutos=(t - e["t0"]) // 60)
            self.op = None; self.al_resultado(dict(e))

    # ---- estado a disco
    CAMPOS = "t barras m15 di ext piv usado armado pend op n".split()
    def estado(self):
        return {**{k: getattr(self, k) for k in self.CAMPOS}, "ultimo": [self.ultimo[1], self.ultimo[-1]],
                "min": [[t, *m[:5], list(m[5].items())] for t, m in self.min.items()]}
    def cargar(self, d):
        for k in self.CAMPOS: setattr(self, k, d[k])
        self.ultimo = {1: d["ultimo"][0], -1: d["ultimo"][1]}
        self.min = {m[0]: [*m[1:6], {k: q for k, q in m[6]}] for m in d["min"]}


class Vigia:
    """Une el modelo con el flujo de operaciones: arma los minutos, carga el historial y avisa."""
    COLS = ["fecha", "operacion", "nivel", "entrada", "stop", "objetivo", "riesgo", "resultado", "salida", "usd_001", "minutos"]

    def __init__(self, cfg, A):
        self.cfg, self.A = cfg, A
        base = os.path.dirname(cfg["_path"])
        self.f_estado, self.f_reg = os.path.join(base, "tendencia_estado.json"), os.path.join(base, "registro_tendencia.csv")
        self.m = Tendencia(self._senal, self._resultado)
        self.id = None; self.cur = None; self.dia = None; self.tam = {}; self.grande = None
        self.listo = False; self.cola = []; self.lock = threading.Lock(); self.guardado = time.time(); self.vivo_desde = time.time()
        try:
            with open(self.f_estado, encoding="utf-8") as f: d = json.load(f)
            if time.time() - d["cur"][0] < 36 * 3600:
                self.m.cargar(d["modelo"]); self.id, self.dia, self.grande = d["id"], d["dia"], d["grande"]
                self.tam = {float(k): n for k, n in d["tam"]}; c = d["cur"]; self.cur = [*c[:9], {k: q for k, q in c[9]}]
        except FileNotFoundError: pass
        except Exception as e: A.log("Tendencia: no se pudo leer el estado guardado:", repr(e))

    # ---- operaciones en vivo: hasta que termine la carga quedan en cola
    def operacion(self, i, t, p, q, vend):
        if not self.listo:
            with self.lock:
                if not self.listo: self.cola.append((i, t, p, q, vend)); return
        self._op(i, t, p, q, vend)

    def _op(self, i, t, p, q, vend):
        if self.id is not None and i <= self.id: return
        self.id = i; d = int(t // 86400); mt = int(t // 60) * 60
        if d != self.dia:
            if self.tam: self.grande = self._p99()
            self.dia = d; self.tam = {}
        self.tam[q] = self.tam.get(q, 0) + 1
        if self.cur and mt > self.cur[0]: self._cerrar()
        if self.cur is None: self.cur = [mt, p, p, p, p, 0.0, 0.0, 0.0, 0.0, {}]
        c = self.cur; c[2] = max(c[2], p); c[3] = min(c[3], p); c[4] = p; c[5] += q
        if not vend: c[6] += q
        if self.grande is not None and q >= self.grande: c[8 if vend else 7] += q
        k = math.floor(p * 2 + 1e-6); c[9][k] = c[9].get(k, 0) + q

    def _cerrar(self):
        c = self.cur; self.cur = None; self.m.minuto(*c)

    def _p99(self):
        n = sum(self.tam.values()); x = (n - 1) * .99; i = int(x); ac = 0; a = b = None
        for q in sorted(self.tam):
            ac += self.tam[q]
            if a is None and ac > i: a = q
            if ac > min(i + 1, n - 1): b = q; break
        return a + (b - a) * (x - i)

    # ---- reloj (1 por segundo)
    def tic(self, conectado):
        if not self.listo: return
        if conectado and self.cur and time.time() > self.cur[0] + 63: self._cerrar()
        if time.time() - self.guardado > 600: self.guardar()

    def guardar(self):
        self.guardado = time.time()
        if not (self.listo and self.cur): return
        c = self.cur
        d = {"modelo": self.m.estado(), "id": self.id, "dia": self.dia, "grande": self.grande, "tam": list(self.tam.items()),
             "cur": [*c[:9], list(c[9].items())]}
        with open(self.f_estado + ".tmp", "w", encoding="utf-8") as f: json.dump(d, f)
        os.replace(self.f_estado + ".tmp", self.f_estado)

    # ---- historial: desde lo guardado, o desde el comienzo del día anterior (UTC). Corre en un hilo aparte.
    def cargar_historial(self, pausa=.6):
        A = self.A; url = f"{A.REST}/aggTrades?symbol={self.cfg['simbolo']}"
        try:
            if self.id is None:
                ini = (int(time.time() // 86400) - 1) * 86400
                fid = A.http_json(f"{url}&startTime={ini * 1000}&endTime={(ini + 3600) * 1000}&limit=1")[0]["a"]
                A.log("Tendencia: cargando el historial desde ayer (puede tardar unos 15 minutos)")
            else: fid = self.id + 1
            n = err = 0
            while True:
                with self.lock:
                    if self.cola and fid >= self.cola[0][0]: break
                try: pag = A.http_json(f"{url}&fromId={fid}&limit=1000"); err = 0
                except Exception as e:
                    err += 1
                    if err > 8: raise
                    A.log("Tendencia: reintento de historial:", repr(e)); time.sleep(10 * err); continue
                if not pag: time.sleep(2); continue
                for x in pag: self._op(x["a"], x["T"] / 1000, float(x["p"]), float(x["q"]), x["m"])
                fid = pag[-1]["a"] + 1; n += len(pag); time.sleep(pausa if len(pag) == 1000 else 2)
            with self.lock:
                for x in self.cola: self._op(*x)
                self.cola = []; self.listo = True; self.vivo_desde = time.time()
            A.log(f"Tendencia: lista ({n} operaciones de historial)"); self.guardar()
        except Exception as e:
            A.log("Tendencia: no se pudo cargar el historial, la señal queda apagada:", repr(e))

    # ---- avisos (lo que ocurrió mientras se cargaba el historial no se avisa ni se registra)
    def _senal(self, s):
        if not self.listo or time.time() - s["t"] > 180: return
        A, c = self.A, self.cfg; r = abs(s["precio"] - s["stop"]); orden = "COMPRAR" if s["dir"] > 0 else "VENDER"
        A.log(f"TENDENCIA: {orden} · {A.precio(c, s['precio'])} · stop {A.precio(c, s['stop'])} · objetivo {A.precio(c, s['objetivo'])}")
        if c.get("pausado") or not c.get("tendencia", True): return
        A.aviso(c, f"{orden} · TENDENCIA (en prueba) · {c['simbolo']}",
                f"Entrada {A.precio(c, s['precio'])} · Stop {A.precio(c, s['stop'])} · Objetivo {A.precio(c, s['objetivo'])}. "
                f"Con 0,01 lote arriesga {r:.1f} USD para ganar {r * OBJ:.1f}. En la prueba acertó 1 de cada 3.", 5,
                ["green_circle" if s["dir"] > 0 else "red_circle"])

    def _resultado(self, e):
        if not self.listo or e["t"] < self.vivo_desde - 60: return
        A, c = self.A, self.cfg; op = "compra" if e["dir"] > 0 else "venta"; nuevo = not os.path.exists(self.f_reg)
        with open(self.f_reg, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if nuevo: w.writerow(self.COLS)
            w.writerow([f"{A.local(e['t0']):%Y-%m-%d %H:%M}", op, e["nivel"], e["entrada"], e["stop"], e["objetivo"], e["riesgo"],
                        e["resultado"], e["salida"], e["usd"], e["minutos"]])
        nom = {"objetivo": "OBJETIVO", "stop": "STOP", "cierre": "cerró el mercado"}[e["resultado"]]
        n, g, u = self.resumen()
        A.log(f"TENDENCIA resultado {op}: {nom} · {e['usd']:+.2f} USD")
        if c.get("avisar_resultado") and c.get("tendencia", True) and not c.get("pausado"):
            A.aviso(c, f"Resultado TENDENCIA {op.upper()}: {nom} ({e['usd']:+.1f} USD)",
                    f"Con 0,01 lote, costo incluido · {e['minutos']} min. Acumulado: {g} ganadas de {n}, {u:+.1f} USD.", 3,
                    ["white_check_mark" if e["usd"] > 0 else "x"])

    def filas(self):
        try:
            with open(self.f_reg, encoding="utf-8") as f: return list(csv.DictReader(f))
        except FileNotFoundError: return []

    def resumen(self):
        u = [float(r["usd_001"]) for r in self.filas()]
        return len(u), sum(x > 0 for x in u), sum(u)

    def texto(self):
        A, c, m = self.A, self.cfg, self.m
        if not self.listo: return "🧭 Tendencia\nCargando el historial… (la primera vez tarda unos 15 minutos)"
        L = ["🧭 Tendencia (en prueba)", "Avisos: " + ("activados" if c.get("tendencia", True) else "apagados")]
        if m.op:
            e = m.op; L.append(f"Abierta: {'COMPRA' if e['dir'] > 0 else 'VENTA'} {A.precio(c, e['entrada'])} · stop {A.precio(c, e['stop'])} · objetivo {A.precio(c, e['objetivo'])}")
        elif m.armado: L.append(f"Esperando: nivel {A.precio(c, m.armado['lv'])} para {'COMPRAR' if m.di > 0 else 'VENDER'}, si aparecen órdenes grandes a favor")
        else: L.append("Sin nivel activo: impulso " + ("alcista" if m.di > 0 else "bajista") + " en curso")
        if not abierto(time.time()): L.append("Oro cerrado en el bróker: no avisa")
        n, g, u = self.resumen()
        L.append(f"Registro: {g} ganadas de {n} · {u:+.1f} USD con 0,01 lote" if n else "Registro: todavía sin operaciones")
        for r in self.filas()[-8:][::-1]: L.append(f"{r['fecha'][8:10]}/{r['fecha'][5:7]} {r['fecha'][11:]} {r['operacion'].upper()} → {r['resultado']} {float(r['usd_001']):+.1f}")
        return "\n".join(L)
