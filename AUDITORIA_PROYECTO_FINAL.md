# Auditoría integral del Proyecto Final

**Proyecto:** Implementación Vectorizada de Regresión Lineal en WebGPU y Evaluación de Rendimiento frente a TensorFlow
**Repositorio:** `dannakgtrz/proyecto_final` (rama de trabajo `claude/blissful-carson-i050uo`)
**Fecha de la auditoría:** 09/12/2026
**Entorno de auditoría:** contenedor Linux en la nube (sin GPU física), Node 22.23, npm 10.9, Python 3.13.18, TensorFlow 2.22.0 (CPU), Chromium headless con WebGPU vía SwiftShader (adaptador de *software*), Typst 0.15.

> **Nota sobre el documento de referencia.** El PDF `Proyecto_Final.pdf` **no está disponible** en el entorno (no se adjuntó al repositorio ni a la sesión). La auditoría usa como especificación oficial la lista completa de requisitos transcrita en la solicitud (secciones A.1, A.2, B.1–B.3, artículo LNCS, entregables y ponderación). Si el PDF contiene requisitos adicionales, deben añadirse a la matriz.

> **Estado del documento.** Las secciones A–D se redactaron tras la inspección y **antes** de las correcciones mayores (la matriz B refleja el estado inicial; la columna "Corrección necesaria" indica lo que se hizo). Las secciones E, F y G se completaron al final con los resultados reales de la verificación posterior.

---

## A. Diagnóstico general

El repositorio contiene una implementación **real, funcional y bien instrumentada** del núcleo técnico (criterio de mayor peso, 50 %):

- `src/shaders/linearRegressionGD.wgsl`: regresión lineal **multivariable** por **descenso de gradiente por lotes** en WGSL, con 7 *entry points*, reducciones en árbol en memoria `workgroup`, *grid-stride loops*, layout *column-major* para accesos coalescentes, historial de MSE y métricas finales (MSE, R² con SST centrado) calculados íntegramente en la GPU.
- `src/utils/linearRegressionExperiment.ts`: pipeline anfitrión sin bibliotecas de ML (WebGPU puro): adaptador/dispositivo con `timestamp-query` y límites ampliados, compilación asíncrona de pipelines (aislada como *warm-up*), Uniform + Storage Buffers, transferencia CPU→GPU sincronizada con `onSubmittedWorkDone()`, lotes de épocas por *submit* (evita TDR), *readback* con *staging buffers*, *error scopes* y liberación de VRAM en `finally`.
- Comparación con TensorFlow.js 4.22 (`cpu`, `webgl`, `webgpu`) y TensorFlow 2.21 Python (CPU oneDNN), con el **mismo** problema: mismo generador sintético (verificado bit a bit entre TS y Python), misma inicialización (ceros), misma tasa de aprendizaje, mismo gradiente y mismo número de épocas.
- Resultados experimentales reales (346 ejecuciones en 3 CSV), análisis estadístico (Etapa 8) con *speedup*, escalabilidad, *break-even*, *warm-up*, IQR, Mann-Whitney/Wilcoxon/Holm, 12 tablas y 12+8 gráficas.

Sin embargo, el proyecto **no está listo para entrega** por tres huecos importantes:

1. **El artículo científico (Typst + PDF) no existe** (0 archivos `.typ`/`.pdf`; el `ROADMAP` lo marca como "Pendiente"). Afecta el 20 % de "Calidad del Artículo" y un entregable obligatorio.
2. **No hay datasets reales de referencia**; solo datos sintéticos. El requisito B.2 exige ambos.
3. **No se evalúa el tamaño de bloque (workgroup)**: el tamaño está fijo (256 en GD, 64 en OLS). El requisito A.1 pide evaluarlo junto con el uso de memoria compartida.

Además hay problemas de **reproducibilidad**: el script que controló Chrome headless para obtener los CSV de las Etapas 5–6 **no está en el repositorio**, `package-lock.json` estaba desincronizado (`npm ci` fallaba), una prueba de integridad SHA-256 fallaba fuera de Windows, y el `README.md` describe todavía la Etapa 4.

**Nivel de cumplimiento estimado antes de correcciones** (ponderado con la rúbrica):

