# Metodología Experimental

Este documento formaliza el protocolo experimental empleado para evaluar y comparar la implementación vectorizada de regresión lineal multivariable en **WebGPU nativo (WGSL)** frente a **TensorFlow.js** (CPU, WebGL y WebGPU) y **TensorFlow Python** (CPU con oneDNN).

---

## 1. Modelo matemático y equivalencia algorítmica

Todas las implementaciones resuelven exactamente el mismo problema de regresión lineal multivariable mediante **descenso de gradiente por lotes (*Batch Gradient Descent*)** en precisión IEEE-754 de 32 bits (`float32`):

$$\hat{y}_i = \beta_0 + \sum_{j=1}^{D} \beta_j x_{i,j} = (X\beta)_i + \beta_0$$

### Función de pérdida y factor de escala

- **Etapas 5, 6 y 7 (por defecto `loss_mode = "mse"`):** minimizan directamente el Error Cuadrático Medio:
  $$\text{MSE}(\beta, \beta_0) = \frac{1}{N}\sum_{i=1}^{N}(\hat{y}_i - y_i)^2$$
  con gradientes exactos:
  $$\frac{\partial \text{MSE}}{\partial \beta} = \frac{2}{N} X^T (\hat{y} - y), \qquad \frac{\partial \text{MSE}}{\partial \beta_0} = \frac{2}{N}\sum_{i=1}^{N}(\hat{y}_i - y_i)$$
  y regla de actualización $\beta \leftarrow \beta - \eta \frac{\partial \text{MSE}}{\partial \beta}$, $\beta_0 \leftarrow \beta_0 - \eta \frac{\partial \text{MSE}}{\partial \beta_0}$.
- **Relación con $J(\beta, \beta_0) = \frac{1}{2N}\sum_{i=1}^{N}(\hat{y}_i - y_i)^2$:** la formulación con factor $\frac{1}{2}$ elimina el factor $2$ en el gradiente ($\nabla J = \frac{1}{N}X^T(\hat{y}-y)$), lo que equivale a reducir a la mitad la tasa de aprendizaje efectiva ($\alpha_{\text{ef}} = \eta / 2$). Para garantizar **equivalencia 1:1 época a época** (especialmente en las configuraciones de 30 y 50 épocas de la Etapa 6), se mantuvo el gradiente exacto $\frac{2}{N}$ con $\eta = 0.1$ en las tres plataformas, dejando `loss_mode="half_mse"` como opción configurable en TensorFlow Python.

### Condiciones idénticas garantizadas

| Aspecto | WebGPU nativo (Etapa 5/6) | TensorFlow.js (Etapa 6) | TensorFlow Python (Etapa 7) |
|---|---|---|---|
| Generador de datos | `Mulberry32` + `Box-Muller` (`syntheticDataset.ts`) | Mismo objeto `SyntheticDataset` en memoria | Réplica vectorizada (`dataset_loader.py`), verificada bit a bit (`max\|Δ\| = 0.0`) |
| Distribución de $X$ | $x_{ij} \sim \mathcal{U}(-\sqrt{3}, +\sqrt{3})$ cuantizado a `f32` (media 0, var 1) | Idéntica | Idéntica |
| Disposición de $X$ | *Column-major* `X[j * N + i]` | Vista `[D, N]` ($X^T$) sin copia CPU | Matriz `x_t` de forma `(D, N)` en `float32` |
| Inicialización | $\beta_0 = 0, \beta_j = 0$ (`f32`) | Idéntica | Idéntica |
| Optimizador | Batch GD puro (sin momento ni Keras) | Batch GD puro (operaciones funcionales `tfjs-core`) | Batch GD puro (operaciones tensoriales `@tf.function`) |
| Evaluación final | MSE y $R^2$ centrado $\text{SST} = \sum(y_i - \bar{y})^2$ en GPU | Idéntica sobre tensores finales | Idéntica en el grafo final |

---

## 2. Métricas de calidad y criterios de equivalencia

1. **Error Cuadrático Medio (MSE):** $\frac{1}{N}\sum_{i=1}^{N}(\hat{y}_i - y_i)^2$ y **RMSE** $= \sqrt{\text{MSE}}$.
2. **Coeficiente de determinación ($R^2$):** $1 - \frac{\sum(\hat{y}_i - y_i)^2}{\sum(y_i - \bar{y})^2}$, calculado con suma centrada para prevenir cancelación catastrófica en `f32`.
3. **Exactitud de coeficientes:** error absoluto máximo $\max_k |\hat{\beta}_k - \beta_k|$ y MAE frente a los coeficientes reales conocidos, además de la discrepancia entre implementaciones $|\hat{\beta}_{\text{impl}} - \hat{\beta}_{\text{WebGPU}}|$ y contra referencia independiente en NumPy `float64` y OLS exacto (`np.linalg.lstsq`).
4. **Residuales y predicciones:** media, desviación estándar y diferencia máxima de predicciones $|\hat{y}_{i,\text{impl}} - \hat{y}_{i,\text{ref}}|$ sobre las primeras 32 observaciones.
5. **Tolerancias numéricas justificadas:** en `float32` IEEE-754 ($\epsilon_{\text{máq}} \approx 1.19 \times 10^{-7}$), las microdiferencias observadas entre plataformas (`ΔMSE ≤ 8.03e-9`, `Δβ ≤ 5.6e-7`) obedecen únicamente al orden de reducción paralela, al uso de instrucciones FMA y a la reordenación de operaciones en oneDNN; no se aplica ningún ajuste artificial para forzar igualdad exacta.

