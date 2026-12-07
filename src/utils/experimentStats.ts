// Orquestación de repeticiones experimentales (warm-up + k corridas medidas),
// estadísticas descriptivas (media, mediana, desviación estándar, detección de
// atípicos por método Tukey IQR sin eliminarlos) y verificación de consistencia.

import type {
  ConsistencyCheck,
  ExperimentConfig,
  MetricSummaryStats,
  RepeatedExperimentResult,
  SingleRunResult,
  SyntheticDataset,
} from "../types/experiments";
import {
  runSingleLinearRegressionExperiment,
  snapshotDeviceConfiguration,
} from "./linearRegressionExperiment";
import { initializeWebGPU } from "./webgpuDevice";

/**
 * Calcula un percentil por interpolación lineal (método R-7 / estándar estadístico)
 * sobre un arreglo previamente ordenado de forma ascendente.
 */
function percentileSorted(sorted: number[], p: number): number {
  const n = sorted.length;
  if (n === 0) return 0;
  if (n === 1) return sorted[0];
  const index = p * (n - 1);
  const lo = Math.floor(index);
  const hi = Math.ceil(index);
  if (lo === hi) return sorted[lo];
  const frac = index - lo;
  return sorted[lo] + (sorted[hi] - sorted[lo]) * frac;
}

/**
 * Calcula media, mediana, desviación estándar muestral, cuartiles e índices (base 1)
 * de valores atípicos mediante el criterio de Tukey (Q1 - 1.5·IQR, Q3 + 1.5·IQR).
 * Los atípicos se identifican para transparencia científica, pero NO se eliminan.
 */
export function computeSummaryStats(values: number[]): MetricSummaryStats {
  const count = values.length;
  if (count === 0) {
    return {
      count: 0,
      mean: 0,
      median: 0,
      stdDev: 0,
      min: 0,
      max: 0,
      q1: 0,
      q3: 0,
      iqr: 0,
      lowerFence: 0,
      upperFence: 0,
      outlierRepetitions: [],
    };
  }

  let sum = 0;
  for (let i = 0; i < count; i++) {
    sum += values[i];
  }
  const mean = sum / count;

  let sumSqDiff = 0;
  for (let i = 0; i < count; i++) {
    const diff = values[i] - mean;
    sumSqDiff += diff * diff;
  }
  // Desviación estándar muestral (n - 1) cuando hay al menos 2 mediciones.
  const stdDev = count > 1 ? Math.sqrt(sumSqDiff / (count - 1)) : 0;

  const sorted = [...values].sort((a, b) => a - b);
  const min = sorted[0];
  const max = sorted[count - 1];
  const median = percentileSorted(sorted, 0.5);
  const q1 = percentileSorted(sorted, 0.25);
  const q3 = percentileSorted(sorted, 0.75);
  const iqr = q3 - q1;
  const lowerFence = q1 - 1.5 * iqr;
  const upperFence = q3 + 1.5 * iqr;

  const outlierRepetitions: number[] = [];
  if (count >= 4) {
    for (let i = 0; i < count; i++) {
      if (values[i] < lowerFence || values[i] > upperFence) {
        outlierRepetitions.push(i + 1); // Repetición base 1
      }
    }
  }

  return {
    count,
    mean,
    median,
    stdDev,
    min,
    max,
    q1,
    q3,
    iqr,
    lowerFence,
    upperFence,
    outlierRepetitions,
  };
}

/**
 * Verifica la consistencia numérica entre repeticiones medidas del mismo experimento.
 */
export function evaluateRunConsistency(runs: SingleRunResult[]): ConsistencyCheck {
  if (runs.length === 0) {
    return { maxMseSpread: 0, maxR2Spread: 0, maxCoefSpread: 0, isConsistent: false };
  }

  let minMse = Number.POSITIVE_INFINITY;
  let maxMse = Number.NEGATIVE_INFINITY;
  let minR2 = Number.POSITIVE_INFINITY;
  let maxR2 = Number.NEGATIVE_INFINITY;
  let allStable = true;

  for (const run of runs) {
    if (!run.metrics.isNumericallyStable) {
      allStable = false;
    }
    if (run.metrics.mse < minMse) minMse = run.metrics.mse;
    if (run.metrics.mse > maxMse) maxMse = run.metrics.mse;
    if (run.metrics.r2 < minR2) minR2 = run.metrics.r2;
    if (run.metrics.r2 > maxR2) maxR2 = run.metrics.r2;
  }

  const paramCount = runs[0].metrics.estimatedCoefficients.length;
  let maxCoefSpread = 0;
  for (let k = 0; k < paramCount; k++) {
    let minC = Number.POSITIVE_INFINITY;
    let maxC = Number.NEGATIVE_INFINITY;
    for (const run of runs) {
      const val = run.metrics.estimatedCoefficients[k];
      if (val < minC) minC = val;
      if (val > maxC) maxC = val;
    }
    const spread = maxC - minC;
    if (spread > maxCoefSpread) maxCoefSpread = spread;
  }

  const maxMseSpread = Number.isFinite(maxMse - minMse) ? maxMse - minMse : Number.POSITIVE_INFINITY;
  const maxR2Spread = Number.isFinite(maxR2 - minR2) ? maxR2 - minR2 : Number.POSITIVE_INFINITY;

  const isConsistent =
    allStable &&
    Number.isFinite(maxMseSpread) &&
    Number.isFinite(maxCoefSpread) &&
    maxCoefSpread <= 1e-4 &&
    maxMseSpread <= 1e-4;

  return {
    maxMseSpread,
    maxR2Spread,
    maxCoefSpread,
    isConsistent,
  };
}

