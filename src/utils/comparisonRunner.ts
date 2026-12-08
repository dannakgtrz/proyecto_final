// Comparador experimental secuencial: WebGPU nativo (WGSL) vs TensorFlow.js (CPU, WebGL, WebGPU).
// Garantiza condiciones equivalentes: mismo SyntheticDataset generado una sola vez,
// mismos hiperparámetros, ejecución estrictamente secuencial sin competencia por recursos,
// protocolo warm-up + k repeticiones, estadísticos (media, mediana, DE, atípicos IQR)
// y análisis de equivalencia matemática entre implementaciones.

import {
  IMPLEMENTATION_CATALOG,
  type ComparisonExperimentResult,
  type ComparisonRunRecord,
  type EquivalenceComparison,
  type ImplementationBenchmarkResult,
  type ImplementationId,
  type TfjsBackendProbeReport,
} from "../types/comparison";
import type {
  DeviceMemoryLimits,
  ExperimentConfig,
  SyntheticDataset,
} from "../types/experiments";
import { computeSummaryStats } from "./experimentStats";
import {
  readDeviceMemoryLimits,
  runSingleLinearRegressionExperiment,
} from "./linearRegressionExperiment";
import {
  estimateExperimentMemory,
  formatBytes,
  generateSyntheticDataset,
  validateExperimentConfig,
} from "./syntheticDataset";
import { describeError } from "./text";
import { drainTfjsBackend, getTfjsVersion } from "./tfjsBackends";
import { runSingleTfjsLinearRegression } from "./tfjsLinearRegression";
import { initializeWebGPU } from "./webgpuDevice";

// Techo preventivo para CPU secuencial en hilo principal JavaScript (evita congelar la pestaña).
export const TFJS_CPU_MAX_MAC_OPS = 120_000_000; // N * D * epochs

// Techo preventivo de matriz X en WebGL para evitar pérdida de contexto GPU en texturas masivas.
export const TFJS_WEBGL_MAX_X_BYTES = 268_435_456; // 256 MiB

function yieldToBrowser(): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, 0));
}

export function createComparisonExperimentId(config: ExperimentConfig): string {
  const stamp = new Date().toISOString().replace(/[-:.]/g, "").slice(0, 15);
  return `cmp_N${config.sampleCount}_D${config.featureCount}_E${config.epochs}_S${config.seed}_${stamp}`;
}

/**
 * Convierte un resultado de la Etapa 5 (WebGPU nativo) al formato unificado de comparación
 * preservando intactas todas sus fases A–E y sus timestamps hardware de GPU.
 */
function adaptNativeRunToComparison(
  nativeRun: Awaited<ReturnType<typeof runSingleLinearRegressionExperiment>>,
  executionOrder: number,
  isColdRun: boolean,
): ComparisonRunRecord {
  const desc = IMPLEMENTATION_CATALOG["webgpu-native"];
  return {
    experimentId: nativeRun.experimentId,
    timestampIso: nativeRun.timestampIso,
    executionOrder,
    implementation: "webgpu-native",
    framework: desc.framework,
    backendRequested: desc.backendLabel,
    backendActive: desc.backendLabel,
    runType: nativeRun.runType,
    repetitionNumber: nativeRun.repetitionNumber,
    config: { ...nativeRun.config },
    metrics: nativeRun.metrics,
    timings: {
      initTimeMs: nativeRun.timings.initTimeMs,
      dataPrepTimeMs: 0, // dataset.x ya está en Float32Array column-major sin conversión CPU
      transferTimeMs: nativeRun.timings.transferTimeMs,
      phaseSeparationNote:
        "WebGPU nativo separa explícitamente Inicialización (compilación async + buffers), Transferencia CPU→GPU (writeBuffer + onSubmittedWorkDone), Ejecución GPU (+ GPUQuerySet timestamps) y Recuperación (mapAsync).",
      trainingTimeMs: nativeRun.timings.gpuExecutionTimeMs,
      gpuTimestampMs: nativeRun.timings.gpuTimestampMs,
      readbackTimeMs: nativeRun.timings.readbackTimeMs,
      totalTimeMs: nativeRun.timings.totalTimeMs,
      wallClockTotalMs: nativeRun.timings.wallClockTotalMs,
      isColdRun,
    },
    tensorCountDelta: null,
    tensorBytesDelta: null,
    tfjsVersion: getTfjsVersion(),
    deviceInfo: nativeRun.deviceInfo,
    userAgent: nativeRun.deviceInfo.userAgent,
    hardwareConcurrency: nativeRun.deviceInfo.hardwareConcurrency,
  };
}

