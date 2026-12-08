# Análisis Estadístico Integral y Evaluación Experimental (Etapa 8)

> **Alcance del documento:** Documento técnico de referencia y cierre experimental de la **Etapa 8** del proyecto de maestría *«Implementación Vectorizada de Regresión Lineal en WebGPU y Evaluación de Rendimiento frente a TensorFlow»*. Consolida, audita y analiza estadísticamente los resultados reales medidos en las Etapas 5, 6 y 7 sin modificar los archivos fuente ni repetir las ejecuciones originales. Este documento es material técnico de apoyo y **no** constituye la redacción del artículo científico.

---

## 1. Fuentes Auditadas, Entorno Histórico e Integridad de Datos

Todos los cálculos proceden exclusivamente de los registros originales generados en las Etapas 5, 6 y 7, auditados en modo de solo lectura mediante [`load_results.py`](../analysis/scripts/load_results.py) con verificación de huellas SHA-256 antes y después del procesamiento (registradas en [`analysis_config.json`](../analysis/config/analysis_config.json)).

### 1.1 Conteo verificado de registros

| Fuente original | Etapa | Filas reales | Columnas | Duplicados exactos | Distribución por `run_type` | Configuraciones únicas |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| `results/webgpu_linear_regression_results_2026-12-07T22-18-56.csv` | Etapa 5 | 70 | 36 | 0 | 54 `repetition`, 12 `warmup`, 4 `single` | 16 (exploratorias WebGPU) |
| `results/comparison_webgpu_vs_tfjs_2026-12-08T01-32-18.csv` | Etapa 6 | 216 | 38 | 0 | 174 `repetition`, 42 `warmup` | 12 (matriz controlada) |
| `python/results/tf_python_experiments.csv` | Etapa 7 | 60 | 47 | 0 | 48 `repetition`, 12 `warmup` | 12 (idénticas 1:1 a Etapa 6) |
| **Suma verificada (consolidado normalizado)** | **Etapas 5–7** | **346** | **51 (norm.)** | **0** | **276 `repetition`, 66 `warmup`, 4 `single`** | **12 controladas + Etapa 5** |

### 1.2 Hallazgos clave de auditoría

1. **Coherencia exacta del consolidado:** $70 + 216 + 60 = 346$ registros exactos, idénticos al consolidado de Etapa 7 (`consolidated_all_runs_stages5_6_7.csv`), con 0 filas duplicadas y unidades verificadas en milisegundos (`ms`) en todas las columnas de tiempo.
2. **Separación metodológica entre Etapa 5 y la matriz controlada (Etapas 6 + 7):** Las 12 configuraciones de la Etapa 6 y la Etapa 7 son **100 % idénticas** en `(N, D, épocas, η = 0.1, σ = 0.1, seed = 42)`, formando un conjunto controlado de **276 ejecuciones** (**222 repeticiones medidas** + **54 warm-ups**). La Etapa 5 se conserva íntegramente en [`normalized_all_runs.csv`](../analysis/results/normalized_all_runs.csv) y [`stage5_webgpu_traceability.csv`](../analysis/results/stage5_webgpu_traceability.csv) para trazabilidad histórica, pues solo 3 de sus series coinciden exactamente en parámetros con las Etapas 6–7 (sus series $D=2$ usaron $\sigma=0$ y varias corridas grandes usaron distinto número de épocas).
3. **Verificación de convergencia y anomalías detectadas:**
   - **100 % de las 222 repeticiones medidas** de la matriz controlada (Etapas 6 y 7) convergieron correctamente (`converged = True`, $R^2 > 0.998$).
   - **Etapa 5 (`1` fila no convergente):** corresponde deliberadamente a la prueba controlada de inestabilidad numérica (`exp_N1000_D2_E40_S42_20261207T221815`, $\eta = 1.5$, `run_type = single`, $\text{MSE} = 5.59 \times 10^{27}$).
   - **Etapa 6 (`1` fila no convergente — hallazgo de auditoría):** corresponde al **warm-up** (índice de fila 180, `run_type = warmup`, `repetition_number = 0`) de **TensorFlow.js WebGL** en `C09` ($100\text{k} \times 100$, 50 épocas, matriz de 38.15 MiB), que registró $\text{MSE} = 330.190826$ y $R^2 = -3.012367$. Las 3 repeticiones medidas posteriores (`1, 2, 3`) de TF.js WebGL en esa misma configuración convergieron de forma idéntica a WebGPU nativo ($\text{MSE} = 0.009934$, $R^2 = 0.999879$, $\Delta\hat{\beta} \le 1.19 \times 10^{-7}$). En la capa de normalización se limpió la propagación de la equivalencia de repeticiones medidas sobre ese warm-up divergente sin tocar el CSV original. Este hallazgo refuerza la necesidad metodológica de excluir los warm-ups del análisis principal y documentarlos por separado.

### 1.3 Entorno histórico de las ejecuciones originales

