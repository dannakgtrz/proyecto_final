# Limitaciones Experimentales y Restricciones Metodológicas (Etapa 8)

Este documento cataloga de forma explícita y trazable todas las limitaciones técnicas, metodológicas y de datos identificadas al consolidar las Etapas 5, 6 y 7. Su tabla estructurada complementaria se encuentra en [`11_omitted_and_limitations.md`](../analysis/tables/11_omitted_and_limitations.md) y [`11_omitted_and_limitations.csv`](../analysis/tables/11_omitted_and_limitations.csv).

---

## 1. Taxonomía de Limitaciones Identificadas

### 1.1 Limitaciones del hardware

| Limitación | Alcance afectado | Impacto técnico y metodológico | Manejo aplicado en el análisis |
| --- | --- | --- | --- |
| **Ausencia de GPU compatible con CUDA (Intel Iris Xe integrada)** | TensorFlow Python GPU (`12/12` configuraciones) | El equipo de pruebas (Intel Core i5-1334U + Intel Iris Xe, `gen-12lp`) no posee GPU NVIDIA CUDA. Combinado con la discontinuación del soporte GPU nativo en Windows para TensorFlow $\ge 2.11$, TensorFlow Python `2.21.0` detectó únicamente `/CPU:0`. | No se ejecutó ni simuló TensorFlow Python GPU. Se declara explícitamente que las comparaciones con Python son **WebGPU (iGPU) vs. TensorFlow Python (CPU oneDNN)** y no contra GPU discreta CUDA. |
| **Arquitectura de memoria unificada y presupuesto térmico compartido (TDP)** | WebGPU Nativo, TF.js WebGPU y TF.js WebGL (`C01–C12`, crítico en `C11–C12`) | Intel Iris Xe carece de VRAM dedicada de alto ancho de banda y comparte RAM DDR/LPDDR (16 GB) y techo térmico con los 10 núcleos/12 hilos del Core i5-1334U. Al crecer la matriz $X$ a 190.73 MiB (`C11`) y 381.47 MiB (`C12`), la contención de bus y copias CPU→GPU elevan la variabilidad y revierten la ventaja de entrenamiento hacia CPU oneDNN. | Todas las conclusiones de velocidad y puntos de equilibrio se acotan estrictamente a hardware portátil con GPU integrada; no se extrapolan a GPUs discretas de alto ancho de banda. |

### 1.2 Limitaciones del framework

| Limitación | Alcance afectado | Impacto técnico y metodológico | Manejo aplicado en el análisis |
| --- | --- | --- | --- |
| **TensorFlow $\ge 2.11$ sin soporte GPU nativo en Windows** | TensorFlow Python (`C01–C12`) | Impide habilitar aceleración GPU nativa en Windows sin recurrir a WSL2 + CUDA (inviable de todos modos en Intel Iris Xe). | Documentado en `experiment_config.json` y `11_omitted_and_limitations.csv`. |
| **Transferencia diferida no instrumentable por separado en TensorFlow.js** | TF.js WebGPU y TF.js WebGL (`C01–C12`) | TensorFlow.js sube buffers/texturas a la GPU de forma diferida al ejecutar el primer kernel, por lo que el costo de transferencia CPU→GPU queda absorbido dentro de `training_time_ms` y no existe una fase `transfer_time_ms` ni `GPUQuerySet` equivalente a WebGPU Nativo. | Las fases no comparables se mantienen separadas (`transfer_explicit_median_ms = N/A` en TF.js). Las comparaciones de tiempo total se marcan explícitamente como **comparaciones parciales**. |
| **Límites de texturas WebGL2 y recompilación de shaders por forma** | TF.js WebGL (`C01–C11`, omitido en `C12`) | WebGL2 requiere empaquetar tensores como texturas 2D, impone compilación diferida costosa por cada forma `(N, D)` (mediana warm-up `5.83×`) y presenta riesgo de pérdida de contexto / TDR en buffers grandes. | Guardia preventiva de 256 MiB en `C12` (381.47 MiB). Nunca imputado como 0. |
| **Anomalía de convergencia en warm-up de TF.js WebGL (`C09`)** | Etapa 6, fila 180 (`tfjs-webgl`, `warmup`, $100\text{k}\times 100$, 50e) | La primera ejecución en frío de TF.js WebGL con una textura de 38.15 MiB no convergió ($\text{MSE} = 330.19$, $R^2 = -3.01$, `converged = False`). Las 3 repeticiones medidas posteriores sí convergieron con $\text{MSE} = 0.009934$ y $\Delta\hat{\beta} \le 1.19\times 10^{-7}$. | Documentado íntegramente en la auditoría (`load_results.py`), en la Tabla 9 de warm-up y en la Tabla 11. No afecta las estadísticas principales (que excluyen warm-ups). |

