# Implementación Vectorizada de Regresión Lineal en WebGPU y Evaluación de Rendimiento frente a TensorFlow

Proyecto final académico de maestría. Implementa **regresión lineal multivariable entrenada por descenso de gradiente por lotes íntegramente en shaders de cómputo WGSL** (WebGPU nativo, sin bibliotecas de ML en la ruta GPU) y la compara experimentalmente con **TensorFlow.js** (backends WebGPU, WebGL y CPU) y **TensorFlow en Python** (CPU oneDNN; CUDA si existe).

| Entregable | Ubicación |
|---|---|
| Código fuente (WebGPU/WGSL + TypeScript) | `src/` |
| Implementación Python (TensorFlow) y datasets | `python/`, `datasets/real/` |
| Resultados experimentales (CSV) | `results/`, `python/results/` |
| Análisis estadístico, tablas y gráficas | `analysis/` |
| Artículo Springer LNCS (Typst + PDF) | `paper/main.typ`, `paper/main.pdf` |
| Guion de la presentación (≤ 10 min) | `docs/PRESENTACION.md` |
| Auditoría de cumplimiento | `AUDITORIA_PROYECTO_FINAL.md` |

## Fundamento

Con $A = [\mathbf{1}, X]$ y $\theta = (\beta_0,\dots,\beta_D)$, cada época ejecuta en la GPU

$$\theta \leftarrow \theta - \eta \cdot \tfrac{2}{N} A^\top (A\theta - y),$$

que es la regla $\theta := \theta - \frac{\alpha}{m} X^\top(X\theta - y)$ del costo $J = \frac{1}{2m}\lVert X\theta-y\rVert^2$ con $\alpha = 2\eta$. Todas las implementaciones usan la misma regla, inicialización en cero, `float32` y los mismos datos.

## Arquitectura

```
src/
├── shaders/linearRegressionGD.wgsl     # GD vectorizado: 7 entry points (forward, gradiente 2D, update, métricas)
├── shaders/linearRegression.wgsl       # OLS simple (y = mx + b) con reducciones paralelas
├── utils/linearRegressionExperiment.ts # Pipeline host: dispositivo, buffers, fases A–D, timestamps, readback
├── utils/syntheticDataset.ts           # Generador reproducible (Mulberry32 + Box-Muller), límites de memoria
├── utils/tfjs*.ts, comparisonRunner.ts # Comparación con TensorFlow.js (mismo algoritmo)
├── bench/                              # Arnés automatizado (bench.html) + referencia CPU float64
└── components/                         # Interfaz: diagnóstico, demos, evaluación y comparación
python/                                 # TF Python, réplica bit-exacta del generador, datasets reales, pruebas
analysis/                               # Etapa 8: estadística, speedup, break-even, pruebas inferenciales
scripts/webgpu-harness.mjs              # Ejecuta suites en Chrome (Playwright) y exporta CSV
paper/                                  # Artículo LNCS en Typst (tablas/figuras generadas desde CSV)
```

Detalles: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/METHODOLOGY.md](docs/METHODOLOGY.md).