- **CPU:** 13th Gen Intel Core i5-1334U (10 núcleos físicos / 12 hilos lógicos).
- **GPU integrada:** Intel Iris Xe Graphics (`gen-12lp`, memoria unificada compartida con la RAM del sistema).
- **Memoria RAM:** 16 GB.
- **Sistema operativo:** Windows 11 Home 64-bit (`10.0.26200` / `10.0.26300`).
- **Navegador (Etapas 5 y 6):** Chrome / HeadlessChrome `158.0.0.0`, Vite `8.3.8`, TypeScript `7.0.2`, TensorFlow.js `4.22.0` (`cpu`, `webgl`, `webgpu`).
- **Entorno Python (Etapa 7):** Python `3.12.10`, TensorFlow `2.21.0` ejecutado exclusivamente en **`/CPU:0` con oneDNN** (`built_with_cuda = False`, `physical_gpus = []`). No se asume aceleración GPU en TensorFlow Python.

---

## 2. Esquema de Normalización y Separación de Fases

El módulo [`normalize_results.py`](../analysis/scripts/normalize_results.py) homologa los 346 registros en un esquema común de 51 columnas respetando estrictamente la semántica de cada medición:

- **Tiempo de entrenamiento (`training_time_ms`) ≠ Tiempo total (`total_time_ms`).**
- **Transferencia explícita (`transfer_time_ms`)** existe únicamente en **WebGPU nativo** (`queue.writeBuffer` cronometrado de forma aislada). En **TF.js WebGPU** y **TF.js WebGL**, la subida de buffers/texturas a GPU es **diferida** y ocurre dentro del primer kernel en `training_time_ms` (por lo que `transfer_time_ms` permanece vacío/`NaN`). En **TF.js CPU** y **TF Python CPU**, el cómputo opera en RAM sin bus CPU→GPU (`transfer_time_ms = NaN`).
- **Tiempo GPU por hardware (`gpu_timestamp_ms`, `GPUQuerySet`)** se mantiene separado de `training_time_ms` (medido desde el host con `onSubmittedWorkDone()`).
- **Comparaciones de tiempo total** entre frameworks con distinta exposición de fases se etiquetan explícitamente como **comparaciones parciales** (Tabla 4).

---

## 3. Estadística Descriptiva y Valores Atípicos (Tukey IQR)

Los estadísticos completos (número de repeticiones válidas $n$, media, mediana R-7, desviación estándar con `ddof=1`, varianza, mínimo, máximo, rango, Q1, Q3, IQR y CV%) sobre las 222 repeticiones medidas se encuentran en [`01_descriptive_stats.md`](../analysis/tables/01_descriptive_stats.md) y [`01_descriptive_stats.csv`](../analysis/tables/01_descriptive_stats.csv).

### 3.1 Resumen global de estabilidad por implementación

| Implementación | Configs ejecutadas | Configs omitidas | Repeticiones medidas | CV mediano entrenamiento (%) | CV máximo entrenamiento (%) | Atípicos IQR (entren.) | Atípicos IQR (total) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **WebGPU Nativo (WGSL)** | 12 | 0 | 48 | 7.62 % | 39.32 % (`C11`) | 4 | 5 |
| **TF.js WebGPU** | 12 | 0 | 48 | 5.05 % | 37.24 % (`C07`) | 4 | 6 |
| **TF.js WebGL** | 11 | 1 (`C12`) | 45 | 11.31 % | 28.80 % (`C06`) | 0 | 2 |
| **TF.js CPU** | 7 | 5 (`C08–C12`) | 33 | 19.13 % | 24.02 % (`C06`) | 3 | 3 |
| **TF Python CPU (oneDNN)** | 12 | 0 | 48 | 5.81 % | 59.80 % (`C02`) | 2 | 2 |

### 3.2 Valores atípicos detectados y política de conservación

Mediante cercas de Tukey ($\text{Q1} - 1.5\cdot\text{IQR}$, $\text{Q3} + 1.5\cdot\text{IQR}$) se identificaron **31 valores atípicos** en total (13 en `training_time_ms` y 18 en `total_time_ms`), registrados íntegra y transparentemente en [`10_outliers_tukey_iqr.md`](../analysis/tables/10_outliers_tukey_iqr.md) y visualizados en [`10_dispersion_variability.png`](../analysis/charts/10_dispersion_variability.png). **Ningún atípico fue eliminado automáticamente**; por ello se adopta la **mediana** y el **IQR** como estimadores centrales y de dispersión robustos en las comparaciones principales, reportando la media y la desviación estándar como complemento.

> **Advertencia de tamaño de muestra:** Las 6 configuraciones pequeñas/medianas (`C01–C03`, `C05–C07`) cuentan con $n = 5$ repeticiones medidas y las 6 configuraciones grandes (`C04`, `C08–C12`) con $n = 3$. Con $n = 3$, cualquier pico transitorio de planificación de SO o throttling térmico eleva notablemente el CV% (p. ej. `C11` WebGPU Nativo con CV = 39.3 % debido a una repetición de 1,012.7 ms frente a 537.5 ms y 538.9 ms) y limita severamente la estimación de varianza.

---

## 4. Calidad Matemática y Equivalencia en Cuatro Niveles

Los resultados por configuración figuran en [`02_mathematical_quality.md`](../analysis/tables/02_mathematical_quality.md) y las gráficas [`05_mse_comparison.png`](../analysis/charts/05_mse_comparison.png) y [`06_r2_comparison.png`](../analysis/charts/06_r2_comparison.png). Para evitar conclusiones débiles basadas únicamente en MSE y $R^2$, la equivalencia se evalúa en cuatro niveles diferenciados:

