# Arquitectura

Solo existen las carpetas que se usan hoy; las demás se agregarán cuando una etapa las necesite.

```text
C:\proyecto_final
├── src/
│   ├── components/
│   │   ├── ProjectCard.ts
│   │   ├── WebGPUDiagnostics.ts
│   │   ├── VectorAddDemo.ts
│   │   ├── LinearRegressionDemo.ts
│   │   └── ExperimentalEvaluation.ts
│   ├── shaders/
│   │   ├── vectorAdd.wgsl
│   │   ├── linearRegression.wgsl
│   │   └── linearRegressionGD.wgsl
│   ├── styles/
│   │   ├── main.css
│   │   ├── diagnostics.css
│   │   ├── vectorAdd.css
│   │   ├── linearRegression.css
│   │   └── experimentalEvaluation.css
│   ├── utils/
│   │   ├── environment.ts
│   │   ├── text.ts
│   │   ├── webgpuSupport.ts
│   │   ├── webgpuDevice.ts
│   │   ├── webgpuInfo.ts
│   │   ├── webgpuDiagnostics.ts
│   │   ├── vectorAdd.ts
│   │   ├── linearRegression.ts
│   │   ├── syntheticDataset.ts
│   │   ├── linearRegressionExperiment.ts
│   │   ├── experimentStats.ts
│   │   ├── experimentCharts.ts
│   │   └── csvExport.ts
│   ├── types/
│   │   ├── project.ts
│   │   ├── webgpu.ts
│   │   ├── webgpu-globals.d.ts
│   │   ├── vectorAdd.ts
│   │   ├── linearRegression.ts
│   │   └── experiments.ts
│   └── main.ts
├── results/
│   └── webgpu_linear_regression_results_*.csv
├── public/
├── docs/
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts
├── .gitignore
└── README.md
```

## Responsabilidad de cada directorio

| Directorio | Responsabilidad | Contenido actual |
|---|---|---|
| `src/` | Todo el código fuente de la aplicación. | — |
| `src/components/` | Funciones que generan partes de la interfaz. | `ProjectCard.ts`, `WebGPUDiagnostics.ts`, `VectorAddDemo.ts`, `LinearRegressionDemo.ts` (Etapa 4) y `ExperimentalEvaluation.ts` (Etapa 5). |
| `src/shaders/` | Código de shaders en WGSL ejecutados en la GPU. | `vectorAdd.wgsl`, `linearRegression.wgsl` (OLS simple) y `linearRegressionGD.wgsl` (descenso de gradiente vectorizado multivariable). |
| `src/styles/` | Hojas de estilo CSS. | `main.css`, `diagnostics.css`, `vectorAdd.css`, `linearRegression.css` y `experimentalEvaluation.css`. |
| `src/utils/` | Lógica y funciones auxiliares, sin HTML. | Módulos WebGPU, `vectorAdd.ts`, `linearRegression.ts`, `syntheticDataset.ts`, `linearRegressionExperiment.ts`, `experimentStats.ts`, `experimentCharts.ts`, `csvExport.ts`, `environment.ts` y `text.ts`. |
| `src/types/` | Definiciones de tipos de TypeScript. | `project.ts`, `webgpu.ts`, `webgpu-globals.d.ts`, `vectorAdd.ts`, `linearRegression.ts` y `experiments.ts`. |
| `results/` | Archivos CSV generados a partir de ejecuciones experimentales reales. | Exportaciones de la Etapa 5. |
| `public/` | Archivos estáticos que se sirven tal cual, sin procesar. | `favicon.svg`. |
| `docs/` | Documentación del proyecto. | Entorno, arquitectura y hoja de ruta. |

## Archivos de la raíz

| Archivo | Responsabilidad |
|---|---|
| `index.html` | Punto de entrada. Contiene `<div id="app">` y carga `src/main.ts`. |
| `src/main.ts` | Punto de entrada del código. Reúne los datos y dibuja la página. |
| `package.json` | Nombre, versión, scripts y dependencias. |
| `tsconfig.json` | Reglas del compilador de TypeScript. |
| `vite.config.ts` | Configuración de Vite. |
| `.gitignore` | Archivos que Git no debe versionar (`node_modules/`, `dist/`). |
| `README.md` | Presentación del proyecto y cómo ejecutarlo. |

