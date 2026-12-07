# Entorno de desarrollo

Versiones detectadas el 17/11/2026 desde la terminal. No se instaló, actualizó ni desinstaló ninguna herramienta del sistema.

## Herramientas del sistema (detectadas)

| Herramienta | Versión | Compatibilidad |
|---|---|---|
| Sistema operativo | Windows 11 Home, 10.0.26200, 64 bits | Compatible |
| Node.js | v24.13.0 | Compatible (Vite 8 requiere 20.19+ o 22.12+) |
| npm | 11.6.2 | Compatible (hay una versión más nueva, 11.21.2; no es necesario actualizar) |
| Git | 2.53.0.windows.1 | Compatible |
| Visual Studio Code | 1.145.2 (x64) | Compatible |
| Google Chrome | 157.0.8103.79 | Compatible (WebGPU incluido por defecto) |
| Microsoft Edge | 157.0.4341.60 | Compatible (WebGPU incluido por defecto) |

## Dependencias del proyecto (instaladas con `npm install`)

Ambas son dependencias de desarrollo (`devDependencies`).

| Paquete | Versión instalada | Para qué sirve |
|---|---|---|
| vite | 8.3.8 | Servidor de desarrollo y empaquetador |
| typescript | 7.0.2 | Compilador y verificador de tipos |

## Verificaciones realizadas

- `npm install`: correcto (17 paquetes añadidos).
- `npm run typecheck`: sin errores.
- `npm run build`: correcto.
- `npm run dev`: Vite inicia en <http://localhost:5173/>.

## Observaciones

- **Aviso de `npm audit`:** reporta 4 vulnerabilidades de severidad alta, todas en una cadena de dependencias de Vite (`picomatch`, `fdir`, `tinyglobby`). Es una vulnerabilidad de ReDoS al procesar patrones glob. Solo afecta herramientas de desarrollo, no la aplicación que se publica. La corrección automática (`npm audit fix --force`) instalaría Vite 6.2.7, una versión anterior. No se aplicó. Conviene revisarlo más adelante, cuando salga una versión corregida.
- **Repositorio Git:** `C:\proyecto_final` no es un repositorio. Existe una subcarpeta `C:\proyecto_final\proyecto_final\` con un `.git` y un `.gitattributes` que no forman parte del proyecto; conviene revisarla y decidir dónde debe estar el repositorio.
- **WebGPU:** comprobado en la etapa 2. Ver las secciones siguientes.

## Requisitos para utilizar WebGPU (etapa 2)

WebGPU es una API del navegador: no requiere instalar ninguna biblioteca. Para que funcione hacen falta cuatro cosas:

1. **Un navegador que la implemente y la tenga activada.** Es la causa más común de fallo.
2. **Un contexto seguro.** La página debe servirse por HTTPS o desde `localhost`. En otro caso `navigator.gpu` no existe. Vite en `http://localhost:5173/` cumple este requisito.
3. **Una GPU con controlador compatible.** El navegador la traduce a la API gráfica nativa del sistema (en Windows, normalmente Direct3D 12). Si el controlador es antiguo o está en la lista de bloqueo del navegador, `requestAdapter()` devuelve `null`.
4. **Aceleración por hardware activada en el navegador.**

### Navegadores

La disponibilidad **depende de la versión del navegador, del sistema operativo y del hardware**. Esta tabla es orientativa; debe confirmarse con el diagnóstico de la aplicación y con la documentación oficial de cada navegador.

| Navegador | Situación general |
|---|---|
| Google Chrome / Microsoft Edge (Chromium) | Soportan WebGPU en las versiones recientes de escritorio. Es el entorno de desarrollo de este proyecto. |
| Firefox | El soporte varía según versión y plataforma. No se probó en este proyecto. |
| Safari | El soporte varía según versión y sistema. No se probó en este proyecto. |

### Recomendaciones para ejecutar el proyecto

- Usar Chrome o Edge actualizados y abrir `http://localhost:5173/` (o el puerto que indique Vite).
- Mantener actualizado el controlador de la tarjeta gráfica.
- Confirmar que la aceleración por hardware esté activada en la configuración del navegador.
- Si el diagnóstico falla, revisar `chrome://gpu` (o `edge://gpu`) para ver el estado de WebGPU.
- Ejecutar siempre los benchmarks futuros en el mismo equipo y navegador, para que los resultados sean comparables.

