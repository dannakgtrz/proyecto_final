# Guion de la presentación (máximo 10 minutos)

Objetivo: explicar la teoría y **demostrar el prototipo funcionando**. Prepare antes: `npm run dev` abierto en Chrome, el PDF del artículo y las figuras de `paper/figures/`.

| Min. | Bloque | Contenido | Material |
|---:|---|---|---|
| 0:00–0:45 | Problema y objetivo | ¿Se puede entrenar ML en la GPU del usuario desde el navegador sin bibliotecas? Objetivo: regresión lineal vectorizada en WGSL y comparación justa con TensorFlow. | Diapositiva título + objetivo |
| 0:45–2:00 | Teoría | Modelo $\hat y = A\theta$, MSE, gradiente $\frac{2}{N}A^\top(A\theta-y)$, regla de actualización y equivalencia con $\theta := \theta - \frac{\alpha}{m}X^\top(X\theta-y)$ ($\alpha = 2\eta$); condición de convergencia $\eta < 2/\lambda_{max}$. | Ecuaciones (Sect. 3.1 del artículo) |
| 2:00–3:30 | Arquitectura WebGPU | Adaptador → dispositivo → buffers (1 uniform + 7 storage) → 3 pases por época sin ida y vuelta a CPU → readback mínimo. Fases A–D medidas. | Fig. 1 del artículo (flujo CPU↔GPU) |
| 3:30–4:45 | Shaders WGSL | Mostrar `linearRegressionGD.wgsl`: layout column-major, *grid-stride*, despacho 2D `rowBlocks × (D+2)`, reducción en árbol con `var<workgroup>` + `workgroupBarrier()`, `override WORKGROUP_SIZE`. | Editor de código |
| 4:45–6:45 | **Demo en vivo** | 1) Diagnóstico WebGPU (adaptador, límites, `timestamp-query`). 2) Evaluación experimental: validación matemática (coeficientes recuperados) y una corrida N = 100,000, D = 10 con desglose de fases. 3) Comparación con TF.js en una configuración pequeña (p. ej. 10k×10). 4) Exportar CSV. Alternativa sin red: `npm run test:webgpu` en terminal (23 casos OK). | Navegador + terminal |
| 6:45–8:45 | Resultados | Equivalencia numérica (ΔMSE ≤ 1e-8); speedup vs TF.js (3.36× / 4.64×); TF Python CPU: empate en entrenamiento, pierde WebGPU en total por transferencia; *break-even* N ≈ 58k; costo de *warm-up*; datasets reales convergen al óptimo OLS. | Fig. 2, Tablas 4–5, Fig. 4 |
| 8:45–9:45 | Conclusiones | Control explícito de buffers/workgroups supera a TF.js; en GPU integrada la transferencia limita; trabajo futuro (tiling del gradiente, GPU discreta/CUDA, mini-batch). | Diapositiva final |
| 9:45–10:00 | Cierre | Repositorio y reproducibilidad (`npm run test:webgpu`, `npm run paper`). | — |

## Recomendaciones para la demo

- Ejecute una vez cada sección **antes** de grabar para que los shaders queden compilados (la primera corrida incluye compilación en frío; explíquelo si aparece).
- No use configuraciones de 1M × 100 en vivo (tardan varios segundos y pueden saturar la GPU integrada).
- Si WebGPU no está disponible en el equipo de grabación, muestre el diagnóstico (que explica el motivo) y use el arnés con `--software` solo para demostrar corrección, aclarando que los tiempos no son representativos.