| Criterio | Peso | Estimación inicial | Comentario |
|---|---:|---:|---|
| Implementación WebGPU (WGSL) | 50 % | ~85 % | Implementación sólida; falta la evaluación de tamaño de workgroup y pruebas automatizadas del shader. |
| Rigor del benchmark | 20 % | ~70 % | Protocolo serio, pero sin datasets reales, repeticiones bajas (n = 3–5), sin CUDA y sin script de ejecución del navegador. |
| Calidad del artículo (LNCS) | 20 % | 0 % | No existe. |
| Reproducibilidad y código | 10 % | ~60 % | Docs extensas pero README obsoleto, lockfile roto, prueba fallando, script de navegador ausente. |
| **Total ponderado** | | **≈ 61 %** | |

---

## B. Matriz de cumplimiento

Estados: **CUMPLE** (implementado y comprobado) · **PARCIAL** (implementado pero incompleto o sin validación suficiente) · **NO CUMPLE** (ausente o incorrecto) · **NO VERIFICADO** (no comprobable en este entorno).

### B.1 Implementación algorítmica y Compute Shaders (A.1)

| Requisito | Estado | Evidencia encontrada | Problema detectado | Corrección necesaria |
|---|---|---|---|---|
| Existen Compute Shaders en WGSL | CUMPLE | `src/shaders/linearRegressionGD.wgsl` (7 entry points `@compute`), `linearRegression.wgsl` (OLS simple, 4 pasos), `vectorAdd.wgsl`. Compilan en Chromium/Tint (verificado aquí con SwiftShader). | — | — |
| Operaciones matriciales del GD ejecutadas en paralelo | CUMPLE | `forwardAndResiduals` (Xθ − y por hilo/fila), `reduceGradientsAndLoss` (Xᵀe con despacho 2D `rowBlocks × (D+2)`), `updateWeightsAndRecordLoss` (un workgroup por parámetro). | — | — |
| Correspondencia matemática con regresión lineal | CUMPLE | Modelo ŷ = β₀ + Σβⱼxⱼ; gradientes del MSE; validación contra coeficientes reales (error máx. 4.8·10⁻⁷ sin ruido, CSV Etapa 5). | — | Verificación automatizada añadida (ver G). |
| Regla θ := θ − (α/m)Xᵀ(Xθ − y) | PARCIAL | Se implementa θ := θ − η·(2/N)Xᵀ(Xθ − y) (gradiente de MSE). Equivale a la regla oficial con α = 2η (J = ½MSE). TF Python admite ambas (`loss_mode`). | La equivalencia no está explicada en el README ni en un artículo; puede leerse como discrepancia. | Documentar la equivalencia α = 2η en README y artículo (hecho). |
| Uso de Storage y Uniform Buffers | CUMPLE | `Params` uniform (32 B, alineado a 16); 7 storage buffers (`read` para X, y; `read_write` para pesos, residuales, parciales, historial, métricas). | — | — |
| Transferencia CPU (Host) ↔ GPU (Device) | CUMPLE | `queue.writeBuffer` + `onSubmittedWorkDone()` (fase B); `copyBufferToBuffer` a *staging* `MAP_READ` + `mapAsync` (fase D); se leen solo pesos, historial, métricas y 32 residuales. | — | — |
| Organización con Workgroups | CUMPLE | `@workgroup_size(256)` en GD, 64 en OLS; *grid-stride* con `rowBlocks ≤ 256`; despacho 2D en el gradiente. | — | — |
| Evaluación del tamaño de bloque | NO CUMPLE | Tamaño fijo `GD_WORKGROUP_SIZE = 256` (constante WGSL y TS). Ninguna tabla/experimento compara tamaños. | Requisito explícito sin evidencia. | Hacer el tamaño configurable con constante `override` de WGSL y añadir un barrido (32/64/128/256) automatizado (hecho; las mediciones de rendimiento deben repetirse en la GPU real). |
| Uso de memoria compartida (`workgroup`) en reducciones | CUMPLE (impl.) / PARCIAL (evaluación) | `var<workgroup> sharedA/B/C` con reducción en árbol log₂(256) = 8 pasos y `workgroupBarrier()`. | No hay análisis cuantitativo de su efecto ni de la ocupación de memoria. | Barrido de workgroup + discusión en el artículo de memoria compartida (bytes por workgroup = 3·WG·4). |

### B.2 Pipeline JavaScript/TypeScript (A.2)

