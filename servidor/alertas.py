#!/usr/bin/env python3
"""
Alertas de Volumen XAUUSD sin la página abierta.

Hace lo mismo que la alerta al cierre de https://cbertol0.github.io/volumen-xauusd/
pero corriendo en un servidor las 24 horas:

  1. Recibe en vivo cada operación de Binance Futuros (XAUUSDT por defecto).
  2. Arma la vela (M15 por defecto) con su perfil de volumen por precio.
  3. Al cerrar la vela calcula ▲/▼ %, patrón P/b/D y "Bien"/"Cuidado"
     exactamente como la página (sin redondeo, medido por volumen negociado).
  4. Si cumple el umbral y los filtros de config.json, manda el aviso por ntfy
     con COMPRAR o VENDER.
  5. Sigue la operación desde la apertura de la vela siguiente y anota qué tocó
     primero, +objetivo o −objetivo (hasta 4 horas). Lo guarda en registro.csv
     y, si está activado, manda un segundo aviso con el resultado.
  6. Si deja de recibir datos por más de 5 minutos, avisa al celular.

Uso:
  python3 alertas.py              corre (Ctrl+C para cortar)
  python3 alertas.py --probar     manda una notificación de prueba y sale
  python3 alertas.py --config otra.json

Necesita Python 3.8 o más nuevo y el paquete "websockets"
(Ubuntu: sudo apt install python3-websockets).
"""
import asyncio, csv, json, math, os, signal, sys, time, urllib.parse, urllib.request
from collections import deque
from datetime import datetime, timezone

AQUI = os.path.dirname(os.path.abspath(__file__))

DEFAULTS = {
    "tema_ntfy": "",
    "servidor_ntfy": "https://ntfy.sh",
    "simbolo": "XAUUSDT",
    "temporalidad_min": 15,
    "umbral": 90,
    "solo_bien": True,
    "flecha_y_senal_coinciden": False,
    "solo_horario_londres_ny": True,
    "objetivo_usd": 10,
    "ajuste_broker": 0,
    "avisar_resultado": True,
    "registro": "registro.csv",
    "zona_horaria": "America/Argentina/Buenos_Aires",
    "telegram_token": "",        # token del bot (de @BotFather); vacío = sin Telegram
    "telegram_chat_id": 0,       # tu chat; el bot solo le responde a este
    "pausado": False,            # con el bot: alertas en pausa (se evalúa igual, no avisa)
    "alertas_volumen": True,     # avisos de la señal de volumen de la vela (▲/▼)
    "tendencia": True,           # avisos de la señal "Tendencia" (en prueba); se registra siempre
}
ZONA = None                      # se fija al cargar la configuración

WS_URL = "wss://fstream.binance.com/market/ws/{sym}@aggTrade"
REST = "https://fapi.binance.com/fapi/v1"
SIN_DATOS_SEG = 300          # aviso si no llegan operaciones por 5 minutos
SEGUIMIENTO_SEG = 4 * 3600   # hasta cuándo se sigue una operación


def ahora():
    return datetime.now(ZONA) if ZONA else datetime.now()


def local(t):
    return datetime.fromtimestamp(t, ZONA) if ZONA else datetime.fromtimestamp(t)


def log(*a):
    print(ahora().strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)


def cargar_config(path):
    cfg = dict(DEFAULTS)
    with open(path, encoding="utf-8") as f:
        cfg.update(json.load(f))
    if not cfg["tema_ntfy"]:
        sys.exit("Falta 'tema_ntfy' en " + path)
    global ZONA
    try:
        from zoneinfo import ZoneInfo
        ZONA = ZoneInfo(cfg["zona_horaria"])
    except Exception as e:
        print("Zona horaria no disponible, uso la del servidor:", repr(e))
    cfg["_path"] = os.path.abspath(path)
    # Credenciales de Telegram en un archivo aparte (así subir config.json no las borra)
    cfg["_tg_path"] = os.path.join(os.path.dirname(cfg["_path"]), "telegram.json")
    if os.path.exists(cfg["_tg_path"]):
        with open(cfg["_tg_path"], encoding="utf-8") as f:
            cfg.update({k: v for k, v in json.load(f).items() if k in ("telegram_token", "telegram_chat_id")})
    cfg["simbolo"] = cfg["simbolo"].upper()
    cfg["bar"] = int(cfg["temporalidad_min"]) * 60
    if not os.path.isabs(cfg["registro"]):
        cfg["registro"] = os.path.join(os.path.dirname(os.path.abspath(path)), cfg["registro"])
    return cfg