1. **Equivalencia de datos:** En la Etapa 6 las 4 implementaciones de navegador compartieron exactamente el mismo objeto `SyntheticDataset` en memoria. En la Etapa 7 la réplica Python de `Mulberry32` + `Box-Muller` fue verificada bit a bit frente a TypeScript con diferencia máxima `0.000e+00`.
2. **Equivalencia algorítmica:** Las 5 implementaciones ejecutan el mismo descenso de gradiente por lotes en `float32` sobre $\text{MSE} = \frac{1}{N}\sum (\hat{y}_i - y_i)^2$ con factor exacto $2/N$, inicialización nula ($\beta_0 = 0, \beta_j = 0$) y $\eta = 0.1$.
3. **Equivalencia numérica (coeficientes, intercepto y predicciones):**
   - **TF.js (WebGPU, WebGL, CPU) vs. WebGPU nativo:** diferencia máxima en coeficientes $\max|\hat{\beta}_A - \hat{\beta}_{\text{WebGPU}}| \le 1.192 \times 10^{-7}$ y en predicciones $\le 7.629 \times 10^{-6}$ en todas las configuraciones medidas.
   - **TF Python CPU vs. referencia independiente NumPy `float64` (7 configuraciones con $N \cdot D \le 2\times 10^6$):** diferencia máxima en coeficientes $\le 5.597 \times 10^{-7}$ y en predicciones $\le 5.032 \times 10^{-6}$; en las 12 configuraciones se verificaron también el intercepto $\hat{\beta}_0$ y $\max|\hat{\beta} - \beta_{\text{real}}| \le 5.024 \times 10^{-3}$ (idéntico al de WebGPU nativo en todos los decimales reportados). Para las 5 configuraciones con $N \cdot D > 2\times 10^6$, la referencia `float64` fue omitida preventivamente (limitación documentada).
4. **Equivalencia de métricas:** En las 222 repeticiones medidas, la dispersión entre repeticiones de MSE y $R^2$ fue exactamente `0.000e+00`, con $\Delta\text{MSE} = |\text{MSE}_A - \text{MSE}_{\text{WebGPU}}| \le 1.0 \times 10^{-8}$ y $\Delta R^2 \le 3.0 \times 10^{-8}$, dos órdenes de magnitud por debajo de la tolerancia `float32` adoptada ($10^{-6}$, justificada por el épsilon de máquina $\varepsilon_{\text{f32}} \approx 1.19 \times 10^{-7}$ y el distinto orden de reducción paralela/FMA).

---

## 5. Respuestas Directas a las 12 Preguntas de Investigación (Sección 2)

Todas las respuestas se sustentan exclusivamente en los datos experimentales medidos.

### Pregunta 1. ¿Qué implementación ofrece menor tiempo de entrenamiento?

No existe un ganador absoluto único en todas las escalas; el liderazgo se reparte exactamente **50 % vs. 50 %** entre **WebGPU Nativo** (6/12 configuraciones) y **TensorFlow Python CPU con oneDNN** (6/12 configuraciones) (ver Tabla [`03_training_time_comparison.md`](../analysis/tables/03_training_time_comparison.md) y [`01_training_time_comparison.png`](../analysis/charts/01_training_time_comparison.png)):

- **WebGPU Nativo** logra el menor tiempo mediano de entrenamiento en **6/12 configuraciones**: `C03` ($100\text{k}\times 2$: **25.40 ms** vs. 30.77 ms Python), `C04` ($1\text{M}\times 2$: **119.00 ms** vs. 131.75 ms), `C06` ($10\text{k}\times 50$: **33.60 ms** vs. 42.18 ms), `C09` ($100\text{k}\times 100$: **155.90 ms** vs. 192.44 ms), `C10` ($1\text{M}\times 10$: **195.60 ms** vs. 279.05 ms; mayor ventaja: **1.43×**) y `C11` ($1\text{M}\times 50$: **537.50 ms** vs. 666.50 ms).
- **TF Python CPU (oneDNN)** logra el menor tiempo mediano de entrenamiento en **6/12 configuraciones**: escalas pequeñas (`C01` 6.94 ms, `C02` 8.76 ms, `C05` 10.85 ms), dos configuraciones intermedias con alta razón $D/N$ o geometría de despacho desfavorable en WGSL (`C07` 48.96 ms, `C08` 109.58 ms), y la carga máxima `C12` ($1\text{M}\times 100$, 381.47 MiB: **1,358.12 ms** vs. 1,784.30 ms en WebGPU Nativo), donde la GPU integrada satura el ancho de banda de memoria compartida.

### Pregunta 2. ¿Qué implementación ofrece menor tiempo total?

Al considerar el **tiempo total** (comparación parcial, pues WebGPU nativo separa la transferencia explícita CPU→GPU, TF.js GPU la acopla al entrenamiento y CPU opera en RAM; ver Tabla [`04_total_time_comparison.md`](../analysis/tables/04_total_time_comparison.md) y [`02_total_time_comparison.png`](../analysis/charts/02_total_time_comparison.png)):

