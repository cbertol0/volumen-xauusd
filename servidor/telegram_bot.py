"""
Bot de Telegram para manejar el servidor de alertas desde el celular.

El token va en telegram.json (al lado de config.json). La primera persona que le
escribe al bot queda vinculada como dueña (se guarda telegram_chat_id en
telegram.json y se avisa por ntfy); desde ahí ignora a cualquier otro chat.

Botones:  📊 Estado · 🕯 Velas · 📈 Registro · ⚙️ Config · ⏸ Pausar · ▶️ Reanudar
Comandos: umbral 80 · bien si|no · flecha si|no · horario si|no · objetivo 10 · ajuste -2.76
"""
import asyncio, csv, json, re, time, unicodedata, urllib.parse, urllib.request
from datetime import datetime

TECLADO = {"keyboard": [["📊 Estado", "🕯 Velas"], ["📈 Registro", "⚙️ Config"], ["🧭 Tendencia"], ["⏸ Pausar", "▶️ Reanudar"]],
           "resize_keyboard": True, "is_persistent": True}

AYUDA = """Comandos (con o sin barra):
• estado · velas · registro · config
• pausar · reanudar  (las velas se siguen evaluando, solo no avisa)
• umbral 80
• bien si | bien no
• flecha si | flecha no
• horario si | horario no   (4 a 13 h)
• tendencia si | tendencia no   (avisos de la señal Tendencia)
• volumen si | volumen no   (avisos de la señal de volumen)
• objetivo 10   (± USD del seguimiento)
• ajuste -2.76   (ajuste al bróker)

Los cambios se guardan en config.json y se aplican al instante, sin reiniciar."""


def _normal(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9 .,\-]", " ", t)
    return " ".join(t.split())


def _sino(v):
    return "sí" if v else "no"