def guardar_config(cfg, claves):
    """Guarda en config.json solo las claves indicadas, respetando el resto del archivo."""
    with open(cfg["_path"], encoding="utf-8") as f:
        actual = json.load(f)
    for k in claves:
        actual[k] = cfg[k]
    tmp = cfg["_path"] + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(actual, f, ensure_ascii=False, indent=2)
    os.replace(tmp, cfg["_path"])


# ======================================================================= cálculo
# Copia del cálculo de index.html (levelsOf, analyze, pattern, strength).

def js_round(x):
    """Como Number(x.toFixed()) de JavaScript para valores positivos."""
    return int(math.floor(x + 0.5))


class Vela:
    __slots__ = ("t", "o", "h", "l", "c", "vol", "buy", "sell", "lv", "n")

    def __init__(self, t, p):
        self.t, self.o, self.h, self.l, self.c = t, p, p, p, p
        self.vol = self.buy = self.sell = 0.0
        self.lv = {}
        self.n = 0

    def agregar(self, p, q, vendedor):
        if p > self.h: self.h = p
        if p < self.l: self.l = p
        self.c = p
        self.vol += q
        self.lv[p] = self.lv.get(p, 0.0) + q
        if vendedor: self.sell += q
        else: self.buy += q
        self.n += 1


def analizar(v):
    """Devuelve el mismo resultado que analyze() + strength() de la página."""
    if not v.lv:
        return None
    lv = sorted(v.lv.items(), key=lambda x: -x[0])          # de mayor a menor precio
    mx, idx = 0.0, 0
    for i, (_, q) in enumerate(lv):
        if q >= mx:                                         # en empate gana el precio más bajo
            mx, idx = q, i
    poc = lv[idx][0]
    pct = js_round(idx * 100 / len(lv))
    color = "red" if v.c < v.o else "green" if v.c > v.o else "grey"
    if color == "red":
        d = "0" if pct == 50 else "down"; pct = 100 - pct
    elif color == "green":
        d = "0" if pct == 50 else "up"
    else:
        d = "0"
    if d == "up": up, down = pct, 100 - pct
    elif d == "down": up, down = 100 - pct, pct
    else: up, down = pct, pct
    # patrón
    pos = idx / (len(lv) - 1) if len(lv) > 1 else 0.5
    shape = "P" if pos < 1 / 3 else "b" if pos > 2 / 3 else "D"
    col = "up" if v.c > v.o else "down" if v.c < v.o else "flat"
    side = "buy" if v.c > poc else "sell" if v.c < poc else "none"
    if shape == "D":
        side = "none"
    verdict = "" if side == "none" or col == "flat" else ("Bien" if (side == "buy") == (col == "up") else "Cuidado")
    flecha, val = ("▲", up) if up >= down else ("▼", down)
    return {"poc": poc, "up": up, "down": down, "shape": shape, "side": side, "verdict": verdict,
            "flecha": flecha, "val": val,
            "sig": "COMPRA" if side == "buy" else "VENTA" if side == "sell" else "sin señal"}


def en_horario(t):
    h = datetime.fromtimestamp(t, timezone.utc).hour
    return 7 <= h < 16                                      # Londres + Nueva York (4 a 13 h de Argentina)


def cumple(cfg, v, a):
    if not a or a["val"] < cfg["umbral"]:
        return False
    if cfg["solo_bien"] and a["verdict"] != "Bien":
        return False
    if cfg["flecha_y_senal_coinciden"] and not ((a["flecha"] == "▲" and a["side"] == "buy") or (a["flecha"] == "▼" and a["side"] == "sell")):
        return False
    if cfg["solo_horario_londres_ny"] and not en_horario(v.t):
        return False
    return True


