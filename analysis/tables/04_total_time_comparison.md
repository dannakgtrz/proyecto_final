# Tabla 4. Comparación de Tiempo Total por Configuración (Comparabilidad Parcial)

> Unidades: milisegundos (ms). Repeticiones medidas: columna n_reps (n=5 o n=3). Nota: WebGPU nativo incluye transferencia explícita CPU→GPU por separado; TF.js GPU la acopla al entrenamiento; TF.js CPU y TF Python CPU operan en RAM.

| config_code | config_label | n_reps | webgpu_native_median_ms | tfjs_webgpu_median_ms | tfjs_webgl_median_ms | tfjs_cpu_median_ms | tf_python_cpu_median_ms | fastest_implementation | ratio_second_over_first |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C01 | 1k×2 (100e) | 5 | 23.80 | 147.80 | 86.10 | 37.50 | 7.32 | TF Python CPU | 3.25× |
| C02 | 10k×2 (100e) | 5 | 31.00 | 137.60 | 99.90 | 128.30 | 9.20 | TF Python CPU | 3.37× |
| C03 | 100k×2 (100e) | 5 | 39.30 | 215.60 | 106.50 | 1622.90 | 31.67 | TF Python CPU | 1.24× |
| C04 | 1M×2 (50e) | 3 | 150.70 | 821.80 | 415.00 | 10094.60 | 138.35 | TF Python CPU | 1.09× |
| C05 | 10k×10 (100e) | 5 | 31.80 | 81.60 | 91.60 | 364.40 | 11.54 | TF Python CPU | 2.75× |
| C06 | 10k×50 (100e) | 5 | 47.90 | 89.00 | 167.70 | 970.60 | 44.22 | TF Python CPU | 1.08× |
| C07 | 10k×100 (100e) | 5 | 140.00 | 125.00 | 172.30 | 1201.80 | 51.59 | TF Python CPU | 2.42× |
| C08 | 100k×50 (50e) | 3 | 298.60 | 181.70 | 569.50 | OMITIDO | 118.99 | TF Python CPU | 1.53× |
| C09 | 100k×100 (50e) | 3 | 209.80 | 337.90 | 1292.10 | OMITIDO | 215.87 | WebGPU Nativo | 1.03× |
| C10 | 1M×10 (50e) | 3 | 246.30 | 898.40 | 1611.90 | OMITIDO | 298.30 | WebGPU Nativo | 1.21× |
| C11 | 1M×50 (30e) | 3 | 793.20 | 1099.40 | 4819.60 | OMITIDO | 763.96 | TF Python CPU | 1.04× |
| C12 | 1M×100 (30e) | 3 | 3243.50 | 4329.70 | OMITIDO | OMITIDO | 1586.65 | TF Python CPU | 2.04× |

# Desglose Detallado por Fases (Mediana en ms y % sobre Total)

> Fases no comparables se mantienen separadas: transfer_explicit solo existe en WebGPU nativo; TF.js GPU acopla la transferencia diferida dentro de training_median_ms; CPU opera en RAM.

