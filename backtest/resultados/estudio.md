# Estudio de umbrales · XAUUSDT M15 · 11/12/2025 a 26/12/2026

35.115 velas. Neto = USD por operación (lote 0,01) con 0,40 de costo; ± es el margen del 95 %. Entrada en la apertura de la vela siguiente, salida en lo que toque primero o a las 4 h. Sin fines de semana ni horas con el oro cerrado en el bróker.

Control: 396 alertas reales del servidor cruzadas con este cálculo, con la misma lectura y el mismo resultado en todas.

```
ELECCIÓN dic25-ago26 | CONFIRMACIÓN sep-dic26
azar: siempre compra                      | n=16489 acierto=48.6% neto=-0.64±0.15 | n= 7722 acierto=46.2% neto=-1.11±0.21
azar: siempre venta                       | n=16489 acierto=51.4% neto=-0.17±0.15 | n= 7722 acierto=53.7% neto=+0.29±0.21

-- umbral, Bien+flecha, ±10
umbral>=50                                | n= 4318 acierto=48.8% neto=-0.63±0.29 | n= 1935 acierto=49.3% neto=-0.58±0.43
umbral>=60                                | n= 4318 acierto=48.8% neto=-0.63±0.29 | n= 1935 acierto=49.3% neto=-0.58±0.43
umbral>=67                                | n= 4316 acierto=48.8% neto=-0.62±0.29 | n= 1934 acierto=49.3% neto=-0.58±0.43
umbral>=70                                | n= 3904 acierto=49.2% neto=-0.54±0.31 | n= 1726 acierto=49.6% neto=-0.52±0.45
umbral>=72                                | n= 3594 acierto=49.1% neto=-0.56±0.32 | n= 1605 acierto=49.7% neto=-0.49±0.47
umbral>=75                                | n= 3188 acierto=49.3% neto=-0.53±0.34 | n= 1384 acierto=50.2% neto=-0.41±0.50
umbral>=80                                | n= 2474 acierto=49.4% neto=-0.53±0.38 | n= 1089 acierto=49.8% neto=-0.46±0.56
umbral>=85                                | n= 1804 acierto=48.4% neto=-0.72±0.45 | n=  772 acierto=49.5% neto=-0.52±0.67
umbral>=90                                | n= 1193 acierto=50.7% neto=-0.31±0.55 | n=  498 acierto=47.8% neto=-0.82±0.82
umbral>=95                                | n=  607 acierto=50.3% neto=-0.37±0.77 | n=  248 acierto=44.6% neto=-1.34±1.14
umbral>=98                                | n=  298 acierto=50.2% neto=-0.37±1.09 | n=  115 acierto=46.7% neto=-0.97±1.65

-- mismas, objetivo/stop en ATR 1/1
umbral>=67 1ATR                           | n= 4316 acierto=49.7% neto=-0.31±0.38 | n= 1934 acierto=49.2% neto=-0.48±0.37
umbral>=75 1ATR                           | n= 3188 acierto=49.9% neto=-0.31±0.43 | n= 1384 acierto=50.5% neto=-0.27±0.43
umbral>=80 1ATR                           | n= 2474 acierto=49.7% neto=-0.31±0.48 | n= 1089 acierto=50.2% neto=-0.26±0.49
umbral>=85 1ATR                           | n= 1804 acierto=49.0% neto=-0.47±0.55 | n=  772 acierto=50.5% neto=-0.24±0.56
umbral>=90 1ATR                           | n= 1193 acierto=49.6% neto=-0.40±0.65 | n=  498 acierto=50.0% neto=-0.27±0.69
umbral>=95 1ATR                           | n=  607 acierto=49.1% neto=-0.66±0.87 | n=  248 acierto=45.6% neto=-1.04±0.92

-- objetivos con umbral 75
+5/-5                                     | n= 3188 acierto=50.0% neto=-0.40±0.17 | n= 1384 acierto=49.7% neto=-0.44±0.26
+7/-7                                     | n= 3188 acierto=49.2% neto=-0.51±0.24 | n= 1384 acierto=48.1% neto=-0.68±0.36
+10/-10                                   | n= 3188 acierto=49.3% neto=-0.53±0.34 | n= 1384 acierto=50.2% neto=-0.41±0.50
+15/-15                                   | n= 3188 acierto=49.3% neto=-0.55±0.48 | n= 1384 acierto=50.5% neto=-0.43±0.69
+20/-20                                   | n= 3188 acierto=49.7% neto=-0.49±0.59 | n= 1384 acierto=51.2% neto=-0.23±0.83
+10/-5                                    | n= 3188 acierto=32.4% neto=-0.51±0.24 | n= 1384 acierto=31.4% neto=-0.64±0.36
+20/-10                                   | n= 3188 acierto=30.7% neto=-0.51±0.45 | n= 1384 acierto=30.6% neto=-0.28±0.66
+30/-10                                   | n= 3188 acierto=20.0% neto=-0.31±0.52 | n= 1384 acierto=20.3% neto=+0.16±0.77
+10/-20                                   | n= 3188 acierto=68.8% neto=-0.40±0.45 | n= 1384 acierto=70.3% neto=-0.56±0.65
+5/-15                                    | n= 3188 acierto=76.1% neto=-0.33±0.29 | n= 1384 acierto=76.2% neto=-0.47±0.44
+40/-20                                   | n= 3188 acierto=24.2% neto=-0.29±0.71 | n= 1384 acierto=23.1% neto=+0.32±0.98

-- filtros (umbral 75, 1 ATR)
Londres 7-16                              | n= 1271 acierto=47.8% neto=-0.85±0.68 | n=  546 acierto=51.6% neto=-0.18±0.69
NY 12-20                                  | n= 1084 acierto=49.7% neto=-0.47±0.82 | n=  505 acierto=50.1% neto=-0.46±0.80
Asia                                      | n= 1068 acierto=50.3% neto=-0.07±0.73 | n=  435 acierto=50.3% neto=-0.33±0.74
delta a favor                             | n= 2024 acierto=49.8% neto=-0.25±0.53 | n=  984 acierto=50.8% neto=-0.06±0.51
delta>=.1                                 | n= 1161 acierto=49.2% neto=-0.45±0.60 | n=  547 acierto=47.7% neto=-0.65±0.63
delta en contra                           | n= 1164 acierto=50.1% neto=-0.43±0.71 | n=  400 acierto=49.7% neto=-0.77±0.79
clv fuerte                                | n= 1973 acierto=50.0% neto=-0.35±0.53 | n=  930 acierto=49.6% neto=-0.28±0.53
rvol>=1.3                                 | n=  762 acierto=46.7% neto=-0.83±0.85 | n=  362 acierto=52.9% neto=+0.14±0.85
rvol>=2                                   | n=  283 acierto=43.8% neto=-1.56±1.44 | n=  150 acierto=44.3% neto=-0.99±1.34
rvol<.7                                   | n= 1379 acierto=51.3% neto=-0.20±0.64 | n=  575 acierto=48.6% neto=-0.47±0.67
rango>=1.5ATR                             | n=  395 acierto=44.4% neto=-1.44±1.07 | n=  209 acierto=45.9% neto=-0.58±1.05
tend 1h                                   | n= 1822 acierto=50.1% neto=-0.10±0.56 | n=  827 acierto=51.2% neto=-0.23±0.56
tend 4h                                   | n= 1626 acierto=50.8% neto=-0.17±0.61 | n=  775 acierto=52.1% neto=-0.19±0.57
tend 1d                                   | n= 1617 acierto=50.9% neto=-0.08±0.62 | n=  687 acierto=52.2% neto=-0.30±0.61
contra 4h                                 | n= 1562 acierto=49.0% neto=-0.46±0.60 | n=  609 acierto=48.5% neto=-0.37±0.65
contra 1d                                 | n= 1571 acierto=48.9% neto=-0.55±0.59 | n=  697 acierto=48.8% neto=-0.24±0.61
4h y 1d                                   | n= 1251 acierto=50.4% neto=-0.19±0.71 | n=  541 acierto=52.4% neto=-0.29±0.69

-- Cuidado (señal contra vela) y sentido inverso
Cuidado >=75, según señal                 | n= 3010 acierto=50.1% neto=-0.37±0.49 | n= 1329 acierto=51.2% neto=+0.01±0.44
INVERSA Bien >=75                         | n= 3188 acierto=50.1% neto=-0.49±0.43 | n= 1384 acierto=49.4% neto=-0.54±0.43
Cuidado >=85, según señal                 | n= 1948 acierto=50.4% neto=-0.26±0.58 | n=  857 acierto=51.3% neto=+0.00±0.55
INVERSA Bien >=85                         | n= 1804 acierto=51.0% neto=-0.33±0.55 | n=  772 acierto=49.5% neto=-0.56±0.56
Cuidado >=95, según señal                 | n=  704 acierto=53.0% neto=+0.26±0.99 | n=  289 acierto=48.0% neto=-0.83±0.90
INVERSA Bien >=95                         | n=  607 acierto=50.9% neto=-0.14±0.87 | n=  248 acierto=54.4% neto=+0.24±0.92
```