## Resultados de las pruebas de la etapa 2

Las pruebas se hicieron el 17/11/2026 con **Chrome 157 en modo headless** (sin ventana), controlado desde un script mediante el protocolo de depuración de Chrome. El equipo usa Windows 11; según el sistema operativo, su tarjeta gráfica es una Intel Iris Xe.

| Prueba | Resultado |
|---|---|
| `navigator.gpu` | Disponible. |
| `requestAdapter()` | Devolvió un adaptador. |
| `requestDevice()` | Creó el dispositivo. |
| Segunda ejecución del diagnóstico (botón) | Reutilizó el dispositivo; no se inicializó de nuevo. |
| Consola del navegador | Solo mensajes informativos de Vite; sin errores ni advertencias. |
| `npm run typecheck` y `npm run build` | Sin errores. |

Información que reportó el navegador:

| Dato | Valor |
|---|---|
| `vendor` | `intel` |
| `architecture` | `gen-12lp` |
| `device` y `description` | Cadenas vacías (el navegador no las proporciona). |
| Características del adaptador | 21 |
| Características del dispositivo | 1 (`core-features-and-limits`) |
| Límites | 36 valores numéricos |

### Pruebas de manejo de errores

| Caso | Cómo se produjo | Resultado en la interfaz |
|---|---|---|
| Adaptador no disponible | Chrome con `--disable-gpu` (**real**) | `requestAdapter()` devolvió `null`. Paso 2 en rojo y paso 3 «No evaluado». |
| Sin `navigator.gpu` | **Simulado:** el script de prueba ocultó la propiedad | Paso 1 en rojo; pasos 2 y 3 «No evaluado». |
| `requestAdapter()` lanza error | **Simulado:** el script de prueba lo hizo fallar | Paso 2 en rojo con el mensaje del error. |
| `requestDevice()` lanza error | **Simulado:** el script de prueba lo hizo fallar | Paso 3 en rojo con el mensaje del error. |

Solo el caso del adaptador no disponible ocurrió realmente en el navegador; los otros tres se simularon para ejercitar nuestro código, porque este equipo sí tiene WebGPU. No se probó el caso de «contexto no seguro».

### Limitaciones encontradas

- **Los límites del dispositivo son menores que los del adaptador.** Si `requestDevice()` no pide límites, se obtienen los valores por defecto. Por ejemplo, `maxBufferSize` fue 268.435.456 en el dispositivo y 2.147.483.648 en el adaptador. Si una etapa futura necesita más, deberá pedirlo al crear el dispositivo.
- **El navegador oculta datos del adaptador.** `device` y `description` llegaron vacíos. La aplicación muestra «No proporcionado por el navegador» y no inventa nada.
- **Las pruebas no se hicieron en una ventana visible**, sino en Chrome headless. Usa el mismo motor, pero conviene confirmar visualmente en tu navegador.
- **Solo se probó un equipo, un navegador y una GPU.** Los resultados no son generalizables.
- **Herramientas de captura:** con `--dump-dom` y `--screenshot` de Chrome el diagnóstico a veces aparecía sin terminar, porque esas opciones no esperan a la GPU. Por eso se usó el protocolo de depuración, que sí espera. No es un fallo de la aplicación.
- **Puerto 5173 ocupado** durante las pruebas: Vite usó el 5174 automáticamente.


## Resultados de las pruebas de la etapa 3 (Suma vectorial paralela)

Pruebas ejecutadas el 23/11/2026 con Chrome 157 sobre la GPU integrada Intel Iris Xe Graphics.

### 1. Caso base (5 elementos)
- **Vector A:** `[1, 2, 3, 4, 5]`
- **Vector B:** `[10, 20, 30, 40, 50]`
- **Esperado (CPU TypeScript):** `[11, 22, 33, 44, 55]`
- **Calculado (WebGPU WGSL):** `[11, 22, 33, 44, 55]`
- **Diferencia máxima:** `0.00e+0` (exactitud numérica absoluta).
- **Grupos de trabajo:** 1 workgroup $\times$ 64 hilos = 64 invocaciones totales (5 activas, 59 descartadas por boundary check).
- **Validación:** 100% de coincidencia numérica.

