# Alertas en un servidor (sin la página abierta)

`alertas.py` hace lo mismo que la **alerta al cierre** de la página, pero corriendo en un servidor las 24 horas. Tu PC puede estar apagada.

- Recibe en vivo las operaciones de Binance Futuros (XAUUSDT) y arma las velas M15.
- Al cerrar cada vela calcula ▲/▼ %, patrón P/b/D y "Bien"/"Cuidado" **exactamente igual que la página** (se comparó con 3.000 velas de prueba, sin diferencias).
- Si cumple el umbral y los filtros, te manda el aviso por ntfy con **COMPRAR** o **VENDER**, con prioridad máxima (la misma alarma que configuraste en el celular).
- Sigue la operación desde la apertura de la vela siguiente y anota qué tocó primero: **+objetivo** o **−objetivo**, hasta 4 horas. Te manda un segundo aviso, más suave, con el resultado y el porcentaje acumulado de aciertos. Todo queda en `registro.csv`.
- Si dejan de llegar datos por más de 5 minutos, te avisa. También te avisa cuando vuelven.
- Si se corta la conexión, se reconecta solo y recupera las operaciones que se perdió en el medio.

> Si dejás el servidor andando, **desactivá "📱 Al celular" en la página**. Si no, te van a llegar las alertas repetidas.

## Configuración (`config.json`)

| Clave | Qué es | Valor sugerido |
|---|---|---|
| `tema_ntfy` | El mismo tema al que estás suscripto en la app ntfy | el tuyo |
| `simbolo` | Contrato de Binance Futuros | `XAUUSDT` |
| `temporalidad_min` | Duración de la vela en minutos | `15` |
| `umbral` | % mínimo de ▲/▼ | `90` |
| `solo_bien` | Solo si el patrón da "Bien" | `true` |
| `flecha_y_senal_coinciden` | Solo si ▲ va con COMPRA o ▼ con VENTA | `false` |
| `solo_horario_londres_ny` | Solo velas de 4 a 13 h de Argentina (7 a 16 UTC) | `true` |
| `objetivo_usd` | Distancia del objetivo y del stop para el seguimiento | `10` |
| `ajuste_broker` | Se suma a los precios de los avisos, como en la página | `0` |
| `avisar_resultado` | Mandar el segundo aviso con el resultado | `true` |
| `tendencia` | Avisar la señal Tendencia (en prueba). Se registra siempre en `registro_tendencia.csv` | `true` |
| `alertas_volumen` | Avisar la señal ▲/▼ de volumen | a gusto |
| `zona_horaria` | Para que las horas de los avisos sean las de Argentina | `America/Argentina/Buenos_Aires` |

Después de cambiar algo: `sudo systemctl restart volxau-alertas`.

---

## Instalación en Oracle Cloud (gratis)

Oracle tiene una capa **Always Free** con máquinas virtuales gratis para siempre. Para este script alcanza la más chica (1 GB de memoria).

### 1. Crear la cuenta

1. Entrá a **oracle.com/cloud/free** y tocá **Start for free** (o "Comience gratis").
2. Completá los datos. Te pide una **tarjeta** para verificar la identidad: hace una retención chica que después devuelve, y no cobra nada mientras uses solo lo gratuito.
3. **Región de inicio (Home Region): elegí "Brazil East (Sao Paulo)".** Esto es importante por dos motivos:
   - **No se puede cambiar después.** Las máquinas gratis solo se pueden crear en esa región.
   - **Binance no acepta conexiones desde Estados Unidos.** Si la región es de EE. UU., el script no va a recibir datos.

### 2. Crear la máquina virtual

1. En la consola de Oracle: menú ☰ → **Compute** → **Instances** → **Create instance**.
2. **Name:** `volxau`.
3. **Image and shape** → **Edit**:
   - **Image:** tocá *Change image* → **Canonical Ubuntu** → la versión **24.04** (o 22.04).
   - **Shape:** tocá *Change shape* → **Virtual machine** → **AMD** → **VM.Standard.E2.1.Micro**. Tiene que decir *Always Free-eligible*.
     (Si preferís la **Ampere A1**, también es gratis, pero en San Pablo a veces aparece "Out of capacity". La Micro alcanza de sobra.)
