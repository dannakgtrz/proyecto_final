# Registro de Experimentos y Resultados Reales

Este documento consolida las configuraciones experimentales, los resultados reales medidos a través de las **Etapas 5, 6 y 7**, los archivos generados y las pruebas pendientes. Ningún valor ha sido estimado ni simulado.

---

## 1. Configuraciones experimentales ejecutadas (trazables desde Etapa 6)

Todas las configuraciones comparten: `seed = 42`, ruido gaussiano controlado $\sigma = 0.1$, tasa de aprendizaje $\eta = 0.1$, inicialización en cero, precisión `float32` y 1 corrida de calentamiento (*warm-up*) previa a las repeticiones medidas.

| # | $N$ (muestras) | $D$ (características) | Épocas | Repeticiones medidas | Tamaño matriz $X$ (`f32`) |
|---:|---:|---:|---:|---:|---:|
| 1 | 1,000 | 2 | 100 | 5 | 7.81 KiB |
| 2 | 10,000 | 2 | 100 | 5 | 78.13 KiB |
| 3 | 100,000 | 2 | 100 | 5 | 781.25 KiB |
| 4 | 1,000,000 | 2 | 50 | 3 | 7.63 MiB |
| 5 | 10,000 | 10 | 100 | 5 | 390.63 KiB |
| 6 | 10,000 | 50 | 100 | 5 | 1.91 MiB |
| 7 | 10,000 | 100 | 100 | 5 | 3.81 MiB |
| 8 | 100,000 | 50 | 50 | 3 | 19.07 MiB |
| 9 | 100,000 | 100 | 50 | 3 | 38.15 MiB |
| 10 | 1,000,000 | 10 | 50 | 3 | 38.15 MiB |
| 11 | 1,000,000 | 50 | 30 | 3 | 190.73 MiB |
| 12 | 1,000,000 | 100 | 30 | 3 | 381.47 MiB |

---

## 2. Resultados consolidados de TensorFlow Python 2.21.0 (CPU oneDNN) — Etapa 7

Ejecutado el 08/12/2026 en `C:\proyecto_final\python\.venv` (Python `3.12.10`, `/CPU:0` con oneDNN sobre Intel Core i5-1334U). El trazado inicial del grafo `@tf.function` (`cold_graph_trace_ms`) ocurrió una sola vez en el *warm-up* de la Configuración 1 (`warm-up total = 869.05 ms`), quedando completamente aislado de las repeticiones medidas.

| # | N | D | Ép. | Rep. | MSE | $R^2$ | $\Delta$MSE vs WebGPU | Prep. med (ms) | Entren. med (ms) | Total med / media ± DE (ms) | Warm-up (ms) | Atípicos IQR |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 1,000 | 2 | 100 | 5 | `0.009348` | `0.998913` | `3.73e-10` | 0.37 | **6.94** | **7.32** / 6.83 ± 1.08 | 869.05 | Ninguno |
| 2 | 10,000 | 2 | 100 | 5 | `0.009783` | `0.998869` | `1.99e-09` | 0.42 | **8.76** | **9.20** / 11.54 ± 6.59 | 10.59 | Rep. 4 |
| 3 | 100,000 | 2 | 100 | 5 | `0.009944` | `0.998869` | `3.01e-09` | 0.95 | **30.77** | **31.67** / 31.05 ± 1.96 | 36.06 | Ninguno |
| 4 | 1,000,000 | 2 | 50 | 3 | `0.009997` | `0.998861` | `2.71e-09` | 3.98 | **131.75** | **138.35** / 137.13 ± 6.90 | 130.63 | Req. $\ge 4$ |
| 5 | 10,000 | 10 | 100 | 5 | `0.009778` | `0.999718` | `3.29e-09` | 0.61 | **10.85** | **11.54** / 11.23 ± 0.60 | 8.69 | Ninguno |
| 6 | 10,000 | 50 | 100 | 5 | `0.009744` | `0.999798` | `1.09e-09` | 1.87 | **42.18** | **44.22** / 54.44 ± 24.50 | 41.10 | Rep. 5 |
| 7 | 10,000 | 100 | 100 | 5 | `0.009709` | `0.999879` | `8.03e-09` | 2.45 | **48.96** | **51.59** / 52.15 ± 1.76 | 54.71 | Ninguno |
| 8 | 100,000 | 50 | 50 | 3 | `0.009939` | `0.999794` | `1.77e-09` | 11.49 | **109.58** | **118.99** / 121.81 ± 6.58 | 124.52 | Req. $\ge 4$ |
| 9 | 100,000 | 100 | 50 | 3 | `0.009934` | `0.999879` | `1.60e-09` | 19.26 | **192.44** | **215.87** / 219.48 ± 10.01 | 220.92 | Req. $\ge 4$ |
| 10 | 1,000,000 | 10 | 50 | 3 | `0.009997` | `0.999708` | `1.34e-09` | 19.10 | **279.05** | **298.30** / 303.82 ± 10.73 | 480.95 | Req. $\ge 4$ |
| 11 | 1,000,000 | 50 | 30 | 3 | `0.010083` | `0.999790` | `4.60e-09` | 94.32 | **666.50** | **763.96** / 762.89 ± 23.57 | 762.04 | Req. $\ge 4$ |
| 12 | 1,000,000 | 100 | 30 | 3 | `0.010134` | `0.999876` | `5.92e-09` | 228.34 | **1358.12** | **1586.65** / 1572.38 ± 96.98 | 1740.58 | Req. $\ge 4$ |