| Requisito | Estado | Evidencia encontrada | Problema detectado | Corrección necesaria |
|---|---|---|---|---|
| Inicialización del dispositivo WebGPU | CUMPLE | `src/utils/webgpuDevice.ts`: `navigator.gpu` → `requestAdapter` → `requestDevice` con *fallback* en 3 niveles; caché; `device.lost`. | — | — |
| Gestión de adaptadores y dispositivos | CUMPLE | Límites ampliados (`maxBufferSize`, `maxStorageBufferBindingSize` hasta 512 MiB), `timestamp-query` opcional, diagnóstico en UI (`WebGPUDiagnostics.ts`). | — | — |
| Transferencia de tensores | CUMPLE | Ver B.1; además verificación de memoria previa (`estimateExperimentMemory`). | — | — |
| Control del ciclo de entrenamiento | CUMPLE | Bucle de épocas codificado en *command encoders* por lotes (`computeEpochsPerSubmission`), contador de época en GPU sin *round-trip*. | — | — |
| Ejecución de shaders y recuperación de resultados | CUMPLE | 3 pases/época + 5 pases de evaluación; *readback* con `mapAsync`. | — | — |
| Manejo de errores y compatibilidad | CUMPLE | `pushErrorScope("validation"/"out-of-memory")`, validación de configuración y límites, mensajes de no-soporte. | — | — |
| Sin bibliotecas externas de ML de alto nivel en el cálculo GPU | CUMPLE | `linearRegressionExperiment.ts` solo importa el WGSL y utilidades propias; TF.js se usa únicamente en los módulos de comparación (`tfjs*.ts`, `comparisonRunner.ts`). | — | — |

### B.3 Plataformas de comparación (B.1)

| Requisito | Estado | Evidencia encontrada | Problema detectado | Corrección necesaria |
|---|---|---|---|---|
| WebGPU nativo (WGSL) en navegador | CUMPLE | Etapas 5–6, 12/12 configuraciones. | — | — |
| TensorFlow.js con backend WebGPU o WebGL | CUMPLE | `tfjsLinearRegression.ts` (mismo GD manual con `tf.matMul`, sin optimizador), backends `webgpu` 12/12, `webgl` 11/12, `cpu` 7/12 (omisiones justificadas y documentadas). | — | — |
| TensorFlow/PyTorch en Python (CPU o CUDA) | PARCIAL | `python/models/linear_regression_tf.py`, `@tf.function`, CPU oneDNN 12/12. | Sin CUDA (hardware Intel Iris Xe; TF ≥ 2.11 sin GPU nativa en Windows). Permitido por el enunciado ("cuando esté disponible"), pero debe declararse. | Documentado. El código ya selecciona `/GPU:0` si existe; ejecutar en equipo con NVIDIA si se desea. |
| Mismo problema y condiciones comparables | CUMPLE | Generador sintético Mulberry32 + Box-Muller replicado bit a bit (verificado aquí: primeros valores y sumas de X, y y β idénticos entre Node y Python); mismos η, épocas, inicialización y float32. | Transferencia en TF.js no separable (absorbida en entrenamiento) — documentado. | — |

### B.4 Datasets y escalabilidad (B.2)

| Requisito | Estado | Evidencia encontrada | Problema detectado | Corrección necesaria |
|---|---|---|---|---|
| Datasets sintéticos controlados | CUMPLE | `syntheticDataset.ts` / `dataset_loader.py`, semilla, σ del ruido, coeficientes conocidos. | — | — |
| Datasets reales de referencia | NO CUMPLE | Ningún dataset real en el repositorio ni en los CSV. | Requisito explícito ausente. | Añadir dataset(s) reales públicos y su ejecución en las 3 plataformas (scripts añadidos; la campaña de tiempos debe ejecutarse en el equipo del autor). |
| N = 1,000 | CUMPLE | C01 (D=2). | — | — |
| N = 10,000 | CUMPLE | C02, C05–C07. | — | — |
| N = 100,000 | CUMPLE | C03, C08–C09. | — | — |
| N = 1,000,000 | CUMPLE | C04, C10–C12. | — | — |
| Características de 2 a ≥ 100 | CUMPLE | D ∈ {2, 10, 50, 100}. | Malla no completa (no todas las combinaciones N×D; p. ej. falta 100k×10, 1k×100). | Aceptable; documentar. Opcional: completar la malla. |
| Reproducibilidad (semillas) y consistencia entre implementaciones | CUMPLE | `seed = 42`, réplica bit-exacta TS↔Python verificada; manifiesto `experiment_config.json`. | — | — |