## Flujo de la página inicial

```text
index.html ──carga──▶ src/main.ts ──usa──▶ utils/environment.ts
                          │
                          ├──usa──▶ components/ProjectCard.ts  (genera el HTML)
                          ├──usa──▶ types/project.ts           (forma de los datos)
                          ├──importa──▶ styles/main.css
                          ├──monta──▶ components/WebGPUDiagnostics.ts  (etapa 2)
                          ├──monta──▶ components/VectorAddDemo.ts          (etapa 3)
                          ├──monta──▶ components/LinearRegressionDemo.ts   (etapa 4)
                          └──monta──▶ components/ExperimentalEvaluation.ts (etapa 5)
```

## Integración de WebGPU (etapa 2)

WebGPU es una API del navegador, así que no se instaló ninguna dependencia: TypeScript ya incluye sus tipos (`GPU`, `GPUAdapter`, `GPUDevice`...).

### Flujo desde el navegador hasta el dispositivo GPU

```text
navigator.gpu                    ¿el navegador ofrece WebGPU?        (webgpuSupport.ts)
     │  existe
     ▼
requestAdapter()  ──▶ GPUAdapter   la GPU física o su implementación (webgpuDevice.ts)
     │  no es null
     ▼
requestDevice()   ──▶ GPUDevice    conexión lógica para trabajar     (webgpuDevice.ts)
     │
     ▼
lectura de info, features y limits                                   (webgpuInfo.ts)
     │
     ▼
objeto WebGPUDiagnostic  ──▶  pantalla                               (WebGPUDiagnostics.ts)
```

- **`navigator.gpu`**: punto de entrada. Si no existe, no hay WebGPU en ese navegador o contexto.
- **Adaptador**: representa la GPU. `requestAdapter()` devuelve `null` (sin lanzar error) cuando no hay una GPU utilizable.
- **Dispositivo**: es el objeto con el que se crearán buffers y se ejecutará trabajo en la GPU en etapas futuras.
- **Features y limits**: el adaptador informa lo máximo que soporta la GPU. El dispositivo solo tiene activado lo que se pidió al crearlo; sin argumentos, recibe los límites por defecto.

### Responsabilidad de cada módulo

| Módulo | Responsabilidad |
|---|---|
| `types/webgpu.ts` | Define los tipos: resultado de cada paso, contexto (`gpu`, `adapter`, `device`), resultado de la inicialización y el diagnóstico completo. |
| `utils/webgpuSupport.ts` | `checkWebGPUSupport()`: comprueba si existe `navigator.gpu` y explica la causa probable si no. |
| `utils/webgpuDevice.ts` | `initializeWebGPU()`: pide adaptador y dispositivo, captura errores y guarda el contexto en caché para no inicializar dos veces. Si el dispositivo se pierde, borra la caché. |
| `utils/webgpuInfo.ts` | Lee descripción del adaptador, features y límites. Solo devuelve lo que la API entrega. |
| `utils/webgpuDiagnostics.ts` | `runDiagnostics()`: ejecuta los pasos anteriores y los reúne en un `WebGPUDiagnostic`. No maneja HTML. |
| `utils/text.ts` | `describeError()` convierte errores en texto y `escapeHtml()` evita que el texto del navegador se interprete como HTML. |
| `components/WebGPUDiagnostics.ts` | Dibuja el diagnóstico y gestiona el botón «Volver a ejecutar». No conoce los detalles de la API de WebGPU. |
| `styles/diagnostics.css` | Estilos de la sección, separados de la lógica. |

### Decisiones de diseño

- **Un solo resultado intermedio** (`WebGPUDiagnostic`): la lógica produce datos y la interfaz los dibuja. Se puede cambiar la interfaz sin tocar la lógica.
- **Los errores no se lanzan hacia la interfaz:** cada paso devuelve un resultado `ok` o `failed`, con el paso donde falló.
- **El dispositivo se crea una sola vez** y se reutiliza. Las etapas siguientes usarán `initializeWebGPU()` para obtenerlo.
- **No se escribe ningún dato inventado:** si el navegador no da un valor, la interfaz lo indica.

## Decisiones de diseño