- **TF Python CPU (oneDNN)** obtiene el menor tiempo total en **10/12 configuraciones (83.3 %)**, ya que los arreglos NumPy residen directamente en RAM sin copias CPU→GPU ni latencia IPC de navegador.
- **WebGPU Nativo** obtiene el menor tiempo total en **2/12 configuraciones (16.7 %)**: `C09` ($100\text{k}\times 100$: **209.80 ms** vs. 215.87 ms Python) y `C10` ($1\text{M}\times 10$: **246.30 ms** vs. 298.30 ms Python, ventaja de **1.21×**). En `C11` ($1\text{M}\times 50$), aunque WebGPU nativo entrena más rápido (537.50 ms vs. 666.50 ms), la transferencia explícita de 190.73 MiB añade **250.00 ms**, revirtiendo el total a 793.20 ms frente a 763.96 ms de Python CPU.
- **Dentro del ecosistema navegador**, **WebGPU Nativo** supera a TF.js CPU en 7/7 (100 %), a TF.js WebGL en 11/11 (100 %) y a TF.js WebGPU en 10/12 (83.3 %) tanto en entrenamiento como en tiempo total.

### Pregunta 3. ¿Cómo cambia el rendimiento al aumentar el número de muestras $N$?

Analizando la serie $D = 2$ ($N \in \{1\text{k}, 10\text{k}, 100\text{k}, 1\text{M}\}$; ver Tabla [`06_scalability_by_n.md`](../analysis/tables/06_scalability_by_n.md) y [`03_scalability_by_n.png`](../analysis/charts/03_scalability_by_n.png)), normalizada a `ms/época` para compensar el cambio de $E = 100$ (1k–100k) a $E = 50$ (1M):

- **Régimen sublineal / amortización de sobrecarga ($1\text{k} \to 100\text{k}$):** Para los backends GPU, al crecer $N$ en $100\times$ (de 1k a 100k), el tiempo por época de WebGPU nativo solo crece de `0.083 ms/época` a `0.254 ms/época` (exponente empírico $\alpha \in [0.19, 0.29]$), desplomando el costo amortizado de **83.0 ns/(muestra·época)** a **2.54 ns/(muestra·época)** (reducción de $32.7\times$). TF.js WebGPU baja de 1,339 a 20.29 ns/(muestra·época), pero mantiene una latencia fija de despacho por época ~8× mayor que WebGPU nativo.
- **Régimen cuasi-lineal de saturación de cómputo ($100\text{k} \to 1\text{M}$):** Al multiplicar $N$ por $10\times$, el exponente empírico tiende a 1 en todos los motores paralelos: WebGPU nativo pasa de `0.254` a `2.380 ms/época` (+837.0 %, $\alpha = 0.97$), TF.js WebGPU a `16.138 ms/época` (+695.4 %, $\alpha = 0.90$), y TF Python CPU a `2.635 ms/época` (+756.3 %, $\alpha = 0.93$).
- **Colapso en hilo único JS:** TF.js CPU crece ya de forma superlineal/lineal desde $10\text{k} \to 100\text{k}$ (+1,167.5 %, $\alpha = 1.10$) y alcanza `201.88 ms/época` (10,094 ms totales) en `1M×2`, obligando a omitirlo en todas las matrices mayores.

### Pregunta 4. ¿Cómo cambia el rendimiento al aumentar el número de características $D$?

Separando estrictamente el efecto de $D$ del de $N$ (Tabla [`07_scalability_by_d.md`](../analysis/tables/07_scalability_by_d.md) y [`04_scalability_by_d.png`](../analysis/charts/04_scalability_by_d.png)):

- **Con $N = 10{,}000$ y $E = 100$ estrictamente constantes ($D = 2, 10, 50, 100$):**
  - **TF Python CPU** aprovecha la vectorización AVX2/oneDNN en caché L2/L3: pasa de 8.76 ms ($D=2$) a 48.96 ms ($D=100$), un incremento acumulado de $5.59\times$ para $50\times$ más características (alcanzando **8.25 GFLOP/s estimados** en $D=100$).
  - **WebGPU Nativo** escala eficientemente de $D=2$ (16.30 ms) a $D=50$ (33.60 ms, donde supera a Python CPU), pero salta +267.6 % entre $D=50$ y $D=100$ (123.50 ms, $\alpha = 1.88$), reflejando presión de registros/reducciones por característica en el kernel WGSL cuando $N$ es moderado.
  - **TF.js WebGPU** muestra una curva casi plana entre $D=10$ (71.20 ms) y $D=50$ (77.10 ms) gracias a kernels `matmul` en bloques (`tiled`), igualando/superando ligeramente a WebGPU nativo en `C07` (115.80 ms vs. 123.50 ms).
- **En gran escala ($N = 1{,}000{,}000$, normalizado `ms/época`, $D = 2 \to 10 \to 50 \to 100$):**
  - WebGPU nativo crece de `2.38` ($D=2$) a `3.91` ($D=10$), `17.92` ($D=50$) y `59.48 ms/época` ($D=100$, +232 % al duplicar $D$ de 50 a 100, exponente $\alpha = 1.73$), revelando saturación de memoria unificada al pasar de 190.7 MiB a 381.5 MiB.
  - TF Python CPU crece de `2.64` ($D=2$) a `45.27 ms/época` ($D=100$, +103.8 % al duplicar $D$ de 50 a 100, $\alpha = 1.03$, escalamiento lineal limpio en RAM).