### B.5 Métricas de evaluación (B.3)

| Requisito | Estado | Evidencia encontrada | Problema detectado | Corrección necesaria |
|---|---|---|---|---|
| Tiempo por época/iteración (ms) | CUMPLE | `training_time_ms`/épocas; normalización ms/época en Etapa 8. | — | — |
| Tiempo de inicialización y compilación de shaders (warm-up) | CUMPLE | `init_time_ms`, `cold_pipeline_compile_ms`, corrida *warm-up* separada; tabla 09. | — | — |
| Tiempo de transferencia CPU ↔ GPU | CUMPLE | `transfer_time_ms` (H→D) y `readback_time_ms` (D→H) separados en WebGPU nativo. | En TF.js la subida es diferida (no separable) — documentado. | — |
| MSE | CUMPLE | Calculado en GPU; idéntico entre implementaciones (ΔMSE ≤ 10⁻⁸). | — | — |
| R² | CUMPLE | Calculado en GPU con SST centrado. | — | — |
| Convergencia tras número fijo de épocas | CUMPLE | `lossHistory` por época en GPU; `converged`; gráficas de MSE. | Falta una figura de curvas de convergencia MSE vs. época comparando implementaciones (los CSV solo guardan MSE final). | Exportar historial de pérdida en el arnés automatizado (añadido) y figura en el artículo. |
| Precisión numérica float32 | CUMPLE | f32 en todas las plataformas; comparación con NumPy float64; uso de `fma` y SST centrado. | — | — |
| Punto de equilibrio (break-even) | CUMPLE | `analysis/tables/08_breakeven_analysis.*` (N* ≈ 58,054 para D=2, WebGPU vs TF Python CPU, interpolación log-lineal). | Es una interpolación entre 2 puntos (10k y 100k); debe presentarse como estimación. | Matizar en el artículo. |
| Separación de tiempos de inicialización y ejecución | CUMPLE | Fases A–E separadas; *warm-ups* excluidos de la estadística principal. | — | — |
| Comparaciones justas, reproducibles y técnicamente válidas | PARCIAL | Protocolo cuidadoso, IQR, pruebas no paramétricas. | n = 3–5 repeticiones; sesiones no emparejadas; script de automatización del navegador ausente del repositorio. | Arnés Playwright reproducible añadido; recomendar n ≥ 10 en la campaña final. |

### B.6 Artículo científico Springer LNCS

| Requisito | Estado | Evidencia encontrada | Problema detectado | Corrección necesaria |
|---|---|---|---|---|
| Documento Typst | NO CUMPLE | No existe ningún `.typ`. | Entregable ausente. | Crear proyecto Typst con formato LNCS (estructura añadida, ver G). |
| PDF | NO CUMPLE | No existe ningún `.pdf`. | Entregable ausente. | Compilar desde Typst. |
| Formato Springer LNCS | NO CUMPLE | — | — | Plantilla con márgenes, tipografía y estilo de encabezados LNCS. |
| Extensión 12–15 páginas | NO CUMPLE | — | — | Redacción completa por el autor. |
| Resumen 150–250 palabras | NO CUMPLE | — | — | — |
| 4–6 palabras clave | NO CUMPLE | — | — | — |
| ≥ 15 referencias | NO CUMPLE | — | — | Bibliografía `.bib` con referencias reales (a verificar por el autor). |
| Secciones 1–8 (Title…References) | NO CUMPLE | — | — | Estructura creada. |
| Fundamentación del GD, arquitectura WebGPU, shaders, workgroups/memoria, flujo CPU↔GPU | NO CUMPLE (artículo) | El material técnico existe en `docs/ARCHITECTURE.md`, `METHODOLOGY.md`. | — | Trasladar al artículo. |
| Hardware/software, metodología, origen de datasets | NO CUMPLE (artículo) | `docs/ENVIRONMENT.md`, `EXPERIMENTS.md`. | — | — |
| Tablas/gráficas, speedup, convergencia, limitaciones, conclusiones con evidencia | NO CUMPLE (artículo) | Material en `analysis/` y `docs/FINAL_EXPERIMENTAL_ANALYSIS.md`. | — | — |
| Compilación Typst y correspondencia PDF ↔ fuente | NO CUMPLE | — | — | Script de compilación. |

