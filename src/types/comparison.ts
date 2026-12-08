// Tipos de datos para la Etapa 6: Integración de TensorFlow.js y
// Comparación Experimental frente a WebGPU nativo.

import type {
  DeviceConfigurationSnapshot,
  ExperimentConfig,
  ExperimentRunType,
  MetricSummaryStats,
  ModelQualityMetrics,
} from "./experiments";

export type TfjsBackendName = "cpu" | "webgl" | "webgpu";

export type ImplementationId =
  | "webgpu-native"
  | "tfjs-cpu"
  | "tfjs-webgl"
  | "tfjs-webgpu";

export interface ImplementationDescriptor {
  id: ImplementationId;
  framework: "WebGPU nativo" | "TensorFlow.js";
  backendLabel: string;
  tfjsBackend: TfjsBackendName | null;
}

export const IMPLEMENTATION_CATALOG: Record<ImplementationId, ImplementationDescriptor> = {
  "webgpu-native": {
    id: "webgpu-native",
    framework: "WebGPU nativo",
    backendLabel: "webgpu (WGSL)",
    tfjsBackend: null,
  },
  "tfjs-cpu": {
    id: "tfjs-cpu",
    framework: "TensorFlow.js",
    backendLabel: "cpu",
    tfjsBackend: "cpu",
  },
  "tfjs-webgl": {
    id: "tfjs-webgl",
    framework: "TensorFlow.js",
    backendLabel: "webgl",
    tfjsBackend: "webgl",
  },
  "tfjs-webgpu": {
    id: "tfjs-webgpu",
    framework: "TensorFlow.js",
    backendLabel: "webgpu",
    tfjsBackend: "webgpu",
  },
};

export interface TfjsBackendStatus {
  backend: TfjsBackendName;
  available: boolean;
  registered: boolean;
  verifiedActiveBackend: string | null;
  initTimeMs: number | null;
  details: string;
  error: string | null;
  limits: {
    maxTextureSize?: number | null;
    maxBufferSize?: number | null;
    maxStorageBufferBindingSize?: number | null;
  };
}

export interface TfjsBackendProbeReport {
  tfjsVersion: string;
  checkedAtIso: string;
  activeBackendAfterProbe: string | null;
  backends: Record<TfjsBackendName, TfjsBackendStatus>;
}

export interface TfjsMemorySnapshot {
  numTensors: number;
  numBytes: number;
  numDataBuffers: number;
}

/**
 * Desglose unificado de tiempos para comparar WebGPU nativo y TensorFlow.js
 * sin confundir fases que miden operaciones distintas.
 */
export interface ComparisonTimingBreakdown {
  /** Inicialización del entorno/backend, compilación en frío (si aplica) y recursos base. */
  initTimeMs: number;
  /** Preparación de estructuras/tensores en CPU (0 ms en WebGPU nativo si X ya es Float32Array). */
  dataPrepTimeMs: number;
  /**
   * Transferencia explícita CPU → GPU cuando el backend permite aislarla (WebGPU nativo).
   * En TensorFlow.js es null cuando la carga a GPU es diferida al primer kernel o no aplica (CPU).
   */
  transferTimeMs: number | null;
  /** Nota explícita sobre qué fases pudieron separarse y cuáles están acopladas en este backend. */
  phaseSeparationNote: string;
  /** Tiempo de entrenamiento (E épocas + evaluación final), sincronizado con el final real del cálculo. */
  trainingTimeMs: number;
  /** Tiempo interno de GPU mediante timestamp-query (solo cuando el dispositivo/backend lo soporta). */
  gpuTimestampMs: number | null;
  /** Tiempo de recuperación de resultados hacia CPU (readback de pesos, historial, métricas y muestra). */
  readbackTimeMs: number;
  /** Tiempo total de la ejecución (suma de fases medidas). */
  totalTimeMs: number;
  /** Reloj continuo de pared de inicio a fin como control de consistencia. */
  wallClockTotalMs: number;
  /** Indica si esta ejecución incluyó inicialización o compilación de shaders en frío. */
  isColdRun: boolean;
}

export interface ComparisonRunRecord {
  experimentId: string;
  timestampIso: string;
  executionOrder: number;
  implementation: ImplementationId;
  framework: "WebGPU nativo" | "TensorFlow.js";
  backendRequested: string;
  backendActive: string;
  runType: ExperimentRunType;
  repetitionNumber: number;
  config: ExperimentConfig;
  metrics: ModelQualityMetrics;
  timings: ComparisonTimingBreakdown;
  /** Variación neta de tensores TF.js (debe ser 0; null en WebGPU nativo). */
  tensorCountDelta: number | null;
  /** Variación neta de bytes TF.js tras la corrida (null en WebGPU nativo). */
  tensorBytesDelta: number | null;
  tfjsVersion: string;
  deviceInfo: DeviceConfigurationSnapshot | null;
  userAgent: string;
  hardwareConcurrency: number | null;
}

export interface EquivalenceComparison {
  referenceImplementation: ImplementationId;
  mseDiff: number;
  r2Diff: number;
  maxCoefDiff: number;
  maeCoefDiff: number;
  maxPredictionDiff: number;
  maePredictionDiff: number;
  withinTolerance: boolean;
  toleranceNote: string;
}

export interface ImplementationBenchmarkResult {
  implementation: ImplementationId;
  framework: "WebGPU nativo" | "TensorFlow.js";
  backendRequested: string;
  backendActive: string | null;
  executionOrder: number;
  status: "ok" | "skipped" | "failed";
  errorMessage: string | null;
  warmupRun: ComparisonRunRecord | null;
  measuredRuns: ComparisonRunRecord[];
  stats: {
    initTimeMs: MetricSummaryStats;
    dataPrepTimeMs: MetricSummaryStats;
    transferTimeMs: MetricSummaryStats | null;
    trainingTimeMs: MetricSummaryStats;
    gpuTimestampMs: MetricSummaryStats | null;
    readbackTimeMs: MetricSummaryStats;
    totalTimeMs: MetricSummaryStats;
  } | null;
  consistency: {
    maxMseSpread: number;
    maxR2Spread: number;
    maxCoefSpread: number;
    isConsistent: boolean;
  } | null;
  equivalenceVsWebGPU: EquivalenceComparison | null;
  speedupTrainVsWebGPU: number | null;
  speedupTotalVsWebGPU: number | null;
  firstRunVsMedianRatio: number | null;
  maxTensorLeak: number | null;
}

export interface ComparisonExperimentResult {
  experimentId: string;
  startedAtIso: string;
  completedAtIso: string;
  config: ExperimentConfig;
  datasetGenerationTimeMs: number;
  tfjsVersion: string;
  executionSequence: ImplementationId[];
  results: ImplementationBenchmarkResult[];
}