### 1.3 Limitaciones del entorno de ejecución

| Limitación | Alcance afectado | Impacto técnico y metodológico | Manejo aplicado en el análisis |
| --- | --- | --- | --- |
| **Diferencias arquitectónicas entre navegador (Chrome 158) y runtime nativo (Python 3.12)** | Comparaciones entre Etapas 5/6 y Etapa 7 | Los backends de navegador ejecutan bajo sandbox, IPC entre proceso de renderizado y proceso GPU, y capas de traducción Dawn/D3D12 (WebGPU) o ANGLE/D3D11 (WebGL). Python ejecuta en proceso nativo C++/oneDNN directamente sobre memoria del sistema. | Las comparaciones inter-plataforma se interpretan como rendimiento de **pila completa** (hardware + runtime + API + compilador), no como rendimiento puro de silicio. |
| **Hilo principal único de JavaScript en TF.js CPU** | TF.js CPU (`C01–C07`; omitido en `C08–C12`) | El backend `cpu` de TensorFlow.js se ejecuta de forma síncrona en un único hilo JS sin paralelismo SIMD multi-núcleo comparable a oneDNN. | Separado explícitamente de `TF Python CPU` en el análisis CPU vs. GPU (`11_cpu_vs_gpu_comparison.png`). |
| **Sesiones experimentales independientes entre navegador y Python** | Emparejamiento de repeticiones individuales (`1..k`) | Las campañas de Etapa 6 (Chrome) y Etapa 7 (Python) se ejecutaron en sesiones separadas (y dentro de Etapa 6 los backends corrieron secuencialmente), por lo que las repeticiones individuales `1..k` no están emparejadas por instante temporal. | Por configuración se emplea **Mann-Whitney U para muestras independientes** (no Wilcoxon pareado sobre `rep 1..k`). El emparejamiento válido de **Wilcoxon signed-rank** se aplica únicamente entre las **12 configuraciones idénticas** (Nivel B). |

### 1.4 Decisiones preventivas de experimentación

| Decisión preventiva | Configuraciones afectadas | Umbral / Justificación | Manejo aplicado en el análisis |
| --- | --- | --- | --- |
| **Omisión preventiva de TF.js CPU** | 5 configuraciones: `C08` ($100\text{k}\times 50$), `C09` ($100\text{k}\times 100$), `C10` ($1\text{M}\times 10$), `C11` ($1\text{M}\times 50$), `C12` ($1\text{M}\times 100$) | Límite preventivo $N \times D \times E > 120{,}000{,}000$ operaciones para evitar congelamientos de la pestaña de Chrome (en `C04` con $100\text{M}$ ops ya tardó 10.1 s por corrida). | Registrado como `OMITIDO` (`NaN` en CSV, marca `×` en gráficas). Jamás tratado como 0 ni estimado. |
| **Omisión preventiva de TF.js WebGL** | 1 configuración: `C12` ($1\text{M}\times 100$, 30e) | Límite preventivo de $256\text{ MiB}$ para la matriz $X$ en texturas WebGL2 (`C12` exige $381.47\text{ MiB}$). | Registrado como `OMITIDO` (`NaN` en CSV, marca `×` en gráficas). Jamás tratado como 0 ni estimado. |
| **Reducción de épocas en escalas grandes** | `C01–C03, C05–C07` ($E=100$) vs. `C04, C08–C10` ($E=50$) vs. `C11–C12` ($E=30$) | Mantener la campaña completa viable sin timeouts de navegador ni throttling prolongado. | En escalabilidad y break-even se prohíbe comparar tiempos brutos entre configuraciones con distinto $E$; se normaliza explícitamente a `ms/época`. |
| **Tamaño de muestra reducido ($n = 5$ y $n = 3$)** | $n=5$ en 6 configs (`C01–C03, C05–C07`); $n=3$ en 6 configs (`C04, C08–C12`) | Equilibrio entre reproducibilidad y costo de cómputo/estabilidad térmica en matrices de hasta 381.47 MiB. | Para $n=3$ se omiten pruebas Mann-Whitney (pues $p_{\min}=0.10 > 0.05$) y bootstrap percentil (solo 10 multimuestras únicas), reportando mediana y rango `[mín, máx]`. |
| **Omisión de referencia NumPy `float64` en matrices masivas (Etapa 7)** | 5 configuraciones de Etapa 7 (`C08–C12`, $N \cdot D > 2{,}000{,}000$) | Evitar duplicar matrices `float64` de hasta 763 MiB en RAM durante el benchmark. | Conservado como `N/A`; la equivalencia en `C08–C12` se respalda por dataset bit-exacto, MSE, $R^2$, intercepto $\hat{\beta}_0$ y $\max|\hat{\beta} - \beta_{\text{real}}|$. |

