# Modelo contexto + lugar + agresión (inspirado en Fabio Valentini) · XAUUSDT

Aproximación mecánica, no es su método: él decide mirando el flujo de órdenes, y opera Nasdaq, no oro.

## Reglas congeladas el 27/12/2026 (no cambiar antes de volver a medir)

`tendencia(kz=2, ses=opn, conf=True, obj=2.5)` en `backtest/modelo_tendencia.py`:

1. Contexto: impulso de 2 ATR (M15) o más que supera el extremo del impulso anterior del mismo lado.
2. Lugar: perfil de volumen del impulso; el nivel es su nodo de menor volumen (entre el 20 y el 80 % del tramo).
3. Confirmación: el precio vuelve al nivel y, en los 30 minutos siguientes, un minuto cierra a favor con delta y órdenes grandes a favor, y más órdenes grandes que el 90 % de los minutos del último día.
4. Entrada: apertura del minuto siguiente. Stop detrás del retroceso. Objetivo: 2,5 veces el riesgo. Costo 0,40 USD.

Los datos posteriores al 27/12/2026 son la prueba que vale: nunca se usaron para elegir.

## Resultados

```
minutos 548155 días con perfil 271
                                                    | ELECCIÓN dic25-ago26 | CONFIRMACIÓN sep-dic26

== TENDENCIA NY
T NY impulso2ATR c/agresión obj=ext                 | n=  96 gan=70.8% neto=+1.23±1.90 R=-0.02 | n=  38 gan=57.9% neto=-0.97±1.71 R=-0.22
T NY impulso2ATR c/agresión obj=2.5                 | n=  99 gan=35.4% neto=+4.11±5.88 R=+0.10 | n=  40 gan=40.0% neto=+1.05±4.24 R=+0.17
T NY impulso2ATR c/agresión obj=5                   | n=  92 gan=26.1% neto=+2.33±7.29 R=+0.02 | n=  39 gan=38.5% neto=+2.55±5.26 R=+0.44
T NY impulso2ATR s/confirmar obj=ext                | n= 320 gan=56.6% neto=+0.68±1.47 R=+0.03 | n= 108 gan=55.6% neto=-0.20±1.49 R=-0.01
T NY impulso2ATR s/confirmar obj=2.5                | n= 265 gan=37.4% neto=+1.97±2.83 R=+0.06 | n=  89 gan=39.3% neto=+0.13±2.69 R=+0.11
T NY impulso2ATR s/confirmar obj=5                  | n= 237 gan=33.3% neto=+2.02±3.48 R=+0.16 | n=  83 gan=36.1% neto=-0.25±3.10 R=+0.06
T NY impulso3ATR c/agresión obj=ext                 | n=  75 gan=62.7% neto=+1.39±2.64 R=-0.05 | n=  32 gan=46.9% neto=-2.66±2.58 R=-0.31
T NY impulso3ATR c/agresión obj=2.5                 | n=  78 gan=33.3% neto=+2.62±6.14 R=+0.06 | n=  28 gan=28.6% neto=-3.56±5.92 R=-0.20
T NY impulso3ATR c/agresión obj=5                   | n=  74 gan=21.6% neto=-1.64±6.11 R=-0.18 | n=  28 gan=21.4% neto=-4.40±6.31 R=-0.44
T NY impulso3ATR s/confirmar obj=ext                | n= 194 gan=44.8% neto=+0.01±2.07 R=-0.07 | n=  80 gan=41.2% neto=-1.07±2.19 R=-0.06
T NY impulso3ATR s/confirmar obj=2.5                | n= 175 gan=31.4% neto=+0.72±3.30 R=-0.04 | n=  69 gan=29.0% neto=-2.66±3.09 R=-0.14
T NY impulso3ATR s/confirmar obj=5                  | n= 166 gan=26.5% neto=+1.09±4.21 R=+0.09 | n=  64 gan=25.0% neto=-2.22±3.92 R=-0.08
T NY impulso4ATR c/agresión obj=ext                 | n=  61 gan=37.7% neto=-1.20±3.55 R=-0.28 | n=  17 gan=41.2% neto=-3.06±4.52 R=-0.29
T NY impulso4ATR c/agresión obj=2.5                 | n=  65 gan=24.6% neto=-2.39±6.35 R=-0.27 | n=  15 gan=20.0% neto=-8.93±6.23 R=-0.60
T NY impulso4ATR c/agresión obj=5                   | n=  63 gan=20.6% neto=-1.96±7.15 R=-0.26 | n=  15 gan=20.0% neto=-8.07±7.15 R=-0.43
T NY impulso4ATR s/confirmar obj=ext                | n= 136 gan=30.9% neto=-2.35±2.48 R=-0.30 | n=  44 gan=31.8% neto=-2.82±2.70 R=-0.26
T NY impulso4ATR s/confirmar obj=2.5                | n= 134 gan=25.4% neto=-2.72±3.34 R=-0.26 | n=  42 gan=23.8% neto=-4.62±3.29 R=-0.31
T NY impulso4ATR s/confirmar obj=5                  | n= 128 gan=19.5% neto=-3.06±3.85 R=-0.29 | n=  41 gan=17.1% neto=-4.68±3.99 R=-0.39
== RUPTURA FALLIDA NY
F NY va c/agresión obj=poc                          | n=  41 gan=51.2% neto=+3.32±6.47 R=+0.22 | n=  40 gan=37.5% neto=-1.32±3.90 R=-0.10
F NY va c/agresión obj=1                            | n=  61 gan=47.5% neto=+1.37±6.87 R=-0.06 | n=  52 gan=55.8% neto=+2.95±4.25 R=+0.10
F NY va c/agresión obj=2.5                          | n=  61 gan=42.6% neto=+6.92±10.15 R=+0.12 | n=  52 gan=40.4% neto=+3.61±5.70 R=+0.16
F NY va s/confirmar obj=poc                         | n= 122 gan=38.5% neto=-1.26±3.01 R=-0.15 | n=  79 gan=36.7% neto=-1.96±2.44 R=-0.17
F NY va s/confirmar obj=1                           | n= 160 gan=42.5% neto=-1.09±3.03 R=-0.16 | n=  94 gan=52.1% neto=+1.06±2.73 R=+0.03
F NY va s/confirmar obj=2.5                         | n= 160 gan=35.6% neto=+0.74±4.35 R=-0.12 | n=  94 gan=37.2% neto=+1.06±3.56 R=+0.00
F NY ext c/agresión obj=poc                         | n=  48 gan=35.4% neto=+1.22±8.27 R=-0.01 | n=  27 gan=33.3% neto=-1.38±4.79 R=-0.21
F NY ext c/agresión obj=1                           | n=  52 gan=46.2% neto=-2.50±5.47 R=-0.06 | n=  30 gan=50.0% neto=+2.99±5.49 R=-0.04
F NY ext c/agresión obj=2.5                         | n=  52 gan=34.6% neto=-0.06±8.14 R=+0.01 | n=  30 gan=40.0% neto=+4.15±7.95 R=+0.00
F NY ext s/confirmar obj=poc                        | n= 143 gan=29.4% neto=-1.19±3.85 R=-0.19 | n=  63 gan=30.2% neto=-1.48±2.80 R=-0.30
F NY ext s/confirmar obj=1                          | n= 159 gan=41.5% neto=-2.71±2.38 R=-0.14 | n=  67 gan=49.3% neto=+1.67±2.94 R=-0.05
F NY ext s/confirmar obj=2.5                        | n= 159 gan=28.9% neto=-2.08±3.37 R=-0.19 | n=  67 gan=35.8% neto=+2.71±4.45 R=-0.06

== TENDENCIA Londres
T Londres impulso2ATR c/agresión obj=ext            | n= 105 gan=72.4% neto=-0.37±1.40 R=+0.02 | n=  33 gan=69.7% neto=+0.32±1.62 R=+0.19
T Londres impulso2ATR c/agresión obj=2.5            | n= 115 gan=32.2% neto=-0.65±4.22 R=-0.13 | n=  48 gan=39.6% neto=+1.29±3.44 R=+0.23
T Londres impulso2ATR c/agresión obj=5              | n= 110 gan=28.2% neto=-1.38±4.02 R=-0.16 | n=  45 gan=31.1% neto=+0.99±4.58 R=+0.13
T Londres impulso2ATR s/confirmar obj=ext           | n= 392 gan=48.2% neto=-0.47±0.87 R=-0.09 | n= 149 gan=47.0% neto=-0.57±0.87 R=-0.18
T Londres impulso2ATR s/confirmar obj=2.5           | n= 338 gan=31.1% neto=-0.16±1.63 R=-0.09 | n= 143 gan=32.2% neto=-0.27±1.63 R=-0.07
T Londres impulso2ATR s/confirmar obj=5             | n= 307 gan=23.8% neto=-0.47±1.88 R=-0.17 | n= 127 gan=23.6% neto=-0.76±1.98 R=-0.17
T Londres impulso3ATR c/agresión obj=ext            | n=  78 gan=73.1% neto=+1.59±1.66 R=+0.10 | n=  23 gan=65.2% neto=+1.57±2.35 R=+0.33
T Londres impulso3ATR c/agresión obj=2.5            | n=  76 gan=36.8% neto=+0.75±4.95 R=+0.04 | n=  25 gan=48.0% neto=+3.48±5.38 R=+0.39
T Londres impulso3ATR c/agresión obj=5              | n=  75 gan=34.7% neto=+1.60±5.95 R=+0.09 | n=  23 gan=43.5% neto=+6.37±8.45 R=+0.76
T Londres impulso3ATR s/confirmar obj=ext           | n= 202 gan=51.0% neto=+0.37±1.32 R=-0.03 | n=  69 gan=46.4% neto=+0.41±1.53 R=+0.02
T Londres impulso3ATR s/confirmar obj=2.5           | n= 180 gan=36.1% neto=+0.12±2.29 R=+0.01 | n=  67 gan=37.3% neto=+0.70±2.48 R=+0.08
T Londres impulso3ATR s/confirmar obj=5             | n= 167 gan=29.9% neto=-0.15±2.54 R=-0.06 | n=  63 gan=28.6% neto=+0.87±3.19 R=+0.10
T Londres impulso4ATR c/agresión obj=ext            | n=  52 gan=65.4% neto=+2.73±4.18 R=+0.12 | n=  21 gan=52.4% neto=-2.84±6.85 R=+0.27
T Londres impulso4ATR c/agresión obj=2.5            | n=  52 gan=36.5% neto=+2.88±6.54 R=-0.00 | n=  23 gan=30.4% neto=-2.51±7.94 R=+0.05
T Londres impulso4ATR c/agresión obj=5              | n=  51 gan=37.3% neto=+1.65±5.83 R=+0.04 | n=  23 gan=30.4% neto=-1.01±9.58 R=+0.29
T Londres impulso4ATR s/confirmar obj=ext           | n= 104 gan=52.9% neto=+2.48±2.87 R=+0.13 | n=  47 gan=38.3% neto=-1.35±2.41 R=+0.00
T Londres impulso4ATR s/confirmar obj=2.5           | n=  98 gan=40.8% neto=+3.50±4.19 R=+0.20 | n=  47 gan=34.0% neto=-0.87±3.32 R=-0.09
T Londres impulso4ATR s/confirmar obj=5             | n=  96 gan=35.4% neto=+1.70±3.65 R=+0.20 | n=  47 gan=29.8% neto=-0.60±3.75 R=+0.02
== RUPTURA FALLIDA Londres
F Londres va c/agresión obj=poc                     | n=  32 gan=40.6% neto=-0.51±3.66 R=-0.02 | n=  24 gan=41.7% neto=+0.46±5.09 R=-0.22
F Londres va c/agresión obj=1                       | n=  39 gan=56.4% neto=-0.85±3.08 R=+0.09 | n=  28 gan=42.9% neto=+0.17±4.51 R=-0.16
F Londres va c/agresión obj=2.5                     | n=  39 gan=30.8% neto=-3.25±3.46 R=-0.29 | n=  28 gan=42.9% neto=+3.12±6.28 R=+0.10
F Londres va s/confirmar obj=poc                    | n= 134 gan=31.3% neto=-0.35±2.33 R=-0.11 | n=  73 gan=37.0% neto=+0.41±2.77 R=-0.06
F Londres va s/confirmar obj=1                      | n= 152 gan=51.3% neto=-0.70±1.45 R=-0.04 | n=  84 gan=47.6% neto=-0.12±2.03 R=-0.09
F Londres va s/confirmar obj=2.5                    | n= 152 gan=29.6% neto=-1.94±1.81 R=-0.26 | n=  84 gan=35.7% neto=+0.67±2.74 R=-0.08
F Londres ext c/agresión obj=poc                    | n=  34 gan=20.6% neto=-7.27±4.27 R=-0.48 | n=  29 gan=34.5% neto=-0.08±4.81 R=-0.18
F Londres ext c/agresión obj=1                      | n=  36 gan=36.1% neto=-3.59±4.70 R=-0.18 | n=  30 gan=50.0% neto=+1.26±4.50 R=+0.02
F Londres ext c/agresión obj=2.5                    | n=  36 gan=22.2% neto=-6.96±4.29 R=-0.37 | n=  30 gan=33.3% neto=+0.90±5.66 R=-0.12
F Londres ext s/confirmar obj=poc                   | n= 116 gan=25.9% neto=-5.38±2.65 R=-0.30 | n=  60 gan=38.3% neto=+3.84±5.16 R=+0.41
F Londres ext s/confirmar obj=1                     | n= 121 gan=39.7% neto=-3.97±2.41 R=-0.19 | n=  61 gan=54.1% neto=+0.76±2.56 R=+0.06
F Londres ext s/confirmar obj=2.5                   | n= 121 gan=25.6% neto=-5.49±2.53 R=-0.33 | n=  61 gan=39.3% neto=+1.37±3.38 R=+0.08

== TENDENCIA todo
T todo impulso2ATR c/agresión obj=ext               | n= 348 gan=69.0% neto=-0.16±0.92 R=-0.04 | n= 113 gan=64.6% neto=-0.31±0.90 R=-0.09
T todo impulso2ATR c/agresión obj=2.5               | n= 371 gan=33.2% neto=+2.34±2.66 R=+0.08 | n= 144 gan=34.0% neto=+0.58±2.02 R=+0.05
T todo impulso2ATR c/agresión obj=5                 | n= 328 gan=22.6% neto=+1.25±3.40 R=+0.07 | n= 134 gan=23.9% neto=+1.55±3.10 R=+0.07
T todo impulso2ATR s/confirmar obj=ext              | n=1308 gan=53.5% neto=+0.21±0.57 R=-0.02 | n= 494 gan=48.8% neto=-0.63±0.55 R=-0.15
T todo impulso2ATR s/confirmar obj=2.5              | n=1071 gan=32.8% neto=+1.49±1.25 R=+0.02 | n= 446 gan=30.9% neto=-0.18±1.02 R=-0.06
T todo impulso2ATR s/confirmar obj=5                | n= 892 gan=23.8% neto=+1.74±1.70 R=+0.08 | n= 380 gan=21.6% neto=-0.28±1.44 R=-0.05
T todo impulso3ATR c/agresión obj=ext               | n= 243 gan=62.6% neto=+0.36±1.29 R=-0.07 | n=  83 gan=51.8% neto=-0.87±1.43 R=-0.16
T todo impulso3ATR c/agresión obj=2.5               | n= 244 gan=33.6% neto=+1.78±3.26 R=+0.08 | n=  88 gan=36.4% neto=+0.69±3.01 R=+0.09
T todo impulso3ATR c/agresión obj=5                 | n= 233 gan=21.5% neto=-1.59±3.65 R=-0.02 | n=  84 gan=26.2% neto=+1.93±4.28 R=+0.15
T todo impulso3ATR s/confirmar obj=ext              | n= 720 gan=44.9% neto=-0.22±0.91 R=-0.10 | n= 254 gan=43.3% neto=+0.07±1.03 R=-0.03
T todo impulso3ATR s/confirmar obj=2.5              | n= 644 gan=29.8% neto=+0.41±1.56 R=-0.08 | n= 247 gan=31.6% neto=-0.03±1.48 R=-0.02
T todo impulso3ATR s/confirmar obj=5                | n= 584 gan=20.9% neto=+0.18±2.02 R=-0.02 | n= 227 gan=20.7% neto=-0.32±1.91 R=-0.02
T todo impulso4ATR c/agresión obj=ext               | n= 185 gan=49.7% neto=+0.20±1.94 R=-0.17 | n=  65 gan=52.3% neto=-2.09±2.90 R=-0.08
T todo impulso4ATR c/agresión obj=2.5               | n= 191 gan=28.8% neto=+1.23±3.78 R=-0.08 | n=  68 gan=35.3% neto=-1.38±4.18 R=+0.07
T todo impulso4ATR c/agresión obj=5                 | n= 183 gan=20.2% neto=-0.87±4.43 R=-0.12 | n=  66 gan=27.3% neto=-0.30±5.30 R=+0.20
T todo impulso4ATR s/confirmar obj=ext              | n= 439 gan=39.9% neto=+0.37±1.53 R=-0.04 | n= 176 gan=36.9% neto=-0.97±1.34 R=-0.01
T todo impulso4ATR s/confirmar obj=2.5              | n= 428 gan=31.3% neto=+1.09±2.04 R=-0.01 | n= 174 gan=33.3% neto=-0.56±1.78 R=+0.05
T todo impulso4ATR s/confirmar obj=5                | n= 402 gan=19.9% neto=+0.16±2.52 R=-0.05 | n= 165 gan=21.2% neto=-0.96±2.14 R=+0.05
== RUPTURA FALLIDA todo
F todo va c/agresión obj=poc                        | n= 137 gan=47.4% neto=+3.29±3.21 R=+0.19 | n= 101 gan=33.7% neto=-1.28±2.68 R=-0.21
F todo va c/agresión obj=1                          | n= 173 gan=54.9% neto=+1.11±3.00 R=+0.07 | n= 121 gan=48.8% neto=+1.54±2.63 R=-0.06
F todo va c/agresión obj=2.5                        | n= 173 gan=33.5% neto=+2.47±4.43 R=-0.01 | n= 121 gan=35.5% neto=+2.28±3.63 R=+0.03
F todo va s/confirmar obj=poc                       | n= 511 gan=35.6% neto=+1.12±1.61 R=+0.10 | n= 304 gan=32.2% neto=-0.74±1.47 R=-0.13
F todo va s/confirmar obj=1                         | n= 594 gan=52.9% neto=+0.11±1.17 R=+0.01 | n= 344 gan=50.9% neto=+0.31±1.17 R=-0.04
F todo va s/confirmar obj=2.5                       | n= 594 gan=30.1% neto=-0.10±1.70 R=-0.08 | n= 344 gan=32.0% neto=+0.38±1.66 R=-0.04
F todo ext c/agresión obj=poc                       | n= 145 gan=26.2% neto=-3.88±4.65 R=-0.26 | n=  88 gan=33.0% neto=-0.06±3.29 R=-0.17
F todo ext c/agresión obj=1                         | n= 155 gan=48.4% neto=-2.51±3.73 R=-0.06 | n=  93 gan=57.0% neto=+2.84±2.77 R=+0.08
F todo ext c/agresión obj=2.5                       | n= 155 gan=29.0% neto=-2.65±5.18 R=-0.16 | n=  93 gan=39.8% neto=+3.44±4.10 R=+0.14
F todo ext s/confirmar obj=poc                      | n= 460 gan=24.3% neto=-2.60±2.28 R=-0.13 | n= 245 gan=28.2% neto=+0.18±2.50 R=-0.06
F todo ext s/confirmar obj=1                        | n= 486 gan=46.9% neto=-2.25±1.59 R=-0.10 | n= 253 gan=53.0% neto=+0.69±1.37 R=-0.01
F todo ext s/confirmar obj=2.5                      | n= 486 gan=28.6% neto=-2.72±2.13 R=-0.15 | n= 253 gan=36.0% neto=+0.93±2.01 R=+0.04

variantes 90 positivas elección 46 positivas en ambas 17

base n 515 neto 1.85±2.00  R 0.070±0.139 t=1.81 stop medio USD 8.1
sin las 5 mejores: 0.63; sin las 10 mejores: -0.16
ym    2025-12  2026-01  2026-02  2026-03  2026-04  2026-05  2026-06  2026-07  2026-08  2026-09  2026-10  2026-11  2026-12
n        20.0     51.0     51.0     49.0     35.0     29.0     40.0     51.0     45.0     34.0     30.0     45.0     35.0
neto    -95.9    645.0     22.5    159.9    -72.3     77.8     30.7    159.6    -59.2     16.2     37.6     24.3      5.0
R       -10.6     21.6      7.8      3.7    -12.4      4.5      5.6     18.9    -10.3      2.0      3.1     -3.3      5.4
meses positivos 10 de 13
racha: peor caída en R 19.8 total R 36.1

sensibilidad (cambiando de a poco cada parámetro)
versiones 72 positivas total 63 en ambas 54 neto mediano 0.82  R mediano 0.026
         eleccion  confirm  neto     R
ruptura                               
False        0.53     0.45  0.51  0.00
True         1.32     0.47  1.08  0.04
         eleccion  confirm  neto     R
impulso                               
1.5          1.16     0.34  0.93  0.01
2.0          1.62     0.07  1.20  0.04
2.5          0.87     0.97  0.89  0.07
3.0          0.06     0.47  0.16 -0.04

control dirección al azar: media -0.25, la real supera al 100% de los sorteos
```