/**
 * Evalúa consistencia numérica entre las repeticiones medidas de una misma implementación.
 */
function computeConsistency(runs: ComparisonRunRecord[]): {
  maxMseSpread: number;
  maxR2Spread: number;
  maxCoefSpread: number;
  isConsistent: boolean;
} {
  if (runs.length === 0) {
    return { maxMseSpread: 0, maxR2Spread: 0, maxCoefSpread: 0, isConsistent: false };
  }

  let minMse = Number.POSITIVE_INFINITY;
  let maxMse = Number.NEGATIVE_INFINITY;
  let minR2 = Number.POSITIVE_INFINITY;
  let maxR2 = Number.NEGATIVE_INFINITY;
  let allStable = true;

  for (const r of runs) {
    if (!r.metrics.isNumericallyStable) allStable = false;
    if (r.metrics.mse < minMse) minMse = r.metrics.mse;
    if (r.metrics.mse > maxMse) maxMse = r.metrics.mse;
    if (r.metrics.r2 < minR2) minR2 = r.metrics.r2;
    if (r.metrics.r2 > maxR2) maxR2 = r.metrics.r2;
  }

  const paramCount = runs[0].metrics.estimatedCoefficients.length;
  let maxCoefSpread = 0;
  for (let k = 0; k < paramCount; k++) {
    let minC = Number.POSITIVE_INFINITY;
    let maxC = Number.NEGATIVE_INFINITY;
    for (const r of runs) {
      const v = r.metrics.estimatedCoefficients[k];
      if (v < minC) minC = v;
      if (v > maxC) maxC = v;
    }
    if (maxC - minC > maxCoefSpread) maxCoefSpread = maxC - minC;
  }

  const maxMseSpread = maxMse - minMse;
  const maxR2Spread = maxR2 - minR2;
  const isConsistent =
    allStable &&
    Number.isFinite(maxMseSpread) &&
    Number.isFinite(maxCoefSpread) &&
    maxCoefSpread <= 1e-4 &&
    maxMseSpread <= 1e-4;

  return { maxMseSpread, maxR2Spread, maxCoefSpread, isConsistent };
}

/**
 * Compara la equivalencia matemática entre una corrida candidata y la referencia WebGPU nativo.
 */