### 2. Prueba de escala (1,000 elementos)
- **Vector A:** $A[i] = i + 1 \quad (i = 0, \dots, 999)$
- **Vector B:** $B[i] = (i + 1) \times 10 \quad (i = 0, \dots, 999)$
- **Esperado (CPU TypeScript):** $[11, 22, 33, \dots, 10989, 11000]$
- **Calculado (WebGPU WGSL):** $[11, 22, 33, \dots, 10989, 11000]$
- **Diferencia máxima:** `0.00e+0`.
- **Grupos de trabajo:** 16 workgroups $\times$ 64 hilos = 1,024 invocaciones totales (1,000 activas, 24 descartadas por boundary check).
- **Validación:** 100% de coincidencia numérica.
- **Consola del navegador:** 0 errores de validación de WebGPU, 0 advertencias de compilación de pipeline.

## Resultados de las pruebas de la etapa 4 (Regresión lineal simple en WebGPU)

Pruebas ejecutadas el 01/12/2026 con Chrome 157 sobre la GPU integrada Intel(R) Iris(R) Xe Graphics. Tolerancia de validación CPU (`f64`) vs GPU (`f32`): `1e-4`.

### 1. Conjunto base (10 observaciones, 1 workgroup × 64 hilos, 4 compute passes)
- **Ecuación GPU:** `y = 2.5170x + 1.3067`
- **Media de X ($\bar{x}$):** GPU `5.500000` | CPU `5.500000` | $|$GPU − CPU$| =$ `0.00e+0`
- **Media de Y ($\bar{y}$):** GPU `15.150001` | CPU `15.150000` | $|$GPU − CPU$| =$ `7.39e-7`
- **Pendiente ($m$):** GPU `2.516969` | CPU `2.516970` | $|$GPU − CPU$| =$ `2.43e-7`
- **Intersección ($b$):** GPU `1.306669` | CPU `1.306667` | $|$GPU − CPU$| =$ `2.07e-6`
- **Sumas centradas en GPU:** $S_{xy} = 207.6500$, $S_{xx} = 82.5000$.
- **Validación:** Equivalente (error máximo `2.07e-6` $\le$ `1e-4`).

### 2. Conjunto ampliado (1,000 observaciones, 16 workgroups × 64 hilos, 4 compute passes)
- **Ecuación GPU:** `y = 2.5000x + 1.5011`
- **Media de X ($\bar{x}$):** GPU `50.050003` | CPU `50.050000` | $|$GPU − CPU$| =$ `3.05e-6`
- **Media de Y ($\bar{y}$):** GPU `126.625679` | CPU `126.625674` | $|$GPU − CPU$| =$ `4.97e-6`
- **Pendiente ($m$):** GPU `2.499991` | CPU `2.499991` | $|$GPU − CPU$| =$ `3.61e-8`
- **Intersección ($b$):** GPU `1.501113` | CPU `1.501114` | $|$GPU − CPU$| =$ `8.17e-7`
- **Validación:** Equivalente (error máximo `4.97e-6` $\le$ `1e-4`). Tiempo local tras compilación: `12.00 ms`.

### 3. Estabilidad y manejo de errores
- **Re-ejecución repetida:** correcta, sin errores de validación WebGPU ni advertencias en consola.
- **Sin GPU (`--disable-gpu`):** la sección mostró el aviso de que `requestAdapter()` devolvió `null`, sin generar resultados simulados.

---

## Entorno real y resultados experimentales de la etapa 5

Pruebas ejecutadas el **07/12/2026** sobre el equipo de desarrollo real, sin datos simulados ni valores inventados.

### Configuración de hardware y software medida (07/12/2026)