### Pregunta 5. ¿Qué diferencias existen entre CPU y GPU?

Los resultados demuestran que **«CPU vs. GPU» no es una dicotomía monolítica**, sino que depende críticamente del runtime (Tabla [`cpu_vs_gpu_summary.csv`](../analysis/results/cpu_vs_gpu_summary.csv) y [`11_cpu_vs_gpu_comparison.png`](../analysis/charts/11_cpu_vs_gpu_comparison.png)):

1. **CPU de navegador (TF.js CPU, hilo único JS) vs. GPU de navegador (WebGPU Nativo):** la brecha es masiva; WebGPU Nativo es **4.42× a 84.82× más rápido** en entrenamiento (mediana **23.46×**, media geométrica **19.91×**).
2. **CPU nativa multi-hilo (TF Python CPU oneDNN, 12 hilos AVX2) vs. GPU integrada de navegador (Intel Iris Xe vía WebGPU Nativo):** compiten en el mismo orden de magnitud. En entrenamiento empatan 6–6 (razón mediana 0.97×); en tiempo total la CPU nativa vence en 10/12 configuraciones porque evita la copia CPU→GPU y el overhead IPC del navegador.
3. **CPU nativa (TF Python CPU) vs. TF.js WebGPU (GPU vía framework de navegador):** la CPU nativa multi-hilo con oneDNN supera a TF.js WebGPU en **12/12 configuraciones (100 %)** tanto en entrenamiento (factor mediano **3.16×**) como en tiempo total (**2.86×**), probando que el overhead del runtime de TensorFlow.js en navegador anula la ventaja paralela de una GPU integrada en problemas de regresión lineal.

### Pregunta 6. ¿En qué escenarios WebGPU nativo supera a TensorFlow.js?

Con la fórmula $\text{Speedup} = T_{\text{comparada}} / T_{\text{WebGPU}}$ (Tabla [`05_speedup_by_config.md`](../analysis/tables/05_speedup_by_config.md) y [`07_speedup_vs_webgpu.png`](../analysis/charts/07_speedup_vs_webgpu.png)):

| Implementación comparada | Métrica | Configs comparables | Peor speedup | Mediana | Media geométrica | Mejor speedup | % configs WebGPU más rápido |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **TF.js CPU** | Entrenamiento | 7 | 4.42× (`C01`) | **23.46×** | 19.91× | **84.82×** (`C04`) | **100.0 %** (7/7) |
| **TF.js CPU** | Total comparable | 7 | 1.58× (`C01`) | **11.46×** | 12.01× | **66.98×** (`C04`) | **100.0 %** (7/7) |
| **TF.js WebGL** | Entrenamiento | 11 | 1.25× (`C07`) | **5.02×** | 4.64× | **8.95×** (`C01`) | **100.0 %** (11/11) |
| **TF.js WebGL** | Total comparable | 11 | 1.23× (`C07`) | **3.22×** | 3.30× | **6.54×** (`C10`) | **100.0 %** (11/11) |
| **TF.js WebGPU** | Entrenamiento | 12 | 0.68× (`C08`) | **3.46×** | 3.36× | **16.13×** (`C01`) | **83.3 %** (10/12) |
| **TF.js WebGPU** | Total comparable | 12 | 0.61× (`C08`) | **2.21×** | 2.31× | **6.21×** (`C01`) | **83.3 %** (10/12) |
| **TF Python CPU** | Entrenamiento | 12 | 0.40× (`C07`) | **0.97×** | 0.85× | **1.43×** (`C10`) | **50.0 %** (6/12) |
| **TF Python CPU** | Total comparable | 12 | 0.30× (`C02`) | **0.65×** | 0.59× | **1.21×** (`C10`) | **16.7 %** (2/12) |

WebGPU Nativo supera a **TF.js CPU** y **TF.js WebGL** en el **100 %** de los escenarios evaluados (y además completa las 5 configuraciones donde TF.js CPU fue omitido y `C12` donde TF.js WebGL fue omitido). Frente a **TF.js WebGPU**, WebGPU Nativo vence en **10 de 12 configuraciones**, con ventajas más amplias en cargas con bajo $D$ y muchas épocas (`C01–C05`: 4.59× a 16.13×) y en `1M` muestras (`C10–C12`: 2.02× a 4.52×), al eliminar la sobrecarga de despacho de tensores intermedios y la asignación dinámica de buffers por época.

### Pregunta 7. ¿En qué escenarios TensorFlow.js WebGPU o TensorFlow Python presentan ventajas?