Puntos clave del shader: matriz $X$ *column-major* (accesos coalescentes), *grid-stride loops*, reducción en árbol en memoria `var<workgroup>` con `workgroupBarrier()`, despacho 2D `rowBlocks × (D+2)` para el gradiente, historial de MSE y métricas finales (MSE, $R^2$ con SST centrado) calculados en GPU, tamaño de workgroup como constante `override` (32/64/128/**256** por defecto).

## Requisitos

- Node.js ≥ 20.19 y npm.
- Google Chrome o Microsoft Edge recientes con WebGPU (el arnés usa el Chrome instalado).
- Python 3.12+ (para TensorFlow Python, análisis y artículo).
- Opcional: GPU NVIDIA + CUDA (Linux/WSL2) para la línea base TensorFlow GPU.

Versiones exactas usadas en las campañas: [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md).

## Instalación

```bash
npm ci
```

```bash
python -m venv python/.venv
```

Active el entorno (`python\.venv\Scripts\activate` en Windows, `source python/.venv/bin/activate` en Linux/macOS) y luego:

```bash
pip install -r python/requirements.txt pytest typst
```

## Ejecución de la aplicación (demostración)

```bash
npm run dev
```

Abra `http://localhost:5173/`. Secciones: diagnóstico WebGPU → suma vectorial → OLS simple → **evaluación experimental del GD en WebGPU** (validación matemática, benchmark con *warm-up* y repeticiones, exportación CSV) → **comparación WebGPU vs. TensorFlow.js**.

## Pruebas

| Comando | Qué valida |
|---|---|
| `npm run typecheck` / `npm run build` | Tipos TypeScript y empaquetado. |
| `npm run test:webgpu` | En la GPU real: suite matemática + verificación cruzada WGSL (f32) vs. referencia CPU float64 para 5 configuraciones × 4 tamaños de workgroup. Falla (exit 1) si algún caso supera la tolerancia. |
| `npm run test:webgpu:software` | Igual, con el adaptador de software SwiftShader (máquinas sin GPU). |
| `npm run test:python` | 23 pruebas: TF Python (Etapa 7), datasets reales, pipeline de análisis (Etapa 8). |

## Reproducción de los experimentos

1. **Datos sintéticos** (N = 1k–1M, D = 2–100, semilla 42): se generan en el navegador y en Python de forma bit-idéntica.
2. **Datasets reales** (Diabetes; California Housing):

   ```bash
   python -m python.datasets.real_datasets
   ```

3. **WebGPU y TensorFlow.js** — campañas de las Etapas 5–6: desde la interfaz (`npm run dev`). Campañas automatizadas nuevas (CSV en `results/automated/`):

   ```bash
   npm run bench:workgroup
   ```

   ```bash
   npm run bench:real
   ```

   ```bash
   npm run bench:convergence
   ```

4. **TensorFlow Python** (12 configuraciones de la Etapa 6 y datasets reales):

   ```bash
   python -m python.main --run-all
   ```

   ```bash
   python -m python.run_real_datasets --repetitions 10
   ```

5. **Análisis estadístico** (tablas y gráficas en `analysis/`): ver [analysis/README.md](analysis/README.md).

> Los resultados en `results/automated/container_swiftshader/` se obtuvieron sin GPU (SwiftShader): sirven solo como evidencia de **corrección numérica**, no de rendimiento.

## Artículo (Typst, formato Springer LNCS)

```bash
npm run paper
```

Regenera tablas y figuras desde los CSV (`paper/tools/build_assets.py`) y compila `paper/main.typ` → `paper/main.pdf`. Con la CLI oficial: `typst compile paper/main.typ paper/main.pdf`. Las secciones marcadas *Pending (author)* requieren las mediciones de `bench:workgroup` y `bench:real` en el equipo de pruebas.

## Resultados principales (Intel Iris Xe, Chrome 158)

- Equivalencia numérica entre las 5 implementaciones: |ΔMSE| ≤ 1e-8; WGSL vs. float64: error relativo ≤ 1.6e-7.
- Entrenamiento: WebGPU nativo 3.36× más rápido que TF.js WebGPU (10/12 configuraciones) y 4.64× que WebGL (11/11), medias geométricas.
- Frente a TensorFlow Python CPU (12 hilos): empate en entrenamiento (6/12); el CPU gana en tiempo total por el costo de transferencia; *break-even* estimado de entrenamiento N ≈ 58,000 (D = 2).

Detalle: [docs/FINAL_EXPERIMENTAL_ANALYSIS.md](docs/FINAL_EXPERIMENTAL_ANALYSIS.md), limitaciones: [docs/EXPERIMENTAL_LIMITATIONS.md](docs/EXPERIMENTAL_LIMITATIONS.md).
