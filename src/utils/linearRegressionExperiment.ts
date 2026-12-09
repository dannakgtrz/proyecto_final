// Motor experimental de Regresión Lineal Vectorizada (Descenso de Gradiente) en WebGPU.
// Separa estrictamente las fases de tiempo (Inicialización, Transferencia, Ejecución GPU,
// Recuperación y Tiempo Total), utiliza sincronización real con la cola GPU, evalúa
// GPU timestamp-query si está disponible y libera todos los recursos en bloque finally.

import shaderCode from "../shaders/linearRegressionGD.wgsl?raw";
import type {
  CoefficientComparison,
  DeviceConfigurationSnapshot,
  DeviceMemoryLimits,
  ExperimentConfig,
  ExperimentRunType,
  MathValidationCase,
  MathValidationCaseResult,
  ModelQualityMetrics,
  PredictionSample,
  ResidualSummary,
  SingleRunResult,
  SyntheticDataset,
  TimingBreakdown,
} from "../types/experiments";
import type { WebGPUContext } from "../types/webgpu";
import {
  computeRowBlocks,
  estimateExperimentMemory,
  GD_WORKGROUP_SIZE,
  generateSyntheticDataset,
  resolveWorkgroupSize,
  SAMPLE_PREDICTIONS_READBACK,
  validateExperimentConfig,
} from "./syntheticDataset";
import { initializeWebGPU } from "./webgpuDevice";
import { readAdapterDescription } from "./webgpuInfo";

const PARAMS_BYTE_LENGTH = 32; // 8 valores de 32 bits (alineado a 16 bytes)
const METRICS_STATE_FIELDS = 12;
const METRICS_STATE_BYTE_LENGTH = METRICS_STATE_FIELDS * 4; // 48 bytes

interface CompiledGDPipelines {
  bindGroupLayout: GPUBindGroupLayout;
  forwardAndResiduals: GPUComputePipeline;
  reduceGradientsAndLoss: GPUComputePipeline;
  updateWeightsAndRecordLoss: GPUComputePipeline;
  evalReduceY: GPUComputePipeline;
  evalComputeMeanY: GPUComputePipeline;
  evalReduceFinalStats: GPUComputePipeline;
  evalFinalizeMetrics: GPUComputePipeline;
}

// Caché de pipelines por GPUDevice para evitar mezclar compilación de shaders
// en las repeticiones medidas, liberándose automáticamente si el dispositivo cambia.
// La clave interna es el tamaño de workgroup (constante `override` WGSL).
const pipelineCache = new WeakMap<GPUDevice, Map<number, CompiledGDPipelines>>();

/**
 * Extrae los límites relevantes del GPUDevice activo para validación previa.
 */
export function readDeviceMemoryLimits(device: GPUDevice): DeviceMemoryLimits {
  return {
    maxBufferSize: device.limits.maxBufferSize,
    maxStorageBufferBindingSize: device.limits.maxStorageBufferBindingSize,
    maxComputeWorkgroupsPerDimension: device.limits.maxComputeWorkgroupsPerDimension,
    maxComputeInvocationsPerWorkgroup: device.limits.maxComputeInvocationsPerWorkgroup,
  };
}

/**
 * Captura una instantánea reproducible de la configuración real del dispositivo y navegador.
 */
export function snapshotDeviceConfiguration(
  context: WebGPUContext,
  workgroupSize: number = GD_WORKGROUP_SIZE,
): DeviceConfigurationSnapshot {
  const adapterInfo = readAdapterDescription(context.adapter);
  const limits = context.device.limits;
  const nav = typeof navigator !== "undefined" ? navigator : null;

  return {
    vendor: adapterInfo.vendor,
    architecture: adapterInfo.architecture,
    device: adapterInfo.device,
    description: adapterInfo.description,
    timestampQuerySupportedByAdapter: context.adapterSupportsTimestampQuery,
    timestampQueryEnabled: context.timestampQueryEnabled,
    maxBufferSize: limits.maxBufferSize,
    maxStorageBufferBindingSize: limits.maxStorageBufferBindingSize,
    maxComputeWorkgroupsPerDimension: limits.maxComputeWorkgroupsPerDimension,
    maxComputeInvocationsPerWorkgroup: limits.maxComputeInvocationsPerWorkgroup,
    workgroupSize,
    userAgent: nav?.userAgent ?? "No disponible",
    platform: nav?.platform ?? "No disponible",
    hardwareConcurrency:
      typeof nav?.hardwareConcurrency === "number" ? nav.hardwareConcurrency : null,
  };
}

