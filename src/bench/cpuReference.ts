// Referencia independiente en CPU (float64) del descenso de gradiente por lotes.
// Implementa exactamente la misma regla que el shader WGSL (gradiente del MSE,
// inicialización en cero), pero en doble precisión y de forma secuencial, para
// verificar automáticamente la corrección numérica de la implementación WebGPU.

export interface CpuReferenceResult {
  coefficients: Float64Array; // [β₀, β₁, ..., β_D]
  lossHistory: Float64Array; // MSE antes de cada actualización (igual que lossHistory en GPU)
  finalMse: number;
  finalR2: number;
}

/**
 * θ ← θ − η · (2/N) · Aᵀ(Aθ − y), con A = [1, X] y X en orden column-major (X[j·N + i]).
 * Equivale a la regla θ ← θ − (α/m)·Xᵀ(Xθ − y) con α = 2η.
 */
export function cpuGradientDescentF64(
  x: Float32Array,
  y: Float32Array,
  n: number,
  d: number,
  epochs: number,
  learningRate: number,
): CpuReferenceResult {
  const w = new Float64Array(d + 1);
  const err = new Float64Array(n);
  const grad = new Float64Array(d + 1);
  const lossHistory = new Float64Array(epochs);

  const forward = (): number => {
    let sse = 0;
    for (let i = 0; i < n; i++) err[i] = w[0] - y[i];
    for (let j = 0; j < d; j++) {
      const off = j * n;
      const wj = w[j + 1];
      for (let i = 0; i < n; i++) err[i] += x[off + i] * wj;
    }
    for (let i = 0; i < n; i++) sse += err[i] * err[i];
    return sse;
  };

  for (let ep = 0; ep < epochs; ep++) {
    lossHistory[ep] = forward() / n;
    let g0 = 0;
    for (let i = 0; i < n; i++) g0 += err[i];
    grad[0] = g0;
    for (let j = 0; j < d; j++) {
      const off = j * n;
      let g = 0;
      for (let i = 0; i < n; i++) g += err[i] * x[off + i];
      grad[j + 1] = g;
    }
    const scale = (2 / n) * learningRate;
    for (let k = 0; k <= d; k++) w[k] -= scale * grad[k];
  }

  const sse = forward();
  let meanY = 0;
  for (let i = 0; i < n; i++) meanY += y[i];
  meanY /= n;
  let sst = 0;
  for (let i = 0; i < n; i++) sst += (y[i] - meanY) ** 2;

  return {
    coefficients: w,
    lossHistory,
    finalMse: sse / n,
    finalR2: sst > 0 ? 1 - sse / sst : 0,
  };
}