---

## 3. Fases de medición y mecanismos de sincronización

Para evitar medir únicamente el despacho asíncrono de comandos en CPU, cada plataforma utiliza un mecanismo explícito de sincronización antes de detener los cronómetros:

| Plataforma | Reloj | Separación de fases | Sincronización real |
|---|---|---|---|
| **WebGPU nativo** | `performance.now()` + `GPUQuerySet` (`timestamp-query`) | Separa **A. Inicialización** (`createComputePipelineAsync` + buffers), **B. Transferencia CPU→GPU** (`writeBuffer`), **C. Ejecución GPU** (+ timestamps hardware), **D. Recuperación** (`mapAsync`). | `await device.queue.onSubmittedWorkDone()` al cierre de B y C; `mapAsync(READ)` en D. |
| **TensorFlow.js WebGPU** | `performance.now()` | Separa Inicialización (`setBackend`/`ready`), Preparación de tensores, Entrenamiento (incluye subida diferida CPU→GPU) y Recuperación (`.data()`). Transferencia reportada como `N/A (acoplada)`. | `await backend.device.queue.onSubmittedWorkDone()` antes de cerrar Entrenamiento. |
| **TensorFlow.js WebGL** | `performance.now()` | Igual que TF.js WebGPU; transferencia de texturas diferida al primer kernel (`N/A acoplada`). Incluye `gl.flush()` cada 10 épocas para evitar bloqueos TDR. | `gl.finish()` + lectura dependiente de 1 escalar (`finalMse`, 4 bytes) antes de cerrar Entrenamiento. |
| **TensorFlow.js CPU** | `performance.now()` | Ejecución síncrona en RAM JS (sin transferencia CPU→GPU). | Síncrona en hilo principal. |
| **TensorFlow Python (CPU oneDNN)** | `time.perf_counter()` | Separa **Inicialización** (trazado único `@tf.function` en *warm-up*), **Preparación** (`tf.convert_to_tensor`), **Entrenamiento** (ejecución del grafo compilado) y **Recuperación** (`.numpy()`). Sin transferencia CPU→GPU en modo CPU. | Ejecución síncrona en CPU (`tf.context.async_wait()` preparado si hubiera GPU). |

---

## 4. Protocolo estadístico y tratamiento de atípicos

- **Ejecución secuencial:** nunca se ejecutan implementaciones concurrentes sobre el mismo equipo, evitando contención de CPU/GPU/memoria.
- **Calentamiento (*warm-up*) separado:** cada serie ejecuta 1 corrida inicial en frío (donde ocurren la compilación de shaders WGSL/GLSL, el trazado `@tf.function` o la paginación inicial de memoria), registrada por separado y **excluida** de la media, mediana y desviación estándar.
- **Estadísticos:** sobre las $k$ repeticiones medidas (5 repeticiones para $N \le 100{,}000$ con $D \le 100$ en ejes principales, y 3 repeticiones para las configuraciones masivas de 100k×50/100 y 1M) se calculan:
  - Media aritmética ($\bar{t}$).
  - Mediana ($\tilde{t}$) con interpolación lineal R-7 (métrica principal recomendada por su robustez ante picos del sistema operativo).
  - Desviación estándar muestral ($s$, divisor $k-1$).
  - Valores atípicos mediante criterio de Tukey ($[Q_1 - 1.5\cdot\text{IQR}, Q_3 + 1.5\cdot\text{IQR}]$ para $k \ge 4$). **Los atípicos se señalan y conservan íntegramente** en estadísticas, gráficas y CSV.

---

## 5. Limitaciones metodológicas de la comparación entre plataformas

1. **Entorno de navegador vs. proceso nativo C++:** WebGPU nativo y TensorFlow.js operan dentro del sandbox de Chrome (con sobrecarga fija de IPC entre proceso renderer y proceso GPU de ~8–15 ms por corrida y cuantización de `performance.now()` / `timestamp-query` por mitigaciones Spectre), mientras que TensorFlow Python ejecuta directamente en código nativo C++ (oneDNN) con `time.perf_counter()` de resolución sub-microsegundo.
2. **Diferencia de dispositivos (GPU integrada vs. CPU multinúcleo):** en Windows 11 con Intel Iris Xe, TensorFlow Python ejecuta en CPU (10 núcleos / 12 hilos con AVX2/FMA) por ausencia de soporte GPU nativo en TensorFlow $\ge 2.11$, mientras que WebGPU nativo y TF.js WebGL/WebGPU ejecutan sobre la GPU integrada (`gen-12lp`) compartiendo la misma memoria RAM física (arquitectura de memoria unificada).
3. **Transferencia acoplada vs. explícita:** WebGPU nativo mide explícitamente `writeBuffer` (incluyendo la paginación de 190–381 MiB en `1M×50/100`), mientras que en TensorFlow.js la transferencia ocurre de forma diferida dentro del tiempo de entrenamiento y en TensorFlow Python CPU no existe transferencia hacia VRAM. Por ello, los tiempos de entrenamiento puro y los tiempos totales deben interpretarse conjuntamente y no como si midieran operaciones idénticas.
4. **Generalizabilidad:** las mediciones corresponden a un único equipo portátil (Intel Core i5-1334U + Intel Iris Xe, 16 GB RAM). Una GPU discreta (NVIDIA/AMD con VRAM dedicada) o un entorno Linux con TensorFlow GPU producirían relaciones de velocidad distintas y quedan documentados como trabajo futuro.