function computeEquivalenceVsReference(
  candidate: ComparisonRunRecord,
  reference: ComparisonRunRecord,
): EquivalenceComparison {
  const mseDiff = Math.abs(candidate.metrics.mse - reference.metrics.mse);
  const r2Diff = Math.abs(candidate.metrics.r2 - reference.metrics.r2);

  const len = Math.min(
    candidate.metrics.estimatedCoefficients.length,
    reference.metrics.estimatedCoefficients.length,
  );
  let maxCoefDiff = 0;
  let sumCoefDiff = 0;
  for (let k = 0; k < len; k++) {
    const diff = Math.abs(
      candidate.metrics.estimatedCoefficients[k] - reference.metrics.estimatedCoefficients[k],
    );
    if (diff > maxCoefDiff) maxCoefDiff = diff;
    sumCoefDiff += diff;
  }
  const maeCoefDiff = len > 0 ? sumCoefDiff / len : 0;

  const predLen = Math.min(
    candidate.metrics.predictionsSample.length,
    reference.metrics.predictionsSample.length,
  );
  let maxPredDiff = 0;
  let sumPredDiff = 0;
  for (let i = 0; i < predLen; i++) {
    const diff = Math.abs(
      candidate.metrics.predictionsSample[i].predictedY -
        reference.metrics.predictionsSample[i].predictedY,
    );
    if (diff > maxPredDiff) maxPredDiff = diff;
    sumPredDiff += diff;
  }
  const maePredictionDiff = predLen > 0 ? sumPredDiff / predLen : 0;

  const tolerance = 1e-3;
  const withinTolerance =
    Number.isFinite(mseDiff) &&
    Number.isFinite(r2Diff) &&
    Number.isFinite(maxCoefDiff) &&
    maxCoefDiff <= tolerance &&
    mseDiff <= tolerance &&
    r2Diff <= tolerance;

  const toleranceNote = withinTolerance
    ? `Equivalente dentro de tolerancia f32 (≤ ${tolerance.toExponential(0)}). Las microdiferencias provienen del orden de reducción paralela y del uso de FMA en cada backend.`
    : `Diferencia superior a ${tolerance.toExponential(0)}; revisar estabilidad, tasa de aprendizaje o precisión numérica del backend.`;

  return {
    referenceImplementation: reference.implementation,
    mseDiff,
    r2Diff,
    maxCoefDiff,
    maeCoefDiff,
    maxPredictionDiff: maxPredDiff,
    maePredictionDiff,
    withinTolerance,
    toleranceNote,
  };
}

/**
 * Comprueba preventivamente si una implementación puede ejecutar la configuración
 * de manera segura sin exceder límites de memoria ni bloquear el navegador.
 */
export function checkImplementationPreflight(
  impl: ImplementationId,
  config: ExperimentConfig,
  probeReport: TfjsBackendProbeReport | null,
  webgpuLimits: DeviceMemoryLimits | null,
): { allowed: boolean; reason: string | null } {
  const xBytes = config.sampleCount * config.featureCount * Float32Array.BYTES_PER_ELEMENT;

  if (impl === "webgpu-native") {
    const mem = estimateExperimentMemory(config, webgpuLimits);
    if (mem.exceedsDeviceLimits) {
      return { allowed: false, reason: mem.limitErrors.join(" ") };
    }
    return { allowed: true, reason: null };
  }

  const desc = IMPLEMENTATION_CATALOG[impl];
  const backendName = desc.tfjsBackend!;

  if (probeReport) {
    const status = probeReport.backends[backendName];
    if (!status.available) {
      return {
        allowed: false,
        reason: status.error ?? `Backend TensorFlow.js "${backendName}" no disponible en este navegador.`,
      };
    }

    if (backendName === "webgpu") {
      const maxStorage = status.limits.maxStorageBufferBindingSize;
      const maxBuffer = status.limits.maxBufferSize;
      if (maxStorage && xBytes > maxStorage) {
        return {
          allowed: false,
          reason: `La matriz X (${formatBytes(xBytes)}) excede maxStorageBufferBindingSize de TF.js WebGPU (${formatBytes(maxStorage)}).`,
        };
      }
      if (maxBuffer && xBytes > maxBuffer) {
        return {
          allowed: false,
          reason: `La matriz X (${formatBytes(xBytes)}) excede maxBufferSize de TF.js WebGPU (${formatBytes(maxBuffer)}).`,
        };
      }
    }
  }

  if (backendName === "cpu") {
    const macOps = config.sampleCount * config.featureCount * config.epochs;
    if (macOps > TFJS_CPU_MAX_MAC_OPS) {
      return {
        allowed: false,
        reason: `Omitido preventivamente en TF.js CPU: ${macOps.toLocaleString("es")} operaciones (N×D×épocas) superarían el umbral seguro de ${TFJS_CPU_MAX_MAC_OPS.toLocaleString("es")} en hilo único JS y podrían congelar el navegador.`,
      };
    }
  }

  if (backendName === "webgl" && xBytes > TFJS_WEBGL_MAX_X_BYTES) {
    return {
      allowed: false,
      reason: `Omitido preventivamente en TF.js WebGL: la matriz X (${formatBytes(xBytes)}) excede el umbral seguro de texturas WebGL (${formatBytes(TFJS_WEBGL_MAX_X_BYTES)}) y podría provocar pérdida de contexto gráfico.`,
    };
  }

  return { allowed: true, reason: null };
}

