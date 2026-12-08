// Implementación equivalente de Regresión Lineal Múltiple con Descenso de Gradiente
// por Lotes (Batch Gradient Descent) utilizando TensorFlow.js (CPU, WebGL, WebGPU).
//
// Equivalencia metodológica garantizada con la Etapa 5 (WebGPU nativo WGSL):
// - Reutiliza exactamente el mismo SyntheticDataset (X column-major, Y, semilla, coeficientes).
// - Vista directa X^T de forma [D, N] sin copiar ni transponer la matriz en CPU.
// - Inicialización idéntica: β₀ = 0, β₁..β_D = 0 en precisión Float32.
// - Misma pérdida MSE = (1/N) Σ (ŷᵢ - yᵢ)² y mismas actualizaciones:
//     β₀ ← β₀ - η · (2/N) Σ eᵢ,   β ← β - η · (2/N) X^T e.
// - Evaluación final centrada de MSE y R² con los pesos finales.
// - Control estricto de memoria de tensores (tf.tidy + dispose en finally + delta de tensores).

import * as tf from "@tensorflow/tfjs-core";

import {
  IMPLEMENTATION_CATALOG,
  type ComparisonRunRecord,
  type ComparisonTimingBreakdown,
  type ImplementationId,
  type TfjsBackendName,
} from "../types/comparison";
import type {
  CoefficientComparison,
  ExperimentConfig,
  ExperimentRunType,
  ModelQualityMetrics,
  PredictionSample,
  ResidualSummary,
  SyntheticDataset,
} from "../types/experiments";
import { SAMPLE_PREDICTIONS_READBACK, validateExperimentConfig } from "./syntheticDataset";
import {
  activateTfjsBackend,
  drainTfjsBackend,
  flushWebGLQueueIfActive,
  getTfjsVersion,
  readTfjsMemorySnapshot,
} from "./tfjsBackends";

function backendToImplementationId(backend: TfjsBackendName): ImplementationId {
  if (backend === "cpu") return "tfjs-cpu";
  if (backend === "webgl") return "tfjs-webgl";
  return "tfjs-webgpu";
}

function getPhaseSeparationNote(backend: TfjsBackendName): string {
  if (backend === "cpu") {
    return "Backend CPU opera en RAM (sin transferencia CPU→GPU). Preparación crea tensores en memoria JS; entrenamiento se ejecuta de forma síncrona en el hilo principal.";
  }
  if (backend === "webgl") {
    return "TensorFlow.js WebGL sube texturas de forma diferida al primer kernel (transferencia CPU→GPU acoplada al entrenamiento). Sincronizado al cierre mediante gl.finish() y lectura dependiente de 1 escalar (finalMse).";
  }
  return "TensorFlow.js WebGPU sube buffers de forma diferida al primer cómputo (transferencia CPU→GPU acoplada al entrenamiento). Sincronizado al cierre mediante device.queue.onSubmittedWorkDone().";
}

/**
 * Construye el mismo objeto ModelQualityMetrics que el motor WebGPU nativo
 * para que las métricas sean 100% comparables en estructura y definición.
 */