/**
 * Compila de forma asíncrona el módulo WGSL y los 7 pipelines de cómputo para que
 * el tiempo real de compilación del backend (p. ej. D3D12) se mida íntegramente
 * dentro de la Fase A (Inicialización) y no se filtre hacia la Fase B.
 */
async function compileGDPipelinesAsync(
  device: GPUDevice,
  workgroupSize: number,
): Promise<CompiledGDPipelines> {
  const shaderModule = device.createShaderModule({
    label: "Stage 5 Linear Regression GD WGSL Module",
    code: shaderCode,
  });

  const bindGroupLayout = device.createBindGroupLayout({
    label: "Stage 5 GD Bind Group Layout",
    entries: [
      { binding: 0, visibility: GPUShaderStage.COMPUTE, buffer: { type: "uniform" } },
      { binding: 1, visibility: GPUShaderStage.COMPUTE, buffer: { type: "read-only-storage" } },
      { binding: 2, visibility: GPUShaderStage.COMPUTE, buffer: { type: "read-only-storage" } },
      { binding: 3, visibility: GPUShaderStage.COMPUTE, buffer: { type: "storage" } },
      { binding: 4, visibility: GPUShaderStage.COMPUTE, buffer: { type: "storage" } },
      { binding: 5, visibility: GPUShaderStage.COMPUTE, buffer: { type: "storage" } },
      { binding: 6, visibility: GPUShaderStage.COMPUTE, buffer: { type: "storage" } },
      { binding: 7, visibility: GPUShaderStage.COMPUTE, buffer: { type: "storage" } },
    ],
  });

  const pipelineLayout = device.createPipelineLayout({
    label: "Stage 5 GD Pipeline Layout",
    bindGroupLayouts: [bindGroupLayout],
  });

  const makePipelineAsync = (entryPoint: string): Promise<GPUComputePipeline> =>
    device.createComputePipelineAsync({
      label: `Stage 5 GD Pipeline: ${entryPoint}`,
      layout: pipelineLayout,
      compute: { module: shaderModule, entryPoint, constants: { WORKGROUP_SIZE: workgroupSize } },
    });

  const [
    forwardAndResiduals,
    reduceGradientsAndLoss,
    updateWeightsAndRecordLoss,
    evalReduceY,
    evalComputeMeanY,
    evalReduceFinalStats,
    evalFinalizeMetrics,
  ] = await Promise.all([
    makePipelineAsync("forwardAndResiduals"),
    makePipelineAsync("reduceGradientsAndLoss"),
    makePipelineAsync("updateWeightsAndRecordLoss"),
    makePipelineAsync("evalReduceY"),
    makePipelineAsync("evalComputeMeanY"),
    makePipelineAsync("evalReduceFinalStats"),
    makePipelineAsync("evalFinalizeMetrics"),
  ]);

  return {
    bindGroupLayout,
    forwardAndResiduals,
    reduceGradientsAndLoss,
    updateWeightsAndRecordLoss,
    evalReduceY,
    evalComputeMeanY,
    evalReduceFinalStats,
    evalFinalizeMetrics,
  };
}

/**
 * Determina el tamaño de lote de épocas por envío a la cola GPU para evitar
 * tiempos de ejecución continuos superiores al límite TDR de Windows (~2 s).
 */
function computeEpochsPerSubmission(sampleCount: number, featureCount: number): number {
  const elements = sampleCount * featureCount;
  if (elements >= 20_000_000) return 5;
  if (elements >= 5_000_000) return 10;
  if (elements >= 500_000) return 25;
  return 50;
}

/**
 * Construye el Uniform Buffer de parámetros (32 bytes).
 */
function buildParamsBufferData(
  sampleCount: number,
  featureCount: number,
  rowBlocks: number,
  epochs: number,
  learningRate: number,
): ArrayBuffer {
  const buffer = new ArrayBuffer(PARAMS_BYTE_LENGTH);
  const u32 = new Uint32Array(buffer);
  const f32 = new Float32Array(buffer);
  u32[0] = sampleCount;
  u32[1] = featureCount;
  u32[2] = rowBlocks;
  u32[3] = epochs;
  f32[4] = learningRate;
  u32[5] = 0;
  u32[6] = 0;
  u32[7] = 0;
  return buffer;
}