| Componente | Valor real detectado |
|---|---|
| Sistema operativo | Windows 11 Home (64 bits, 10.0.26200) |
| Procesador (CPU) | 13th Gen Intel(R) Core(TM) i5-1334U (10 núcleos físicos, 12 procesadores lógicos) |
| Memoria RAM del sistema | 16 GB (`16,806,244,352` bytes) |
| GPU (WMI) | Intel(R) Iris(R) Xe Graphics · Driver `32.0.101.7076` · AdapterRAM reportado `2,147,479,552` bytes (≈ 2 GiB) |
| Adaptador WebGPU (`adapter.info`) | `vendor: "intel"`, `architecture: "gen-12lp"` (`device` y `description` vacíos por privacidad del navegador) |
| Navegador de pruebas | Google Chrome / HeadlessChrome `158.0.0.0` (Windows x64, backend Dawn/D3D12) |
| Runtime / Build | Node.js `v24.13.0`, Vite `8.3.8`, TypeScript `7.0.2` |
| Features activas en `GPUDevice` | `core-features-and-limits`, `timestamp-query` (2 activas de 21 reportadas por el adaptador) |
| Límites activos en `GPUDevice` | `maxBufferSize = 536,870,912` B (512 MiB; adaptador: 2 GiB), `maxStorageBufferBindingSize = 536,870,912` B (512 MiB), `maxComputeWorkgroupsPerDimension = 65,535`, `maxComputeInvocationsPerWorkgroup = 256`, `maxStorageBuffersPerShaderStage = 8` |

### Decisiones metodológicas para medir el rendimiento

1. **Separación estricta de fases (A–E):**
   - **Fase A (Inicialización):** preparación del dispositivo WebGPU, compilación asíncrona de shaders/pipelines (`createComputePipelineAsync`, únicamente cuando no están en caché o en la corrida *warm-up*) y creación de buffers/`BindGroup`. Se emplea `createComputePipelineAsync()` porque `createComputePipeline()` síncrono en Dawn/D3D12 puede diferir parte de la compilación al primer envío en cola y contaminar la Fase B.
   - **Fase B (Transferencia CPU→GPU):** `device.queue.writeBuffer()` de parámetros, matriz `X`, vector `Y`, pesos iniciales y estado, finalizado con `await device.queue.onSubmittedWorkDone()` para evitar que la carga de memoria se solape con la Fase C.
   - **Fase C (Ejecución en GPU):** codificación y envío en bloques anti-TDR de las $E$ épocas (3 compute passes/época) y la evaluación final (5 compute passes), sincronizado mediante `await device.queue.onSubmittedWorkDone()`.
   - **Fase C' (Timestamps de GPU):** medición paralela en hardware mediante `GPUQuerySet` (`type: "timestamp"`), ya que el adaptador Intel Iris Xe en Chrome 158 expone `timestamp-query`. Permite cuantificar la diferencia entre tiempo efectivo de kernels en GPU y tiempo de pared host-sincronizado (que incluye ~8–10 ms de sobrecarga fija de cola, IPC del proceso GPU y controlador).
   - **Fase D (Recuperación GPU→CPU):** `copyBufferToBuffer()` a staging buffers pequeños + `mapAsync(GPUMapMode.READ)` + copia a `Float32Array`/`BigUint64Array` + `unmap()`.
   - **Fase E (Tiempo total):** suma $A + B + C + D$, verificada frente al reloj continuo `wallClockTotalMs` (excluyendo generación del dataset sintético en CPU y renderizado DOM).
2. **Limitaciones documentadas de la instrumentación:**
   - `performance.now()` en navegador presenta resolución reducida (~0.1 ms) por mitigaciones contra ataques de temporización (Spectre) y mide tiempo de pared (CPU + IPC + driver + GPU), no tiempo exclusivo del silicio GPU.
   - Los timestamps de `GPUQuerySet` en WebGPU también son cuantizados por el navegador (típicamente a pasos de ~65–100 µs según plataforma) por seguridad; ejecuciones ultracortas pueden redondearse.
   - El sistema utiliza memoria unificada (GPU integrada Intel Iris Xe sobre RAM compartida); las transferencias de gran escala (190–381 MiB) reflejan paginación/mapeo inicial del controlador en el *warm-up* (`1,459 ms` en *warm-up* frente a `459 ms` de media en repeticiones para $N = 1{,}000{,}000, D = 100$).