- **TensorFlow.js WebGPU** superó a WebGPU Nativo únicamente en **2 configuraciones** (`C07`: $10\text{k}\times 100$, 115.80 ms vs. 123.50 ms — diferencia no significativa tras Mann-Whitney, $p_{\text{Holm}}=0.548$; y `C08`: $100\text{k}\times 50$, 174.00 ms vs. 256.60 ms, $n=3$), donde las primitivas matriciales en bloques (`matmul`) de TF.js compensan su sobrecarga de despacho frente al esquema de reducción por columnas de WGSL.
- **TensorFlow Python CPU (oneDNN)** presenta ventajas claras en:
  1. **Datasets pequeños** ($N \le 10\text{k}$ con $D \le 10$): latencia mínima sin costos de transferencia CPU→GPU ni IPC del navegador (`C01`: 6.94 ms entren. / 7.32 ms total vs. 8.30 / 23.80 ms WebGPU).
  2. **Tiempo total extremo en memoria grande** (`C11` 190.7 MiB y `C12` 381.5 MiB): al operar en RAM sin copia `writeBuffer` (que cuesta 250 ms en `C11` y 1,279 ms en `C12` en WebGPU Nativo), Python CPU reduce el tiempo total en `C12` a la mitad (**1,586.65 ms vs. 3,243.50 ms**).
  3. **Comparación frente a TF.js WebGPU:** ventaja en el **100 % (12/12)** de las configuraciones.

### Pregunta 8. ¿Cómo influye el tamaño del dataset ($N \times D$) en el rendimiento?

El comportamiento se divide en tres regímenes físicos claros sobre hardware integrado (`i5-1334U + Iris Xe`):

1. **Régimen pequeño ($N \cdot D \le 10^5$, `C01`, `C02`, `C05`):** dominado por latencia fija (despacho de kernels, readback de ~8 ms en WebGPU). TF Python CPU es más rápido; WebGPU Nativo vence con holgura a todo TF.js (media estratificada de speedup entrenamiento vs. TF.js WebGPU = **9.52×**).
2. **Régimen intermedio–alto ($10^5 < N \cdot D \le 5 \times 10^7$, `C03`, `C04`, `C06`, `C09`, `C10`, `C11`):** el paralelismo masivo amortiza los ~8 ms de despacho y el cómputo GPU de WebGPU Nativo supera a TF Python CPU en entrenamiento (hasta **1.43×** en `C10`), logrando sus mayores ventajas globales en `C09` y `C10`.
3. **Régimen de saturación de memoria unificada ($N \cdot D = 10^8$, 381.47 MiB en `C12`):** la copia explícita CPU→GPU (1,279.10 ms = 39.4 % del tiempo total) y la contención de ancho de banda de la iGPU degradan el rendimiento de WebGPU Nativo y devuelven la ventaja a TF Python CPU en RAM.

### Pregunta 9. ¿Qué impacto tiene la inicialización, el warm-up y la transferencia de datos?

- **Transferencia y readback en estado estacionario (repeticiones medidas, Tabla 4):**
  - En WebGPU Nativo, en escalas pequeñas (`C01`), la fase de entrenamiento representa apenas **34.9 %** del tiempo total (`8.30 / 23.80 ms`), mientras que la transferencia explícita (`7.10 ms`) y el readback (`8.30 ms`) consumen **65.1 %**. Al crecer a `C09` y `C10`, el entrenamiento domina (74–79 %). Sin embargo, en `C12` ($381.47\text{ MiB}$, solo 30 épocas), la transferencia explícita asciende a **1,279.10 ms** (39.4 % del total; overhead no-entrenamiento = **45.0 %**), anulando el beneficio del cómputo paralelo para entrenamientos cortos de pocas épocas.
  - En TF Python CPU, la preparación de tensores en RAM consume solo 0.37 ms (`C01`) a 228.34 ms (`C12`, 14.4 % del total), y el readback es $\le 0.16\text{ ms}$ en todas las configuraciones.
- **Impacto del warm-up (primera ejecución en frío, Tabla [`09_warmup_analysis.md`](../analysis/tables/09_warmup_analysis.md) y [`09_warmup_vs_measured.png`](../analysis/charts/09_warmup_vs_measured.png)):**
  - **Entorno Python nativo (`TF Python CPU`):** sufre una penalización extrema **una sola vez** en el primer trazado de `@tf.function` (`C01`: **869.05 ms vs. 7.32 ms = 118.72×** en tiempo total; 185.99 ms vs. 6.94 ms = **26.79×** en entrenamiento), pero en las 11 configuraciones posteriores (`C02–C12`) el grafo queda en caché y la razón mediana cae a **1.05×**.
  - **Entorno navegador (`WebGPU Nativo` y `TF.js WebGPU`):** en `C01` presentan penalizaciones iniciales de **7.22×** y **7.10×** en tiempo total (compilación de pipelines WGSL en Dawn/D3D12 y asignación de recursos GPU), bajando en `C02–C12` a medianas de **1.31×** (WebGPU Nativo; **1.06×** en entrenamiento puro) y **1.34×** (TF.js WebGPU).
  - **Entorno navegador WebGL (`TF.js WebGL`):** exhibe penalizaciones severas y **persistentes** en casi todas las configuraciones (**15.73×** en `C01`, mediana de **5.83×** en total y sobrecarga de hasta **+2,517 ms**), debido a compilación diferida de shaders GLSL/ANGLE especializados por forma `(N, D)` y gestión de texturas, además del warm-up no convergente registrado en `C09`.

### Pregunta 10. ¿Existe un punto de equilibrio (break-even point) donde cambia la ventaja?