### B.7 Entregables y reproducibilidad

| Requisito | Estado | Evidencia encontrada | Problema detectado | Corrección necesaria |
|---|---|---|---|---|
| Código fuente en repositorio público de GitHub | NO VERIFICADO | Repositorio `dannakgtrz/proyecto_final`. | No se pudo comprobar la visibilidad pública desde aquí. | El autor debe confirmar que es público. |
| README con objetivo, arquitectura, tecnologías, requisitos, instalación, ejecución y reproducción | PARCIAL | `README.md` existe. | Obsoleto: dice "Etapa 4 completada… Todavía no incluye descenso de gradiente, TensorFlow ni benchmarking"; rutas solo de Windows; sin Python, análisis ni artículo. | Reescribir (hecho). |
| Requisitos y dependencias | PARCIAL | `package.json`, `python/requirements.txt` con versiones exactas. | `package-lock.json` desincronizado (`npm ci` → `EUSAGE: Missing @emnapi/core@2.0.0-beta.2`). | Regenerado con `npm install` (hecho). |
| Scripts de experimentación / benchmarks | PARCIAL | UI interactiva (Etapas 5–6), `python/main.py`, `analysis/scripts/*`. | El script CDP que manejó Chrome headless no está versionado; reproducir la Etapa 5–6 exige clics manuales. | Arnés `npm run bench:webgpu` / `test:webgpu` con Playwright (añadido). |
| Pruebas automatizadas | PARCIAL | 10 pruebas Python Etapa 7 + 9 pruebas Etapa 8. | 1 prueba fallaba fuera de Windows (SHA-256 sensible a CRLF/LF). No había pruebas automatizadas del shader WGSL. | Corregido + pruebas WebGPU automatizadas (añadido). |
| Resultados, tablas y gráficas | CUMPLE | `results/`, `python/results/`, `analysis/tables`, `analysis/charts`. | — | — |
| Instrucciones para compilar Typst | NO CUMPLE | — | — | Añadidas al README. |
| Presentación ≤ 10 min (preparación) | PARCIAL | La UI permite demostrar diagnóstico, OLS, GD, comparación y exportación CSV. | No hay guion ni distribución del tiempo. | `docs/PRESENTACION.md` (añadido). |

---

## C. Errores y riesgos (por prioridad)

### Crítica
1. **Artículo LNCS inexistente (Typst y PDF).** Entregable obligatorio y 20 % de la nota.
2. **Sin datasets reales.** Requisito B.2 explícito incumplido; resta rigor al benchmark.

### Alta
3. **Tamaño de workgroup no evaluado.** Requisito A.1 explícito dentro del 50 % de WGSL.
4. **Script de automatización del navegador ausente** → los CSV de Etapas 5–6 no se pueden regenerar de forma automática ni verificable por terceros.
5. **Repeticiones bajas (n = 3 en 6 de 12 configuraciones).** Limita las pruebas inferenciales (el propio análisis lo reconoce); los IC/p-valores en n = 3 no son informativos.
6. **README obsoleto y contradictorio** con el estado real (dice que no hay GD ni TensorFlow).

### Media
7. **`package-lock.json` desincronizado**: `npm ci` fallaba (reproducibilidad).
8. **Prueba SHA-256 dependiente del sistema operativo**: hashes registrados sobre archivos CRLF (Windows) mientras Git entrega LF en Linux/macOS (`.gitattributes: * text=auto`) → falso negativo de integridad.
9. **Escala del gradiente (2/N) frente a la regla oficial (1/m)** sin explicar: riesgo de que el evaluador lo considere un error.
10. **Break-even estimado por interpolación entre dos puntos** (10k y 100k): debe presentarse como estimación, no como valor medido.
11. **Kernel de gradiente lee el vector de residuales D + 2 veces por época** (un workgroup por parámetro): para D = 100 el tráfico de residuales ≈ tráfico de X. Explica en parte que 1M×100 sea más lento en WebGPU (1784 ms) que en TF Python CPU (1358 ms). Optimización posible (*tiling* de columnas reutilizando residuales en memoria `workgroup`), pero **cambia los resultados científicos** → requiere decisión del autor.