function buildTfjsQualityMetrics(
  dataset: SyntheticDataset,
  estimatedCoefficients: Float32Array,
  lossHistory: Float32Array,
  finalMse: number,
  finalR2: number,
  finalMeanRes: number,
  rawSampleErr: Float32Array,
): ModelQualityMetrics {
  const trueCoefficients = dataset.trueCoefficients;
  const paramCount = trueCoefficients.length;

  const coefficientComparisons: CoefficientComparison[] = [];
  let maxCoefError = 0;
  let sumAbsCoefError = 0;
  let sumSqCoefError = 0;
  let allWeightsFinite = true;

  for (let k = 0; k < paramCount; k++) {
    const trueVal = trueCoefficients[k];
    const estVal = estimatedCoefficients[k];
    if (!Number.isFinite(estVal)) {
      allWeightsFinite = false;
    }
    const absErr = Math.abs(estVal - trueVal);
    const relErr = Math.abs(trueVal) > 1e-12 ? absErr / Math.abs(trueVal) : null;

    if (absErr > maxCoefError) maxCoefError = absErr;
    sumAbsCoefError += absErr;
    sumSqCoefError += absErr * absErr;

    coefficientComparisons.push({
      index: k,
      label: k === 0 ? "β₀ (intercepto)" : `β${k}`,
      trueValue: trueVal,
      estimatedValue: estVal,
      absoluteError: absErr,
      relativeError: relErr,
    });
  }

  const maeCoefficientError = sumAbsCoefError / paramCount;
  const rmseCoefficientError = Math.sqrt(sumSqCoefError / paramCount);

  const initialMse = lossHistory.length > 0 ? lossHistory[0] : finalMse;
  const lossReductionRatio =
    Number.isFinite(initialMse) && initialMse > 0 && Number.isFinite(finalMse)
      ? (initialMse - finalMse) / initialMse
      : 0;

  let allLossFinite = true;
  for (let ep = 0; ep < lossHistory.length; ep++) {
    if (!Number.isFinite(lossHistory[ep])) {
      allLossFinite = false;
      break;
    }
  }

  const isNumericallyStable =
    allWeightsFinite &&
    allLossFinite &&
    Number.isFinite(finalMse) &&
    Number.isFinite(finalR2) &&
    finalMse < 1e20;

  const converged =
    isNumericallyStable &&
    (initialMse === 0 ? finalMse === 0 : finalMse <= initialMse * 1.0001);

  const predictionsSample: PredictionSample[] = [];
  let sampleMin = Number.POSITIVE_INFINITY;
  let sampleMax = Number.NEGATIVE_INFINITY;
  let sampleMaxAbs = 0;

  for (let i = 0; i < rawSampleErr.length; i++) {
    const e = rawSampleErr[i]; // e = ŷ - y
    const actualY = dataset.y[i];
    const predictedY = actualY + e;
    const residual = -e; // r = y - ŷ
    if (residual < sampleMin) sampleMin = residual;
    if (residual > sampleMax) sampleMax = residual;
    if (Math.abs(residual) > sampleMaxAbs) sampleMaxAbs = Math.abs(residual);

    predictionsSample.push({
      sampleIndex: i,
      firstFeatureX: dataset.x[i],
      actualY,
      predictedY,
      residual,
    });
  }

  const resVariance = Math.max(0, finalMse - finalMeanRes * finalMeanRes);
  const residualSummary: ResidualSummary = {
    mean: finalMeanRes,
    std: Math.sqrt(resVariance),
    sampleMin: predictionsSample.length > 0 ? sampleMin : 0,
    sampleMax: predictionsSample.length > 0 ? sampleMax : 0,
    sampleMaxAbs,
    sampleCountShown: predictionsSample.length,
  };

  return {
    mse: finalMse,
    rmse: Math.sqrt(Math.max(0, finalMse)),
    r2: finalR2,
    initialMse,
    finalMse,
    lossReductionRatio,
    isNumericallyStable,
    converged,
    estimatedCoefficients,
    trueCoefficients,
    coefficientComparisons,
    maxCoefficientError: maxCoefError,
    maeCoefficientError,
    rmseCoefficientError,
    lossHistory,
    predictionsSample,
    residualSummary,
  };
}

export interface RunTfjsExperimentOptions {
  experimentId: string;
  backend: TfjsBackendName;
  executionOrder: number;
  runType: ExperimentRunType;
  repetitionNumber: number;
  isColdRun: boolean;
}

/**
 * Ejecuta una corrida completa e instrumentada de regresión lineal multivariable
 * en TensorFlow.js sobre el backend especificado, garantizando liberación total
 * de tensores y sincronización real antes de detener el cronómetro de entrenamiento.
 */
