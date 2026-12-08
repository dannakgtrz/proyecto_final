# Tabla 10. Registro Íntegro de Valores Atípicos Detectados mediante Tukey IQR (Conservados)

> Unidades: ms. Criterio Tukey IQR: x < Q1 − 1.5·IQR o x > Q3 + 1.5·IQR. Repeticiones por grupo en n_valid. Todos los atípicos se conservan en los cálculos (sin eliminación automática).

| config_code | config_label | implementation | metric_key | n_valid | repetition_number | measured_value_ms | median_ms | q1_ms | q3_ms | iqr_ms | lower_fence_ms | upper_fence_ms | deviation_direction |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C01 | 1k×2 (100e) | WebGPU Nativo | training_time_ms | 5 | 5 | 15.60 | 8.30 | 8.20 | 8.40 | 0.20 | 7.90 | 8.70 | superior (> Q3 + 1.5·IQR) |
| C01 | 1k×2 (100e) | WebGPU Nativo | total_time_ms | 5 | 5 | 31.60 | 23.80 | 21.40 | 24.90 | 3.50 | 16.15 | 30.15 | superior (> Q3 + 1.5·IQR) |
| C02 | 10k×2 (100e) | WebGPU Nativo | training_time_ms | 5 | 1 | 18.20 | 16.30 | 16.10 | 16.70 | 0.60 | 15.20 | 17.60 | superior (> Q3 + 1.5·IQR) |
| C02 | 10k×2 (100e) | WebGPU Nativo | total_time_ms | 5 | 1 | 35.00 | 31.00 | 29.90 | 31.10 | 1.20 | 28.10 | 32.90 | superior (> Q3 + 1.5·IQR) |
| C02 | 10k×2 (100e) | TF.js WebGPU | training_time_ms | 5 | 4 | 135.30 | 127.60 | 125.70 | 128.10 | 2.40 | 122.10 | 131.70 | superior (> Q3 + 1.5·IQR) |
| C02 | 10k×2 (100e) | TF.js WebGPU | total_time_ms | 5 | 4 | 146.20 | 137.60 | 136.50 | 138.00 | 1.50 | 134.25 | 140.25 | superior (> Q3 + 1.5·IQR) |
| C02 | 10k×2 (100e) | TF Python CPU | training_time_ms | 5 | 4 | 22.72 | 8.76 | 7.78 | 8.91 | 1.13 | 6.08 | 10.60 | superior (> Q3 + 1.5·IQR) |
| C02 | 10k×2 (100e) | TF Python CPU | total_time_ms | 5 | 4 | 23.23 | 9.20 | 8.30 | 9.61 | 1.31 | 6.34 | 11.56 | superior (> Q3 + 1.5·IQR) |
| C03 | 100k×2 (100e) | WebGPU Nativo | training_time_ms | 5 | 3 | 29.20 | 25.40 | 24.70 | 25.50 | 0.80 | 23.50 | 26.70 | superior (> Q3 + 1.5·IQR) |
| C03 | 100k×2 (100e) | TF.js WebGPU | training_time_ms | 5 | 4 | 219.30 | 202.90 | 202.60 | 205.40 | 2.80 | 198.40 | 209.60 | superior (> Q3 + 1.5·IQR) |
| C03 | 100k×2 (100e) | TF.js WebGPU | training_time_ms | 5 | 5 | 183.70 | 202.90 | 202.60 | 205.40 | 2.80 | 198.40 | 209.60 | inferior (< Q1 - 1.5·IQR) |
| C03 | 100k×2 (100e) | TF.js WebGPU | total_time_ms | 5 | 4 | 246.40 | 215.60 | 213.60 | 217.10 | 3.50 | 208.35 | 222.35 | superior (> Q3 + 1.5·IQR) |
| C03 | 100k×2 (100e) | TF.js WebGPU | total_time_ms | 5 | 5 | 193.60 | 215.60 | 213.60 | 217.10 | 3.50 | 208.35 | 222.35 | inferior (< Q1 - 1.5·IQR) |
| C03 | 100k×2 (100e) | TF.js WebGL | total_time_ms | 5 | 2 | 100.00 | 106.50 | 105.00 | 107.10 | 2.10 | 101.85 | 110.25 | inferior (< Q1 - 1.5·IQR) |
| C03 | 100k×2 (100e) | TF.js WebGL | total_time_ms | 5 | 4 | 115.00 | 106.50 | 105.00 | 107.10 | 2.10 | 101.85 | 110.25 | superior (> Q3 + 1.5·IQR) |
| C03 | 100k×2 (100e) | TF.js CPU | training_time_ms | 5 | 1 | 1191.00 | 1622.40 | 1479.70 | 1624.80 | 145.10 | 1262.05 | 1842.45 | inferior (< Q1 - 1.5·IQR) |
| C03 | 100k×2 (100e) | TF.js CPU | total_time_ms | 5 | 1 | 1191.60 | 1622.90 | 1480.10 | 1625.30 | 145.20 | 1262.30 | 1843.10 | inferior (< Q1 - 1.5·IQR) |
| C05 | 10k×10 (100e) | WebGPU Nativo | total_time_ms | 5 | 4 | 25.10 | 31.80 | 30.50 | 32.00 | 1.50 | 28.25 | 34.25 | inferior (< Q1 - 1.5·IQR) |
| C05 | 10k×10 (100e) | WebGPU Nativo | total_time_ms | 5 | 5 | 38.10 | 31.80 | 30.50 | 32.00 | 1.50 | 28.25 | 34.25 | superior (> Q3 + 1.5·IQR) |
| C05 | 10k×10 (100e) | TF.js WebGPU | total_time_ms | 5 | 4 | 89.10 | 81.60 | 81.20 | 81.70 | 0.50 | 80.45 | 82.45 | superior (> Q3 + 1.5·IQR) |
| C06 | 10k×50 (100e) | WebGPU Nativo | training_time_ms | 5 | 1 | 55.40 | 33.60 | 32.20 | 40.00 | 7.80 | 20.50 | 51.70 | superior (> Q3 + 1.5·IQR) |
| C06 | 10k×50 (100e) | WebGPU Nativo | total_time_ms | 5 | 1 | 70.30 | 47.90 | 47.80 | 54.40 | 6.60 | 37.90 | 64.30 | superior (> Q3 + 1.5·IQR) |
| C06 | 10k×50 (100e) | TF.js WebGPU | total_time_ms | 5 | 3 | 73.10 | 89.00 | 88.80 | 97.80 | 9.00 | 75.30 | 111.30 | inferior (< Q1 - 1.5·IQR) |
| C06 | 10k×50 (100e) | TF.js CPU | training_time_ms | 5 | 1 | 1325.50 | 970.20 | 794.00 | 998.20 | 204.20 | 487.70 | 1304.50 | superior (> Q3 + 1.5·IQR) |
| C06 | 10k×50 (100e) | TF.js CPU | total_time_ms | 5 | 1 | 1326.20 | 970.60 | 794.40 | 998.50 | 204.10 | 488.25 | 1304.65 | superior (> Q3 + 1.5·IQR) |
| C06 | 10k×50 (100e) | TF Python CPU | training_time_ms | 5 | 5 | 95.46 | 42.18 | 40.66 | 47.90 | 7.24 | 29.79 | 58.77 | superior (> Q3 + 1.5·IQR) |
| C06 | 10k×50 (100e) | TF Python CPU | total_time_ms | 5 | 5 | 97.56 | 44.22 | 42.00 | 50.21 | 8.21 | 29.68 | 62.53 | superior (> Q3 + 1.5·IQR) |
| C07 | 10k×100 (100e) | TF.js WebGPU | training_time_ms | 5 | 1 | 229.20 | 115.80 | 113.00 | 119.60 | 6.60 | 103.10 | 129.50 | superior (> Q3 + 1.5·IQR) |
| C07 | 10k×100 (100e) | TF.js WebGPU | total_time_ms | 5 | 1 | 243.50 | 125.00 | 125.00 | 127.50 | 2.50 | 121.25 | 131.25 | superior (> Q3 + 1.5·IQR) |
| C07 | 10k×100 (100e) | TF.js CPU | training_time_ms | 5 | 1 | 1342.10 | 1201.70 | 1187.50 | 1232.70 | 45.20 | 1119.70 | 1300.50 | superior (> Q3 + 1.5·IQR) |
| C07 | 10k×100 (100e) | TF.js CPU | total_time_ms | 5 | 1 | 1342.30 | 1201.80 | 1188.20 | 1232.90 | 44.70 | 1121.15 | 1299.95 | superior (> Q3 + 1.5·IQR) |