Los 5 pares obligatorios fueron evaluados estrictamente sobre series con dimensiones controladas (sin extrapolación; Tabla [`08_breakeven_analysis.md`](../analysis/tables/08_breakeven_analysis.md) y [`08_breakeven_analysis.png`](../analysis/charts/08_breakeven_analysis.png)):

1. **WebGPU Nativo vs. TF.js CPU:** **No observado dentro del rango evaluado** (`[1k, 1M]` en $N$; `[2, 100]` en $D$). WebGPU Nativo dominó el 100 % de las configuraciones en entrenamiento y total.
2. **WebGPU Nativo vs. TF.js WebGL:** **No observado dentro del rango evaluado**. WebGPU Nativo dominó el 100 % (11/11) de las configuraciones en entrenamiento y total.
3. **TF.js WebGPU vs. TF Python CPU:** **No observado dentro del rango evaluado**. TF Python CPU dominó el 100 % (12/12) de las configuraciones en entrenamiento y total.
4. **WebGPU Nativo vs. TF Python CPU:** **Sí se observan cruces claros dentro del rango experimental:**
   - **Por $N$ ($D = 2$, entrenamiento, épocas estrictamente constantes $E=100$):** cambia de TF Python CPU ($N=10\text{k}$) a WebGPU Nativo ($N=100\text{k}$) dentro del intervalo medido **`[10,000, 100,000]`** (`C02–C03`), con estimación analítica por interpolación log-lineal en **$N^* \approx 58{,}054$ muestras** *(estimación interpolada, no medición directa)*. En **tiempo total**, no hubo cruce en $D=2$ (TF Python CPU lideró todo `[1k, 1M]`).
   - **Por $D$ en $N = 1{,}000{,}000$ (normalizado `ms/época`):** en **entrenamiento**, WebGPU Nativo domina en $D \in \{2, 10, 50\}$, pero la saturación de memoria en 381.47 MiB revierte la ventaja de vuelta a TF Python CPU dentro de **`[50, 100]`** (`C11–C12`, estimación interpolada $D^* \approx 67.9$). En **tiempo total**, se observan dos transiciones: `[2, 10]` (hacia WebGPU Nativo, $D^* \approx 3.3$) y `[10, 50]` (reversión hacia TF Python CPU por costo de transferencia, $D^* \approx 38.4$).
   - **Por $D$ en $N=10\text{k}$ ($E=100$) y $N=100\text{k}$ ($E=50$):** transiciones locales no monotónicas en `[10, 50]` ($D^* \approx 26.7$), `[50, 100]` ($D^* \approx 57.3$ en 10k; $D^* \approx 87.2$ entrenamiento y $97.9$ total en 100k).
5. **WebGPU Nativo vs. TF.js WebGPU:** sin cruce por $N$ ($D=2$) ni por $D$ en $N=1\text{M}$ (WebGPU Nativo domina 100 %). Se detectaron dos cruces locales no monotónicos en la región $D \in [50, 100]$: en $N=10\text{k}$ (`C06–C07`, $D^* \approx 95.1$ entren. / $89.8$ total hacia TF.js WebGPU) y reversión inmediata hacia WebGPU Nativo en $N=100\text{k}$ (`C08–C09`, $D^* \approx 63.6$ entren. / $71.2$ total).

### Pregunta 11. ¿Las diferencias de rendimiento son consistentes entre repeticiones y estadísticamente robustas?

El análisis inferencial no paramétrico ([`statistical_tests.py`](../analysis/scripts/statistical_tests.py), Tabla [`12_inferential_tests.md`](../analysis/tables/12_inferential_tests.md) y [`12_confidence_intervals_95.png`](../analysis/charts/12_confidence_intervals_95.png)) distingue rigurosamente diferencia observada, magnitud práctica, evidencia estadística y limitación de potencia:

- **Nivel B — Wilcoxon signed-rank exacto bilateral sobre log-razones de medianas $\log(T_B / T_A)$ entre configuraciones emparejadas (con corrección Holm-Bonferroni, $\alpha = 0.05$):**
  - *Tiempo de entrenamiento:* evidencia estadística consistente tras Holm-Bonferroni a favor de **WebGPU Nativo** sobre **TF.js WebGPU** ($m=12$, 10–2, $p_{\text{Holm}} = 0.0073$, $r_{rb} = +0.923$), **TF.js WebGL** ($m=11$, 11–0, $p_{\text{Holm}} = 0.0039$, $r_{rb} = +1.000$) y **TF.js CPU** ($m=7$, 7–0, $p_{\text{Holm}} = 0.0312$, $r_{rb} = +1.000$); y a favor de **TF Python CPU** sobre **TF.js WebGPU** ($m=12$, 12–0, $p_{\text{Holm}} = 0.0024$, $r_{rb} = -1.000$). Entre **WebGPU Nativo y TF Python CPU** en entrenamiento **no** existe evidencia de dominancia global ($m=12$, 6–6, $p_{\text{Holm}} = 0.3804$, $r_{rb} = -0.308$), confirmando que la ventaja depende del régimen de tamaño.
  - *Tiempo total comparable (parcial):* **WebGPU Nativo** mantiene evidencia estadística consistente sobre los tres backends de TF.js ($p_{\text{Holm}} \le 0.0205$), mientras **TF Python CPU** muestra evidencia consistente sobre WebGPU Nativo ($m=12$, 10–2, $p_{\text{Holm}} = 0.0205$, $r_{rb} = -0.846$) y sobre TF.js WebGPU ($p_{\text{Holm}} = 0.0024$).