def direccion(cfg, a):
    """Igual que la columna "Operación" de la página."""
    if (cfg["solo_bien"] or cfg["flecha_y_senal_coinciden"]) and a["side"] != "none":
        return 1 if a["side"] == "buy" else -1
    return 1 if a["flecha"] == "▲" else -1


# ======================================================================= red
def http_json(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "volxau-alertas"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def ntfy(cfg, titulo, mensaje, prioridad=5, tags=None):
    cuerpo = json.dumps({"topic": cfg["tema_ntfy"], "title": titulo, "message": mensaje, "priority": prioridad,
                         "tags": tags or ["bell"], "click": "https://cbertol0.github.io/volumen-xauusd/"}).encode()
    for intento in range(3):
        try:
            req = urllib.request.Request(cfg["servidor_ntfy"].rstrip("/") + "/", data=cuerpo, method="POST",
                                         headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=15).read()
            return True
        except Exception as e:
            log("ntfy falló:", repr(e))
            time.sleep(2 + intento * 3)
    return False


TELEGRAM = None                  # se fija en principal() si hay token
VIGIA = None                     # señal Tendencia, para guardar su estado al salir


def aviso(cfg, titulo, mensaje, prioridad=5, tags=None):
    """Manda el aviso por ntfy y, si está configurado, también por Telegram."""
    ok = ntfy(cfg, titulo, mensaje, prioridad, tags)
    if TELEGRAM:
        TELEGRAM.enviar_aviso(titulo, mensaje, prioridad)
    return ok


def precio(cfg, p):
    return f"{p + cfg['ajuste_broker']:.2f}"


def hhmm(t):
    return local(t).strftime("%H:%M")


def rango(t, bar):
    """Vela como rango de horas: 20:00–20:15 (empieza–termina)."""
    return f"{hhmm(t)}–{hhmm(t + bar)}"


# ======================================================================= motor
class Motor:
    def __init__(self, cfg):
        self.cfg = cfg
        self.bar = cfg["bar"]
        self.vela = None                 # vela en curso
        self.evaluada = 0                # inicio de la última vela evaluada
        self.ultimo_id = None            # último id de operación procesado
        self.ultimo_dato = time.time()
        self.avisado_sin_datos = False
        self.vols = deque(maxlen=20)     # volumen de las últimas velas cerradas (para volumen relativo)
        self.seguimiento = []            # operaciones abiertas en seguimiento
        self.primera_vela = True         # la vela en curso al arrancar puede estar incompleta
        self.conectado = False           # en vivo y sin huecos pendientes: recién ahí el reloj puede cerrar velas
        self.inicio = time.time()
        self.ultimas = deque(maxlen=12)  # últimas velas cerradas (texto), para el bot
        self.alertas = deque(maxlen=50)  # (inicio de vela, título) de las alertas mandadas
        self.tend = None                 # señal "Tendencia" (tendencia.Vigia)

    # ---------- operaciones
    def operacion(self, aid, t, p, q, vendedor):
        if self.ultimo_id is not None and aid <= self.ultimo_id:
            return
        self.ultimo_id = aid
        self.ultimo_dato = time.time()
        if self.avisado_sin_datos:
            self.avisado_sin_datos = False
            log("Vuelven a llegar datos")
            aviso(self.cfg, "Volumen XAUUSD · datos restablecidos", "Vuelven a llegar operaciones de Binance.", 3, ["white_check_mark"])
        b = int(t // self.bar) * self.bar
        if self.vela is None:
            self.vela = Vela(b, p)
        elif b > self.vela.t:
            self.cerrar(self.vela)
            self.vela = Vela(b, p)
        self.vela.agregar(p, q, vendedor)
        self.seguir(t, p)
        if self.tend:
            try:
                self.tend.operacion(aid, t, p, q, vendedor)
            except Exception as e:           # un error acá nunca frena las alertas de siempre
                log("Tendencia apagada por un error:", repr(e))
                self.tend = None

    # ---------- cierre de vela
    def cerrar(self, v):
        if v.t <= self.evaluada:
            return
        self.evaluada = v.t
        completa = not self.primera_vela
        self.primera_vela = False
        rvol = None
        if len(self.vols) >= 5:
            prom = sum(self.vols) / len(self.vols)
            rvol = round(v.vol / prom, 2) if prom else None
        self.vols.append(v.vol)
        a = analizar(v)
        if not a:
            return
        txt = f"{a['flecha']} {a['val']} % · {a['shape']} {a['sig']}" + (f" ({a['verdict']})" if a["verdict"] else "")
        linea = f"{rango(v.t, self.bar)}: {txt} · cierre {precio(self.cfg, v.c)}"
        log(f"Cerró vela {linea} · {v.n} operaciones" + ("" if completa else " · (incompleta, no se evalúa)"))
        if not completa or not cumple(self.cfg, v, a):
            self.ultimas.append(linea)
            return
        if self.cfg.get("pausado"):
            self.ultimas.append(linea + " · (alerta en pausa)")
            log("Alerta no enviada: las alertas están en pausa")
            return
        if not self.cfg.get("alertas_volumen", True):
            self.ultimas.append(linea + " · (aviso apagado)")
            return
        self.ultimas.append(linea + " · 🔔")
        d = direccion(self.cfg, a)
        rng = v.h - v.l
        delta = round((v.buy - v.sell) / v.vol, 3) if v.vol else None
        clv = round((v.c - v.l) / rng, 2) if rng > 0 else 0.5
        orden = "COMPRAR" if d > 0 else "VENDER"
        tf = f"M{self.bar // 60}" if self.bar < 3600 else f"H{self.bar // 3600}"
        titulo = f"{orden} · {self.cfg['simbolo']} {tf} · {a['flecha']} {a['val']} %" + (" ✓" if a["verdict"] == "Bien" else "")
        msg = f"Cerró la vela {rango(v.t, self.bar)} con {txt} · cierre {precio(self.cfg, v.c)}"
        log("ALERTA:", titulo)
        self.alertas.append((v.t, titulo))
        aviso(self.cfg, titulo, msg, 5, ["green_circle" if d > 0 else "red_circle"])
        self.seguimiento.append({
            "fecha": ahora().strftime("%Y-%m-%d %H:%M:%S"), "vela": local(v.t).strftime("%Y-%m-%d ") + rango(v.t, self.bar),
            "t0": v.t + self.bar, "flecha": a["flecha"], "porcentaje": a["val"], "forma": a["shape"], "senal": a["sig"],
            "veredicto": a["verdict"], "operacion": "compra" if d > 0 else "venta", "dir": d, "cierre": round(v.c, 2),
            "delta": delta, "clv": clv, "vol_relativo": rvol, "objetivo": self.cfg["objetivo_usd"], "entrada": None,
            "resultado": "", "minutos": ""})

    # ---------- seguimiento: ¿qué tocó primero?
    def seguir(self, t, p):
        if not self.seguimiento:
            return
        for e in list(self.seguimiento):
            if t < e["t0"]:
                continue
            if e["entrada"] is None:
                e["entrada"] = p                          # apertura de la vela siguiente
            mv = e["dir"] * (p - e["entrada"])
            if mv >= e["objetivo"]:
                e["resultado"] = "objetivo"
            elif mv <= -e["objetivo"]:
                e["resultado"] = "stop"
            elif t - e["t0"] > SEGUIMIENTO_SEG:
                e["resultado"] = "ninguno"
            if e["resultado"]:
                e["minutos"] = round((t - e["t0"]) / 60)
                self.seguimiento.remove(e)
                self.registrar(e)

    def registrar(self, e):
        cols = ["fecha", "vela", "flecha", "porcentaje", "forma", "senal", "veredicto", "operacion", "cierre",
                "delta", "clv", "vol_relativo", "objetivo", "entrada", "resultado", "minutos"]
        nuevo = not os.path.exists(self.cfg["registro"])
        with open(self.cfg["registro"], "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if nuevo:
                w.writerow(cols)
            w.writerow(["" if e[c] is None else e[c] for c in cols])
        res = {"objetivo": f"+{e['objetivo']} primero", "stop": f"−{e['objetivo']} primero", "ninguno": "ninguno en 4 h"}[e["resultado"]]
        log(f"Resultado vela {e['vela']} ({e['operacion']}): {res} · {e['minutos']} min")
        if self.cfg["avisar_resultado"]:
            gano, total = self.resumen()
            aviso(self.cfg, f"Resultado {e['operacion'].upper()} vela {e['vela'][11:]}: {res}",
                 f"Entrada {precio(self.cfg, e['entrada'])} · {e['minutos']} min." + (f" Acumulado: {gano} de {total} tocaron primero el objetivo ({round(gano / total * 100)} %)." if total else ""),
                 3, ["white_check_mark" if e["resultado"] == "objetivo" else "x" if e["resultado"] == "stop" else "zzz"])

    def resumen(self):
        gano = total = 0
        try:
            with open(self.cfg["registro"], encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    if r["resultado"] in ("objetivo", "stop"):
                        total += 1
                        gano += r["resultado"] == "objetivo"
        except FileNotFoundError:
            pass
        return gano, total

    # ---------- reloj: cierra la vela aunque no lleguen operaciones nuevas
    def tic(self):
        now = time.time()
        if self.conectado and self.vela and now >= self.vela.t + self.bar + 3:
            self.cerrar(self.vela)
        if self.tend:
            self.tend.tic(self.conectado)
        if not self.avisado_sin_datos and now - self.ultimo_dato > SIN_DATOS_SEG:
            self.avisado_sin_datos = True
            log("Sin datos hace más de 5 minutos")
            aviso(self.cfg, "Volumen XAUUSD · SIN DATOS", "Hace más de 5 minutos que no llegan operaciones de Binance. Las alertas están frenadas hasta que vuelvan.", 4, ["warning"])


# ======================================================================= Binance
def rellenar(motor, sym, desde_id, hasta_id=None, max_paginas=60):
    """Trae por REST las operaciones que faltan (arranque o reconexión)."""
    fid, paginas = desde_id, 0
    while paginas < max_paginas:
        page = http_json(f"{REST}/aggTrades?symbol={sym}&fromId={fid}&limit=1000")
        paginas += 1
        if not page:
            break
        for x in page:
            if hasta_id is not None and x["a"] >= hasta_id:
                return
            motor.operacion(x["a"], x["T"] / 1000, float(x["p"]), float(x["q"]), x["m"])
        fid = page[-1]["a"] + 1
        if len(page) < 1000:
            break


def arranque(motor, sym, bar):
    """Volumen de las velas anteriores (para volumen relativo) y operaciones de la vela en curso."""
    try:
        kl = http_json(f"{REST}/klines?symbol={sym}&interval={bar // 60}m&limit=21") if bar < 3600 else \
             http_json(f"{REST}/klines?symbol={sym}&interval={bar // 3600}h&limit=21")
        for k in kl[:-1]:
            motor.vols.append(float(k[5]))
    except Exception as e:
        log("No se pudo leer el volumen de las velas anteriores:", repr(e))
    inicio = int(time.time() // bar) * bar
    try:
        first = http_json(f"{REST}/aggTrades?symbol={sym}&startTime={inicio * 1000}&endTime={inicio * 1000 + 3600 * 1000}&limit=1")
        if first:
            motor.primera_vela = False                  # la vela en curso se carga completa desde su inicio
            rellenar(motor, sym, first[0]["a"], max_paginas=400)
            log(f"Vela en curso cargada desde {hhmm(inicio)}: {motor.vela.n if motor.vela else 0} operaciones")
    except Exception as e:
        log("No se pudo cargar la vela en curso (la primera vela no se va a evaluar):", repr(e))


async def escuchar(motor, cfg):
    import websockets
    sym = cfg["simbolo"]
    url = WS_URL.format(sym=sym.lower())
    espera = 2
    while True:
        try:
            async with websockets.connect(url, ping_interval=20, ping_timeout=20, close_timeout=5, max_size=2 ** 22) as ws:
                log("Conectado a Binance", url)
                espera = 2
                primera = True
                async for raw in ws:
                    d = json.loads(raw)
                    if d.get("e") != "aggTrade":
                        continue
                    if primera:
                        primera = False
                        motor.conectado = False
                        # lo que se perdió entre la carga anterior y la conexión
                        if motor.ultimo_id is not None and d["a"] > motor.ultimo_id + 1:
                            try:
                                await asyncio.get_running_loop().run_in_executor(None, rellenar, motor, sym, motor.ultimo_id + 1, d["a"])
                            except Exception as e:
                                log("No se pudo rellenar el hueco:", repr(e))
                        motor.conectado = True
                    motor.operacion(d["a"], d["T"] / 1000, float(d["p"]), float(d["q"]), d["m"])
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log(f"Conexión cortada ({e!r}); reintento en {espera} s")
        motor.conectado = False
        await asyncio.sleep(espera)
        espera = min(espera * 2, 60)


async def reloj(motor):
    while True:
        await asyncio.sleep(1)
        try:
            motor.tic()
        except Exception as e:
            log("Error en el reloj:", repr(e))


async def principal(cfg):
    global VIGIA
    motor = Motor(cfg)
    try:
        import tendencia, threading
        VIGIA = motor.tend = tendencia.Vigia(cfg, sys.modules[__name__])
        threading.Thread(target=motor.tend.cargar_historial, daemon=True).start()
    except Exception as e:
        log("No se pudo iniciar la señal Tendencia:", repr(e))
    log(f"Arranca · {cfg['simbolo']} M{cfg['bar'] // 60} · umbral {cfg['umbral']} % · Bien: {cfg['solo_bien']} · "
        f"flecha=señal: {cfg['flecha_y_senal_coinciden']} · horario Londres/NY: {cfg['solo_horario_londres_ny']} · "
        f"objetivo ±{cfg['objetivo_usd']} · tema {cfg['tema_ntfy']}")
    await asyncio.get_running_loop().run_in_executor(None, arranque, motor, cfg["simbolo"], cfg["bar"])
    global TELEGRAM
    if cfg.get("telegram_token"):
        import telegram_bot
        TELEGRAM = telegram_bot.Bot(cfg, motor, sys.modules[__name__])
    aviso(cfg, "Volumen XAUUSD · servidor en marcha",
         f"Vigilando {cfg['simbolo']} M{cfg['bar'] // 60}. Umbral {cfg['umbral']} %"
         + (", solo Bien" if cfg["solo_bien"] else "") + (", flecha = señal" if cfg["flecha_y_senal_coinciden"] else "")
         + (", de 4 a 13 h" if cfg["solo_horario_londres_ny"] else "")
         + (". ALERTAS EN PAUSA" if cfg.get("pausado") else "") + ".", 3, ["rocket"])
    tareas = [escuchar(motor, cfg), reloj(motor)]
    if TELEGRAM:
        tareas.append(TELEGRAM.correr())
    await asyncio.gather(*tareas)


def main():
    args = sys.argv[1:]
    path = os.path.join(AQUI, "config.json")
    if "--config" in args:
        path = args[args.index("--config") + 1]
    cfg = cargar_config(path)
    if "--probar" in args:
        ok = ntfy(cfg, "Prueba · Volumen XAUUSD (servidor)", "Si ves esto, el servidor puede mandarte las alertas.", 5, ["bell"])
        print("Enviada." if ok else "No se pudo enviar.")
        return
    asyncio.run(correr(cfg))


async def correr(cfg):
    """Corre hasta Ctrl+C o hasta que systemd lo detenga, y cierra la conexión prolijamente."""
    loop = asyncio.get_running_loop()
    tarea = asyncio.current_task()
    for s in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(s, tarea.cancel)
        except NotImplementedError:
            pass
    try:
        await principal(cfg)
    except asyncio.CancelledError:
        if VIGIA:
            VIGIA.guardar()
        log("Detenido")

if __name__ == "__main__":
    main()
