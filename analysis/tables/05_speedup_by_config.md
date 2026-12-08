# Tabla 5. Speedup respecto a WebGPU Nativo por Configuración (Speedup = T_comparada / T_WebGPU)

> Unidades: adimensional (×); tiempos base en ms. Speedup > 1× indica WebGPU Nativo más rápido; Speedup < 1× indica la implementación comparada más rápida. Repeticiones por celda en n_reps_webgpu y n_reps_compared.

| config_code | config_label | n_reps_webgpu | compared_implementation | status | webgpu_train_median_ms | compared_train_median_ms | speedup_training_x | training_advantage | speedup_total_comparable_x | total_advantage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C01 | 1k×2 (100e) | 5 | TF.js WebGPU | MEDIDO | 8.30 | 133.90 | 16.13× | WebGPU Nativo | 6.21× | WebGPU Nativo |
| C01 | 1k×2 (100e) | 5 | TF.js WebGL | MEDIDO | 8.30 | 74.30 | 8.95× | WebGPU Nativo | 3.62× | WebGPU Nativo |
| C01 | 1k×2 (100e) | 5 | TF.js CPU | MEDIDO | 8.30 | 36.70 | 4.42× | WebGPU Nativo | 1.58× | WebGPU Nativo |
| C01 | 1k×2 (100e) | 5 | TF Python CPU | MEDIDO | 8.30 | 6.94 | 0.84× | TF Python CPU | 0.31× | TF Python CPU |
| C02 | 10k×2 (100e) | 5 | TF.js WebGPU | MEDIDO | 16.30 | 127.60 | 7.83× | WebGPU Nativo | 4.44× | WebGPU Nativo |
| C02 | 10k×2 (100e) | 5 | TF.js WebGL | MEDIDO | 16.30 | 81.80 | 5.02× | WebGPU Nativo | 3.22× | WebGPU Nativo |
| C02 | 10k×2 (100e) | 5 | TF.js CPU | MEDIDO | 16.30 | 128.00 | 7.85× | WebGPU Nativo | 4.14× | WebGPU Nativo |
| C02 | 10k×2 (100e) | 5 | TF Python CPU | MEDIDO | 16.30 | 8.76 | 0.54× | TF Python CPU | 0.30× | TF Python CPU |
| C03 | 100k×2 (100e) | 5 | TF.js WebGPU | MEDIDO | 25.40 | 202.90 | 7.99× | WebGPU Nativo | 5.49× | WebGPU Nativo |
| C03 | 100k×2 (100e) | 5 | TF.js WebGL | MEDIDO | 25.40 | 91.30 | 3.59× | WebGPU Nativo | 2.71× | WebGPU Nativo |
| C03 | 100k×2 (100e) | 5 | TF.js CPU | MEDIDO | 25.40 | 1622.40 | 63.87× | WebGPU Nativo | 41.30× | WebGPU Nativo |
| C03 | 100k×2 (100e) | 5 | TF Python CPU | MEDIDO | 25.40 | 30.77 | 1.21× | WebGPU Nativo | 0.81× | TF Python CPU |
| C04 | 1M×2 (50e) | 3 | TF.js WebGPU | MEDIDO | 119.00 | 806.90 | 6.78× | WebGPU Nativo | 5.45× | WebGPU Nativo |
| C04 | 1M×2 (50e) | 3 | TF.js WebGL | MEDIDO | 119.00 | 397.50 | 3.34× | WebGPU Nativo | 2.75× | WebGPU Nativo |
| C04 | 1M×2 (50e) | 3 | TF.js CPU | MEDIDO | 119.00 | 10094.10 | 84.82× | WebGPU Nativo | 66.98× | WebGPU Nativo |
| C04 | 1M×2 (50e) | 3 | TF Python CPU | MEDIDO | 119.00 | 131.75 | 1.11× | WebGPU Nativo | 0.92× | TF Python CPU |
| C05 | 10k×10 (100e) | 5 | TF.js WebGPU | MEDIDO | 15.50 | 71.20 | 4.59× | WebGPU Nativo | 2.57× | WebGPU Nativo |
| C05 | 10k×10 (100e) | 5 | TF.js WebGL | MEDIDO | 15.50 | 82.30 | 5.31× | WebGPU Nativo | 2.88× | WebGPU Nativo |
| C05 | 10k×10 (100e) | 5 | TF.js CPU | MEDIDO | 15.50 | 363.60 | 23.46× | WebGPU Nativo | 11.46× | WebGPU Nativo |
| C05 | 10k×10 (100e) | 5 | TF Python CPU | MEDIDO | 15.50 | 10.85 | 0.70× | TF Python CPU | 0.36× | TF Python CPU |
| C06 | 10k×50 (100e) | 5 | TF.js WebGPU | MEDIDO | 33.60 | 77.10 | 2.29× | WebGPU Nativo | 1.86× | WebGPU Nativo |
| C06 | 10k×50 (100e) | 5 | TF.js WebGL | MEDIDO | 33.60 | 159.90 | 4.76× | WebGPU Nativo | 3.50× | WebGPU Nativo |
| C06 | 10k×50 (100e) | 5 | TF.js CPU | MEDIDO | 33.60 | 970.20 | 28.88× | WebGPU Nativo | 20.26× | WebGPU Nativo |
| C06 | 10k×50 (100e) | 5 | TF Python CPU | MEDIDO | 33.60 | 42.18 | 1.26× | WebGPU Nativo | 0.92× | TF Python CPU |
| C07 | 10k×100 (100e) | 5 | TF.js WebGPU | MEDIDO | 123.50 | 115.80 | 0.94× | TF.js WebGPU | 0.89× | TF.js WebGPU |
| C07 | 10k×100 (100e) | 5 | TF.js WebGL | MEDIDO | 123.50 | 153.90 | 1.25× | WebGPU Nativo | 1.23× | WebGPU Nativo |
| C07 | 10k×100 (100e) | 5 | TF.js CPU | MEDIDO | 123.50 | 1201.70 | 9.73× | WebGPU Nativo | 8.58× | WebGPU Nativo |
| C07 | 10k×100 (100e) | 5 | TF Python CPU | MEDIDO | 123.50 | 48.96 | 0.40× | TF Python CPU | 0.37× | TF Python CPU |
| C08 | 100k×50 (50e) | 3 | TF.js WebGPU | MEDIDO | 256.60 | 174.00 | 0.68× | TF.js WebGPU | 0.61× | TF.js WebGPU |
| C08 | 100k×50 (50e) | 3 | TF.js WebGL | MEDIDO | 256.60 | 545.00 | 2.12× | WebGPU Nativo | 1.91× | WebGPU Nativo |
| C08 | 100k×50 (50e) | 3 | TF.js CPU | OMITIDO | 256.60 | N/A | OMITIDO | OMITIDO | OMITIDO | OMITIDO |
| C08 | 100k×50 (50e) | 3 | TF Python CPU | MEDIDO | 256.60 | 109.58 | 0.43× | TF Python CPU | 0.40× | TF Python CPU |
| C09 | 100k×100 (50e) | 3 | TF.js WebGPU | MEDIDO | 155.90 | 323.30 | 2.07× | WebGPU Nativo | 1.61× | WebGPU Nativo |
| C09 | 100k×100 (50e) | 3 | TF.js WebGL | MEDIDO | 155.90 | 1277.20 | 8.19× | WebGPU Nativo | 6.16× | WebGPU Nativo |
| C09 | 100k×100 (50e) | 3 | TF.js CPU | OMITIDO | 155.90 | N/A | OMITIDO | OMITIDO | OMITIDO | OMITIDO |
| C09 | 100k×100 (50e) | 3 | TF Python CPU | MEDIDO | 155.90 | 192.44 | 1.23× | WebGPU Nativo | 1.03× | WebGPU Nativo |
| C10 | 1M×10 (50e) | 3 | TF.js WebGPU | MEDIDO | 195.60 | 883.70 | 4.52× | WebGPU Nativo | 3.65× | WebGPU Nativo |
| C10 | 1M×10 (50e) | 3 | TF.js WebGL | MEDIDO | 195.60 | 1595.90 | 8.16× | WebGPU Nativo | 6.54× | WebGPU Nativo |
| C10 | 1M×10 (50e) | 3 | TF.js CPU | OMITIDO | 195.60 | N/A | OMITIDO | OMITIDO | OMITIDO | OMITIDO |
| C10 | 1M×10 (50e) | 3 | TF Python CPU | MEDIDO | 195.60 | 279.05 | 1.43× | WebGPU Nativo | 1.21× | WebGPU Nativo |
| C11 | 1M×50 (30e) | 3 | TF.js WebGPU | MEDIDO | 537.50 | 1085.60 | 2.02× | WebGPU Nativo | 1.39× | WebGPU Nativo |
| C11 | 1M×50 (30e) | 3 | TF.js WebGL | MEDIDO | 537.50 | 4797.70 | 8.93× | WebGPU Nativo | 6.08× | WebGPU Nativo |
| C11 | 1M×50 (30e) | 3 | TF.js CPU | OMITIDO | 537.50 | N/A | OMITIDO | OMITIDO | OMITIDO | OMITIDO |
| C11 | 1M×50 (30e) | 3 | TF Python CPU | MEDIDO | 537.50 | 666.50 | 1.24× | WebGPU Nativo | 0.96× | TF Python CPU |
| C12 | 1M×100 (30e) | 3 | TF.js WebGPU | MEDIDO | 1784.30 | 4274.40 | 2.40× | WebGPU Nativo | 1.33× | WebGPU Nativo |
| C12 | 1M×100 (30e) | 3 | TF.js WebGL | OMITIDO | 1784.30 | N/A | OMITIDO | OMITIDO | OMITIDO | OMITIDO |
| C12 | 1M×100 (30e) | 3 | TF.js CPU | OMITIDO | 1784.30 | N/A | OMITIDO | OMITIDO | OMITIDO | OMITIDO |
| C12 | 1M×100 (30e) | 3 | TF Python CPU | MEDIDO | 1784.30 | 1358.12 | 0.76× | TF Python CPU | 0.49× | TF Python CPU |

