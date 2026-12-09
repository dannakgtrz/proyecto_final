// Generador determinista de datasets sintéticos reproducibles y estimador
// de requisitos de memoria / límites WebGPU para la Etapa 5.

import type {
  DeviceMemoryLimits,
  ExperimentConfig,
  MathValidationCase,
  MemoryRequirementEstimate,
  SyntheticDataset,
} from "../types/experiments";

export const GD_WORKGROUP_SIZE = 256;
export const MAX_ROW_BLOCKS = 256;
export const SAMPLE_PREDICTIONS_READBACK = 32;

// Techo preventivo para evitar agotar la memoria del proceso del navegador.
const SAFE_HOST_ALLOCATION_LIMIT_BYTES = 1_073_741_824; // 1 GiB
const LARGE_DATASET_WARNING_ELEMENTS = 20_000_000;

// Constante √3 para que U(-√3, +√3) tenga media exacta 0 y varianza exacta 1.
const SQRT_3 = Math.sqrt(3);

/**
 * Generador pseudoaleatorio determinista Mulberry32 (32 bits).
 * Permite reproducir exactamente los mismos datasets a partir de una semilla entera.
 */
function createMulberry32(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4_294_967_296;
  };
}

/**
 * Genera una muestra gaussiana estándar N(0, 1) mediante la transformación de Box-Muller.
 */
function nextGaussian(rng: () => number): number {
  let u1 = rng();
  while (u1 <= 1e-12) {
    u1 = rng();
  }
  const u2 = rng();
  return Math.sqrt(-2.0 * Math.log(u1)) * Math.cos(2.0 * Math.PI * u2);
}

/**
 * Calcula el número de bloques de filas (workgroups en eje X) para reducciones
 * paralelas con bucle grid-stride, acotado para evitar exceder límites de despacho.
 */
export function computeRowBlocks(
  sampleCount: number,
  workgroupSize: number = GD_WORKGROUP_SIZE,
): number {
  const needed = Math.ceil(sampleCount / workgroupSize);
  return Math.max(1, Math.min(needed, MAX_ROW_BLOCKS));
}

/** Tamaños de workgroup admitidos por la reducción en árbol (potencias de 2). */
export const SUPPORTED_WORKGROUP_SIZES: readonly number[] = [32, 64, 128, 256];

/** Devuelve el tamaño de workgroup efectivo de una configuración (por defecto 256). */
export function resolveWorkgroupSize(config: Pick<ExperimentConfig, "workgroupSize">): number {
  return config.workgroupSize ?? GD_WORKGROUP_SIZE;
}

/**
 * Formatea una cantidad de bytes en una unidad legible (B, KiB, MiB, GiB).
 */