- **Nivel A — Mann-Whitney U exacto bilateral por configuración (muestras independientes):**
  - En las 6 configuraciones con $n = 5$ (`C01–C03`, `C05–C07`), de 60 pruebas ejecutadas, **50 alcanzan $p_{\text{Holm}} = 0.0476 < 0.05$** con distribuciones completamente disjuntas ($|\delta_{\text{Cliff}}| = 1.00$), confirmando alta consistencia entre repeticiones allí donde la separación práctica es grande. En contrastes estrechos (p. ej. `C07` WebGPU vs. TF.js WebGPU, $p_{\text{Holm}} = 0.548$, o `C03` WebGPU vs. Python CPU, $p_{\text{raw}} = 0.0317$ pero $p_{\text{Holm}} = 0.0952$), la potencia con $n = 5$ no permite declarar significancia tras el ajuste múltiple.
  - En las 6 configuraciones con $n = 3$ (`C04`, `C08–C12`), **las 48 pruebas por configuración se omiten justificadamente** (pues $p_{\min} = 2/\binom{6}{3} = 0.10 > 0.05$ hace matemáticamente imposible rechazar $H_0$); del mismo modo se omite el bootstrap percentil para $n = 3$ y se muestran medianas con rango empírico `[mín, máx]`.

### Pregunta 12. ¿Qué limitaciones impiden realizar comparaciones directas en determinados escenarios?

Las restricciones técnicas, de entorno, preventivas y de disponibilidad de datos se encuentran clasificadas en detalle en [`EXPERIMENTAL_LIMITATIONS.md`](EXPERIMENTAL_LIMITATIONS.md) y en la Tabla [`11_omitted_and_limitations.md`](../analysis/tables/11_omitted_and_limitations.md). En síntesis: (1) ausencia de **TF Python GPU (CUDA)** por hardware Intel Iris Xe + TF $\ge 2.11$ sin soporte GPU nativo en Windows; (2) omisiones preventivas de **TF.js CPU** (5 configs $> 120\text{M}$ ops) y **TF.js WebGL** (`C12` $> 256\text{ MiB}$); (3) exposición asimétrica de `transfer_time_ms` y `gpu_timestamp_ms` entre WebGPU nativo y TF.js; (4) memoria unificada compartida en Intel Iris Xe; (5) reducción preventiva de épocas ($100 \to 50 \to 30$) y repeticiones ($n=5 \to n=3$) en gran escala.

---

## 6. Conclusiones Técnicas de la Etapa 8

1. **Validez matemática demostrada en los cuatro niveles:** Las cinco implementaciones reproducen el mismo algoritmo de descenso de gradiente en `float32` con $\Delta\text{MSE} \le 10^{-8}$, $\Delta R^2 \le 3\times 10^{-8}$ y desviaciones en coeficientes $\le 1.19\times 10^{-7}$ (TF.js vs. WebGPU) y $\le 5.60\times 10^{-7}$ (Python vs. NumPy `float64`), con 0 fugas de tensores y 100 % de convergencia en las 222 repeticiones medidas.
2. **Superioridad consistente de WebGPU Nativo dentro del navegador:** Escribir shaders WGSL vectorizados a medida produce aceleraciones medianas de **3.46× sobre TF.js WebGPU**, **5.02× sobre TF.js WebGL** y **23.46× sobre TF.js CPU** en entrenamiento (todas respaldadas por Wilcoxon pareado con Holm-Bonferroni, $p_{\text{Holm}} \le 0.0312$), además de permitir completar matrices de 381.47 MiB (`1M×100`) donde TF.js CPU y WebGL fueron omitidos preventivamente.
3. **Competitividad real frente a TensorFlow Python CPU (oneDNN) en cómputo, condicionada por transferencia en tiempo total:** En una GPU integrada Intel Iris Xe dentro de Chrome 158, WebGPU Nativo logra igualar y superar a TensorFlow 2.21.0 nativo en CPU de 12 hilos durante la fase de entrenamiento en el régimen medio-grande (6/12 configuraciones, hasta **1.43×** en `1M×10`, break-even estimado en $N^* \approx 58{,}054$ para $D=2$). Sin embargo, en **tiempo total** para entrenamientos cortos (30–100 épocas), la transferencia CPU→GPU y el ancho de banda de memoria unificada otorgan ventaja a TensorFlow Python CPU en 10/12 configuraciones ($p_{\text{Holm}} = 0.0205$).
4. **Implicación práctica de ingeniería:** En navegadores web sin acceso a runtime nativo, WebGPU Nativo en WGSL constituye la alternativa más rápida, predecible en warm-up y escalable del estudio. En entornos de escritorio con acceso a CPU nativa oneDNN y sin GPU discreta, la transferencia CPU→GPU solo se amortiza cuando el número de épocas o el volumen aritmético por byte transferido es suficientemente alto (`C09`, `C10`) sin saturar el ancho de banda compartido de la iGPU (`C12`).