/**
 * Construye el reporte completo de calidad matemática del modelo a partir
 * de los resultados recuperados de la GPU.
 */
function buildQualityMetrics(
  dataset: SyntheticDataset,
  estimatedCoefficients: Float32Array,
  lossHistory: Float32Array,
  rawMetrics: Float32Array,
  rawSampleResiduals: Float32Array,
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

  // Índices en MetricsState (48 bytes = 12 valores de 32 bits):
  // [4]=finalSse, [5]=finalSumRes, [6]=finalSumY, [7]=finalSst,
  // [8]=finalMse, [9]=finalR2, [10]=finalMeanY, [11]=finalMeanRes
  const finalMse = rawMetrics[8];
  const finalR2 = rawMetrics[9];
  const finalMeanRes = rawMetrics[11];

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

  // Muestra determinista de predicciones y residuales (primeras M observaciones).
  // En GPU guardamos e_i = ŷ_i - y_i, por lo que ŷ_i = y_i + e_i y r_i = y_i - ŷ_i = -e_i.
  const predictionsSample: PredictionSample[] = [];
  let sampleMin = Number.POSITIVE_INFINITY;
  let sampleMax = Number.NEGATIVE_INFINITY;
  let sampleMaxAbs = 0;

  for (let i = 0; i < rawSampleResiduals.length; i++) {
    const e = rawSampleResiduals[i];
    const actualY = dataset.y[i];
    const predictedY = actualY + e;
    const residual = -e;
    if (residual < sampleMin) sampleMin = residual;
    if (residual > sampleMax) sampleMax = residual;
    if (Math.abs(residual) > sampleMaxAbs) sampleMaxAbs = Math.abs(residual);

    predictionsSample.push({
      sampleIndex: i,
      firstFeatureX: dataset.x[i], // Columna 0 en layout column-major: x[0 * N + i]
      actualY,
      predictedY,
      residual,
    });
  }

  // Varianza exacta de residuales sobre las N muestras: Var(r) = E[r²] - (E[r])² = MSE - meanRes²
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

export interface RunExperimentOptions {
  experimentId: string;
  runType: ExperimentRunType;
  repetitionNumber: number;
  forceRecompilePipelines?: boolean;
  webgpuContext?: WebGPUContext;
}

/**
 * Ejecuta una corrida completa e instrumentada de regresión lineal vectorizada
 * por descenso de gradiente en WebGPU, separando las fases A–E y liberando
 * todos los recursos de VRAM al concluir.
 */
export async function runSingleLinearRegressionExperiment(
  dataset: SyntheticDataset,
  config: ExperimentConfig,
  options: RunExperimentOptions,
): Promise<SingleRunResult> {
  const configErrors = validateExperimentConfig(config);
  if (configErrors.length > 0) {
    throw new Error(configErrors.join(" "));
  }
  if (dataset.sampleCount !== config.sampleCount || dataset.featureCount !== config.featureCount) {
    throw new Error(
      "El dataset generado no coincide con las dimensiones (N, D) de la configuración seleccionada.",
    );
  }

  const timestampIso = new Date().toISOString();
  const n = config.sampleCount;
  const d = config.featureCount;
  const epochs = config.epochs;
  const workgroupSize = resolveWorkgroupSize(config);
  const rowBlocks = computeRowBlocks(n, workgroupSize);
  const sampleReadCount = Math.min(n, SAMPLE_PREDICTIONS_READBACK);

  const buffersToDestroy: GPUBuffer[] = [];
  let querySetToDestroy: GPUQuerySet | null = null;

  const wallStart = performance.now();

  // ==========================================================================
  // FASE A: INICIALIZACIÓN (entorno WebGPU, compilación WGSL/pipelines, buffers)
  // ==========================================================================
  const initStart = performance.now();

  let context: WebGPUContext;
  if (options.webgpuContext) {
    context = options.webgpuContext;
  } else {
    const initRes = await initializeWebGPU();
    if (!initRes.ok) {
      throw new Error(`WebGPU no disponible: ${initRes.message}`);
    }
    context = initRes.context;
  }

  const device = context.device;
  const deviceLimits = readDeviceMemoryLimits(device);
  const memEstimate = estimateExperimentMemory(config, deviceLimits);
  if (memEstimate.exceedsDeviceLimits) {
    throw new Error(memEstimate.limitErrors.join(" "));
  }

  // Activamos scopes de error para capturar cualquier fallo de validación o VRAM.
  device.pushErrorScope("out-of-memory");
  device.pushErrorScope("validation");
  let errorScopesActive = true;

  try {
    let devicePipelines = pipelineCache.get(device);
    if (!devicePipelines) {
      devicePipelines = new Map<number, CompiledGDPipelines>();
      pipelineCache.set(device, devicePipelines);
    }
    let pipelines = options.forceRecompilePipelines
      ? undefined
      : devicePipelines.get(workgroupSize);
    let pipelinesCompiledCold = false;
    let coldPipelineCompileMs = 0;

    if (!pipelines) {
      const compileStart = performance.now();
      pipelines = await compileGDPipelinesAsync(device, workgroupSize);
      coldPipelineCompileMs = performance.now() - compileStart;
      pipelinesCompiledCold = true;
      devicePipelines.set(workgroupSize, pipelines);
    }

    const createTrackedBuffer = (descriptor: GPUBufferDescriptor): GPUBuffer => {
      const buf = device.createBuffer(descriptor);
      buffersToDestroy.push(buf);
      return buf;
    };

    const weightsByteLength = (d + 1) * Float32Array.BYTES_PER_ELEMENT;
    const partialByteLength = rowBlocks * (d + 2) * Float32Array.BYTES_PER_ELEMENT;
    const lossHistoryByteLength = epochs * Float32Array.BYTES_PER_ELEMENT;
    const sampleReadByteLength = sampleReadCount * Float32Array.BYTES_PER_ELEMENT;

    const paramsBuffer = createTrackedBuffer({
      label: "Stage 5 Params Uniform",
      size: PARAMS_BYTE_LENGTH,
      usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST,
    });

    const bufferX = createTrackedBuffer({
      label: "Stage 5 Matrix X (column-major)",
      size: dataset.x.byteLength,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
    });

    const bufferY = createTrackedBuffer({
      label: "Stage 5 Vector Y",
      size: dataset.y.byteLength,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
    });

    const bufferWeights = createTrackedBuffer({
      label: "Stage 5 Weights [β₀..β_D]",
      size: weightsByteLength,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST | GPUBufferUsage.COPY_SRC,
    });

    const bufferResiduals = createTrackedBuffer({
      label: "Stage 5 Residuals (ŷ - y)",
      size: dataset.y.byteLength,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });

    const bufferPartialSums = createTrackedBuffer({
      label: "Stage 5 Partial Reductions",
      size: partialByteLength,
      usage: GPUBufferUsage.STORAGE,
    });

    const bufferLossHistory = createTrackedBuffer({
      label: "Stage 5 Loss History (MSE/epoch)",
      size: lossHistoryByteLength,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
    });

    const bufferMetricsState = createTrackedBuffer({
      label: "Stage 5 Metrics & Epoch State",
      size: METRICS_STATE_BYTE_LENGTH,
      usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST | GPUBufferUsage.COPY_SRC,
    });

    // Staging buffers pequeños para Fase D (recuperación GPU → CPU).
    const stagingWeights = createTrackedBuffer({
      label: "Stage 5 Staging Weights",
      size: weightsByteLength,
      usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });

    const stagingLoss = createTrackedBuffer({
      label: "Stage 5 Staging Loss History",
      size: lossHistoryByteLength,
      usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });

    const stagingMetrics = createTrackedBuffer({
      label: "Stage 5 Staging Metrics",
      size: METRICS_STATE_BYTE_LENGTH,
      usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });

    const stagingSampleResiduals = createTrackedBuffer({
      label: "Stage 5 Staging Sample Residuals",
      size: sampleReadByteLength,
      usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
    });

    const bindGroup = device.createBindGroup({
      label: "Stage 5 GD Bind Group",
      layout: pipelines.bindGroupLayout,
      entries: [
        { binding: 0, resource: { buffer: paramsBuffer } },
        { binding: 1, resource: { buffer: bufferX } },
        { binding: 2, resource: { buffer: bufferY } },
        { binding: 3, resource: { buffer: bufferWeights } },
        { binding: 4, resource: { buffer: bufferResiduals } },
        { binding: 5, resource: { buffer: bufferPartialSums } },
        { binding: 6, resource: { buffer: bufferLossHistory } },
        { binding: 7, resource: { buffer: bufferMetricsState } },
      ],
    });

    // Preparación opcional de GPUQuerySet para timestamps de GPU si el dispositivo lo soporta.
    const epochsPerChunk = computeEpochsPerSubmission(n, d);
    const numTrainChunks = Math.ceil(epochs / epochsPerChunk);
    const totalTimestampPairs = numTrainChunks + 1; // +1 para evaluación final
    const queryCount = totalTimestampPairs * 2;
    const canUseTimestamps = context.timestampQueryEnabled && queryCount <= 4096;

    let timestampResolveBuffer: GPUBuffer | null = null;
    let timestampStagingBuffer: GPUBuffer | null = null;

    if (canUseTimestamps) {
      querySetToDestroy = device.createQuerySet({
        label: "Stage 5 GPU Timestamps QuerySet",
        type: "timestamp",
        count: queryCount,
      });
      const tsByteLength = queryCount * BigUint64Array.BYTES_PER_ELEMENT;
      timestampResolveBuffer = createTrackedBuffer({
        label: "Stage 5 Timestamp Resolve Buffer",
        size: tsByteLength,
        usage: GPUBufferUsage.QUERY_RESOLVE | GPUBufferUsage.COPY_SRC,
      });
      timestampStagingBuffer = createTrackedBuffer({
        label: "Stage 5 Timestamp Staging Buffer",
        size: tsByteLength,
        usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
      });
    }

    const initTimeMs = performance.now() - initStart;

    // ==========================================================================
    // FASE B: TRANSFERENCIA DE DATOS CPU → GPU
    // Incluye: escritura de params, matriz X, vector Y, pesos iniciales (0)
    // y estado inicial mediante writeBuffer(), sincronizando con onSubmittedWorkDone().
    // ==========================================================================
    const transferStart = performance.now();

    const paramsData = buildParamsBufferData(n, d, rowBlocks, epochs, config.learningRate);
    const initialWeights = new Float32Array(d + 1); // inicializados en 0.0
    const initialMetricsState = new Uint32Array(METRICS_STATE_FIELDS); // todos en 0

    device.queue.writeBuffer(paramsBuffer, 0, paramsData);
    device.queue.writeBuffer(bufferX, 0, dataset.x);
    device.queue.writeBuffer(bufferY, 0, dataset.y);
    device.queue.writeBuffer(bufferWeights, 0, initialWeights);
    device.queue.writeBuffer(bufferMetricsState, 0, initialMetricsState);

    // Sincronización explícita: garantiza que todas las cargas CPU → GPU concluyeron
    // antes de iniciar el cronómetro de la Fase C (ejecución en GPU).
    await device.queue.onSubmittedWorkDone();
    const transferTimeMs = performance.now() - transferStart;

    // ==========================================================================
    // FASE C: EJECUCIÓN EN GPU (E épocas de descenso de gradiente + evaluación final)
    // ==========================================================================
    const gpuExecStart = performance.now();

    for (let chunkIdx = 0; chunkIdx < numTrainChunks; chunkIdx++) {
      const startEpoch = chunkIdx * epochsPerChunk;
      const endEpoch = Math.min(epochs, startEpoch + epochsPerChunk);
      const encoder = device.createCommandEncoder({
        label: `Stage 5 Train Chunk ${chunkIdx + 1}/${numTrainChunks}`,
      });

      for (let ep = startEpoch; ep < endEpoch; ep++) {
        const isFirstPassOfChunk = ep === startEpoch;
        const isLastEpochOfChunk = ep === endEpoch - 1;

        // Pase 1: Forward y error (ŷ - y)
        const p1Desc: GPUComputePassDescriptor = { label: `Epoch ${ep} Forward` };
        if (canUseTimestamps && querySetToDestroy && isFirstPassOfChunk) {
          p1Desc.timestampWrites = {
            querySet: querySetToDestroy,
            beginningOfPassWriteIndex: chunkIdx * 2,
          };
        }
        const pass1 = encoder.beginComputePass(p1Desc);
        pass1.setPipeline(pipelines.forwardAndResiduals);
        pass1.setBindGroup(0, bindGroup);
        pass1.dispatchWorkgroups(rowBlocks, 1, 1);
        pass1.end();

        // Pase 2: Reducción paralela de gradientes y suma de cuadrados del error
        const pass2 = encoder.beginComputePass({ label: `Epoch ${ep} Reduce Gradients` });
        pass2.setPipeline(pipelines.reduceGradientsAndLoss);
        pass2.setBindGroup(0, bindGroup);
        pass2.dispatchWorkgroups(rowBlocks, d + 2, 1);
        pass2.end();

        // Pase 3: Consolidación, actualización de pesos y registro de MSE en lossHistory
        const p3Desc: GPUComputePassDescriptor = { label: `Epoch ${ep} Update Weights` };
        if (canUseTimestamps && querySetToDestroy && isLastEpochOfChunk) {
          p3Desc.timestampWrites = {
            querySet: querySetToDestroy,
            endOfPassWriteIndex: chunkIdx * 2 + 1,
          };
        }
        const pass3 = encoder.beginComputePass(p3Desc);
        pass3.setPipeline(pipelines.updateWeightsAndRecordLoss);
        pass3.setBindGroup(0, bindGroup);
        pass3.dispatchWorkgroups(d + 2, 1, 1);
        pass3.end();
      }

      device.queue.submit([encoder.finish()]);
    }

    // Bloque de evaluación final con los pesos actualizados de la última época.
    const evalEncoder = device.createCommandEncoder({ label: "Stage 5 Final Evaluation" });
    const evalTsBase = numTrainChunks * 2;

    const evalForwardDesc: GPUComputePassDescriptor = { label: "Eval Forward Final" };
    if (canUseTimestamps && querySetToDestroy) {
      evalForwardDesc.timestampWrites = {
        querySet: querySetToDestroy,
        beginningOfPassWriteIndex: evalTsBase,
      };
    }
    const evalForward = evalEncoder.beginComputePass(evalForwardDesc);
    evalForward.setPipeline(pipelines.forwardAndResiduals);
    evalForward.setBindGroup(0, bindGroup);
    evalForward.dispatchWorkgroups(rowBlocks, 1, 1);
    evalForward.end();

    const evalRedY = evalEncoder.beginComputePass({ label: "Eval Reduce Y" });
    evalRedY.setPipeline(pipelines.evalReduceY);
    evalRedY.setBindGroup(0, bindGroup);
    evalRedY.dispatchWorkgroups(rowBlocks, 1, 1);
    evalRedY.end();

    const evalMeanY = evalEncoder.beginComputePass({ label: "Eval Compute Mean Y" });
    evalMeanY.setPipeline(pipelines.evalComputeMeanY);
    evalMeanY.setBindGroup(0, bindGroup);
    evalMeanY.dispatchWorkgroups(1, 1, 1);
    evalMeanY.end();

    const evalStats = evalEncoder.beginComputePass({ label: "Eval Reduce Final Stats" });
    evalStats.setPipeline(pipelines.evalReduceFinalStats);
    evalStats.setBindGroup(0, bindGroup);
    evalStats.dispatchWorkgroups(rowBlocks, 1, 1);
    evalStats.end();

    const evalFinalizeDesc: GPUComputePassDescriptor = { label: "Eval Finalize Metrics" };
    if (canUseTimestamps && querySetToDestroy) {
      evalFinalizeDesc.timestampWrites = {
        querySet: querySetToDestroy,
        endOfPassWriteIndex: evalTsBase + 1,
      };
    }
    const evalFinalize = evalEncoder.beginComputePass(evalFinalizeDesc);
    evalFinalize.setPipeline(pipelines.evalFinalizeMetrics);
    evalFinalize.setBindGroup(0, bindGroup);
    evalFinalize.dispatchWorkgroups(1, 1, 1);
    evalFinalize.end();

    if (canUseTimestamps && querySetToDestroy && timestampResolveBuffer) {
      evalEncoder.resolveQuerySet(querySetToDestroy, 0, queryCount, timestampResolveBuffer, 0);
    }

    device.queue.submit([evalEncoder.finish()]);

    // Sincronización estricta: espera a que la GPU termine físicamente todos los pases.
    await device.queue.onSubmittedWorkDone();
    const gpuExecutionTimeMs = performance.now() - gpuExecStart;

    // ==========================================================================
    // FASE D: RECUPERACIÓN DE RESULTADOS GPU → CPU
    // ==========================================================================
    const readbackStart = performance.now();

    const readbackEncoder = device.createCommandEncoder({ label: "Stage 5 Readback Copies" });
    readbackEncoder.copyBufferToBuffer(bufferWeights, 0, stagingWeights, 0, weightsByteLength);
    readbackEncoder.copyBufferToBuffer(bufferLossHistory, 0, stagingLoss, 0, lossHistoryByteLength);
    readbackEncoder.copyBufferToBuffer(
      bufferMetricsState,
      0,
      stagingMetrics,
      0,
      METRICS_STATE_BYTE_LENGTH,
    );
    readbackEncoder.copyBufferToBuffer(
      bufferResiduals,
      0,
      stagingSampleResiduals,
      0,
      sampleReadByteLength,
    );

    if (canUseTimestamps && timestampResolveBuffer && timestampStagingBuffer) {
      readbackEncoder.copyBufferToBuffer(
        timestampResolveBuffer,
        0,
        timestampStagingBuffer,
        0,
        queryCount * BigUint64Array.BYTES_PER_ELEMENT,
      );
    }

    device.queue.submit([readbackEncoder.finish()]);

    const mapPromises: Promise<void>[] = [
      stagingWeights.mapAsync(GPUMapMode.READ),
      stagingLoss.mapAsync(GPUMapMode.READ),
      stagingMetrics.mapAsync(GPUMapMode.READ),
      stagingSampleResiduals.mapAsync(GPUMapMode.READ),
    ];
    if (timestampStagingBuffer) {
      mapPromises.push(timestampStagingBuffer.mapAsync(GPUMapMode.READ));
    }
    await Promise.all(mapPromises);

    const estimatedCoefficients = new Float32Array(stagingWeights.getMappedRange().slice(0));
    stagingWeights.unmap();

    const lossHistory = new Float32Array(stagingLoss.getMappedRange().slice(0));
    stagingLoss.unmap();

    const rawMetrics = new Float32Array(stagingMetrics.getMappedRange().slice(0));
    stagingMetrics.unmap();

    const rawSampleResiduals = new Float32Array(stagingSampleResiduals.getMappedRange().slice(0));
    stagingSampleResiduals.unmap();

    let rawTimestamps: BigUint64Array | null = null;
    if (timestampStagingBuffer) {
      rawTimestamps = new BigUint64Array(timestampStagingBuffer.getMappedRange().slice(0));
      timestampStagingBuffer.unmap();
    }

    const readbackTimeMs = performance.now() - readbackStart;
    const wallClockTotalMs = performance.now() - wallStart;
    const totalTimeMs = initTimeMs + transferTimeMs + gpuExecutionTimeMs + readbackTimeMs;

    // Comprobación de errores de validación o memoria reportados por el runtime WebGPU.
    errorScopesActive = false;
    const validationErr = await device.popErrorScope();
    const oomErr = await device.popErrorScope();
    if (validationErr) {
      throw new Error(`Error de validación WebGPU: ${validationErr.message}`);
    }
    if (oomErr) {
      throw new Error(`Memoria GPU insuficiente (Out-of-Memory): ${oomErr.message}`);
    }

    // Procesamiento de timestamps GPU si estuvieron disponibles.
    let gpuTimestampMs: number | null = null;
    let gpuTimestampNote: string;

    if (rawTimestamps && canUseTimestamps) {
      let totalNs = 0n;
      let validPairs = 0;
      for (let pair = 0; pair < totalTimestampPairs; pair++) {
        const t0 = rawTimestamps[pair * 2];
        const t1 = rawTimestamps[pair * 2 + 1];
        if (t1 >= t0) {
          totalNs += t1 - t0;
          validPairs++;
        }
      }
      if (validPairs === totalTimestampPairs) {
        gpuTimestampMs = Number(totalNs) / 1_000_000;
        gpuTimestampNote =
          "Activo (GPUQuerySet). Nota metodológica: los navegadores cuantizan los timestamps WebGPU (típicamente a 100 µs) por seguridad, por lo que ejecuciones muy cortas pueden redondearse a 0.00 ms.";
      } else {
        gpuTimestampNote =
          "timestamp-query activo, pero los contadores no fueron monótonos entre envíos; se omite el valor.";
      }
    } else if (!context.adapterSupportsTimestampQuery) {
      gpuTimestampNote =
        "No disponible: el adaptador GPU o navegador no expone la característica opcional timestamp-query.";
    } else if (!context.timestampQueryEnabled) {
      gpuTimestampNote =
        "El adaptador reporta timestamp-query, pero no quedó activa en el dispositivo WebGPU.";
    } else {
      gpuTimestampNote =
        "Omitido en esta corrida porque el número de consultas superó el límite de 4,096 del QuerySet.";
    }

    const timings: TimingBreakdown = {
      initTimeMs,
      pipelinesCompiledCold,
      coldPipelineCompileMs,
      transferTimeMs,
      gpuExecutionTimeMs,
      gpuTimestampMs,
      gpuTimestampNote,
      readbackTimeMs,
      totalTimeMs,
      wallClockTotalMs,
    };

    const metrics = buildQualityMetrics(
      dataset,
      estimatedCoefficients,
      lossHistory,
      rawMetrics,
      rawSampleResiduals,
    );

    return {
      experimentId: options.experimentId,
      timestampIso,
      runType: options.runType,
      repetitionNumber: options.repetitionNumber,
      config: { ...config },
      deviceInfo: snapshotDeviceConfiguration(context, workgroupSize),
      workgroupSize,
      rowBlocks,
      metrics,
      timings,
    };
  } catch (error) {
    // Vacía los scopes de error pendientes para dejar el dispositivo en estado limpio.
    if (errorScopesActive) {
      errorScopesActive = false;
      await device.popErrorScope().catch(() => null);
      await device.popErrorScope().catch(() => null);
    }
    throw error;
  } finally {
    // Liberación explícita de todos los recursos de VRAM (cero fugas en ejecuciones repetidas).
    for (const buf of buffersToDestroy) {
      buf.destroy();
    }
    if (querySetToDestroy) {
      querySetToDestroy.destroy();
    }
  }
}

/**
 * Ejecuta la batería de pruebas de validación matemática (Sección 3)
 * sobre datasets sintéticos controlados con coeficientes conocidos.
 */
export async function runMathValidationSuite(
  cases: MathValidationCase[],
): Promise<MathValidationCaseResult[]> {
  const initRes = await initializeWebGPU();
  if (!initRes.ok) {
    throw new Error(`WebGPU no disponible: ${initRes.message}`);
  }
  const context = initRes.context;
  const deviceLimits = readDeviceMemoryLimits(context.device);
  const results: MathValidationCaseResult[] = [];

  for (const testCase of cases) {
    const dataset = generateSyntheticDataset(testCase.config, deviceLimits);
    const run = await runSingleLinearRegressionExperiment(dataset, testCase.config, {
      experimentId: `val_${testCase.id}_${Date.now()}`,
      runType: "single",
      repetitionNumber: 0,
      webgpuContext: context,
    });

    const failureReasons: string[] = [];
    if (!run.metrics.isNumericallyStable) {
      failureReasons.push("El entrenamiento presentó inestabilidad numérica (NaN/Infinity).");
    }
    if (run.metrics.maxCoefficientError > testCase.maxCoefErrorTolerance) {
      failureReasons.push(
        `Error máximo de coeficientes (${run.metrics.maxCoefficientError.toExponential(2)}) > tolerancia (${testCase.maxCoefErrorTolerance.toExponential(2)}).`,
      );
    }
    if (
      testCase.maxMseTolerance !== null &&
      run.metrics.mse > testCase.maxMseTolerance
    ) {
      failureReasons.push(
        `MSE (${run.metrics.mse.toExponential(2)}) > tolerancia (${testCase.maxMseTolerance.toExponential(2)}).`,
      );
    }
    if (run.metrics.r2 < testCase.minR2Threshold) {
      failureReasons.push(
        `R² (${run.metrics.r2.toFixed(6)}) < umbral esperado (${testCase.minR2Threshold}).`,
      );
    }

    results.push({
      testCase,
      passed: failureReasons.length === 0,
      failureReasons,
      run,
    });
  }

  return results;
}