export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(2)} KiB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(2)} MiB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GiB`;
}

/**
 * Valida parámetros básicos de un experimento antes de asignar memoria.
 */
export function validateExperimentConfig(config: ExperimentConfig): string[] {
  const errors: string[] = [];

  if (!Number.isInteger(config.sampleCount) || config.sampleCount < 10) {
    errors.push("El número de muestras (N) debe ser un entero mayor o igual a 10.");
  }
  if (!Number.isInteger(config.featureCount) || config.featureCount < 1 || config.featureCount > 512) {
    errors.push("El número de características (D) debe ser un entero entre 1 y 512.");
  }
  if (!Number.isInteger(config.epochs) || config.epochs < 1 || config.epochs > 5000) {
    errors.push("El número de épocas debe ser un entero entre 1 y 5,000.");
  }
  if (!Number.isFinite(config.learningRate) || config.learningRate <= 0 || config.learningRate > 10) {
    errors.push("La tasa de aprendizaje debe ser un número finito en el rango (0, 10].");
  }
  if (!Number.isFinite(config.noiseStd) || config.noiseStd < 0 || config.noiseStd > 100) {
    errors.push("La desviación estándar del ruido (σ) debe ser un número finito en [0, 100].");
  }
  if (!Number.isInteger(config.seed)) {
    errors.push("La semilla debe ser un número entero.");
  }
  if (!Number.isInteger(config.repetitions) || config.repetitions < 1 || config.repetitions > 30) {
    errors.push("El número de repeticiones debe ser un entero entre 1 y 30.");
  }
  if (
    config.workgroupSize !== undefined &&
    !SUPPORTED_WORKGROUP_SIZES.includes(config.workgroupSize)
  ) {
    errors.push(
      `El tamaño de workgroup debe ser una potencia de 2 en {${SUPPORTED_WORKGROUP_SIZES.join(", ")}} (reducción en árbol).`,
    );
  }
  if (
    config.customTrueCoefficients &&
    config.customTrueCoefficients.length !== config.featureCount + 1
  ) {
    errors.push(
      `Se esperaban ${config.featureCount + 1} coeficientes reales (β₀..β_${config.featureCount}), pero se recibieron ${config.customTrueCoefficients.length}.`,
    );
  }

  return errors;
}

/**
 * Estima con precisión la memoria requerida en CPU y GPU y verifica si la configuración
 * respeta los límites reales del dispositivo WebGPU antes de intentar crear buffers.
 */
export function estimateExperimentMemory(
  config: Pick<ExperimentConfig, "sampleCount" | "featureCount" | "epochs" | "workgroupSize">,
  deviceLimits?: DeviceMemoryLimits | null,
): MemoryRequirementEstimate {
  const bytesPerFloat = Float32Array.BYTES_PER_ELEMENT;
  const n = config.sampleCount;
  const d = config.featureCount;
  const workgroupSize = resolveWorkgroupSize(config);
  const rowBlocks = computeRowBlocks(n, workgroupSize);

  const xBufferBytes = n * d * bytesPerFloat;
  const yBufferBytes = n * bytesPerFloat;
  const residualsBufferBytes = n * bytesPerFloat;

  const weightsBytes = (d + 1) * bytesPerFloat;
  const partialsBytes = rowBlocks * (d + 2) * bytesPerFloat;
  const lossHistoryBytes = Math.max(1, config.epochs) * bytesPerFloat;
  const evalPartialsBytes = rowBlocks * 4 * bytesPerFloat; // sse, sumRes, sumY, sumY2
  const stateAndMetricsBytes = 64; // 16 valores f32/u32
  const paramsUniformBytes = 32;
  const sampleReadbackBytes = Math.min(n, SAMPLE_PREDICTIONS_READBACK) * bytesPerFloat;

  // Incluye staging buffers pequeños para pesos, historial de pérdida, métricas y muestras.
  const auxiliaryBuffersBytes =
    weightsBytes * 2 +
    partialsBytes +
    lossHistoryBytes * 2 +
    evalPartialsBytes +
    stateAndMetricsBytes * 2 +
    paramsUniformBytes +
    sampleReadbackBytes;

  const totalGpuBytes =
    xBufferBytes + yBufferBytes + residualsBufferBytes + auxiliaryBuffersBytes;
  const largestSingleBufferBytes = Math.max(
    xBufferBytes,
    yBufferBytes,
    residualsBufferBytes,
    partialsBytes,
    lossHistoryBytes,
  );
  // En CPU se mantienen los arrays X, Y y coeficientes reales.
  const estimatedCpuBytes = xBufferBytes + yBufferBytes + weightsBytes;

  const limitErrors: string[] = [];
  const warnings: string[] = [];

  if (estimatedCpuBytes > SAFE_HOST_ALLOCATION_LIMIT_BYTES) {
    limitErrors.push(
      `El dataset requiere ${formatBytes(estimatedCpuBytes)} en RAM del navegador, superando el límite preventivo de ${formatBytes(SAFE_HOST_ALLOCATION_LIMIT_BYTES)}.`,
    );
  }

  if (deviceLimits) {
    if (largestSingleBufferBytes > deviceLimits.maxStorageBufferBindingSize) {
      limitErrors.push(
        `La matriz X (${formatBytes(xBufferBytes)}) excede maxStorageBufferBindingSize del dispositivo (${formatBytes(deviceLimits.maxStorageBufferBindingSize)}).`,
      );
    }
    if (largestSingleBufferBytes > deviceLimits.maxBufferSize) {
      limitErrors.push(
        `La matriz X (${formatBytes(xBufferBytes)}) excede maxBufferSize del dispositivo (${formatBytes(deviceLimits.maxBufferSize)}).`,
      );
    }
    if (rowBlocks > deviceLimits.maxComputeWorkgroupsPerDimension) {
      limitErrors.push(
        `Los workgroups requeridos (${rowBlocks}) exceden maxComputeWorkgroupsPerDimension (${deviceLimits.maxComputeWorkgroupsPerDimension}).`,
      );
    }
    if (d + 2 > deviceLimits.maxComputeWorkgroupsPerDimension) {
      limitErrors.push(
        `El eje Y de despacho (${d + 2}) excede maxComputeWorkgroupsPerDimension (${deviceLimits.maxComputeWorkgroupsPerDimension}).`,
      );
    }
    if (workgroupSize > deviceLimits.maxComputeInvocationsPerWorkgroup) {
      limitErrors.push(
        `El tamaño de workgroup (${workgroupSize}) excede maxComputeInvocationsPerWorkgroup (${deviceLimits.maxComputeInvocationsPerWorkgroup}).`,
      );
    }
  }

  if (n * d >= LARGE_DATASET_WARNING_ELEMENTS && limitErrors.length === 0) {
    warnings.push(
      `Dataset de gran escala (${(n * d).toLocaleString("es")} valores flotantes, ${formatBytes(xBufferBytes)} en X). La generación en CPU y transferencia hacia la GPU pueden tardar varios segundos.`,
    );
  }

  return {
    xBufferBytes,
    yBufferBytes,
    residualsBufferBytes,
    auxiliaryBuffersBytes,
    totalGpuBytes,
    largestSingleBufferBytes,
    estimatedCpuBytes,
    exceedsDeviceLimits: limitErrors.length > 0,
    limitErrors,
    warnings,
  };
}

/**
 * Construye los coeficientes verdaderos [β₀, β₁, ..., β_D] de manera determinista.
 * Evita valores demasiado cercanos a cero para que la verificación de errores sea clara.
 */
function createTrueCoefficients(
  featureCount: number,
  seed: number,
  custom?: number[],
): Float32Array {
  const coeffs = new Float32Array(featureCount + 1);
  if (custom) {
    for (let k = 0; k <= featureCount; k++) {
      coeffs[k] = custom[k];
    }
    return coeffs;
  }

  // Semilla derivada para coeficientes (independiente de la secuencia de X).
  const rng = createMulberry32((seed ^ 0x9e3779b9) >>> 0);

  // Intercepto β₀ en [-2.5, -0.5] U [0.5, 2.5]
  const interceptSign = rng() < 0.5 ? -1 : 1;
  coeffs[0] = Math.round(interceptSign * (0.5 + rng() * 2.0) * 100) / 100;

  // Pendientes β_j escaladas suavemente cuando D crece para mantener y en rango saludable de f32.
  const maxMag = featureCount <= 10 ? 2.5 : 1.5;
  const minMag = featureCount <= 10 ? 0.4 : 0.2;

  for (let j = 1; j <= featureCount; j++) {
    const sign = rng() < 0.5 ? -1 : 1;
    const raw = sign * (minMag + rng() * (maxMag - minMag));
    coeffs[j] = Math.round(raw * 100) / 100;
  }

  return coeffs;
}

/**
 * Genera un dataset sintético controlado para regresión lineal:
 *   y_i = β₀ + Σ_{j=1..D} β_j · x_{i,j} + ε_i
 *
 * - Características: x_{i,j} ~ U(-√3, +√3) (media 0, varianza 1, bien condicionadas).
 * - Layout en memoria: column-major X[j * N + i] para accesos coalescentes en GPU.
 * - Ruido opcional: ε_i ~ N(0, noiseStd²).
 */
export function generateSyntheticDataset(
  config: Pick<
    ExperimentConfig,
    "sampleCount" | "featureCount" | "seed" | "noiseStd" | "customTrueCoefficients"
  >,
  deviceLimits?: DeviceMemoryLimits | null,
): SyntheticDataset {
  const mem = estimateExperimentMemory(
    { sampleCount: config.sampleCount, featureCount: config.featureCount, epochs: 1 },
    deviceLimits,
  );
  if (mem.exceedsDeviceLimits) {
    throw new Error(mem.limitErrors.join(" "));
  }

  const startMs = performance.now();
  const n = config.sampleCount;
  const d = config.featureCount;
  const noiseStd = config.noiseStd;

  const trueCoefficients = createTrueCoefficients(d, config.seed, config.customTrueCoefficients);

  // Se reserva en Float32Array (4 bytes por valor, mismo formato que WGSL f32).
  const x = new Float32Array(n * d);
  const y = new Float32Array(n);

  // Acumulador temporal en f64 para construir y sin perder precisión antes de cuantizar a f32.
  const yAccum = new Float64Array(n);
  const intercept = trueCoefficients[0];
  yAccum.fill(intercept);

  const featureRng = createMulberry32(config.seed);
  const scale = 2.0 * SQRT_3;

  // Llenado por columnas (secuencial en memoria) → óptimo en caché CPU y layout column-major GPU.
  for (let j = 0; j < d; j++) {
    const colOffset = j * n;
    const betaJ = trueCoefficients[j + 1];
    for (let i = 0; i < n; i++) {
      // Cuantizamos xVal a f32 exacto (Math.fround) para que y refleje los valores reales en GPU.
      const xVal = Math.fround((featureRng() - 0.5) * scale);
      x[colOffset + i] = xVal;
      yAccum[i] += betaJ * xVal;
    }
  }

  // Ruido gaussiano opcional y estadísticos descriptivos de Y.
  const noiseRng = createMulberry32((config.seed ^ 0x85ebca6b) >>> 0);
  let sumY = 0;
  for (let i = 0; i < n; i++) {
    const noise = noiseStd > 0 ? nextGaussian(noiseRng) * noiseStd : 0;
    const yi = Math.fround(yAccum[i] + noise);
    y[i] = yi;
    sumY += yi;
  }

  const yMean = sumY / n;
  let sumSqDiff = 0;
  for (let i = 0; i < n; i++) {
    const diff = y[i] - yMean;
    sumSqDiff += diff * diff;
  }
  const yStd = Math.sqrt(sumSqDiff / n);

  const generationTimeMs = performance.now() - startMs;

  return {
    id: `ds_N${n}_D${d}_s${config.seed}_n${noiseStd}`,
    sampleCount: n,
    featureCount: d,
    seed: config.seed,
    noiseStd,
    generationTimeMs,
    layout: "column-major",
    x,
    y,
    trueCoefficients,
    yMean,
    yStd,
    byteLengthX: x.byteLength,
    byteLengthY: y.byteLength,
  };
}

/**
 * Batería controlada de validación matemática (Sección 3):
 * 1. Modelo simple sin ruido: y = 1.5 + 2.5x
 * 2. Modelo simple con ruido controlado: y = 1.5 + 2.5x + ε, σ = 0.25
 * 3. Modelo multivariable sin ruido (D = 2): y = -1.2 + 3.0x₁ - 2.0x₂
 */
export function createMathValidationSuite(): MathValidationCase[] {
  return [
    {
      id: "math-simple-noiseless",
      title: "1. Modelo simple sin ruido (y = 1.5 + 2.5x)",
      description:
        "Dataset sintético controlado (N = 1,000, D = 1, σ = 0). Verifica que el modelo en WebGPU recupere exactamente β₀ = 1.5 y β₁ = 2.5 dentro de una tolerancia estricta de 1e-4.",
      config: {
        sampleCount: 1_000,
        featureCount: 1,
        epochs: 150,
        learningRate: 0.1,
        noiseStd: 0,
        seed: 101,
        repetitions: 1,
        customTrueCoefficients: [1.5, 2.5],
      },
      maxCoefErrorTolerance: 1e-4,
      maxMseTolerance: 1e-7,
      minR2Threshold: 0.999999,
    },
    {
      id: "math-simple-noisy",
      title: "2. Modelo simple con ruido controlado (y = 1.5 + 2.5x + ε, σ = 0.25)",
      description:
        "Dataset sintético (N = 2,000, D = 1, σ = 0.25). Comprueba recuperación estable de coeficientes con error acotado, MSE cercano a σ² = 0.0625 y R² alto.",
      config: {
        sampleCount: 2_000,
        featureCount: 1,
        epochs: 150,
        learningRate: 0.1,
        noiseStd: 0.25,
        seed: 202,
        repetitions: 1,
        customTrueCoefficients: [1.5, 2.5],
      },
      maxCoefErrorTolerance: 0.03,
      maxMseTolerance: 0.09,
      minR2Threshold: 0.985,
    },
    {
      id: "math-multi-d2-noiseless",
      title: "3. Modelo multivariable sin ruido (D = 2: y = -1.2 + 3.0x₁ - 2.0x₂)",
      description:
        "Dataset sintético (N = 1,000, D = 2, σ = 0). Verifica la extensión vectorizada a múltiples características con error máximo ≤ 1e-4 y R² ≈ 1.",
      config: {
        sampleCount: 1_000,
        featureCount: 2,
        epochs: 150,
        learningRate: 0.1,
        noiseStd: 0,
        seed: 303,
        repetitions: 1,
        customTrueCoefficients: [-1.2, 3.0, -2.0],
      },
      maxCoefErrorTolerance: 1e-4,
      maxMseTolerance: 1e-7,
      minR2Threshold: 0.999999,
    },
  ];
}