4. **Networking:** dejá lo que viene. Fijate que esté marcado **Assign a public IPv4 address**.
5. **Add SSH keys:** elegí **Generate a key pair for me** y tocá **Save private key**. Guardá ese archivo (`ssh-key-....key`) en una carpeta tuya, por ejemplo `C:\Users\TU_USUARIO\oracle\`. **Sin ese archivo no vas a poder entrar.**
6. Tocá **Create**. En uno o dos minutos el estado pasa a **Running**.
7. Copiá la **Public IP address** que aparece en la página de la instancia.

No hace falta abrir puertos: el script solo hace conexiones de salida.

### 3. Entrar al servidor desde tu PC (Windows)

Abrí **PowerShell** y ejecutá (cambiá la ruta del archivo y la IP):

```powershell
icacls "C:\Users\TU_USUARIO\oracle\ssh-key.key" /inheritance:r /grant:r "$($env:USERNAME):(R)"
ssh -i "C:\Users\TU_USUARIO\oracle\ssh-key.key" ubuntu@IP_PUBLICA
```

La primera línea deja el archivo de la llave legible solo por vos (si no, `ssh` lo rechaza). La primera vez que te conectes te pregunta si confiás en el servidor: escribí `yes`.

### 4. Instalar el script

Ya dentro del servidor (vas a ver algo como `ubuntu@volxau:~$`), pegá:

```bash
sudo apt update && sudo apt install -y python3-websockets git
git clone https://github.com/cbertol0/volumen-xauusd.git
cd volumen-xauusd/servidor
cp config.ejemplo.json config.json
nano config.json
```

En `nano`, cambiá `volxau-CAMBIAR-ESTO` por tu tema de ntfy y ajustá lo que quieras. Para guardar: **Ctrl+O**, **Enter**, y **Ctrl+X** para salir.

Probá que llegue la notificación:

```bash
python3 alertas.py --probar
```

Probá que reciba datos de Binance (cortalo con **Ctrl+C** después de ver que conecta):

```bash
python3 alertas.py
```

Tiene que decir `Vela en curso cargada…` y `Conectado a Binance…`, y te tiene que llegar el aviso "servidor en marcha". Si ves errores con **451** o **403**, Binance está rechazando la región del servidor.

### 5. Dejarlo corriendo siempre

```bash
sudo cp volxau-alertas.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now volxau-alertas
```

Con esto arranca solo, se reinicia si se cae y vuelve a arrancar si se reinicia el servidor. Ya podés cerrar PowerShell.

---

## Uso diario

Siempre desde PowerShell, primero entrás con el `ssh -i ...` del paso 3.

| Para… | Comando |
|---|---|
| Ver qué está haciendo (en vivo, Ctrl+C para salir) | `journalctl -u volxau-alertas -f` |
| Ver si está andando | `systemctl status volxau-alertas` |
| Cambiar la configuración | `nano ~/volumen-xauusd/servidor/config.json` y después `sudo systemctl restart volxau-alertas` |
| Pausarlo / volver a prenderlo | `sudo systemctl stop volxau-alertas` / `sudo systemctl start volxau-alertas` |
| Actualizarlo cuando haya cambios en el repo | `cd ~/volumen-xauusd && git pull && sudo systemctl restart volxau-alertas` |

Para **bajar el registro** a tu PC, en PowerShell **sin** entrar al servidor:

```powershell
scp -i "C:\Users\TU_USUARIO\oracle\ssh-key.key" ubuntu@IP_PUBLICA:volumen-xauusd/servidor/registro.csv .
```

Queda en la carpeta donde estés parado en PowerShell y se abre con Excel o Google Sheets.

## Bot de Telegram (opcional)

Con el bot manejás el servidor desde el celular: botones de **📊 Estado · 🕯 Velas · 📈 Registro · ⚙️ Config · ⏸ Pausar · ▶️ Reanudar** y comandos para cambiar la configuración al instante (`umbral 80`, `bien si`, `flecha no`, `horario si`, `objetivo 10`, `ajuste -2.76`, `tendencia si`, `volumen no`). El botón **🧭 Tendencia** muestra el nivel que está esperando, la operación abierta y el registro de esa señal. Las alertas y los resultados también te llegan por ahí, además de por ntfy.

1. En Telegram, abrí **@BotFather** → `/newbot` → elegí un nombre y un usuario que termine en `bot`. Te da un **token** (algo como `123456789:AAH...`).
2. En la PC, doble clic en **configurar-telegram.bat**, pegá el token y Enter. Queda guardado en el servidor en `servidor/telegram.json` (no en el repo) y reinicia el servicio.
3. Abrí tu bot en Telegram y mandale cualquier mensaje. **El primer chat que le escribe queda vinculado** y desde ahí ignora a cualquier otro. Te llega un aviso por ntfy confirmando el vínculo.

Los cambios que hacés desde el bot se guardan en el `config.json` del servidor. Si después usás `subir-configuracion.bat`, el archivo de la PC los pisa: usá siempre una sola de las dos formas.

## A tener en cuenta

- **Oracle puede recuperar las máquinas gratis que considera "ociosas".** Este script usa muy poco procesador, así que podría pasarle. Si un día te llega el aviso de SIN DATOS y no vuelve, o Oracle te manda un mail avisando, la forma de evitarlo es pasar la cuenta a **Pay As You Go**. Lo de Always Free sigue sin costo, pero dejan de recuperarte la máquina. Lo podés hacer desde el principio o esperar a ver si pasa.
- La **primera vela** al arrancar se carga completa desde su inicio. Si eso falla, esa vela no se evalúa y el script lo anota en el log.
- Las horas de los avisos son las de Argentina. El filtro de horario siempre se calcula en UTC (7 a 16), como en la página.