### 1.5 Datos no disponibles

- **Identificadores `gpu_device` y `gpu_description` en Etapa 5:** devueltos vacíos por las políticas de privacidad de `GPUAdapterInfo` en Chrome 158 (solo se exponen `vendor = intel` y `architecture = gen-12lp`).
- **Diferencia directa de vectores de coeficientes $\Delta\hat{\beta}$ entre TF Python CPU y WebGPU Nativo:** el CSV de Etapa 7 registró $\Delta\text{MSE}$, $\Delta R^2$, intercepto $\hat{\beta}_0$, $\max|\hat{\beta} - \beta_{\text{real}}|$ y $\Delta\hat{\beta}$ frente a NumPy `float64`, pero no exportó el vector completo de 100 coeficientes de WebGPU nativo para comparación elemento a elemento con Python. Por ello, en la Sección 6 del análisis no se afirma identidad exacta de coeficientes entre Python y WebGPU solo a partir de MSE y $R^2$, sino equivalencia de datos bit-exacta, equivalencia algorítmica, equivalencia numérica frente a NumPy `float64` ($\le 5.60\times 10^{-7}$ en 7/12 configs) y equivalencia de métricas ($\Delta\text{MSE} \le 10^{-8}$ en 12/12 configs).
- **Consumo energético (W) y uso de VRAM dedicada:** las APIs estándar de navegador (WebGPU/WebGL) no exponen telemetría directa de consumo eléctrico ni ocupación exacta de memoria del driver gráfico.

---

## 2. Resumen de Casos Omitidos (Nunca Imputados como Cero)

| Implementación | Configuraciones ejecutadas | Configuraciones omitidas | Total celdas omitidas | Categoría principal |
| --- | ---: | --- | ---: | --- |
| WebGPU Nativo | 12 / 12 | Ninguna | 0 | — |
| TF.js WebGPU | 12 / 12 | Ninguna | 0 | — |
| TF Python CPU (oneDNN) | 12 / 12 | Ninguna | 0 | — |
| TF.js WebGL | 11 / 12 | `C12` ($1\text{M}\times 100$) | 1 | Decisión preventiva / Límite WebGL2 (>256 MiB) |
| TF.js CPU | 7 / 12 | `C08`, `C09`, `C10`, `C11`, `C12` | 5 | Decisión preventiva / Hilo único JS (>120M ops) |
| TF Python GPU (CUDA) | 0 / 12 | `C01–C12` (todas) | 12 | Limitación de hardware (Intel Iris Xe) y framework (TF $\ge 2.11$ Windows) |

---

## 3. Amenazas a la Validez

- **Validez interna:** Mitigada mediante generación sintética bit-exacta (`Mulberry32` + `Box-Muller`, `seed=42`), verificación de 0 fugas de tensores en TF.js, sincronización explícita (`onSubmittedWorkDone`, `gl.finish` + lectura escalar dependiente), separación de warm-ups y conservación íntegra de los 31 atípicos IQR. Subsiste ruido del planificador de Windows y gestión térmica en repeticiones individuales ($n \in \{3, 5\}$).
- **Validez estadística:** Limitada por $n \in \{3, 5\}$ por configuración; mitigada evitando pruebas paramétricas, omitiendo inferencia por configuración en $n = 3$, aplicando Holm-Bonferroni y complementando con Wilcoxon pareado sobre las $m \in \{7, 11, 12\}$ configuraciones emparejadas y tamaños del efecto ($r_{rb}$, Cliff's $\delta$).
- **Validez externa:** Los tiempos absolutos, los puntos de equilibrio ($N^* \approx 58{,}054$ en $D=2$; reversión en `C12`) y el balance CPU vs. GPU son específicos de un sistema portátil con CPU de 12 hilos + GPU integrada Intel Iris Xe y de regresión lineal por lotes en `float32`. No deben generalizarse sin nueva experimentación a GPUs discretas (NVIDIA/AMD), Linux/macOS ni arquitecturas de redes profundas con mayor intensidad aritmética por byte transferido.