/**
 * Genera un identificador único y legible para trazabilidad de cada experimento.
 */
export function createExperimentId(config: ExperimentConfig): string {
  const now = new Date();
  const stamp = now.toISOString().replace(/[-:.]/g, "").slice(0, 15);
  return `exp_N${config.sampleCount}_D${config.featureCount}_E${config.epochs}_S${config.seed}_${stamp}`;
}

function yieldToBrowser(): Promise<void> {
  return new Promise((resolve) => {
    setTimeout(resolve, 0);
  });
}

export interface RepeatExperimentCallbacks {
  onProgress?: (label: string, step: number, totalSteps: number) => void;
}

/**
 * Ejecuta un experimento repetible con protocolo científico:
 *  - 1 corrida inicial de calentamiento (warm-up) compilando pipelines en frío,
 *    registrada por separado para no contaminar las repeticiones medidas.
 *  - k repeticiones medidas reutilizando los pipelines compilados.
 *  - Estadísticos (media, mediana, desviación estándar, detección IQR de atípicos).
 */
export async function runRepeatedLinearRegressionExperiment(
  dataset: SyntheticDataset,
  config: ExperimentConfig,
  callbacks?: RepeatExperimentCallbacks,
): Promise<RepeatedExperimentResult> {
  const initRes = await initializeWebGPU();
  if (!initRes.ok) {
    throw new Error(`WebGPU no disponible: ${initRes.message}`);
  }
  const context = initRes.context;
  const experimentId = createExperimentId(config);
  const startedAtIso = new Date().toISOString();
  const totalSteps = config.repetitions + 1;

  // Paso 0: Ejecución de calentamiento (warm-up) con compilación en frío medida aparte.
  callbacks?.onProgress?.(
    `Calentamiento (warm-up) — compilación inicial y primera ejecución…`,
    0,
    totalSteps,
  );
  await yieldToBrowser();

  const warmupRun = await runSingleLinearRegressionExperiment(dataset, config, {
    experimentId,
    runType: "warmup",
    repetitionNumber: 0,
    forceRecompilePipelines: true,
    webgpuContext: context,
  });

  // Pasos 1..k: Repeticiones medidas con pipelines ya compilados.
  const measuredRuns: SingleRunResult[] = [];
  for (let rep = 1; rep <= config.repetitions; rep++) {
    callbacks?.onProgress?.(
      `Ejecutando repetición medida ${rep} de ${config.repetitions}…`,
      rep,
      totalSteps,
    );
    await yieldToBrowser();

    const run = await runSingleLinearRegressionExperiment(dataset, config, {
      experimentId,
      runType: "repetition",
      repetitionNumber: rep,
      forceRecompilePipelines: false,
      webgpuContext: context,
    });
    measuredRuns.push(run);
  }

  const completedAtIso = new Date().toISOString();

  const allHaveGpuTimestamps =
    measuredRuns.length > 0 && measuredRuns.every((r) => r.timings.gpuTimestampMs !== null);

  const stats = {
    initTimeMs: computeSummaryStats(measuredRuns.map((r) => r.timings.initTimeMs)),
    transferTimeMs: computeSummaryStats(measuredRuns.map((r) => r.timings.transferTimeMs)),
    gpuExecutionTimeMs: computeSummaryStats(measuredRuns.map((r) => r.timings.gpuExecutionTimeMs)),
    gpuTimestampMs: allHaveGpuTimestamps
      ? computeSummaryStats(measuredRuns.map((r) => r.timings.gpuTimestampMs as number))
      : null,
    readbackTimeMs: computeSummaryStats(measuredRuns.map((r) => r.timings.readbackTimeMs)),
    totalTimeMs: computeSummaryStats(measuredRuns.map((r) => r.timings.totalTimeMs)),
  };

  const consistency = evaluateRunConsistency(measuredRuns);

  return {
    experimentId,
    startedAtIso,
    completedAtIso,
    config: { ...config },
    deviceInfo: snapshotDeviceConfiguration(context),
    warmupRun,
    measuredRuns,
    stats,
    consistency,
  };
}