### Baja
12. *Bundle* de 1 MB (TF.js) — aviso de Vite; no afecta a los experimentos.
13. `main.ts` muestra "Etapa 6" como estado.
14. Falta figura de curvas de convergencia (MSE por época) comparando implementaciones.
15. `docs/ENVIRONMENT.md` y README usan rutas exclusivamente de Windows (`C:\proyecto_final`).

---

## D. Plan de corrección

| # | Archivo(s) | Acción | Seguridad |
|---|---|---|---|
| 1 | `analysis/scripts/load_results.py` | Canonicalizar finales de línea antes de calcular SHA-256. | Segura (no cambia datos). |
| 2 | `package-lock.json` | Regenerar con `npm install` para que `npm ci` funcione. | Segura. |
| 3 | `src/shaders/linearRegressionGD.wgsl`, `src/utils/linearRegressionExperiment.ts`, `src/utils/syntheticDataset.ts`, `src/types/experiments.ts` | Tamaño de workgroup como constante `override` (por defecto 256 → comportamiento idéntico al medido); validación de potencia de 2 y límites; caché de pipelines por tamaño. | Segura (valor por defecto sin cambios). |
| 4 | `bench.html`, `src/bench/benchEntry.ts`, `scripts/webgpu-harness.mjs`, `package.json` | Arnés automatizado Playwright: (a) suite de validación matemática WGSL vs. referencia CPU float64; (b) barrido de tamaño de workgroup; (c) dataset real; exporta JSON/CSV a `results/automated/`. | Aditiva. |
| 5 | `python/datasets/real_datasets.py`, `datasets/real/` , `python/run_real_datasets.py` | Datasets reales públicos (California Housing; Diabetes) estandarizados, exportados en formato binario común y ejecutados con TF Python; referencia OLS float64. | Aditiva. |
| 6 | `paper/` | Proyecto Typst LNCS: plantilla, estructura de 8 secciones, tablas/figuras con datos reales del repositorio, bibliografía real; `paper/build.sh`. | Aditiva. Redacción final = autor. |
| 7 | `README.md`, `docs/PRESENTACION.md`, `src/main.ts`, `docs/ROADMAP.md` | Actualizar documentación, guion de presentación. | Segura. |
| — | Kernel de gradiente con *tiling* | **No aplicado**: cambia los tiempos publicados. Se propone al autor. | Requiere decisión. |

---

## E. Resultados de pruebas

Todas las pruebas siguientes se **ejecutaron realmente** en el contenedor de auditoría (09/12/2026). Lo que no pudo ejecutarse se indica como tal.