export async function runSingleTfjsLinearRegression(
  dataset: SyntheticDataset,
  config: ExperimentConfig,
  options: RunTfjsExperimentOptions,
): Promise<ComparisonRunRecord> {
  const configErrors = validateExperimentConfig(config);
  if (configErrors.length > 0) {
    throw new Error(configErrors.join(" "));
  }
  if (dataset.sampleCount !== config.sampleCount || dataset.featureCount !== config.featureCount) {
    throw new Error(
      "El dataset proporcionado no coincide con las dimensiones (N, D) de la configuración.",
    );
  }

  const timestampIso = new Date().toISOString();
  const n = config.sampleCount;
  const d = config.featureCount;
  const epochs = config.epochs;
  const sampleReadCount = Math.min(n, SAMPLE_PREDICTIONS_READBACK);
  const implId = backendToImplementationId(options.backend);
  const descriptor = IMPLEMENTATION_CATALOG[implId];

  const wallStart = performance.now();

  // ==========================================================================
  // FASE 1: INICIALIZACIÓN / ACTIVACIÓN DEL BACKEND
  // ==========================================================================
  const activation = await activateTfjsBackend(options.backend);
  if (!activation.ok || activation.activeBackend !== options.backend) {
    throw new Error(
      activation.error ??
        `No se pudo verificar el backend activo "${options.backend}" en TensorFlow.js.`,
    );
  }
  // Drena cualquier trabajo previo pendiente en este backend antes de iniciar la medición de datos/cómputo.
  await drainTfjsBackend(options.backend);
  const initTimeMs = performance.now() - wallStart;
  const memBefore = readTfjsMemorySnapshot();

  // Referencias a todos los tensores persistentes fuera de tf.tidy para dispose() garantizado.
  let xT: tf.Tensor2D | null = null;
  let yCol: tf.Tensor2D | null = null;
  let w: tf.Tensor2D | null = null;
  let b: tf.Scalar | null = null;
  let twoOverN: tf.Scalar | null = null;
  let twoScalar: tf.Scalar | null = null;
  let lrScalar: tf.Scalar | null = null;
  const lossTensors: tf.Scalar[] = [];
  let lossHistoryTensor: tf.Tensor1D | null = null;
  let metricsPackTensor: tf.Tensor1D | null = null;
  let sampleErrTensor: tf.Tensor1D | null = null;

  try {
    // ========================================================================
    // FASE 2: PREPARACIÓN DE DATOS (creación de tensores sobre el mismo Float32Array)
    // dataset.x tiene layout column-major X[j * N + i] ≡ X^T de forma [D, N].
    // ========================================================================
    const prepStart = performance.now();
    xT = tf.tensor2d(dataset.x, [d, n], "float32");
    yCol = tf.tensor2d(dataset.y, [n, 1], "float32");
    w = tf.zeros([d, 1], "float32");
    b = tf.scalar(0, "float32");
    twoOverN = tf.scalar(2 / n, "float32");
    twoScalar = tf.scalar(2, "float32");
    lrScalar = tf.scalar(config.learningRate, "float32");
    const dataPrepTimeMs = performance.now() - prepStart;

    // ========================================================================
    // FASE 3: ENTRENAMIENTO (E épocas de Batch Gradient Descent + evaluación final)
    // ========================================================================
    const trainStart = performance.now();

    for (let ep = 0; ep < epochs; ep++) {
      const currentW = w;
      const currentB = b;
      const stepOut = tf.tidy(() => {
        // ŷ = (X^T)^T · w + b = X · w + b  → forma [N, 1]
        const pred = tf.add(tf.matMul(xT!, currentW, true, false), currentB);
        const err = tf.sub(pred, yCol!); // e = ŷ - y
        const mseEpoch = tf.mean(tf.square(err)) as tf.Scalar;
        // ∂MSE/∂w = (2/N) · X^T · e  → forma [D, 1]
        const gradW = tf.mul(tf.matMul(xT!, err, false, false), twoOverN!);
        // ∂MSE/∂b = (2/N) · Σ e = 2 · mean(e)
        const gradB = tf.mul(tf.mean(err), twoScalar!);
        const nextW = tf.sub(currentW, tf.mul(gradW, lrScalar!)) as tf.Tensor2D;
        const nextB = tf.sub(currentB, tf.mul(gradB, lrScalar!)) as tf.Scalar;
        return { nextW, nextB, mseEpoch };
      });

      currentW.dispose();
      currentB.dispose();
      w = stepOut.nextW;
      b = stepOut.nextB;
      lossTensors.push(stepOut.mseEpoch);

      if (options.backend === "webgl" && (ep + 1) % 10 === 0) {
        flushWebGLQueueIfActive();
      }
    }

    // Evaluación final centrada (MSE, R², media de residuales y muestra de 32 errores)
    const evalOut = tf.tidy(() => {
      const finalPred = tf.add(tf.matMul(xT!, w!, true, false), b!);
      const finalErr = tf.sub(finalPred, yCol!); // e = ŷ - y
      const finalSse = tf.sum(tf.square(finalErr));
      const finalMse = tf.div(finalSse, tf.scalar(n, "float32"));
      const meanY = tf.mean(yCol!);
      const finalSst = tf.sum(tf.square(tf.sub(yCol!, meanY)));
      const finalMeanRes = tf.mean(tf.neg(finalErr));
      const stackedLoss = tf.stack(lossTensors) as tf.Tensor1D;
      const metricsPack = tf.stack([finalSse, finalSst, finalMse, finalMeanRes]) as tf.Tensor1D;
      const sampleErr = tf.reshape(
        tf.slice(finalErr, [0, 0], [sampleReadCount, 1]),
        [sampleReadCount],
      ) as tf.Tensor1D;
      return { stackedLoss, metricsPack, sampleErr };
    });

    lossHistoryTensor = evalOut.stackedLoss;
    metricsPackTensor = evalOut.metricsPack;
    sampleErrTensor = evalOut.sampleErr;

    // Sincronización estricta antes de detener el cronómetro de entrenamiento:
    // garantiza que todo el trabajo asíncrono en GPU/WebGL concluyó realmente.
    if (options.backend === "webgl") {
      // En WebGL se lee un escalar dependiente del resultado final (finalMse, 4 bytes)
      // para forzar la finalización real de toda la cadena de shaders antes de cerrar la fase.
      const syncScalar = tf.slice(metricsPackTensor, [2], [1]);
      try {
        await syncScalar.data();
      } finally {
        syncScalar.dispose();
      }
    } else if (options.backend === "webgpu") {
      await drainTfjsBackend("webgpu");
    }
    const trainingTimeMs = performance.now() - trainStart;

    // ========================================================================
    // FASE 4: RECUPERACIÓN DE RESULTADOS HACIA CPU
    // ========================================================================
    const readStart = performance.now();
    const [wRaw, bRaw, lossRaw, metricsRaw, sampleErrRaw] = await Promise.all([
      w.data(),
      b.data(),
      lossHistoryTensor.data(),
      metricsPackTensor.data(),
      sampleErrTensor.data(),
    ]);
    const readbackTimeMs = performance.now() - readStart;

    const wallClockTotalMs = performance.now() - wallStart;
    const totalTimeMs = initTimeMs + dataPrepTimeMs + trainingTimeMs + readbackTimeMs;

    // Reconstrucción de [β₀, β₁, ..., β_D]
    const estimatedCoefficients = new Float32Array(d + 1);
    estimatedCoefficients[0] = bRaw[0];
    for (let j = 0; j < d; j++) {
      estimatedCoefficients[j + 1] = wRaw[j];
    }

    const lossHistory = new Float32Array(lossRaw);
    const finalSse = metricsRaw[0];
    const finalSst = metricsRaw[1];
    const finalMse = metricsRaw[2];
    const finalMeanRes = metricsRaw[3];
    const finalR2 = finalSst > 0 ? 1 - finalSse / finalSst : 0;
    const rawSampleErr = new Float32Array(sampleErrRaw);

    const metrics = buildTfjsQualityMetrics(
      dataset,
      estimatedCoefficients,
      lossHistory,
      finalMse,
      finalR2,
      finalMeanRes,
      rawSampleErr,
    );

    const timings: ComparisonTimingBreakdown = {
      initTimeMs,
      dataPrepTimeMs,
      transferTimeMs: null,
      phaseSeparationNote: getPhaseSeparationNote(options.backend),
      trainingTimeMs,
      gpuTimestampMs: null,
      readbackTimeMs,
      totalTimeMs,
      wallClockTotalMs,
      isColdRun: options.isColdRun,
    };

    // Liberación explícita antes de medir la variación neta de tensores.
    xT.dispose();
    xT = null;
    yCol.dispose();
    yCol = null;
    w.dispose();
    w = null;
    b.dispose();
    b = null;
    twoOverN.dispose();
    twoOverN = null;
    twoScalar.dispose();
    twoScalar = null;
    lrScalar.dispose();
    lrScalar = null;
    for (const t of lossTensors) t.dispose();
    lossTensors.length = 0;
    lossHistoryTensor.dispose();
    lossHistoryTensor = null;
    metricsPackTensor.dispose();
    metricsPackTensor = null;
    sampleErrTensor.dispose();
    sampleErrTensor = null;

    const memAfter = readTfjsMemorySnapshot();
    const nav = typeof navigator !== "undefined" ? navigator : null;

    return {
      experimentId: options.experimentId,
      timestampIso,
      executionOrder: options.executionOrder,
      implementation: implId,
      framework: descriptor.framework,
      backendRequested: options.backend,
      backendActive: activation.activeBackend,
      runType: options.runType,
      repetitionNumber: options.repetitionNumber,
      config: { ...config },
      metrics,
      timings,
      tensorCountDelta: memAfter.numTensors - memBefore.numTensors,
      tensorBytesDelta: memAfter.numBytes - memBefore.numBytes,
      tfjsVersion: getTfjsVersion(),
      deviceInfo: null,
      userAgent: nav?.userAgent ?? "No disponible",
      hardwareConcurrency:
        typeof nav?.hardwareConcurrency === "number" ? nav.hardwareConcurrency : null,
    };
  } finally {
    // Seguridad en caso de excepción: libera cualquier tensor que haya quedado vivo.
    xT?.dispose();
    yCol?.dispose();
    w?.dispose();
    b?.dispose();
    twoOverN?.dispose();
    twoScalar?.dispose();
    lrScalar?.dispose();
    for (const t of lossTensors) {
      t.dispose();
    }
    lossHistoryTensor?.dispose();
    metricsPackTensor?.dispose();
    sampleErrTensor?.dispose();
  }
}
