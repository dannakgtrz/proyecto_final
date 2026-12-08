# Tabla 6. Escalabilidad según el Número de Muestras N

> Unidades: ms, ms/época, ns/(muestra·época), ns/Op_est, GFLOP/s estimados y %. Repeticiones en n_valid. Ops_epoca = 4·N·D + 4·N + 2·(D+1). El exponente empírico α = log(T2/T1)/log(S2/S1) sobre ms/época caracteriza el régimen: α < 0.7 (dominado por sobrecarga fija/latencia de despacho), 0.7 ≤ α ≤ 1.15 (escalamiento cuasi-lineal esperado en O(N·D)), α > 1.15 (saturación de caché/memoria).

| slice_name | implementation | config_code | samples_n | features_d | epochs | n_valid | train_median_ms | train_ms_per_epoch | train_ns_per_sample_epoch | train_ns_per_est_op | est_effective_gflops | pct_increase_train_ms_per_epoch | empirical_scaling_exponent_alpha |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Serie principal por N (D = 2) | WebGPU Nativo | C01 | 1,000 | 2 | 100 | 5 | 8.30 | 0.08 | 83.00 | 6.913 | 0.145 | N/A | N/A |
| Serie principal por N (D = 2) | WebGPU Nativo | C02 | 10,000 | 2 | 100 | 5 | 16.30 | 0.16 | 16.30 | 1.358 | 0.736 | 96.39% | 0.293 |
| Serie principal por N (D = 2) | WebGPU Nativo | C03 | 100,000 | 2 | 100 | 5 | 25.40 | 0.25 | 2.54 | 0.212 | 4.724 | 55.83% | 0.193 |
| Serie principal por N (D = 2) | WebGPU Nativo | C04 | 1,000,000 | 2 | 50 | 3 | 119.00 | 2.38 | 2.38 | 0.198 | 5.042 | 837.01% | 0.972 |
| Serie principal por N (D = 2) | TF.js WebGPU | C01 | 1,000 | 2 | 100 | 5 | 133.90 | 1.34 | 1339.00 | 111.528 | 0.009 | N/A | N/A |
| Serie principal por N (D = 2) | TF.js WebGPU | C02 | 10,000 | 2 | 100 | 5 | 127.60 | 1.28 | 127.60 | 10.633 | 0.094 | -4.71% | -0.021 |
| Serie principal por N (D = 2) | TF.js WebGPU | C03 | 100,000 | 2 | 100 | 5 | 202.90 | 2.03 | 20.29 | 1.691 | 0.591 | 59.01% | 0.201 |
| Serie principal por N (D = 2) | TF.js WebGPU | C04 | 1,000,000 | 2 | 50 | 3 | 806.90 | 16.14 | 16.14 | 1.345 | 0.744 | 695.37% | 0.901 |
| Serie principal por N (D = 2) | TF.js WebGL | C01 | 1,000 | 2 | 100 | 5 | 74.30 | 0.74 | 743.00 | 61.886 | 0.016 | N/A | N/A |
| Serie principal por N (D = 2) | TF.js WebGL | C02 | 10,000 | 2 | 100 | 5 | 81.80 | 0.82 | 81.80 | 6.816 | 0.147 | 10.09% | 0.042 |
| Serie principal por N (D = 2) | TF.js WebGL | C03 | 100,000 | 2 | 100 | 5 | 91.30 | 0.91 | 9.13 | 0.761 | 1.314 | 11.61% | 0.048 |
| Serie principal por N (D = 2) | TF.js WebGL | C04 | 1,000,000 | 2 | 50 | 3 | 397.50 | 7.95 | 7.95 | 0.662 | 1.509 | 770.76% | 0.940 |
| Serie principal por N (D = 2) | TF.js CPU | C01 | 1,000 | 2 | 100 | 5 | 36.70 | 0.37 | 367.00 | 30.568 | 0.033 | N/A | N/A |
| Serie principal por N (D = 2) | TF.js CPU | C02 | 10,000 | 2 | 100 | 5 | 128.00 | 1.28 | 128.00 | 10.666 | 0.094 | 248.77% | 0.543 |
| Serie principal por N (D = 2) | TF.js CPU | C03 | 100,000 | 2 | 100 | 5 | 1622.40 | 16.22 | 162.24 | 13.520 | 0.074 | 1167.50% | 1.103 |
| Serie principal por N (D = 2) | TF.js CPU | C04 | 1,000,000 | 2 | 50 | 3 | 10094.10 | 201.88 | 201.88 | 16.823 | 0.059 | 1144.34% | 1.095 |
| Serie principal por N (D = 2) | TF Python CPU | C01 | 1,000 | 2 | 100 | 5 | 6.94 | 0.07 | 69.44 | 5.783 | 0.173 | N/A | N/A |
| Serie principal por N (D = 2) | TF Python CPU | C02 | 10,000 | 2 | 100 | 5 | 8.76 | 0.09 | 8.76 | 0.730 | 1.369 | 26.23% | 0.101 |
| Serie principal por N (D = 2) | TF Python CPU | C03 | 100,000 | 2 | 100 | 5 | 30.77 | 0.31 | 3.08 | 0.256 | 3.900 | 251.08% | 0.545 |
| Serie principal por N (D = 2) | TF Python CPU | C04 | 1,000,000 | 2 | 50 | 3 | 131.75 | 2.63 | 2.63 | 0.220 | 4.554 | 756.30% | 0.933 |
| Serie complementaria por N (D = 50) | WebGPU Nativo | C06 | 10,000 | 50 | 100 | 5 | 33.60 | 0.34 | 33.60 | 0.165 | 6.072 | N/A | N/A |
| Serie complementaria por N (D = 50) | WebGPU Nativo | C08 | 100,000 | 50 | 50 | 3 | 256.60 | 5.13 | 51.32 | 0.252 | 3.975 | 1427.38% | 1.184 |
| Serie complementaria por N (D = 50) | WebGPU Nativo | C11 | 1,000,000 | 50 | 30 | 3 | 537.50 | 17.92 | 17.92 | 0.088 | 11.386 | 249.12% | 0.543 |
| Serie complementaria por N (D = 50) | TF.js WebGPU | C06 | 10,000 | 50 | 100 | 5 | 77.10 | 0.77 | 77.10 | 0.378 | 2.646 | N/A | N/A |
| Serie complementaria por N (D = 50) | TF.js WebGPU | C08 | 100,000 | 50 | 50 | 3 | 174.00 | 3.48 | 34.80 | 0.171 | 5.862 | 351.36% | 0.655 |
| Serie complementaria por N (D = 50) | TF.js WebGPU | C11 | 1,000,000 | 50 | 30 | 3 | 1085.60 | 36.19 | 36.19 | 0.177 | 5.637 | 939.85% | 1.017 |
| Serie complementaria por N (D = 50) | TF.js WebGL | C06 | 10,000 | 50 | 100 | 5 | 159.90 | 1.60 | 159.90 | 0.784 | 1.276 | N/A | N/A |
| Serie complementaria por N (D = 50) | TF.js WebGL | C08 | 100,000 | 50 | 50 | 3 | 545.00 | 10.90 | 109.00 | 0.534 | 1.872 | 581.68% | 0.834 |
| Serie complementaria por N (D = 50) | TF.js WebGL | C11 | 1,000,000 | 50 | 30 | 3 | 4797.70 | 159.92 | 159.92 | 0.784 | 1.276 | 1367.19% | 1.166 |
| Serie complementaria por N (D = 50) | TF.js CPU | C06 | 10,000 | 50 | 100 | 5 | 970.20 | 9.70 | 970.20 | 4.756 | 0.210 | N/A | N/A |
| Serie complementaria por N (D = 50) | TF Python CPU | C06 | 10,000 | 50 | 100 | 5 | 42.18 | 0.42 | 42.18 | 0.207 | 4.837 | N/A | N/A |
| Serie complementaria por N (D = 50) | TF Python CPU | C08 | 100,000 | 50 | 50 | 3 | 109.58 | 2.19 | 21.92 | 0.107 | 9.309 | 419.58% | 0.716 |
| Serie complementaria por N (D = 50) | TF Python CPU | C11 | 1,000,000 | 50 | 30 | 3 | 666.50 | 22.22 | 22.22 | 0.109 | 9.182 | 913.75% | 1.006 |
| Serie complementaria por N (D = 100) | WebGPU Nativo | C07 | 10,000 | 100 | 100 | 5 | 123.50 | 1.24 | 123.50 | 0.306 | 3.271 | N/A | N/A |
| Serie complementaria por N (D = 100) | WebGPU Nativo | C09 | 100,000 | 100 | 50 | 3 | 155.90 | 3.12 | 31.18 | 0.077 | 12.957 | 152.47% | 0.402 |
| Serie complementaria por N (D = 100) | WebGPU Nativo | C12 | 1,000,000 | 100 | 30 | 3 | 1784.30 | 59.48 | 59.48 | 0.147 | 6.793 | 1807.53% | 1.280 |
| Serie complementaria por N (D = 100) | TF.js WebGPU | C07 | 10,000 | 100 | 100 | 5 | 115.80 | 1.16 | 115.80 | 0.287 | 3.489 | N/A | N/A |
| Serie complementaria por N (D = 100) | TF.js WebGPU | C09 | 100,000 | 100 | 50 | 3 | 323.30 | 6.47 | 64.66 | 0.160 | 6.248 | 458.38% | 0.747 |
| Serie complementaria por N (D = 100) | TF.js WebGPU | C12 | 1,000,000 | 100 | 30 | 3 | 4274.40 | 142.48 | 142.48 | 0.353 | 2.835 | 2103.53% | 1.343 |
| Serie complementaria por N (D = 100) | TF.js WebGL | C07 | 10,000 | 100 | 100 | 5 | 153.90 | 1.54 | 153.90 | 0.381 | 2.625 | N/A | N/A |
| Serie complementaria por N (D = 100) | TF.js WebGL | C09 | 100,000 | 100 | 50 | 3 | 1277.20 | 25.54 | 255.44 | 0.632 | 1.582 | 1559.78% | 1.220 |
| Serie complementaria por N (D = 100) | TF.js CPU | C07 | 10,000 | 100 | 100 | 5 | 1201.70 | 12.02 | 1201.70 | 2.974 | 0.336 | N/A | N/A |
| Serie complementaria por N (D = 100) | TF Python CPU | C07 | 10,000 | 100 | 100 | 5 | 48.96 | 0.49 | 48.96 | 0.121 | 8.252 | N/A | N/A |
| Serie complementaria por N (D = 100) | TF Python CPU | C09 | 100,000 | 100 | 50 | 3 | 192.44 | 3.85 | 38.49 | 0.095 | 10.497 | 686.06% | 0.895 |
| Serie complementaria por N (D = 100) | TF Python CPU | C12 | 1,000,000 | 100 | 30 | 3 | 1358.12 | 45.27 | 45.27 | 0.112 | 8.924 | 1076.23% | 1.070 |