---

## 3. Comparación integrada de las 5 implementaciones (medianas reales, ms)

La tabla siguiente reúne las medianas de **tiempo de entrenamiento / tiempo total (ms)** de las 5 implementaciones realmente ejecutadas (Chrome 158 + Intel Iris Xe para navegador; Python 3.12 + TF 2.21 CPU oneDNN para escritorio). Entre paréntesis se muestra la relación de tiempo total frente a WebGPU nativo (`> 1×` = WebGPU nativo más rápido; `< 1×` = la otra implementación más rápida).

| Config | WebGPU nativo [GPU] | TF.js WebGPU [GPU] | TF.js WebGL [GPU] | TF.js CPU [CPU] | TF Python oneDNN [CPU] |
|---|---:|---:|---:|---:|---:|
| `1k × 2` (100e) | 8.30 / **23.80** | 133.90 / **147.80** (`6.21×`) | 74.30 / **86.10** (`3.62×`) | 36.70 / **37.50** (`1.58×`) | 6.94 / **7.32** (`0.31×`) |
| `10k × 2` (100e) | 16.30 / **31.00** | 127.60 / **137.60** (`4.44×`) | 81.80 / **99.90** (`3.22×`) | 128.00 / **128.30** (`4.14×`) | 8.76 / **9.20** (`0.30×`) |
| `100k × 2` (100e) | 25.40 / **39.30** | 202.90 / **215.60** (`5.49×`) | 91.30 / **106.50** (`2.71×`) | 1622.40 / **1622.90** (`41.30×`) | 30.77 / **31.67** (`0.81×`) |
| `1M × 2` (50e) | 119.00 / **150.70** | 806.90 / **821.80** (`5.45×`) | 397.50 / **415.00** (`2.75×`) | 10094.10 / **10094.60** (`66.98×`) | 131.75 / **138.35** (`0.92×`) |
| `10k × 10` (100e) | 15.50 / **31.80** | 71.20 / **81.60** (`2.57×`) | 82.30 / **91.60** (`2.88×`) | 363.60 / **364.40** (`11.46×`) | 10.85 / **11.54** (`0.36×`) |
| `10k × 50` (100e) | 33.60 / **47.90** | 77.10 / **89.00** (`1.86×`) | 159.90 / **167.70** (`3.50×`) | 970.20 / **970.60** (`20.26×`) | 42.18 / **44.22** (`0.92×`) |
| `10k × 100` (100e) | 123.50 / **140.00** | 115.80 / **125.00** (`0.89×`) | 153.90 / **172.30** (`1.23×`) | 1201.70 / **1201.80** (`8.58×`) | 48.96 / **51.59** (`0.37×`) |
| `100k × 50` (50e) | 256.60 / **298.60** | 174.00 / **181.70** (`0.61×`) | 545.00 / **569.50** (`1.91×`) | *Omitido (>120M ops)* | 109.58 / **118.99** (`0.40×`) |
| `100k × 100` (50e) | 155.90 / **209.80** | 323.30 / **337.90** (`1.61×`) | 1277.20 / **1292.10** (`6.16×`) | *Omitido (>120M ops)* | 192.44 / **215.87** (`1.03×`) |
| `1M × 10` (50e) | 195.60 / **246.30** | 883.70 / **898.40** (`3.65×`) | 1595.90 / **1611.90** (`6.54×`) | *Omitido (>120M ops)* | 279.05 / **298.30** (`1.21×`) |
| `1M × 50` (30e) | 537.50 / **793.20** | 1085.60 / **1099.40** (`1.39×`) | 4797.70 / **4819.60** (`6.08×`) | *Omitido (>120M ops)* | 666.50 / **763.96** (`0.96×`) |
| `1M × 100` (30e) | 1784.30 / **3243.50** | 4274.40 / **4329.70** (`1.33×`) | *Omitido (>256 MiB)* | *Omitido (>120M ops)* | 1358.12 / **1586.65** (`0.49×`) |