- **Sin framework:** TypeScript con funciones simples basta para esta etapa. Es más fácil de entender.
- **Sin dependencias de ejecución:** solo `vite` y `typescript`, ambas de desarrollo.
- **Carpetas por responsabilidad:** separar código, estilos, tipos y utilidades facilita crecer sin desorden.



## Primer shader de cómputo en WGSL (etapa 3)

La etapa 3 implementa la primera operación matemática paralela ejecutada directamente en la GPU: la suma de vectores element-wise ($C = A + B$).

### Flujo de ejecución del cómputo paralelo

```text
[CPU Host: TypeScript]
   │
   ├── 1. Prepara vectores en memoria principal (Float32Array)
   ├── 2. Crea GPUBuffer (STORAGE, COPY_DST, COPY_SRC, MAP_READ)
   ├── 3. Transfiere datos a la VRAM: device.queue.writeBuffer()
   ├── 4. Compila shader WGSL: device.createShaderModule()
   ├── 5. Define BindGroupLayout y crea ComputePipeline
   ├── 6. Vincula buffers reales: device.createBindGroup()
   ├── 7. Graba comandos en CommandEncoder (beginComputePass -> dispatchWorkgroups)
   ├── 8. Ordena copia GPU->Staging: copyBufferToBuffer()
   ├── 9. Envía comandos a la GPU: device.queue.submit()
   │
[GPU Device: WGSL Compute Shader]
   │  Despacho masivo en paralelo:
   │  N invocaciones concurrentes distribuidas en workgroups de 64 hilos.
   │  Cada hilo calcula: vectorC[global_id.x] = vectorA[global_id.x] + vectorB[global_id.x]
   │
[CPU Host: Lectura Asíncrona]
   │
   ├── 10. Mapea staging buffer: stagingBuffer.mapAsync(GPUMapMode.READ)
   ├── 11. Lee rango de memoria: stagingBuffer.getMappedRange()
   ├── 12. Clona a Float32Array y desmapea: stagingBuffer.unmap()
   ├── 13. Destruye buffers para liberar VRAM: buffer.destroy()
   └── 14. Valida numéricamente frente al cálculo de referencia en TypeScript.
```

### Modelo de memoria y buffers

En WebGPU la memoria de la GPU no es directamente legible por la CPU si se encuentra configurada para operaciones de cómputo de alta velocidad (VRAM dedicada). Por ello se utilizan dos categorías de búferes:

1. **Storage Buffers (VRAM interna de la GPU):**
   - `vectorA` y `vectorB`: `GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST`. El shader los lee (`var<storage, read>`) y la CPU escribe en ellos al inicio (`writeBuffer`).
   - `vectorC`: `GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC`. El shader escribe en él (`var<storage, read_write>`) y la GPU permite usarlo como origen de copia hacia el staging buffer.

2. **Staging Buffer (Búfer de paso accesible por la CPU):**
   - `stagingBuffer`: `GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST`. No puede ser enlazado directamente a un compute shader, pero permite el mapeo asíncrono hacia el espacio de direcciones de JavaScript mediante `mapAsync()`.

### Jerarquía de ejecución paralela: Invocaciones y Workgroups

- **Invocación (Invocation / Thread):** La ejecución individual del shader para un único elemento. Cada invocación obtiene su índice unívoco mediante `@builtin(global_invocation_id) global_id: vec3<u32>`.
- **Grupo de trabajo (Workgroup):** Conjunto cooperativo de hilos que se ejecutan juntos en la misma unidad de cómputo (Compute Unit). Se definió `@workgroup_size(64, 1, 1)`.
- **Despacho (Dispatch):** Se calcula $\lceil N / 64 \rceil$. Para $N=5$ se despacha 1 grupo (64 hilos creados). El control de límites `if (index >= arrayLength(&vectorA.values)) return;` descarta inmediatamente las 59 invocaciones sobrantes. Para $N=1000$ se despachan 16 grupos (1024 hilos creados).


## Regresión lineal simple en WebGPU (etapa 4)

La etapa 4 traslada a la GPU el cálculo analítico de mínimos cuadrados ordinarios (OLS) para el modelo $y = mx + b$:

$$\bar{x} = \frac{1}{n}\sum_{i=0}^{n-1} x_i, \quad \bar{y} = \frac{1}{n}\sum_{i=0}^{n-1} y_i, \quad m = \frac{\sum_{i=0}^{n-1}(x_i - \bar{x})(y_i - \bar{y})}{\sum_{i=0}^{n-1}(x_i - \bar{x})^2}, \quad b = \bar{y} - m\bar{x}$$

Se utiliza la forma centrada ($x_i - \bar{x}$) para evitar cancelación catastrófica en aritmética `f32`.

### Pipeline de cómputo en 4 pasos (`src/shaders/linearRegression.wgsl`)

Todos los pasos se ejecutan en la GPU dentro de un único `GPUCommandEncoder`, compartiendo un mismo `BindGroupLayout` y `BindGroup` de 6 bindings (`params`, `vectorX`, `vectorY`, `partialA`, `partialB`, `stats`):

```text
Paso 1: reduceXY (W workgroups × 64 hilos)
        Reducción paralela en árbol (var<workgroup>) de X e Y → partialA, partialB
   │
Paso 2: computeMeans (1 workgroup × 64 hilos)
        Consolida sumas parciales y escribe meanX, meanY en stats
   │
Paso 3: reduceCovarianceAndVariance (W workgroups × 64 hilos)
        Calcula (xᵢ - meanX)(yᵢ - meanY) y (xᵢ - meanX)² + reducción paralela → partialA, partialB
   │
Paso 4: computeSlopeAndIntercept (1 workgroup × 64 hilos)
        Consolida Sxy y Sxx, calcula m = Sxy / Sxx y b = meanY - m·meanX → stats (24 bytes)
   │
Lectura: copyBufferToBuffer(stats → stagingBuffer) → mapAsync(READ) → Float32Array(6)
```

### Buffers utilizados (`src/utils/linearRegression.ts`)

| Buffer | Uso (`GPUBufferUsage`) | Tamaño | Función |
|---|---|---|---|
| `paramsBuffer` | `UNIFORM \| COPY_DST` | 16 bytes | Pasa `count` ($n$) y `numWorkgroups` ($W$) al shader. |
| `bufferX`, `bufferY` | `STORAGE \| COPY_DST` | $4n$ bytes c/u | Vectores de observaciones $X$ e $Y$ (solo lectura en GPU). |
| `partialBufferA`, `partialBufferB` | `STORAGE` | $4W$ bytes c/u | Sumas parciales por workgroup, reutilizados entre fases. |
| `statsBuffer` | `STORAGE \| COPY_SRC` | 24 bytes | Almacena `[meanX, meanY, sumSxy, sumSxx, slope, intercept]`. |
| `stagingBuffer` | `MAP_READ \| COPY_DST` | 24 bytes | Lectura asíncrona de los 6 resultados hacia la CPU. |

Todos los buffers se destruyen en un bloque `finally` al concluir cada ejecución. Los resultados de GPU (`f32`) se validan automáticamente frente a `cpuLinearRegression()` (`f64`) con tolerancia absoluta `1e-4`.

---

## Sistema de validación experimental y evaluación de rendimiento (etapa 5)

La etapa 5 conserva intacta la demostración analítica OLS de la etapa 4 ($D = 1$) y añade un subsistema modular para validar y evaluar el rendimiento de la **Regresión Lineal Múltiple Vectorizada con Descenso de Gradiente por Lotes** en WebGPU ($D \in \{1, 2, 10, 50, 100\}$, $N \in \{1\,000, 10\,000, 100\,000, 1\,000\,000\}$).

### 1. Arquitectura modular de la etapa 5

```text
ExperimentalEvaluation.ts (UI + tablas + control progresivo)
   ├── syntheticDataset.ts          → generación determinista (Mulberry32) y validación de VRAM/límites
   ├── linearRegressionExperiment.ts → motor WebGPU, fases A–E, timestamps GPU, error scopes, métricas
   │      └── linearRegressionGD.wgsl (7 entry points en un único Bind Group de 8 bindings)
   ├── experimentStats.ts           → warm-up + k repeticiones, media, mediana, DE, atípicos IQR, consistencia
   ├── experimentCharts.ts          → gráficas SVG (curva MSE, desglose fases A–D, repeticiones)
   └── csvExport.ts                 → serialización RFC 4180 (BOM UTF-8, 36 columnas) y descarga
```

