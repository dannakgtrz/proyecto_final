# Evidencia de verificación en contenedor (SwiftShader) — solo correctitud

Archivos generados el 09/12/2026 durante la auditoría, en un contenedor Linux **sin GPU física**:

- WebGPU se ejecutó con el adaptador de *software* **SwiftShader** (`isFallbackAdapter = true`) en
  Chrome for Testing 158 headless. Sirve para verificar que los shaders WGSL compilan y producen
  resultados numéricamente correctos, **no** para medir rendimiento.
- `real_datasets_tf_python_container_cpu.csv`: TensorFlow 2.22 CPU en el contenedor (Python 3.13).

**Los tiempos de estos archivos NO deben usarse en el artículo ni compararse con las campañas
de las Etapas 5–7** (hardware y software distintos). Las columnas de calidad numérica
(MSE, R², diferencias frente a float64/OLS) sí son válidas como evidencia de corrección.

Reproducir:

```bash
npm run test:webgpu:software
node scripts/webgpu-harness.mjs real --software --reps 1 --warmups 0 --tfjs webgpu,webgl,cpu
python -m python.run_real_datasets --repetitions 5
```