| config_code | implementation | n_valid | init_median_ms | data_prep_median_ms | transfer_explicit_median_ms | training_median_ms | gpu_timestamp_median_ms | readback_median_ms | total_median_ms | training_share_pct | overhead_share_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C01 | WebGPU Nativo | 5 | 0.20 | 0.00 | 7.10 | 8.30 | 2.23 | 8.30 | 23.80 | 34.87% | 65.13% |
| C01 | TF.js WebGPU | 5 | 2.50 | 0.10 | N/A | 133.90 | N/A | 8.50 | 147.80 | 90.60% | 9.40% |
| C01 | TF.js WebGL | 5 | 0.90 | 0.00 | N/A | 74.30 | N/A | 9.80 | 86.10 | 86.30% | 13.70% |
| C01 | TF.js CPU | 5 | 0.50 | 0.10 | N/A | 36.70 | N/A | 0.00 | 37.50 | 97.87% | 2.13% |
| C01 | TF Python CPU | 5 | 0.00 | 0.37 | N/A | 6.94 | N/A | 0.08 | 7.32 | 94.86% | 5.14% |
| C02 | WebGPU Nativo | 5 | 0.10 | 0.00 | 6.00 | 16.30 | 8.91 | 8.40 | 31.00 | 52.58% | 47.42% |
| C02 | TF.js WebGPU | 5 | 2.40 | 0.00 | N/A | 127.60 | N/A | 8.00 | 137.60 | 92.73% | 7.27% |
| C02 | TF.js WebGL | 5 | 1.20 | 0.10 | N/A | 81.80 | N/A | 16.80 | 99.90 | 81.88% | 18.12% |
| C02 | TF.js CPU | 5 | 0.30 | 0.10 | N/A | 128.00 | N/A | 0.00 | 128.30 | 99.77% | 0.23% |
| C02 | TF Python CPU | 5 | 0.00 | 0.42 | N/A | 8.76 | N/A | 0.09 | 9.20 | 95.28% | 4.72% |
| C03 | WebGPU Nativo | 5 | 0.20 | 0.00 | 6.20 | 25.40 | 19.86 | 7.90 | 39.30 | 64.63% | 35.37% |
| C03 | TF.js WebGPU | 5 | 2.80 | 0.10 | N/A | 202.90 | N/A | 8.10 | 215.60 | 94.11% | 5.89% |
| C03 | TF.js WebGL | 5 | 0.70 | 0.00 | N/A | 91.30 | N/A | 16.30 | 106.50 | 85.73% | 14.27% |
| C03 | TF.js CPU | 5 | 0.50 | 0.10 | N/A | 1622.40 | N/A | 0.00 | 1622.90 | 99.97% | 0.03% |
| C03 | TF Python CPU | 5 | 0.00 | 0.95 | N/A | 30.77 | N/A | 0.10 | 31.67 | 97.15% | 2.85% |
| C04 | WebGPU Nativo | 3 | 0.30 | 0.00 | 22.50 | 119.00 | 109.31 | 8.80 | 150.70 | 78.96% | 21.04% |
| C04 | TF.js WebGPU | 3 | 4.60 | 0.10 | N/A | 806.90 | N/A | 7.80 | 821.80 | 98.19% | 1.81% |
| C04 | TF.js WebGL | 3 | 1.60 | 0.10 | N/A | 397.50 | N/A | 15.10 | 415.00 | 95.78% | 4.22% |
| C04 | TF.js CPU | 3 | 0.60 | 0.10 | N/A | 10094.10 | N/A | 0.10 | 10094.60 | 100.00% | 0.00% |
| C04 | TF Python CPU | 3 | 0.00 | 3.98 | N/A | 131.75 | N/A | 0.10 | 138.35 | 95.22% | 4.78% |
| C05 | WebGPU Nativo | 5 | 0.10 | 0.00 | 8.10 | 15.50 | 10.35 | 8.10 | 31.80 | 48.74% | 51.26% |
| C05 | TF.js WebGPU | 5 | 3.20 | 0.10 | N/A | 71.20 | N/A | 8.10 | 81.60 | 87.25% | 12.75% |
| C05 | TF.js WebGL | 5 | 1.20 | 0.00 | N/A | 82.30 | N/A | 8.80 | 91.60 | 89.85% | 10.15% |
| C05 | TF.js CPU | 5 | 0.50 | 0.10 | N/A | 363.60 | N/A | 0.00 | 364.40 | 99.78% | 0.22% |
| C05 | TF Python CPU | 5 | 0.00 | 0.61 | N/A | 10.85 | N/A | 0.08 | 11.54 | 94.03% | 5.97% |
| C06 | WebGPU Nativo | 5 | 0.20 | 0.00 | 5.80 | 33.60 | 26.94 | 8.60 | 47.90 | 70.15% | 29.85% |
| C06 | TF.js WebGPU | 5 | 3.80 | 0.10 | N/A | 77.10 | N/A | 8.10 | 89.00 | 86.63% | 13.37% |
| C06 | TF.js WebGL | 5 | 1.50 | 0.10 | N/A | 159.90 | N/A | 14.90 | 167.70 | 95.35% | 4.65% |
| C06 | TF.js CPU | 5 | 0.30 | 0.10 | N/A | 970.20 | N/A | 0.00 | 970.60 | 99.96% | 0.04% |
| C06 | TF Python CPU | 5 | 0.00 | 1.87 | N/A | 42.18 | N/A | 0.09 | 44.22 | 95.39% | 4.61% |
| C07 | WebGPU Nativo | 5 | 0.30 | 0.00 | 7.80 | 123.50 | 115.74 | 8.70 | 140.00 | 88.21% | 11.79% |
| C07 | TF.js WebGPU | 5 | 3.30 | 0.20 | N/A | 115.80 | N/A | 8.20 | 125.00 | 92.64% | 7.36% |
| C07 | TF.js WebGL | 5 | 1.40 | 0.10 | N/A | 153.90 | N/A | 15.10 | 172.30 | 89.32% | 10.68% |
| C07 | TF.js CPU | 5 | 0.20 | 0.00 | N/A | 1201.70 | N/A | 0.00 | 1201.80 | 99.99% | 0.01% |
| C07 | TF Python CPU | 5 | 0.00 | 2.45 | N/A | 48.96 | N/A | 0.09 | 51.59 | 94.91% | 5.09% |
| C08 | WebGPU Nativo | 3 | 0.40 | 0.00 | 37.80 | 256.60 | 243.86 | 7.30 | 298.60 | 85.93% | 14.07% |
| C08 | TF.js WebGPU | 3 | 4.00 | 0.10 | N/A | 174.00 | N/A | 9.20 | 181.70 | 95.76% | 4.24% |
| C08 | TF.js WebGL | 3 | 1.50 | 0.00 | N/A | 545.00 | N/A | 16.90 | 569.50 | 95.70% | 4.30% |
| C08 | TF Python CPU | 3 | 0.00 | 11.49 | N/A | 109.58 | N/A | 0.07 | 118.99 | 92.09% | 7.91% |
| C09 | WebGPU Nativo | 3 | 0.40 | 0.00 | 46.40 | 155.90 | 151.32 | 8.10 | 209.80 | 74.31% | 25.69% |
| C09 | TF.js WebGPU | 3 | 4.20 | 0.10 | N/A | 323.30 | N/A | 7.90 | 337.90 | 95.68% | 4.32% |
| C09 | TF.js WebGL | 3 | 1.40 | 0.10 | N/A | 1277.20 | N/A | 16.50 | 1292.10 | 98.85% | 1.15% |
| C09 | TF Python CPU | 3 | 0.00 | 19.26 | N/A | 192.44 | N/A | 0.07 | 215.87 | 89.14% | 10.86% |
| C10 | WebGPU Nativo | 3 | 0.30 | 0.00 | 35.70 | 195.60 | 188.87 | 7.40 | 246.30 | 79.42% | 20.58% |
| C10 | TF.js WebGPU | 3 | 4.60 | 0.10 | N/A | 883.70 | N/A | 7.80 | 898.40 | 98.36% | 1.64% |
| C10 | TF.js WebGL | 3 | 1.90 | 0.10 | N/A | 1595.90 | N/A | 13.90 | 1611.90 | 99.01% | 0.99% |
| C10 | TF Python CPU | 3 | 0.00 | 19.10 | N/A | 279.05 | N/A | 0.16 | 298.30 | 93.55% | 6.45% |
| C11 | WebGPU Nativo | 3 | 0.60 | 0.00 | 250.00 | 537.50 | 504.69 | 2.10 | 793.20 | 67.76% | 32.24% |
| C11 | TF.js WebGPU | 3 | 4.50 | 0.10 | N/A | 1085.60 | N/A | 7.90 | 1099.40 | 98.74% | 1.26% |
| C11 | TF.js WebGL | 3 | 1.80 | 0.10 | N/A | 4797.70 | N/A | 19.70 | 4819.60 | 99.55% | 0.45% |
| C11 | TF Python CPU | 3 | 0.00 | 94.32 | N/A | 666.50 | N/A | 0.11 | 763.96 | 87.24% | 12.76% |
| C12 | WebGPU Nativo | 3 | 0.70 | 0.00 | 1279.10 | 1784.30 | 1410.60 | 9.90 | 3243.50 | 55.01% | 44.99% |
| C12 | TF.js WebGPU | 3 | 15.50 | 0.30 | N/A | 4274.40 | N/A | 33.50 | 4329.70 | 98.72% | 1.28% |
| C12 | TF Python CPU | 3 | 0.00 | 228.34 | N/A | 1358.12 | N/A | 0.13 | 1586.65 | 85.60% | 14.40% |