Asimismo, `src/utils/webgpuDevice.ts` se amplió de forma retrocompatible para solicitar la característica opcional `timestamp-query` (si el adaptador la reporta) y elevar `maxBufferSize` y `maxStorageBufferBindingSize` hasta 512 MiB (acotados por los límites del adaptador), con respaldo automático por niveles hasta los valores por defecto si el controlador los rechaza. Esto permite alojar matrices de hasta $N = 1\,000\,000 \times D = 100$ en `f32` ($381.47$ MiB) sin rebasar el límite por defecto de 128 MiB.

### 2. Generación de datasets sintéticos (`src/utils/syntheticDataset.ts`)

- **Modelo generativo controlado:** $y_i = \beta_0 + \sum_{j=1}^{D} \beta_j x_{i,j} + \varepsilon_i$, con semilla entera reproducible (`Mulberry32`).
- **Distribución de características:** $x_{i,j} \sim \mathcal{U}(-\sqrt{3}, +\sqrt{3})$ cuantizado a `f32` exacto (`Math.fround`), garantizando media $0$, varianza $1$ y buen condicionamiento numérico en todas las dimensionalidades $D$.
- **Ruido controlado:** $\varepsilon_i \sim \mathcal{N}(0, \sigma^2)$ mediante Box-Muller ($\sigma = 0$ produce datos exactos sin ruido).
- **Disposición en memoria (*column-major*):** la matriz $X$ se almacena como `X[j * N + i]` para que los hilos contiguos en la GPU lean posiciones adyacentes de memoria tanto en el pase *forward* como en la reducción de gradientes (accesos coalescentes).
- **Guardia previa de memoria:** `estimateExperimentMemory()` calcula el tamaño exacto de cada buffer y bloquea de manera preventiva cualquier configuración que exceda `maxStorageBufferBindingSize`, `maxBufferSize`, los límites de despacho o el tope de RAM del navegador (1 GiB).

### 3. Proceso de entrenamiento y evaluación en GPU (`src/shaders/linearRegressionGD.wgsl`)

Todos los pases operan con `@workgroup_size(256, 1, 1)` y un número acotado de bloques de filas $W = \min(\lceil N / 256 \rceil, 256)$ usando bucles *grid-stride* para soportar cualquier $N$ sin superar `maxComputeWorkgroupsPerDimension` (65,535). El `BindGroup` usa 1 uniform + 7 storage buffers (dentro del límite mínimo WebGPU de 8 storage buffers por etapa).

Por cada época ($e = 0, \dots, E-1$), sin lecturas intermedias a CPU:
1. **`forwardAndResiduals`** — despacho `(W, 1, 1)`: calcula $\hat{y}_i = \beta_0 + \sum_{j=1}^D x_{i,j}\beta_j$ con `fma` y guarda $e_i = \hat{y}_i - y_i$ en `residuals`.
2. **`reduceGradientsAndLoss`** — despacho 2D `(W, D + 2, 1)`: reduce en paralelo (árbol binario en `var<workgroup>`) los $D+1$ términos del gradiente y la suma $\sum e_i^2$ en el canal $D+1$.
3. **`updateWeightsAndRecordLoss`** — despacho `(D + 2, 1, 1)`: consolida las sumas parciales por bloque, actualiza $\beta_k \leftarrow \beta_k - \eta \frac{2}{N} \sum \cdot$, y registra el MSE de la época en `lossHistory[currentEpoch]` incrementando el contador directamente en GPU.

Para evitar reinicios TDR (*Timeout Detection and Recovery*, ~2 s en Windows) con datasets masivos, las épocas se envían en bloques (`CommandEncoder` de 5 a 50 épocas según $N \cdot D$). Al concluir las $E$ épocas, se ejecuta una evaluación final de 5 pases (`forwardAndResiduals`, `evalReduceY`, `evalComputeMeanY`, `evalReduceFinalStats`, `evalFinalizeMetrics`) que calcula de forma centrada en GPU el MSE final, $R^2 = 1 - \text{SSE}/\text{SST}$ y la media de residuales, evitando cancelación catastrófica en `f32`.

### 4. Sistema de medición de rendimiento y decisiones metodológicas

