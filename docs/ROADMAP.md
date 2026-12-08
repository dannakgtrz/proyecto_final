# Hoja de ruta

Plan de etapas del proyecto. Las etapas 1 a 6 están realizadas y verificadas; las demás son planes y no están implementadas.

| # | Etapa | Estado |
|---|---|---|
| 1 | Preparación del entorno y estructura base | Completada |
| 2 | Introducción a WebGPU y detección del dispositivo GPU | Completada |
| 3 | Primer shader de cómputo con WebGPU y WGSL (suma vectorial) | Completada |
| 4 | Implementación matemática de la regresión lineal con WebGPU (OLS simple) | Completada |
| 5 | Validación experimental y evaluación de rendimiento de regresión lineal vectorizada en WebGPU | Completada |
| 6 | Integración de TensorFlow.js y comparación experimental con WebGPU | Completada |
| 7 | Implementación de referencia en Python | Pendiente |
| 8 | Benchmarking comparativo formal extendido (incluyendo referencia Python / hardware adicional) | Pendiente |
| 9 | Visualización comparativa y análisis estadístico final | Pendiente |
| 10 | Artículo científico Springer LNCS con Typst | Pendiente |
| 11 | Preparación de la presentación final | Pendiente |

## Descripción de las etapas

1. **Preparación del entorno y estructura base.** Herramientas verificadas, proyecto Vite + TypeScript, carpetas, página inicial y documentación.
2. **Introducción a WebGPU y detección del dispositivo GPU.** Comprobar que el navegador soporta WebGPU y obtener información del adaptador y dispositivo. *Realizada: diagnóstico en pantalla y pruebas documentadas en `ENVIRONMENT.md`.*
3. **Primer shader de cómputo con WebGPU y WGSL.** Creación de buffers (STORAGE y STAGING), compilación de shader WGSL, pipeline de cómputo, despacho de workgroups y transferencia asíncrona de resultados CPU-GPU-CPU validados numéricamente. *Realizada.*
4. **Implementación matemática de la regresión lineal con WebGPU (OLS simple).** Cálculo completo en WGSL (4 pasos con reducción paralela en memoria compartida) de $\bar{x}$, $\bar{y}$, pendiente ($m$) e intersección ($b$) para $y = mx + b$, con validación numérica frente a referencia CPU. *Realizada y conservada intacta.*
5. **Validación experimental y evaluación de rendimiento de regresión lineal vectorizada en WebGPU.** Implementación vectorizada multivariable en WGSL por descenso de gradiente ($D \in \{1, 2, 10, 50, 100\}$, $N$ hasta $1{,}000{,}000$), generador sintético reproducible por semilla, validación matemática controlada (MSE, $R^2$, residuales, error de coeficientes y estabilidad), medición por fases (A–E) con `onSubmittedWorkDone()` y `timestamp-query`, protocolo de repeticiones (*warm-up*, media, mediana, DE, atípicos IQR), gráficas SVG y exportación real a CSV. *Realizada y verificada en Chrome 158 sobre Intel Iris Xe; ver `ENVIRONMENT.md`.*
6. **Integración de TensorFlow.js y comparación experimental con WebGPU.** Integración oficial de TensorFlow.js `4.22.0` (`cpu`, `webgl`, `webgpu`), detección y verificación real de backends, descenso de gradiente por lotes equivalente reutilizando el mismo dataset sintético, comparador secuencial con protocolo *warm-up* + repeticiones y análisis IQR, verificación de equivalencia matemática y cero fugas de tensores, 5 gráficas SVG reales y exportación CSV independiente. *Realizada y verificada en Chrome 158 sobre Intel Iris Xe; ver `ENVIRONMENT.md`.*
7. **Implementación de referencia en Python.** Crear una versión de referencia para contrastar resultados y tiempos (pendiente de autorización).
8. **Benchmarking comparativo formal (WebGPU vs. TensorFlow).** Diseñar y ejecutar comparaciones reproducibles bajo condiciones controladas.
9. **Visualización comparativa y análisis estadístico final.** Consolidar tablas y gráficas comparativas para la tesis.
10. **Artículo científico Springer LNCS con Typst.** Redactar el artículo con la plantilla LNCS.
11. **Preparación de la presentación final.** Preparar la presentación de defensa del proyecto.

> Cada etapa se iniciará solo después de aprobar la anterior. Este plan puede ajustarse conforme avance el proyecto.

