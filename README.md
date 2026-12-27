# Volumen XAUUSD

Página web de un solo archivo que muestra el **perfil de volumen por vela** del oro (XAUUSD) y el **porcentaje del máximo volumen**, con el mismo cálculo que usa [va-mod.ru](https://va-mod.ru/), pero sin depender de ese sitio.

No necesita instalación, servidor ni cuentas: es un `index.html` que se conecta directo a las fuentes de datos públicas desde el navegador.

## Cómo usarla

- **En tu compu:** descargá `index.html` y abrilo con doble clic (Chrome, Edge o Firefox).
- **Online con GitHub Pages:** en el repo, *Settings → Pages → Branch: `main` / root → Save*. Queda en `https://<usuario>.github.io/volumen-xauusd/`. En un repo privado, GitHub Pages requiere un plan pago.

La configuración elegida (fuente, temporalidad, cantidad de velas, redondeo y alertas) se guarda en el navegador.

## Fuentes de datos

| Fuente | Instrumento | Qué es el "volumen" | Horario | Notas |
|---|---|---|---|---|
| **Deriv** | `frxXAUUSD` | Cantidad de ticks (≈1 por segundo) | Horario forex, cerrado el fin de semana | La misma fuente que usa va-mod.ru. |
| **Binance Futuros** (por defecto) | `XAUUSDT` (perpetuo TradFi) | Volumen negociado real, en onzas, o cantidad de operaciones | 24/7 | Historial rápido. Binance no está disponible desde EE. UU. |
| **OKX** | `XAU-USDT-SWAP` (perpetuo) | Volumen negociado real, en contratos de 0,001 oz, o cantidad de operaciones | 24/7 | Paso de precio de 0,1. El historial tarda más en cargar (de a 100 operaciones por pedido). |

Si una fuente deja de funcionar, se elige otra desde el selector **Fuente**. Ninguna requiere clave.

Diferencias a tener en cuenta:

- Binance y OKX son contratos perpetuos que cotizan en USDT. El precio suele diferir unos dólares del XAUUSD de un broker de CFD, pero el porcentaje es relativo al rango de cada vela, así que lo que importa es la forma del perfil.
- Con Binance u OKX el resultado puede no coincidir con va-mod.ru, porque el volumen sale de operaciones reales y no de ticks de cotización.

## Cómo se calcula el porcentaje

Para cada vela:

1. Se suma el volumen de cada precio (ticks, operaciones o volumen negociado, según la fuente y la opción elegida).
2. El precio con más volumen es el **máximo volumen** de la vela.
3. Los niveles de precio se ordenan de mayor a menor y se mira en qué posición quedó el máximo volumen: `posición × 100 / cantidad de niveles`, redondeado.
4. Si la vela es alcista se muestra ese valor con ⬈. Si es bajista se muestra `100 − valor` con ⬊. Si da 50, o la vela no tiene cuerpo, se muestra ⬍.
5. El color compara el máximo volumen con el último precio de la vela: **verde** si el máximo volumen está por debajo del precio, **rojo** si está por encima.

En las tarjetas superiores, ▲ y ▼ son ese porcentaje y su complemento, para la vela anterior (cerrada) y la vela en curso.

Con la fuente Deriv, en vivo solo se cuenta un tick cuando cambia el precio, igual que va-mod.ru. La opción *Contar ticks repetidos en vivo* cuenta todos.

## Patrón de la vela

Cada vela muestra además el patrón de la tabla de va-mod (РОСТ/ПАДЕНИЕ, P/Ь/D, ХОРОШО/ОСТОРОЖНО):

- **Forma:** **P** si el máximo volumen está en el tercio superior del rango de la vela, **b** si está en el tercio inferior, **D** si está en el medio.
- **Señal:** si la vela cerró por encima del máximo volumen marca **compra**; si cerró por debajo, **venta**. La forma D no da señal.
- **Bien / Cuidado:** "Bien" cuando la señal va a favor del color de la vela (continuación) y "Cuidado" cuando va en contra (posible giro).

En la vela en curso el patrón dice "por ahora", porque puede cambiar hasta el cierre. Las alertas incluyen el patrón en el mensaje.

Ojo: el número grande (▲/▼) y el patrón pueden apuntar para lados opuestos. Por ejemplo, una vela alcista con el volumen arriba y cierre en el máximo marca ▼ 94 % y, a la vez, patrón P · compra · Bien.

## Alertas sonoras

En la barra **Alertas**, debajo de los controles:

- **Antes del cierre:** suenan tres pitidos agudos si, en los últimos segundos de la vela en curso (10 por defecto), ▲ o ▼ llega al umbral (90 % por defecto). Suena una sola vez por vela, la primera vez que se cumple dentro de esa ventana.
- **Al cierre:** suena una campana de dos notas si la vela que acaba de cerrar quedó con ▲ o ▼ en el umbral o más. Se evalúa 1,5 s después del cierre, para que lleguen las últimas operaciones.
- **Solo si el patrón da "Bien":** con esta casilla marcada, las dos alertas suenan únicamente cuando, además del umbral, la señal del patrón va a favor del color de la vela (compra en vela alcista o venta en vela bajista). Si el patrón da "Cuidado" o no da señal (forma D o vela sin cuerpo), no suena. En la alerta antes del cierre se mira cómo viene la vela en ese momento, así que puede terminar cerrando distinto.

- **Avisar N s antes del cierre:** si la vela es más corta que N, se usa como máximo la duración de la vela menos 2 s (con velas de 15 s, hasta 13 s antes).
- **🔊 / 🔇:** silencia los sonidos con un clic sin tocar la configuración. El aviso al celular y el registro siguen funcionando.

### Registro de alertas

Debajo del historial se anota cada vela que cumplió la condición de la alerta al cierre (umbral y, si está marcado, "Bien"), aunque el sonido esté apagado, y cada alerta antes del cierre que sonó. Cuando cierra la vela siguiente se completa cuánto se movió **a favor** y **en contra** de la señal (en USD, desde el cierre de la vela de la alerta) y dónde cerró. Arriba de la tabla hay un resumen de cuántas llegaron a +10 USD a favor y cuántas a 10 USD en contra. La página no sabe qué pasó primero dentro de la vela siguiente, y el resultado solo se completa si la página sigue abierta. Se guardan las últimas 200 en el navegador y se pueden bajar con **Exportar CSV**.

### Ajuste al bróker y reloj

- **Ajuste al bróker:** un valor en USD que se suma a todos los precios que muestra la página, para que coincidan con MT5. No cambia el cálculo. Podés escribirlo a mano o poner el precio que ves en MT5 en ese momento y tocar **Igualar**.
- **Reloj:** la página compara la hora de las operaciones del exchange con la de la compu. Si tu reloj está corrido 0,5 s o más, lo corrige para la cuenta regresiva y las alertas, y lo muestra junto a "Cierra en".

- **Solo si la flecha y la señal coinciden:** suena solo si ▲ va con COMPRA o ▼ con VENTA.
- **Solo de 4 a 13 h (Londres/NY):** suena solo con velas que empiezan entre las 7 y las 16 UTC.

### Qué dice el estudio de un año (Binance M15)

[`backtest/resultados/estudio.md`](backtest/resultados/estudio.md) evalúa la señal con todo el historial de XAUUSDT (dic 2025 a dic 2026): entrada en la apertura de la vela siguiente, 0,40 USD de costo, lo que toque primero. Reproduce exactamente las 396 alertas reales del servidor con las que se pudo cruzar.

- **Ningún umbral da ventaja.** De 50 a 98 %, el acierto con +10/−10 queda entre 45 y 51 %, y el resultado es negativo en todos.
- **Tampoco los filtros** (horario, delta, CLV, volumen relativo, tendencia de 1 h, 4 h o 1 día), la señal "Cuidado" ni operar al revés.
- El filtro de horario, que en una prueba anterior de 60 días parecía prometedor, no se sostuvo con más datos.
- Cambiar objetivo y stop cambia el porcentaje de acierto, no el resultado: +5/−15 acierta el 76 % y también pierde.

### Señal Tendencia (en prueba)

Aproximación con reglas fijas al método de Fabio Valentini (él opera Nasdaq y decide mirando el flujo de órdenes). La calcula el servidor (`servidor/tendencia.py`) con cada operación de Binance; la página muestra lo que el servidor manda al tema de ntfy (últimas 12 h, más lo que ya vio ese navegador).

1. Impulso de 2 ATR (M15) o más que supera el extremo del impulso anterior.
2. El precio vuelve al nodo de menor volumen de ese impulso.
3. En los 30 minutos siguientes, un minuto cierra a favor con delta y órdenes grandes a favor, en cantidad inusual.
4. Entrada en el minuto siguiente, stop detrás del retroceso, objetivo 2,5 veces el riesgo. Solo con el oro abierto.

En un año dio 515 operaciones, 33 % de aciertos y +1,85 ± 2,00 USD por operación (lote 0,01, con costo): **no alcanza para descartar que sea suerte**. Las reglas quedaron congeladas el 27/12/2026, así que lo que se registre desde esa fecha es la prueba que vale. Detalle en la rama `estudio`, `backtest/resultados/modelo_tendencia.md`.

### Alertas sin la página abierta

En [`servidor/`](servidor/) hay un script que hace la alerta al cierre en un servidor las 24 horas (por ejemplo, gratis en Oracle Cloud), con el mismo cálculo y los mismos filtros. Avisa por ntfy con COMPRAR o VENDER, sigue cada operación hasta ±objetivo y lleva su propio registro. Instrucciones paso a paso en [`servidor/LEEME.md`](servidor/LEEME.md).

### Notificación al celular (ntfy)

La alerta al cierre también puede llegar al celular con [ntfy](https://ntfy.sh), gratis y sin cuenta:

1. Instalá **ntfy** en el celular (Play Store o App Store).
2. En la página, marcá **📱 Al celular (ntfy)**: se genera un tema al azar (por ejemplo `volxau-k3m9q2x7ab`). Podés poner otro, pero conviene que sea difícil de adivinar, porque cualquiera que sepa el nombre puede leer esos avisos.
3. En la app, tocá **+** y suscribite a ese mismo tema.
4. Probá con **▶ Probar celular**.
5. Los avisos salen con prioridad máxima (5). En Android, para que suene hasta que lo veas: en la app, entrá al tema → ⋮ → Configuración, activá **Seguir alertando en prioridad máxima** (Keep alerting for highest priority) y, en las notificaciones del tema, elegí un sonido propio.

Usa las mismas condiciones que la alerta al cierre (umbral y, si está marcado, "Bien"), aunque el sonido esté apagado. La página tiene que estar abierta en la compu: es la que detecta el cierre y manda el aviso.

En el historial **Por vela**, las velas ya cerradas llevan una marca abajo de todo: **✓ alerta** (recuadro verde) si cerraron en "Bien" y con ▲/▼ en el umbral o más, o sea las que habrían hecho sonar la alerta al cierre con el filtro; y **✓ Bien** si cerraron a favor de la vela pero sin llegar al umbral. Debajo se cuenta cuántas hay de cada una en pantalla. Si cambiás el umbral, las marcas se recalculan.

Los botones ▶ prueban cada sonido. El navegador solo habilita el audio después de un clic en la página: si la abrís y no la tocás, no suena. Las alertas siguen funcionando con la pestaña en segundo plano, pero no con el navegador cerrado ni con la compu suspendida.

## Prueba histórica

`backtest/backtest.py` baja las últimas semanas de ticks de Deriv y de operaciones de Binance Futuros, arma velas M15 con el mismo cálculo de la página y mide qué hizo la vela siguiente después de cada lectura (flecha ≥90 %, patrón, Bien/Cuidado). Corre en GitHub Actions y deja el informe en [`backtest/resultados/resultados.md`](backtest/resultados/resultados.md).

Para repetirla: pestaña *Actions → Prueba histórica → Run workflow* (se puede elegir cuántos días).

## Limitaciones

- El "volumen" de Deriv no es volumen real: es la cantidad de veces que el broker publicó cada precio.
- La página depende de que las APIs públicas de Deriv, Binance y OKX sigan abiertas y con el mismo formato.
- El historial se descarga al abrir la página o al cambiar un ajuste. Con muchas velas o temporalidades altas puede tardar.
- Es una herramienta de análisis, no una señal de trading.