| # | Prueba | Comando | Resultado | Limitación |
|---|---|---|---|---|
| 1 | Instalación reproducible Node | `npm ci` | **Fallaba** (`EUSAGE`, lockfile desincronizado) → tras regenerar el lockfile: OK, 0 vulnerabilidades. | — |
| 2 | Dependencias Python | `pip install tensorflow-cpu scipy matplotlib scikit-learn typst` | OK (TF 2.22.0, no la 2.21.0 fijada en `requirements.txt`, que no existe para Python 3.13). | Versión de TF distinta a la de las campañas; no afecta a la corrección. |
| 3 | Tipos TypeScript | `npm run typecheck` | OK (antes y después de los cambios). | — |
| 4 | Build de producción | `npm run build` | OK; aviso de *chunk* > 500 kB (TF.js). | — |
| 5 | Disponibilidad de WebGPU | `node scripts/webgpu-harness.mjs env --software` | Adaptador `google/swiftshader`, `isFallbackAdapter = true`, `timestamp-query` disponible. | **Sin GPU física**: no se puede medir rendimiento aquí. |
| 6 | Compilación de shaders WGSL | (dentro de 7 y 8) | Los 7 pipelines GD compilan con `override WORKGROUP_SIZE` = 32/64/128/256 (Tint, Chrome 158). | `linearRegression.wgsl` y `vectorAdd.wgsl` solo se comprobaron indirectamente (la UI carga sin errores); su validación numérica previa está en `docs/ENVIRONMENT.md`. |
| 7 | Suite matemática Etapa 5 | `npm run test:webgpu:software` | 3/3 OK (sin ruido: \|Δβ\|max = 4.77e-7; con ruido: R² = 0.98939). | — |
| 8 | WGSL f32 vs. referencia CPU f64 | `npm run test:webgpu:software` | **20/20 OK** (5 configuraciones hasta 1M×2 y 100k×50 × 4 tamaños de workgroup): \|Δβ\|rel ≤ 1.61e-7, ΔMSE rel ≤ 1.03e-6, historial de pérdida ≤ 1.31e-6. Re-ejecutado al final: 23/23 OK. | — |
| 9 | Coherencia del generador TS ↔ Python | script Node vs. `generate_synthetic_dataset` | Primeros valores de X, y, β y sumas completas **idénticos** (N=1000, D=5, seed 42). | — |
| 10 | Datasets reales — 5 implementaciones | `node scripts/webgpu-harness.mjs real --software ...` + `python -m python.run_real_datasets` | California Housing: MSE = 0.483806 en WGSL, TF.js webgpu/webgl/cpu y TF Python (= óptimo OLS); Diabetes: 2859.72 vs. óptimo 2859.70. Δ vs GD f64 ≤ 5.2e-8 (rel.). | Tiempos obtenidos con SwiftShader/CPU del contenedor: **no válidos** para el artículo. |
| 11 | Barrido de workgroup (funcionalidad) | `node scripts/webgpu-harness.mjs workgroup --software --quick` | Ejecuta y exporta CSV para WG ∈ {32,64,128,256}. | Tiempos no representativos (SwiftShader). Campaña real pendiente. |
| 12 | Curva de convergencia | `node scripts/webgpu-harness.mjs convergence --software` | 200 filas; MSE WGSL ≡ referencia f64 por época. | — |
| 13 | Pruebas Python | `python -m pytest python/tests analysis/tests` | **Antes:** 18/19 (fallaba SHA-256 por CRLF/LF). **Después:** 23/23 (incluye 4 nuevas de datasets reales). | — |
| 14 | UI principal | Playwright sobre `index.html` (SwiftShader) | Las 6 secciones se montan, 0 errores de página. | Interacción manual (botones) no automatizada. |
| 15 | Compilación Typst | `npm run paper` | OK, `paper/main.pdf` de **14 páginas**; resumen de 219 palabras; 6 palabras clave; 25 referencias. | La CLI `typst` no estaba instalada; se usa el paquete Python `typst` (mismo compilador). |
| 16 | Benchmark en GPU real (Iris Xe) | `npm run bench:workgroup`, `npm run bench:real` | **NO EJECUTADO** | Requiere el equipo del autor. |
| 17 | TensorFlow Python con CUDA | — | **NO EJECUTADO** | No hay GPU NVIDIA (ni aquí ni en el equipo del autor). |
| 18 | Visibilidad pública del repositorio | — | **NO VERIFICADO** | — |

Evidencia guardada en `results/automated/container_swiftshader/` (con README que prohíbe usar esos tiempos en el artículo).

---

## F. Estado de entregables

| Entregable | Estado antes | Estado después | Pendiente para el autor |
|---|---|---|---|
| **Repositorio / código** | Funcional pero con README obsoleto, `npm ci` roto, 1 prueba fallando, script de navegador ausente, sin datasets reales ni estudio de workgroup. | Funcional y verificado; arnés reproducible (`test:webgpu`, `bench:*`), workgroup configurable, datasets reales, 23 pruebas Python + 23 casos WebGPU en verde, README completo. | Confirmar que el repositorio es **público**; ejecutar `bench:workgroup` y `bench:real` (n ≥ 10) en la laptop; commit/push (no realizados, por instrucción). |
| **Artículo Typst** | Inexistente. | `paper/main.typ` + plantilla LNCS autocontenida + `refs.bib` (25 refs.) + tablas/figuras generadas desde los CSV. 8 secciones requeridas. | Datos de autoría; revisar y reescribir con voz propia; completar los 3 recuadros *Pending (author)* (trabajos recientes 2022–2026, resultados de workgroup y datos reales); **verificar cada referencia** (DOI/editorial). |
| **PDF** | Inexistente. | `paper/main.pdf` (14 pp.) generado desde la fuente actual. | Recompilar (`npm run paper`) tras cada cambio. |
| **Presentación** | Sin guion. | `docs/PRESENTACION.md`: distribución de 10 min, demo en vivo y plan B. | Preparar diapositivas y grabar. |

