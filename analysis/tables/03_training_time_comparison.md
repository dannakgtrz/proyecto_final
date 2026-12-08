# Tabla 3. Comparación de Tiempo de Entrenamiento por Configuración (Mediana e IQR)

> Unidades: milisegundos (ms). Repeticiones medidas por celda: columna n_reps (n=5 o n=3). Celdas OMITIDO / N/A corresponden a guardias preventivas documentadas (nunca imputadas como 0).

| config_code | config_label | n_reps | webgpu_native_median_ms | webgpu_native_iqr_ms | tfjs_webgpu_median_ms | tfjs_webgl_median_ms | tfjs_cpu_median_ms | tf_python_cpu_median_ms | fastest_implementation | ratio_second_over_first |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C01 | 1k×2 (100e) | 5 | 8.30 | 0.20 | 133.90 | 74.30 | 36.70 | 6.94 | TF Python CPU | 1.20× |
| C02 | 10k×2 (100e) | 5 | 16.30 | 0.60 | 127.60 | 81.80 | 128.00 | 8.76 | TF Python CPU | 1.86× |
| C03 | 100k×2 (100e) | 5 | 25.40 | 0.80 | 202.90 | 91.30 | 1622.40 | 30.77 | WebGPU Nativo | 1.21× |
| C04 | 1M×2 (50e) | 3 | 119.00 | 1.45 | 806.90 | 397.50 | 10094.10 | 131.75 | WebGPU Nativo | 1.11× |
| C05 | 10k×10 (100e) | 5 | 15.50 | 1.80 | 71.20 | 82.30 | 363.60 | 10.85 | TF Python CPU | 1.43× |
| C06 | 10k×50 (100e) | 5 | 33.60 | 7.80 | 77.10 | 159.90 | 970.20 | 42.18 | WebGPU Nativo | 1.26× |
| C07 | 10k×100 (100e) | 5 | 123.50 | 9.80 | 115.80 | 153.90 | 1201.70 | 48.96 | TF Python CPU | 2.37× |
| C08 | 100k×50 (50e) | 3 | 256.60 | 13.25 | 174.00 | 545.00 | OMITIDO | 109.58 | TF Python CPU | 1.59× |
| C09 | 100k×100 (50e) | 3 | 155.90 | 3.80 | 323.30 | 1277.20 | OMITIDO | 192.44 | WebGPU Nativo | 1.23× |
| C10 | 1M×10 (50e) | 3 | 195.60 | 16.25 | 883.70 | 1595.90 | OMITIDO | 279.05 | WebGPU Nativo | 1.43× |
| C11 | 1M×50 (30e) | 3 | 537.50 | 236.90 | 1085.60 | 4797.70 | OMITIDO | 666.50 | WebGPU Nativo | 1.24× |
| C12 | 1M×100 (30e) | 3 | 1784.30 | 268.45 | 4274.40 | OMITIDO | OMITIDO | 1358.12 | TF Python CPU | 1.31× |