El motor (`src/utils/linearRegressionExperiment.ts`) aísla cinco fases explícitas mediante sincronización real y captura errores de runtime con `pushErrorScope("validation")` y `pushErrorScope("out-of-memory")`:

| Fase | Qué incluye exactamente | Mecanismo de sincronización |
|---|---|---|
| **A. Inicialización** | Obtención de contexto WebGPU, compilación asíncrona de shaders/pipelines (`createComputePipelineAsync`, solo en frío), creación de buffers y `BindGroup`. | `await Promise.all(createComputePipelineAsync)` |
| **B. Transferencia CPU→GPU** | `device.queue.writeBuffer()` de `params`, matriz `X`, vector `Y`, pesos iniciales y estado en cero. | `await device.queue.onSubmittedWorkDone()` |
| **C. Ejecución en GPU** | Codificación y envío de las $E$ épocas + evaluación final en GPU. | `await device.queue.onSubmittedWorkDone()` |
| **C'. Timestamps GPU** | Consultas hardware `GPUQuerySet` (`type: "timestamp"`) al inicio y fin de cada bloque de cómputo (cuando `timestamp-query` está activo). | `resolveQuerySet` + lectura `BigUint64Array` |
| **D. Recuperación GPU→CPU** | `copyBufferToBuffer()` hacia staging buffers pequeños (pesos, historial de pérdida, 48 B de métricas y muestra de 32 residuales) + `mapAsync(READ)` + copia + `unmap()`. | `await Promise.all(mapAsync)` |
| **E. Tiempo total** | Suma $A + B + C + D$ contrastada con reloj continuo de pared (`wallClockTotalMs`). | `performance.now()` |

**Decisiones metodológicas clave:**
- **Compilación asíncrona aislada:** se emplea `createComputePipelineAsync()` en lugar de `createComputePipeline()` síncrono porque en Chromium/Dawn (D3D12) la creación síncrona puede diferir la compilación real de shaders al primer envío en cola, contaminando artificialmente la Fase B.
- **Honestidad de `performance.now()`:** los tiempos host-sincronizados (`onSubmittedWorkDone()`) son tiempos de pared que incluyen latencia de codificación, cola, IPC del proceso GPU y controlador, además de la reducción de resolución temporal del navegador por mitigaciones de seguridad (Spectre). Cuando `timestamp-query` está disponible, se reporta en paralelo para distinguir el tiempo efectivo en GPU (sujeto a cuantización de navegador) del tiempo total percibido por el host.
- **Liberación determinista de memoria:** cada corrida destruye todos sus buffers y `GPUQuerySet` en un bloque `finally`, evitando fugas de VRAM entre repeticiones.

### 5. Protocolo de repeticiones y exportación CSV

- **Calentamiento (*warm-up*) separado:** cada experimento repetido (`src/utils/experimentStats.ts`) ejecuta primero 1 corrida de calentamiento con compilación en frío (`runType: "warmup"`), registrada aparte y excluida de los estadísticos para no sesgar las $k$ repeticiones medidas (`runType: "repetition"`), que reutilizan los pipelines compilados.
- **Estadísticos descriptivos:** se calculan media, mediana (interpolación lineal R-7), desviación estándar muestral ($s$, divisor $k-1$), mínimo, máximo y detección de valores atípicos mediante el criterio de Tukey ($[Q_1 - 1.5\cdot\text{IQR}, Q_3 + 1.5\cdot\text{IQR}]$ para $k \ge 4$). Los atípicos se señalizan explícitamente en tablas, gráficas y CSV **sin eliminarlos automáticamente**.
- **Consistencia:** se verifica la dispersión máxima de coeficientes, MSE y $R^2$ entre repeticiones.
- **Exportación CSV (`src/utils/csvExport.ts`):** genera un archivo RFC 4180 con BOM UTF-8 y 36 columnas (identificador, fecha ISO, $N$, $D$, épocas, $\eta$, $\sigma$, semilla, tipo de corrida, número de repetición, bandera de atípico, MSE, $R^2$, errores de coeficientes, convergencia, tiempos A–E + timestamps GPU + compilación en frío, configuración de workgroups y metadatos reales del adaptador y navegador). Solo se exportan corridas realmente ejecutadas.
