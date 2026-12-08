# Tabla 7. Escalabilidad según el Número de Características D

> Unidades: ms, ms/época, ns/(muestra·época), ns/Op_est, GFLOP/s estimados y %. Repeticiones en n_valid. Serie principal N=10,000 mantiene E=100 estrictamente constantes; N=100k y N=1M normalizan a ms/época.

| slice_name | implementation | config_code | samples_n | features_d | epochs | n_valid | train_median_ms | train_ms_per_epoch | train_ns_per_sample_epoch | train_ns_per_est_op | est_effective_gflops | pct_increase_train_ms_per_epoch | empirical_scaling_exponent_alpha |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Serie principal por D (N = 10,000, E = 100 constantes) | WebGPU Nativo | C02 | 10,000 | 2 | 100 | 5 | 16.30 | 0.16 | 16.30 | 1.358 | 0.736 | N/A | N/A |
| Serie principal por D (N = 10,000, E = 100 constantes) | WebGPU Nativo | C05 | 10,000 | 10 | 100 | 5 | 15.50 | 0.15 | 15.50 | 0.352 | 2.839 | -4.91% | -0.031 |
| Serie principal por D (N = 10,000, E = 100 constantes) | WebGPU Nativo | C06 | 10,000 | 50 | 100 | 5 | 33.60 | 0.34 | 33.60 | 0.165 | 6.072 | 116.77% | 0.481 |
| Serie principal por D (N = 10,000, E = 100 constantes) | WebGPU Nativo | C07 | 10,000 | 100 | 100 | 5 | 123.50 | 1.24 | 123.50 | 0.306 | 3.271 | 267.56% | 1.878 |
| Serie principal por D (N = 10,000, E = 100 constantes) | TF.js WebGPU | C02 | 10,000 | 2 | 100 | 5 | 127.60 | 1.28 | 127.60 | 10.633 | 0.094 | N/A | N/A |
| Serie principal por D (N = 10,000, E = 100 constantes) | TF.js WebGPU | C05 | 10,000 | 10 | 100 | 5 | 71.20 | 0.71 | 71.20 | 1.618 | 0.618 | -44.20% | -0.362 |
| Serie principal por D (N = 10,000, E = 100 constantes) | TF.js WebGPU | C06 | 10,000 | 50 | 100 | 5 | 77.10 | 0.77 | 77.10 | 0.378 | 2.646 | 8.29% | 0.049 |
| Serie principal por D (N = 10,000, E = 100 constantes) | TF.js WebGPU | C07 | 10,000 | 100 | 100 | 5 | 115.80 | 1.16 | 115.80 | 0.287 | 3.489 | 50.19% | 0.587 |
| Serie principal por D (N = 10,000, E = 100 constantes) | TF.js WebGL | C02 | 10,000 | 2 | 100 | 5 | 81.80 | 0.82 | 81.80 | 6.816 | 0.147 | N/A | N/A |
| Serie principal por D (N = 10,000, E = 100 constantes) | TF.js WebGL | C05 | 10,000 | 10 | 100 | 5 | 82.30 | 0.82 | 82.30 | 1.870 | 0.535 | 0.61% | 0.004 |
| Serie principal por D (N = 10,000, E = 100 constantes) | TF.js WebGL | C06 | 10,000 | 50 | 100 | 5 | 159.90 | 1.60 | 159.90 | 0.784 | 1.276 | 94.29% | 0.413 |
| Serie principal por D (N = 10,000, E = 100 constantes) | TF.js WebGL | C07 | 10,000 | 100 | 100 | 5 | 153.90 | 1.54 | 153.90 | 0.381 | 2.625 | -3.75% | -0.055 |
| Serie principal por D (N = 10,000, E = 100 constantes) | TF.js CPU | C02 | 10,000 | 2 | 100 | 5 | 128.00 | 1.28 | 128.00 | 10.666 | 0.094 | N/A | N/A |
| Serie principal por D (N = 10,000, E = 100 constantes) | TF.js CPU | C05 | 10,000 | 10 | 100 | 5 | 363.60 | 3.64 | 363.60 | 8.263 | 0.121 | 184.06% | 0.649 |
| Serie principal por D (N = 10,000, E = 100 constantes) | TF.js CPU | C06 | 10,000 | 50 | 100 | 5 | 970.20 | 9.70 | 970.20 | 4.756 | 0.210 | 166.83% | 0.610 |
| Serie principal por D (N = 10,000, E = 100 constantes) | TF.js CPU | C07 | 10,000 | 100 | 100 | 5 | 1201.70 | 12.02 | 1201.70 | 2.974 | 0.336 | 23.86% | 0.309 |
| Serie principal por D (N = 10,000, E = 100 constantes) | TF Python CPU | C02 | 10,000 | 2 | 100 | 5 | 8.76 | 0.09 | 8.76 | 0.730 | 1.369 | N/A | N/A |
| Serie principal por D (N = 10,000, E = 100 constantes) | TF Python CPU | C05 | 10,000 | 10 | 100 | 5 | 10.85 | 0.11 | 10.85 | 0.247 | 4.054 | 23.84% | 0.133 |
| Serie principal por D (N = 10,000, E = 100 constantes) | TF Python CPU | C06 | 10,000 | 50 | 100 | 5 | 42.18 | 0.42 | 42.18 | 0.207 | 4.837 | 288.58% | 0.843 |
| Serie principal por D (N = 10,000, E = 100 constantes) | TF Python CPU | C07 | 10,000 | 100 | 100 | 5 | 48.96 | 0.49 | 48.96 | 0.121 | 8.252 | 16.09% | 0.215 |
| Serie complementaria por D (N = 100,000) | WebGPU Nativo | C03 | 100,000 | 2 | 100 | 5 | 25.40 | 0.25 | 2.54 | 0.212 | 4.724 | N/A | N/A |
| Serie complementaria por D (N = 100,000) | WebGPU Nativo | C08 | 100,000 | 50 | 50 | 3 | 256.60 | 5.13 | 51.32 | 0.252 | 3.975 | 1920.47% | 0.934 |
| Serie complementaria por D (N = 100,000) | WebGPU Nativo | C09 | 100,000 | 100 | 50 | 3 | 155.90 | 3.12 | 31.18 | 0.077 | 12.957 | -39.24% | -0.719 |
| Serie complementaria por D (N = 100,000) | TF.js WebGPU | C03 | 100,000 | 2 | 100 | 5 | 202.90 | 2.03 | 20.29 | 1.691 | 0.591 | N/A | N/A |
| Serie complementaria por D (N = 100,000) | TF.js WebGPU | C08 | 100,000 | 50 | 50 | 3 | 174.00 | 3.48 | 34.80 | 0.171 | 5.862 | 71.51% | 0.168 |
| Serie complementaria por D (N = 100,000) | TF.js WebGPU | C09 | 100,000 | 100 | 50 | 3 | 323.30 | 6.47 | 64.66 | 0.160 | 6.248 | 85.80% | 0.894 |
| Serie complementaria por D (N = 100,000) | TF.js WebGL | C03 | 100,000 | 2 | 100 | 5 | 91.30 | 0.91 | 9.13 | 0.761 | 1.314 | N/A | N/A |
| Serie complementaria por D (N = 100,000) | TF.js WebGL | C08 | 100,000 | 50 | 50 | 3 | 545.00 | 10.90 | 109.00 | 0.534 | 1.872 | 1093.87% | 0.770 |
| Serie complementaria por D (N = 100,000) | TF.js WebGL | C09 | 100,000 | 100 | 50 | 3 | 1277.20 | 25.54 | 255.44 | 0.632 | 1.582 | 134.35% | 1.229 |
| Serie complementaria por D (N = 100,000) | TF.js CPU | C03 | 100,000 | 2 | 100 | 5 | 1622.40 | 16.22 | 162.24 | 13.520 | 0.074 | N/A | N/A |
| Serie complementaria por D (N = 100,000) | TF Python CPU | C03 | 100,000 | 2 | 100 | 5 | 30.77 | 0.31 | 3.08 | 0.256 | 3.900 | N/A | N/A |
| Serie complementaria por D (N = 100,000) | TF Python CPU | C08 | 100,000 | 50 | 50 | 3 | 109.58 | 2.19 | 21.92 | 0.107 | 9.309 | 612.20% | 0.610 |
| Serie complementaria por D (N = 100,000) | TF Python CPU | C09 | 100,000 | 100 | 50 | 3 | 192.44 | 3.85 | 38.49 | 0.095 | 10.497 | 75.62% | 0.812 |
| Serie complementaria por D (N = 1,000,000) | WebGPU Nativo | C04 | 1,000,000 | 2 | 50 | 3 | 119.00 | 2.38 | 2.38 | 0.198 | 5.042 | N/A | N/A |
| Serie complementaria por D (N = 1,000,000) | WebGPU Nativo | C10 | 1,000,000 | 10 | 50 | 3 | 195.60 | 3.91 | 3.91 | 0.089 | 11.247 | 64.37% | 0.309 |
| Serie complementaria por D (N = 1,000,000) | WebGPU Nativo | C11 | 1,000,000 | 50 | 30 | 3 | 537.50 | 17.92 | 17.92 | 0.088 | 11.386 | 357.99% | 0.945 |
| Serie complementaria por D (N = 1,000,000) | WebGPU Nativo | C12 | 1,000,000 | 100 | 30 | 3 | 1784.30 | 59.48 | 59.48 | 0.147 | 6.793 | 231.96% | 1.731 |
| Serie complementaria por D (N = 1,000,000) | TF.js WebGPU | C04 | 1,000,000 | 2 | 50 | 3 | 806.90 | 16.14 | 16.14 | 1.345 | 0.744 | N/A | N/A |
| Serie complementaria por D (N = 1,000,000) | TF.js WebGPU | C10 | 1,000,000 | 10 | 50 | 3 | 883.70 | 17.67 | 17.67 | 0.402 | 2.490 | 9.52% | 0.056 |
| Serie complementaria por D (N = 1,000,000) | TF.js WebGPU | C11 | 1,000,000 | 50 | 30 | 3 | 1085.60 | 36.19 | 36.19 | 0.177 | 5.637 | 104.75% | 0.445 |
| Serie complementaria por D (N = 1,000,000) | TF.js WebGPU | C12 | 1,000,000 | 100 | 30 | 3 | 4274.40 | 142.48 | 142.48 | 0.353 | 2.835 | 293.74% | 1.977 |
| Serie complementaria por D (N = 1,000,000) | TF.js WebGL | C04 | 1,000,000 | 2 | 50 | 3 | 397.50 | 7.95 | 7.95 | 0.662 | 1.509 | N/A | N/A |
| Serie complementaria por D (N = 1,000,000) | TF.js WebGL | C10 | 1,000,000 | 10 | 50 | 3 | 1595.90 | 31.92 | 31.92 | 0.725 | 1.379 | 301.48% | 0.864 |
| Serie complementaria por D (N = 1,000,000) | TF.js WebGL | C11 | 1,000,000 | 50 | 30 | 3 | 4797.70 | 159.92 | 159.92 | 0.784 | 1.276 | 401.04% | 1.001 |
| Serie complementaria por D (N = 1,000,000) | TF.js CPU | C04 | 1,000,000 | 2 | 50 | 3 | 10094.10 | 201.88 | 201.88 | 16.823 | 0.059 | N/A | N/A |
| Serie complementaria por D (N = 1,000,000) | TF Python CPU | C04 | 1,000,000 | 2 | 50 | 3 | 131.75 | 2.63 | 2.63 | 0.220 | 4.554 | N/A | N/A |
| Serie complementaria por D (N = 1,000,000) | TF Python CPU | C10 | 1,000,000 | 10 | 50 | 3 | 279.05 | 5.58 | 5.58 | 0.127 | 7.884 | 111.80% | 0.466 |
| Serie complementaria por D (N = 1,000,000) | TF Python CPU | C11 | 1,000,000 | 50 | 30 | 3 | 666.50 | 22.22 | 22.22 | 0.109 | 9.182 | 298.08% | 0.858 |
| Serie complementaria por D (N = 1,000,000) | TF Python CPU | C12 | 1,000,000 | 100 | 30 | 3 | 1358.12 | 45.27 | 45.27 | 0.112 | 8.924 | 103.77% | 1.027 |