export interface ComparisonRunCallbacks {
  onProgress?: (message: string, step: number, totalSteps: number) => void;
}

/**
 * Ejecuta la comparación experimental secuencial bajo condiciones equivalentes
 * entre WebGPU nativo y los backends seleccionados de TensorFlow.js.
 */
export async function runFrameworkComparison(
  config: ExperimentConfig,
  selectedImplementations: ImplementationId[],
  options?: {
    sharedDataset?: SyntheticDataset | null;
    probeReport?: TfjsBackendProbeReport | null;
    callbacks?: ComparisonRunCallbacks;
  },
): Promise<{ comparison: ComparisonExperimentResult; dataset: SyntheticDataset }> {
  const configErrors = validateExperimentConfig(config);
  if (configErrors.length > 0) {
    throw new Error(configErrors.join(" "));
  }
  if (selectedImplementations.length === 0) {
    throw new Error("Selecciona al menos una implementación para ejecutar la comparación.");
  }

  const experimentId = createComparisonExperimentId(config);
  const startedAtIso = new Date().toISOString();
  const totalSteps = selectedImplementations.length * (config.repetitions + 1);
  let completedSteps = 0;

  // 1. Verificar contexto WebGPU si webgpu-native está incluido
  let webgpuContext = null;
  let webgpuLimits: DeviceMemoryLimits | null = null;
  if (selectedImplementations.includes("webgpu-native")) {
    const initRes = await initializeWebGPU();
    if (initRes.ok) {
      webgpuContext = initRes.context;
      webgpuLimits = readDeviceMemoryLimits(initRes.context.device);
    }
  }

  // 2. Generar (o reutilizar) el dataset sintético UNA SOLA VEZ para todas las implementaciones
  options?.callbacks?.onProgress?.(
    `Preparando dataset compartido (N = ${config.sampleCount.toLocaleString("es")}, D = ${config.featureCount}, seed = ${config.seed})…`,
    0,
    totalSteps,
  );
  await yieldToBrowser();

  let dataset: SyntheticDataset;
  if (
    options?.sharedDataset &&
    options.sharedDataset.sampleCount === config.sampleCount &&
    options.sharedDataset.featureCount === config.featureCount &&
    options.sharedDataset.seed === config.seed &&
    options.sharedDataset.noiseStd === config.noiseStd
  ) {
    dataset = options.sharedDataset;
  } else {
    dataset = generateSyntheticDataset(config, null);
  }

  const results: ImplementationBenchmarkResult[] = [];

  // 3. Ejecución estrictamente SECUENCIAL (una implementación a la vez)
  for (let idx = 0; idx < selectedImplementations.length; idx++) {
    const impl = selectedImplementations[idx];
    const desc = IMPLEMENTATION_CATALOG[impl];
    const executionOrder = idx + 1;

    const preflight = checkImplementationPreflight(
      impl,
      config,
      options?.probeReport ?? null,
      webgpuLimits,
    );

    if (!preflight.allowed) {
      completedSteps += config.repetitions + 1;
      results.push({
        implementation: impl,
        framework: desc.framework,
        backendRequested: desc.backendLabel,
        backendActive: null,
        executionOrder,
        status: "skipped",
        errorMessage: preflight.reason,
        warmupRun: null,
        measuredRuns: [],
        stats: null,
        consistency: null,
        equivalenceVsWebGPU: null,
        speedupTrainVsWebGPU: null,
        speedupTotalVsWebGPU: null,
        firstRunVsMedianRatio: null,
        maxTensorLeak: null,
      });
      continue;
    }

    if (impl === "webgpu-native" && !webgpuContext) {
      completedSteps += config.repetitions + 1;
      results.push({
        implementation: impl,
        framework: desc.framework,
        backendRequested: desc.backendLabel,
        backendActive: null,
        executionOrder,
        status: "failed",
        errorMessage: "WebGPU nativo no está disponible en este navegador o dispositivo.",
        warmupRun: null,
        measuredRuns: [],
        stats: null,
        consistency: null,
        equivalenceVsWebGPU: null,
        speedupTrainVsWebGPU: null,
        speedupTotalVsWebGPU: null,
        firstRunVsMedianRatio: null,
        maxTensorLeak: null,
      });
      continue;
    }

    try {
      // --- Warm-up ---
      options?.callbacks?.onProgress?.(
        `[${executionOrder}/${selectedImplementations.length}] ${desc.framework} (${desc.backendLabel}) — Warm-up…`,
        completedSteps,
        totalSteps,
      );
      await yieldToBrowser();

      let warmupRun: ComparisonRunRecord;
      if (impl === "webgpu-native") {
        const nativeWarmup = await runSingleLinearRegressionExperiment(dataset, config, {
          experimentId,
          runType: "warmup",
          repetitionNumber: 0,
          forceRecompilePipelines: true,
          webgpuContext: webgpuContext!,
        });
        warmupRun = adaptNativeRunToComparison(nativeWarmup, executionOrder, true);
      } else {
        warmupRun = await runSingleTfjsLinearRegression(dataset, config, {
          experimentId,
          backend: desc.tfjsBackend!,
          executionOrder,
          runType: "warmup",
          repetitionNumber: 0,
          isColdRun: true,
        });
      }
      completedSteps++;

      // --- Repeticiones medidas (1..k) ---
      const measuredRuns: ComparisonRunRecord[] = [];
      for (let rep = 1; rep <= config.repetitions; rep++) {
        options?.callbacks?.onProgress?.(
          `[${executionOrder}/${selectedImplementations.length}] ${desc.framework} (${desc.backendLabel}) — Repetición ${rep}/${config.repetitions}…`,
          completedSteps,
          totalSteps,
        );
        await yieldToBrowser();

        if (impl === "webgpu-native") {
          const nativeRep = await runSingleLinearRegressionExperiment(dataset, config, {
            experimentId,
            runType: "repetition",
            repetitionNumber: rep,
            forceRecompilePipelines: false,
            webgpuContext: webgpuContext!,
          });
          measuredRuns.push(adaptNativeRunToComparison(nativeRep, executionOrder, false));
        } else {
          const tfRep = await runSingleTfjsLinearRegression(dataset, config, {
            experimentId,
            backend: desc.tfjsBackend!,
            executionOrder,
            runType: "repetition",
            repetitionNumber: rep,
            isColdRun: false,
          });
          measuredRuns.push(tfRep);
        }
        completedSteps++;
      }

      // Asegura drenaje total antes de pasar a la siguiente implementación
      if (impl === "webgpu-native" && webgpuContext) {
        await webgpuContext.device.queue.onSubmittedWorkDone();
      } else if (desc.tfjsBackend) {
        await drainTfjsBackend(desc.tfjsBackend);
      }

      const allHaveTransfer = measuredRuns.every((r) => r.timings.transferTimeMs !== null);
      const allHaveGpuTs = measuredRuns.every((r) => r.timings.gpuTimestampMs !== null);

      const stats = {
        initTimeMs: computeSummaryStats(measuredRuns.map((r) => r.timings.initTimeMs)),
        dataPrepTimeMs: computeSummaryStats(measuredRuns.map((r) => r.timings.dataPrepTimeMs)),
        transferTimeMs: allHaveTransfer
          ? computeSummaryStats(measuredRuns.map((r) => r.timings.transferTimeMs as number))
          : null,
        trainingTimeMs: computeSummaryStats(measuredRuns.map((r) => r.timings.trainingTimeMs)),
        gpuTimestampMs: allHaveGpuTs
          ? computeSummaryStats(measuredRuns.map((r) => r.timings.gpuTimestampMs as number))
          : null,
        readbackTimeMs: computeSummaryStats(measuredRuns.map((r) => r.timings.readbackTimeMs)),
        totalTimeMs: computeSummaryStats(measuredRuns.map((r) => r.timings.totalTimeMs)),
      };

      const consistency = computeConsistency(measuredRuns);
      const firstRunVsMedianRatio =
        stats.totalTimeMs.median > 0
          ? warmupRun.timings.totalTimeMs / stats.totalTimeMs.median
          : null;

      let maxTensorLeak: number | null = null;
      if (desc.tfjsBackend) {
        const allRuns = [warmupRun, ...measuredRuns];
        maxTensorLeak = Math.max(
          ...allRuns.map((r) => Math.abs(r.tensorCountDelta ?? 0)),
        );
      }

      results.push({
        implementation: impl,
        framework: desc.framework,
        backendRequested: desc.backendLabel,
        backendActive: warmupRun.backendActive,
        executionOrder,
        status: "ok",
        errorMessage: null,
        warmupRun,
        measuredRuns,
        stats,
        consistency,
        equivalenceVsWebGPU: null,
        speedupTrainVsWebGPU: null,
        speedupTotalVsWebGPU: null,
        firstRunVsMedianRatio,
        maxTensorLeak,
      });
    } catch (error) {
      results.push({
        implementation: impl,
        framework: desc.framework,
        backendRequested: desc.backendLabel,
        backendActive: null,
        executionOrder,
        status: "failed",
        errorMessage: describeError(error),
        warmupRun: null,
        measuredRuns: [],
        stats: null,
        consistency: null,
        equivalenceVsWebGPU: null,
        speedupTrainVsWebGPU: null,
        speedupTotalVsWebGPU: null,
        firstRunVsMedianRatio: null,
        maxTensorLeak: null,
      });
    }
  }

  // 4. Calcular equivalencia matemática y relaciones de velocidad frente a WebGPU nativo
  const nativeEntry = results.find(
    (r) => r.implementation === "webgpu-native" && r.status === "ok" && r.measuredRuns.length > 0 && r.stats,
  );
  if (nativeEntry && nativeEntry.stats) {
    const nativeRefRun = nativeEntry.measuredRuns[nativeEntry.measuredRuns.length - 1];
    const nativeTrainMed = nativeEntry.stats.trainingTimeMs.median;
    const nativeTotalMed = nativeEntry.stats.totalTimeMs.median;

    for (const entry of results) {
      if (entry.status !== "ok" || entry.measuredRuns.length === 0 || !entry.stats) continue;
      if (entry.implementation === "webgpu-native") {
        entry.speedupTrainVsWebGPU = 1.0;
        entry.speedupTotalVsWebGPU = 1.0;
        continue;
      }
      const candRun = entry.measuredRuns[entry.measuredRuns.length - 1];
      entry.equivalenceVsWebGPU = computeEquivalenceVsReference(candRun, nativeRefRun);
      entry.speedupTrainVsWebGPU =
        nativeTrainMed > 0 ? entry.stats.trainingTimeMs.median / nativeTrainMed : null;
      entry.speedupTotalVsWebGPU =
        nativeTotalMed > 0 ? entry.stats.totalTimeMs.median / nativeTotalMed : null;
    }
  }

  const completedAtIso = new Date().toISOString();

  return {
    comparison: {
      experimentId,
      startedAtIso,
      completedAtIso,
      config: { ...config },
      datasetGenerationTimeMs: dataset.generationTimeMs,
      tfjsVersion: getTfjsVersion(),
      executionSequence: [...selectedImplementations],
      results,
    },
    dataset,
  };
}