3. **Protocolo de repetición y atípicos:**
   - Cada serie ejecuta 1 corrida inicial de calentamiento (*warm-up*) con compilación en frío medida aparte y excluida de media/mediana/DE, seguida de $k$ repeticiones medidas con los pipelines ya compilados.
   - Los valores atípicos se detectan mediante el criterio de Tukey ($[Q_1 - 1.5\cdot\text{IQR}, Q_3 + 1.5\cdot\text{IQR}]$ para $k \ge 4$) y **se conservan** tanto en los estadísticos como en el CSV exportado.

### 1. Verificación de no regresión (Etapa 4) y validación matemática controlada (Etapa 5)

- **Etapa 4 (OLS simple intacta):** caso base (`y = 2.5170x + 1.3067`) y ampliado 1,000 datos (`y = 2.5000x + 1.5011`), ambos validados sin errores.
- **Batería matemática controlada (3/3 superadas, $\eta = 0.1$, 150 épocas):**

| Caso | Dataset | Coeficientes reales → estimados | Error máx. $\|\hat{\beta}-\beta\|$ | MSE | $R^2$ | Estado |
|---|---|---|---:|---:|---:|---|
| 1. Simple sin ruido | $N=1{,}000, D=1, \sigma=0$ | $\beta_0: 1.50 \to 1.50000$, $\beta_1: 2.50 \to 2.50000$ | `4.768e-7` | `2.895e-13` | `1.000000` | Validado |
| 2. Simple con ruido | $N=2{,}000, D=1, \sigma=0.25$ | $\beta_0: 1.50 \to 1.49093$, $\beta_1: 2.50 \to 2.49897$ | `0.009068` | `0.066301` | `0.989391` | Validado |
| 3. Multivariable sin ruido | $N=1{,}000, D=2, \sigma=0$ | $\beta_0: -1.20 \to -1.20000$, $\beta_1: 3.00 \to 3.00000$, $\beta_2: -2.00 \to -2.00000$ | `4.768e-7` | `4.281e-13` | `1.000000` | Validado |

- **Prueba de inestabilidad controlada ($\eta = 1.5$, $N = 1{,}000, D = 2, 40$ épocas):** detectó divergencia (`MSE = 5.592e+27`, estado `Inestable / Divergente (explosión numérica)`) sin bloquear ni producir errores de validación WebGPU.

### 2. Escalamiento progresivo y repeticiones medidas (seed = 42, $\eta = 0.1$)

Todos los experimentos mostraron **consistencia exacta (`0.000000` de dispersión en coeficientes, MSE y $R^2$)** entre repeticiones y **0 errores** en consola WebGPU.