**Estimación de cumplimiento tras las correcciones** (misma rúbrica): WGSL ≈ 95 % (falta la campaña de tiempos del barrido de workgroup en GPU real) · Benchmark ≈ 85 % (faltan tiempos con datos reales en GPU real y más repeticiones) · Artículo ≈ 70 % (borrador completo; falta revisión del autor, recuadros pendientes y verificación de referencias) · Reproducibilidad ≈ 95 %. **Total ponderado ≈ 88 %** (antes ≈ 61 %).

---

## G. Cambios realizados

| Archivo | Cambio | Motivo |
|---|---|---|
| `analysis/scripts/load_results.py` | `compute_sha256` canonicaliza finales de línea a CRLF antes del hash. | Las huellas se registraron en Windows; en Linux/macOS Git entrega LF → falso fallo de integridad. Los CSV no se modificaron. |
| `package-lock.json`, `package.json` | Lockfile regenerado; `playwright-core@1.63.0` (dev) para el arnés; scripts `test:webgpu`, `test:webgpu:software`, `test:python`, `bench:workgroup`, `bench:real`, `bench:convergence`, `paper`. | Reproducibilidad (`npm ci`) y automatización. `playwright-core` no descarga navegadores: usa el Chrome instalado. |
| `src/shaders/linearRegressionGD.wgsl` | `const WORKGROUP_SIZE` → `override WORKGROUP_SIZE: u32 = 256u`; arreglos `var<workgroup>` y `@workgroup_size` dimensionados con él. | Requisito A.1 (evaluar tamaño de bloque). Valor por defecto idéntico → resultados previos siguen siendo válidos. |
| `src/utils/linearRegressionExperiment.ts`, `syntheticDataset.ts`, `types/experiments.ts` | `ExperimentConfig.workgroupSize?` (32/64/128/256, validado); `constants` en `createComputePipelineAsync`; caché de pipelines por (dispositivo, WG); `rowBlocks` y límites según el WG efectivo; el WG real se reporta en resultados. | Idem. |
| `src/bench/benchEntry.ts`, `src/bench/cpuReference.ts`, `bench.html`, `scripts/webgpu-harness.mjs` | Arnés automatizado: suite matemática, verificación cruzada vs. f64, barrido de workgroup (orden intercalado), datasets reales (WebGPU + TF.js), curva de convergencia; exporta CSV/JSON. | Reproducibilidad y validación automática del 50 % WGSL; sustituye al script CDP no versionado. |
| `python/datasets/real_datasets.py`, `datasets/real/*` | Diabetes (scikit-learn) y California Housing (CSV público, SHA-256 registrado); estandarización, referencia OLS f64, η máx. estable y κ; formato binario común. | Requisito B.2 (datasets reales). |
| `python/run_real_datasets.py`, `python/tests/test_real_datasets.py` | Benchmark TF Python sobre datos reales; 4 pruebas nuevas. | Idem. |
| `paper/` | Plantilla LNCS (`lncs.typ`), artículo (`main.typ`), `refs.bib`, `tools/build_assets.py`, `build.py`, tablas y figuras generadas, `main.pdf`. | Entregable del artículo. |
| `README.md`, `docs/PRESENTACION.md`, `docs/ROADMAP.md`, `src/main.ts` | Documentación actualizada; guion de presentación; estado de la app. | Reproducibilidad y presentación. |
| `results/automated/container_swiftshader/` | Evidencia de corrección (no de rendimiento). | Trazabilidad de las pruebas de esta auditoría. |

**No se modificó** ningún CSV de resultados de las Etapas 5–7 ni los análisis de la Etapa 8. **No se hicieron commits ni push.**

### Decisiones que requieren al autor

1. **Optimización del kernel de gradiente** (*tiling* de varias columnas por workgroup reutilizando residuales en memoria compartida). Probablemente mejora D = 100, pero invalidaría los tiempos ya publicados y obligaría a repetir las campañas. No aplicada.
2. **Idioma del artículo**: el borrador está en inglés (convención LNCS y nombres de sección del enunciado). Si el curso exige español, debe traducirse.
3. **Autoría del artículo**: el `ROADMAP` indicaba redacción personal del autor; el borrador debe revisarse y reescribirse con voz propia.
4. **Campaña final**: se recomienda n ≥ 10 repeticiones en las configuraciones con n = 3.