### Configuraciones omitidas y causas técnicas registradas

- **TensorFlow Python GPU:** no disponible en el equipo (Windows 11 nativo + TensorFlow 2.21.0 + GPU integrada Intel Iris Xe sin soporte CUDA/DirectML).
- **TensorFlow.js CPU (`100k×50/100` y `1M×10/50/100`):** omitido preventivamente al superar `120,000,000` operaciones en hilo único JavaScript (evita bloquear la pestaña del navegador; en `1M×2` ya tomó `10.09 s` por corrida).
- **TensorFlow.js WebGL (`1M×100`):** omitido preventivamente al superar el umbral seguro de `256 MiB` en texturas WebGL (`381.47 MiB` para la matriz $X$).

---

## 4. Artefactos de datos y gráficas generados

- **CSV Etapa 5 (intacto):** `results/webgpu_linear_regression_results_2026-12-07T22-18-56.csv` (70 filas).
- **CSV Etapa 6 (intacto):** `results/comparison_webgpu_vs_tfjs_2026-12-08T01-32-18.csv` (216 filas).
- **CSV Etapa 7 (TensorFlow Python):** `python/results/tf_python_experiments.csv` (60 filas).
- **CSV consolidado (todas las corridas Etapas 5–7):** `python/results/consolidated_all_runs_stages5_6_7.csv` (346 filas).
- **CSV resumen consolidado:** `python/results/consolidated_summary_comparison.csv` (70 resúmenes).
- **Manifiesto JSON reproducible:** `python/results/experiment_config.json`.
- **Informe Markdown autogenerado:** `python/results/stage7_results_report.md`.
- **8 gráficas PNG (300 DPI) en `python/results/charts/`:**
  1. `01_training_time_by_implementation.png`
  2. `02_total_time_by_implementation.png`
  3. `03_scalability_by_samples.png`
  4. `04_scalability_by_features.png`
  5. `05_mse_comparison.png`
  6. `06_r2_comparison.png`
  7. `07_speedup_vs_webgpu_native.png`
  8. `08_mean_median_dispersion.png`

---

## 5. Pruebas pendientes (para etapas posteriores)

- Evaluación de **TensorFlow Python GPU** en un equipo con GPU dedicada compatible (NVIDIA con CUDA en Linux/WSL2) para contrastar WebGPU nativo frente a CUDA.
- Validación visual interactiva de la aplicación web en ventana visible de Chrome/Edge por parte del autor.
- Pruebas estadísticas inferenciales adicionales (p. ej. intervalos de confianza o pruebas no paramétricas Mann-Whitney / Wilcoxon) y redacción definitiva del artículo Springer LNCS con Typst.