| $N$ | $D$ | Épocas | $\sigma$ | Rep. | MSE | $R^2$ | Error máx. coef | Transf. media (ms) | GPU host media (ms) | GPU TS media ± DE (ms) | Lect. media (ms) | Total media / mediana ± DE (ms) | Atípicos IQR (total) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1,000 | 2 | 100 | 0.0 | 5 | `5.612e-13` | `1.000000` | `4.768e-7` | 6.70 | 13.08 | 5.34 ± 2.21 | 8.26 | 28.18 / 30.70 ± 4.10 | Ninguno |
| 10,000 | 2 | 100 | 0.0 | 5 | `5.338e-13` | `1.000000` | `4.768e-7` | 6.56 | 16.28 | 7.66 ± 0.09 | 8.28 | 31.24 / 31.10 ± 1.05 | Rep. 1, 4 |
| 100,000 | 2 | 100 | 0.0 | 5 | `5.445e-13` | `1.000000` | `4.768e-7` | 7.22 | 22.84 | 15.78 ± 8.77 | 8.84 | 39.00 / 33.10 ± 11.13 | Rep. 1 |
| 1,000,000 | 2 | 100 | 0.0 | 5 | `5.457e-13` | `1.000000` | `4.768e-7` | 22.16 | 93.74 | 85.29 ± 7.53 | 5.62 | 121.82 / 121.50 ± 11.39 | Ninguno |
| 10,000 | 10 | 100 | 0.1 | 5 | `0.009778` | `0.999718` | `0.001233` | 4.90 | 16.80 | 5.32 ± 0.03 | 7.86 | 29.84 / 30.30 ± 2.41 | Ninguno |
| 10,000 | 50 | 100 | 0.1 | 5 | `0.009744` | `0.999798` | `0.001993` | 7.86 | 32.58 | 23.96 ± 0.56 | 4.60 | 45.40 / 45.90 ± 2.92 | Rep. 1, 3 |
| 10,000 | 100 | 100 | 0.1 | 5 | `0.009709` | `0.999879` | `0.002108` | 12.58 | 63.24 | 54.57 ± 3.29 | 8.38 | 84.60 / 84.10 ± 3.69 | Ninguno |
| 100,000 | 50 | 100 | 0.1 | 5 | `0.009939` | `0.999794` | `0.000704` | 33.98 | 307.62 | 298.36 ± 34.11 | 5.94 | 347.90 / 367.30 ± 32.69 | Ninguno |
| 100,000 | 100 | 100 | 0.1 | 5 | `0.009934` | `0.999879` | `0.000752` | 61.02 | 458.56 | 447.02 ± 136.76 | 4.42 | 524.28 / 532.00 ± 155.03 | Ninguno |
| 1,000,000 | 10 | 100 | 0.1 | 3 | `0.009997` | `0.999708` | `0.000196` | 56.27 | 446.00 | 435.75 ± 41.27 | 2.20 | 504.77 / 525.40 ± 39.34 | Req. ≥ 4 |
| 1,000,000 | 50 | 50 | 0.1 | 3 | `0.009997` | `0.999792` | `0.000211` | 331.30 | 968.17 | 896.25 ± 191.51 | 1.83 | 1301.80 / 1145.60 ± 431.45 | Req. ≥ 4 |
| 1,000,000 | 100 | 50 | 0.1 | 3 | `0.009996` | `0.999878` | `0.000232` | 459.23 | 1903.50 | 1717.50 ± 24.45 | 1.37 | 2364.47 / 2380.70 ± 124.65 | Req. ≥ 4 |

- **Compilación en frío (primera corrida de sesión):** `83.60 ms` aislada dentro de la Fase A (`init_time_ms = 86.50 ms`), sin contaminar la Fase B (`transfer_time_ms = 9.50 ms`). En *warm-ups* posteriores con caché de driver caliente, `cold_pipeline_compile_ms` osciló entre `0.90 ms` y `26.10 ms`; en las repeticiones medidas, `init_time_ms` (creación de buffers y `BindGroup`) se mantuvo entre `0.10 ms` y `0.50 ms`.
- **Archivo CSV real exportado desde la aplicación:** `results/webgpu_linear_regression_results_2026-12-07T22-18-56.csv` (71 líneas: 1 encabezado de 36 columnas + 70 registros reales de ejecución).

### 3. Pruebas de control de errores y verificaciones unitarias (Etapa 5)

| Prueba | Resultado real |
|---|---|
| Chrome sin GPU (`--disable-gpu`) | Aviso claro de `requestAdapter() devolvió null`; botones de entrenamiento, repetición y validación matemática deshabilitados; 0 excepciones no capturadas. |
| Reproducibilidad exacta por semilla | Dos generaciones consecutivas con `seed = 42` ($N=1{,}000, D=10, \sigma=0.1$) produjeron arreglos `X` e `Y` bit a bit idénticos. |
| Exceso de límite 128 MiB por defecto ($N=1{,}000{,}000, D=100$) | Bloqueado preventivamente informando exceso de `maxStorageBufferBindingSize` (128 MiB) y `maxBufferSize` (256 MiB). |
| Exceso de límite ampliado 512 MiB ($N=1{,}000{,}000, D=200$) | Bloqueado preventivamente informando exceso de `maxStorageBufferBindingSize` (512 MiB) y `maxBufferSize` (512 MiB). |
| Estadísticos y atípicos IQR (`[10, 11, 10.5, 10.2, 45]`) | Media `17.34` (conservando el atípico), mediana `10.5`, DE `15.467`, atípico detectado en repetición `5`. |
| Consola del navegador durante 70 ejecuciones GPU | 0 errores de validación WebGPU, 0 errores OOM, 0 advertencias WGSL, 0 excepciones JS. |