# Resumen Metodológico del Speedup (Sin Promedio Aritmético Indiscriminado entre Escalas)

> Se usa Speedup = T_comparada / T_WebGPU sobre medianas por configuración. Para agregar razones entre escalas que varían en varios órdenes de magnitud (1k×2 a 1M×100), se reportan mediana y media geométrica (invariante al marco de referencia) junto con el rango [mín, máx] y porcentajes de configuraciones ganadas; se evita el promedio aritmético global indiscriminado de razones.

| compared_implementation | metric | configs_comparable | worst_speedup_webgpu_x | median_speedup_x | geometric_mean_speedup_x | best_speedup_webgpu_x | pct_configs_webgpu_faster | pct_configs_compared_faster |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TF.js WebGPU | Tiempo de entrenamiento | 12 | 0.68× | 3.46× | 3.36× | 16.13× | 83.33% | 16.67% |
| TF.js WebGPU | Tiempo total comparable (parcial) | 12 | 0.61× | 2.21× | 2.31× | 6.21× | 83.33% | 16.67% |
| TF.js WebGL | Tiempo de entrenamiento | 11 | 1.25× | 5.02× | 4.64× | 8.95× | 100.00% | 0.00% |
| TF.js WebGL | Tiempo total comparable (parcial) | 11 | 1.23× | 3.22× | 3.30× | 6.54× | 100.00% | 0.00% |
| TF.js CPU | Tiempo de entrenamiento | 7 | 4.42× | 23.46× | 19.91× | 84.82× | 100.00% | 0.00% |
| TF.js CPU | Tiempo total comparable (parcial) | 7 | 1.58× | 11.46× | 12.01× | 66.98× | 100.00% | 0.00% |
| TF Python CPU | Tiempo de entrenamiento | 12 | 0.40× | 0.97× | 0.85× | 1.43× | 50.00% | 50.00% |
| TF Python CPU | Tiempo total comparable (parcial) | 12 | 0.30× | 0.65× | 0.59× | 1.21× | 16.67% | 83.33% |