class Bot:
    def __init__(self, cfg, motor, A):
        self.cfg, self.motor, self.A = cfg, motor, A     # A = módulo alertas (log, guardar_config, etc.)
        self.base = f"https://api.telegram.org/bot{cfg['telegram_token']}/"
        self.offset = None

    # ------------------------------------------------------------------ red
    def _api(self, metodo, datos=None, timeout=20):
        body = json.dumps(datos or {}).encode()
        req = urllib.request.Request(self.base + metodo, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())

    def enviar(self, chat, texto, teclado=True):
        try:
            d = {"chat_id": chat, "text": texto[:4000], "disable_web_page_preview": True}
            if teclado:
                d["reply_markup"] = TECLADO
            self._api("sendMessage", d)
        except Exception as e:
            self.A.log("Telegram: no se pudo enviar:", repr(e))

    def enviar_aviso(self, titulo, mensaje, prioridad):
        chat = self.cfg.get("telegram_chat_id")
        if chat:
            pre = "🔔 " if prioridad >= 5 else ""
            self.enviar(chat, f"{pre}{titulo}\n{mensaje}")

    # ------------------------------------------------------------------ bucle
    async def correr(self):
        loop = asyncio.get_running_loop()
        self.A.log("Telegram: bot activo" + ("" if self.cfg.get("telegram_chat_id") else " (falta telegram_chat_id)"))
        espera = 2
        while True:
            try:
                q = {"timeout": 50, "allowed_updates": ["message"]}
                if self.offset is not None:
                    q["offset"] = self.offset
                res = await loop.run_in_executor(None, lambda: self._api("getUpdates", q, timeout=65))
                espera = 2
                for u in res.get("result", []):
                    self.offset = u["update_id"] + 1
                    m = u.get("message") or {}
                    if "text" in m:
                        self.atender(m["chat"]["id"], m["text"])
            except asyncio.CancelledError:
                raise
            except Exception as e:
                self.A.log(f"Telegram: error ({e!r}); reintento en {espera} s")
                await asyncio.sleep(espera)
                espera = min(espera * 2, 120)

    # ------------------------------------------------------------------ comandos
    def atender(self, chat, texto):
        autorizado = self.cfg.get("telegram_chat_id")
        if not autorizado:
            self.vincular(chat)
            return
        if int(chat) != int(autorizado):
            self.A.log(f"Telegram: ignorado mensaje del chat {chat} (no autorizado)")
            return
        t = _normal(texto)
        if t.startswith("/"):
            t = t[1:]
        palabras = t.split()
        cmd = palabras[0] if palabras else ""
        arg = palabras[1] if len(palabras) > 1 else ""
        try:
            if cmd in ("start", "ayuda", "help"):
                self.enviar(chat, "Bot de Volumen XAUUSD.\n\n" + AYUDA)
            elif cmd == "estado":
                self.enviar(chat, self.estado())
            elif cmd == "velas":
                self.enviar(chat, self.velas())
            elif cmd == "registro":
                self.enviar(chat, self.registro())
            elif cmd == "config":
                self.enviar(chat, self.config_txt() + "\n\n" + AYUDA)
            elif cmd in ("pausar", "pausa"):
                self.cambiar(chat, "pausado", True)
            elif cmd in ("reanudar", "seguir"):
                self.cambiar(chat, "pausado", False)
            elif cmd == "umbral":
                v = int(float(arg.replace(",", ".")))
                if not 50 <= v <= 100:
                    raise ValueError("el umbral tiene que estar entre 50 y 100")
                self.cambiar(chat, "umbral", v)
            elif cmd == "tendencia" and not arg:
                self.enviar(chat, self.motor.tend.texto() if self.motor.tend else "🧭 La señal Tendencia no está funcionando. Fijate el registro del servidor.")
            elif cmd in ("bien", "flecha", "horario", "tendencia", "volumen"):
                if arg not in ("si", "no"):
                    raise ValueError(f"escribí «{cmd} si» o «{cmd} no»")
                clave = {"bien": "solo_bien", "flecha": "flecha_y_senal_coinciden", "horario": "solo_horario_londres_ny",
                         "tendencia": "tendencia", "volumen": "alertas_volumen"}[cmd]
                self.cambiar(chat, clave, arg == "si")
            elif cmd == "objetivo":
                v = float(arg.replace(",", "."))
                if not 1 <= v <= 200:
                    raise ValueError("el objetivo tiene que estar entre 1 y 200")
                self.cambiar(chat, "objetivo_usd", int(v) if v == int(v) else v)
            elif cmd == "ajuste":
                v = float(arg.replace(",", "."))
                if not -100 <= v <= 100:
                    raise ValueError("el ajuste tiene que estar entre -100 y 100")
                self.cambiar(chat, "ajuste_broker", v)
            else:
                self.enviar(chat, "No entendí. Usá los botones o escribí «ayuda».")
        except ValueError as e:
            msg = str(e)
            if "could not convert" in msg or "invalid literal" in msg:
                msg = "falta el número o no es válido"
            self.enviar(chat, f"⚠️ {msg}")

    def vincular(self, chat):
        """El primer chat que escribe queda como dueño del bot."""
        self.cfg["telegram_chat_id"] = int(chat)
        datos = {}
        try:
            with open(self.cfg["_tg_path"], encoding="utf-8") as f:
                datos = json.load(f)
        except Exception:
            pass
        datos["telegram_token"] = self.cfg["telegram_token"]
        datos["telegram_chat_id"] = int(chat)
        with open(self.cfg["_tg_path"], "w", encoding="utf-8") as f:
            json.dump(datos, f, indent=2)
        self.A.log(f"Telegram: bot vinculado al chat {chat}")
        self.A.ntfy(self.cfg, "Volumen XAUUSD · bot de Telegram vinculado",
                    f"El bot quedó vinculado al chat {chat}. Si no fuiste vos, avisá.", 4, ["link"])
        self.enviar(chat, "✅ Listo, este bot quedó vinculado a vos. Desde ahora solo te respondo a vos.\n\n" + AYUDA)

    NOMBRES = {"umbral": "Umbral", "solo_bien": "Solo Bien", "flecha_y_senal_coinciden": "Flecha = señal",
               "solo_horario_londres_ny": "Horario 4 a 13 h", "objetivo_usd": "Objetivo/stop", "ajuste_broker": "Ajuste al bróker",
               "tendencia": "Avisos de Tendencia", "alertas_volumen": "Avisos de volumen"}

    def cambiar(self, chat, clave, valor):
        antes = self.cfg.get(clave)
        self.cfg[clave] = valor
        self.A.guardar_config(self.cfg, [clave])
        self.A.log(f"Telegram: {clave} {antes} -> {valor}")
        if clave == "pausado":
            self.enviar(chat, "⏸ Alertas EN PAUSA. Las velas se siguen evaluando, pero no te aviso hasta que toques ▶️ Reanudar."
                        if valor else "▶️ Alertas REANUDADAS.")
        else:
            v = _sino(valor) if isinstance(valor, bool) else valor
            self.enviar(chat, f"✅ {self.NOMBRES.get(clave, clave)}: {v}\n\n" + self.config_txt())

    # ------------------------------------------------------------------ textos
    def config_txt(self):
        c = self.cfg
        return ("⚙️ Configuración\n"
                f"Umbral: {c['umbral']} %\n"
                f"Solo Bien: {_sino(c['solo_bien'])}\n"
                f"Flecha = señal: {_sino(c['flecha_y_senal_coinciden'])}\n"
                f"Horario 4 a 13 h: {_sino(c['solo_horario_londres_ny'])}\n"
                f"Objetivo/stop: ±{c['objetivo_usd']} USD\n"
                f"Ajuste al bróker: {c['ajuste_broker']}\n"
                f"Avisos de volumen: {_sino(c.get('alertas_volumen', True))}\n"
                f"Avisos de Tendencia: {_sino(c.get('tendencia', True))}\n"
                f"Alertas: {'EN PAUSA' if c.get('pausado') else 'activas'}")

    def estado(self):
        m, A, c = self.motor, self.A, self.cfg
        ahora = time.time()
        dato = int(ahora - m.ultimo_dato)
        hoy = A.ahora().date()
        alertas_hoy = [x for x in m.alertas if A.local(x[0]).date() == hoy]
        lineas = [
            ("⏸ Alertas EN PAUSA" if c.get("pausado") else "🟢 Funcionando, alertas activas"),
            f"Desde: {A.local(m.inicio):%d/%m %H:%M}",
            f"Binance: {'conectado' if m.conectado else 'reconectando…'} · último dato hace {dato} s",
        ]
        if m.vela:
            falta = int(m.vela.t + m.bar - ahora)
            lineas.append(f"Vela en curso: {A.rango(m.vela.t, m.bar)} · {m.vela.n} operaciones · cierra en {max(falta, 0) // 60}:{max(falta, 0) % 60:02d}")
        if m.ultimas:
            lineas.append(f"Última: {m.ultimas[-1]}")
        lineas.append(f"Alertas hoy: {len(alertas_hoy)} · en seguimiento: {len(m.seguimiento)}")
        for t, tit in alertas_hoy[-5:]:
            lineas.append(f"  {A.rango(t, m.bar)} {tit.split(' · ')[0]} {tit.split(' · ')[-1]}")
        lineas.append(f"Umbral {c['umbral']} · Bien {_sino(c['solo_bien'])} · flecha=señal {_sino(c['flecha_y_senal_coinciden'])} · "
                      f"horario {_sino(c['solo_horario_londres_ny'])}")
        return "📊 Estado\n" + "\n".join(lineas)

    def velas(self):
        if not self.motor.ultimas:
            return "Todavía no cerró ninguna vela desde que arrancó."
        return "🕯 Últimas velas (🔔 = alertó)\n" + "\n".join(self.motor.ultimas)

    def registro(self):
        try:
            with open(self.cfg["registro"], encoding="utf-8") as f:
                filas = list(csv.DictReader(f))
        except FileNotFoundError:
            return "Todavía no hay registro: ninguna alerta terminó su seguimiento."
        con = [r for r in filas if r.get("resultado") in ("objetivo", "stop")]
        ok = sum(1 for r in con if r["resultado"] == "objetivo")
        hoy = self.A.ahora().strftime("%Y-%m-%d")
        con_hoy = [r for r in con if r["fecha"].startswith(hoy)]
        ok_hoy = sum(1 for r in con_hoy if r["resultado"] == "objetivo")
        txt = ["📈 Registro"]
        if con:
            txt.append(f"Total: {ok} de {len(con)} tocaron primero el objetivo ({round(ok / len(con) * 100)} %)")
        if con_hoy:
            txt.append(f"Hoy: {ok_hoy} de {len(con_hoy)}")
        txt.append("(hace falta más del 52 % para ganar con ±objetivo y 0,40 de costo)\n")
        for r in filas[-10:][::-1]:
            res = {"objetivo": f"✅ +{r['objetivo']}", "stop": f"❌ −{r['objetivo']}", "ninguno": "➖ ninguno"}.get(r["resultado"], r["resultado"])
            txt.append(f"{r['vela'][8:10]}/{r['vela'][5:7]} {r['vela'][11:]} {r['operacion'].upper()} {r['flecha']}{r['porcentaje']} → {res} ({r['minutos']} min)")
        return "\n".join(txt)
