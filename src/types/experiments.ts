// Tipos de datos para la Etapa 5: Validación Experimental y Evaluación de Rendimiento
// de Regresión Lineal Vectorizada (Descenso de Gradiente) en WebGPU.

export const DATASET_SIZE_PRESETS = [
  { label: "Pequeño (1,000)", value: 1_000 },
  { label: "Mediano (10,000)", value: 10_000 },
  { label: "Grande (100,000)", value: 100_000 },
  { label: "Muy grande (1,000,000)", value: 1_000_000 },
] as const;

export const FEATURE_COUNT_PRESETS = [
  { label: "D = 1 (simple: y = β₀ + β₁x)", value: 1 },
  { label: "D = 2", value: 2 },
  { label: "D = 10", value: 10 },
  { label: "D = 50", value: 50 },
  { label: "D = 100", value: 100 },
] as const;

export interface ExperimentConfig {
  sampleCount: number;
  featureCount: number;
  epochs: number;
  learningRate: number;
  noiseStd: number;
  seed: number;
  repetitions: number;
  /** Coeficientes reales explícitos [β₀, β₁, ..., β_D] para pruebas controladas (opcional). */
  customTrueCoefficients?: number[];
  /**
   * Tamaño de workgroup del shader GD (constante `override` WGSL). Potencia de 2 en [32, 256].
   * Opcional: por defecto 256 (valor usado en todas las campañas de las Etapas 5–8).
   */
  workgroupSize?: number;
}

export interface DeviceMemoryLimits {
  maxBufferSize: number;
  maxStorageBufferBindingSize: number;
  maxComputeWorkgroupsPerDimension: number;
  maxComputeInvocationsPerWorkgroup: number;
}

export interface MemoryRequirementEstimate {
  xBufferBytes: number;
  yBufferBytes: number;
  residualsBufferBytes: number;
  auxiliaryBuffersBytes: number;
  totalGpuBytes: number;
  largestSingleBufferBytes: number;
  estimatedCpuBytes: number;
  exceedsDeviceLimits: boolean;
  limitErrors: string[];
  warnings: string[];
}

export interface SyntheticDataset {
  id: string;
  sampleCount: number;
  featureCount: number;
  seed: number;
  noiseStd: number;
  generationTimeMs: number;
  /** Matriz X en orden por columnas (column-major): X[j * N + i] para característica j y muestra i. */
  layout: "column-major";
  x: Float32Array;
  y: Float32Array;
  /** Vector de coeficientes verdaderos [β₀, β₁, ..., β_D] de longitud D + 1. */
  trueCoefficients: Float32Array;
  yMean: number;
  yStd: number;
  byteLengthX: number;
  byteLengthY: number;
}

export interface DeviceConfigurationSnapshot {
  vendor: string;
  architecture: string;
  device: string;
  description: string;
  timestampQuerySupportedByAdapter: boolean;
  timestampQueryEnabled: boolean;
  maxBufferSize: number;
  maxStorageBufferBindingSize: number;
  maxComputeWorkgroupsPerDimension: number;
  maxComputeInvocationsPerWorkgroup: number;
  workgroupSize: number;
  userAgent: string;
  platform: string;
  hardwareConcurrency: number | null;
}

export interface CoefficientComparison {
  index: number;
  label: string;
  trueValue: number;
  estimatedValue: number;
  absoluteError: number;
  relativeError: number | null;
}

export interface PredictionSample {
  sampleIndex: number;
  firstFeatureX: number;
  actualY: number;
  predictedY: number;
  /** Residual definido como r_i = y_i - ŷ_i. */
  residual: number;
}

export interface ResidualSummary {
  mean: number;
  std: number;
  sampleMin: number;
  sampleMax: number;
  sampleMaxAbs: number;
  sampleCountShown: number;
}

export interface ModelQualityMetrics {
  mse: number;
  rmse: number;
  r2: number;
  initialMse: number;
  finalMse: number;
  lossReductionRatio: number;
  isNumericallyStable: boolean;
  converged: boolean;
  estimatedCoefficients: Float32Array;
  trueCoefficients: Float32Array;
  coefficientComparisons: CoefficientComparison[];
  maxCoefficientError: number;
  maeCoefficientError: number;
  rmseCoefficientError: number;
  /** Historial de MSE por época registrado directamente en GPU. */
  lossHistory: Float32Array;
  predictionsSample: PredictionSample[];
  residualSummary: ResidualSummary;
}

export interface TimingBreakdown {
  /** A. Preparación del entorno WebGPU, shader/pipelines (si aplica) y creación de buffers/bindGroup. */
  initTimeMs: number;
  /** Indica si el módulo WGSL y los pipelines se compilaron en frío durante esta ejecución. */
  pipelinesCompiledCold: boolean;
  /** Tiempo específico de compilación de shader y creación de pipelines (0 si se reutilizaron). */
  coldPipelineCompileMs: number;
  /** B. Transferencia de datos CPU → GPU (writeBuffer + sincronización de cola). */
  transferTimeMs: number;
  /** C. Ejecución en GPU de las épocas y evaluación final (host-sincronizado vía onSubmittedWorkDone). */
  gpuExecutionTimeMs: number;
  /** Tiempo de GPU medido por GPUQuerySet (timestamp-query), o null si no está disponible. */
  gpuTimestampMs: number | null;
  /** Nota técnica sobre la disponibilidad y restricciones de timestamps GPU en este entorno. */
  gpuTimestampNote: string;
  /** D. Recuperación de resultados GPU → CPU (copyBufferToBuffer + mapAsync + lectura + unmap). */
  readbackTimeMs: number;
  /** E. Tiempo total del experimento (suma de fases A + B + C + D). */
  totalTimeMs: number;
  /** Tiempo de reloj de pared continuo desde inicio de A hasta fin de D (referencia de control). */
  wallClockTotalMs: number;
}

export type ExperimentRunType = "single" | "warmup" | "repetition";

export interface SingleRunResult {
  experimentId: string;
  timestampIso: string;
  runType: ExperimentRunType;
  repetitionNumber: number;
  config: ExperimentConfig;
  deviceInfo: DeviceConfigurationSnapshot;
  workgroupSize: number;
  rowBlocks: number;
  metrics: ModelQualityMetrics;
  timings: TimingBreakdown;
}

export interface MetricSummaryStats {
  count: number;
  mean: number;
  median: number;
  stdDev: number;
  min: number;
  max: number;
  q1: number;
  q3: number;
  iqr: number;
  lowerFence: number;
  upperFence: number;
  /** Números de repetición (base 1) identificados como atípicos por método Tukey IQR (sin eliminar). */
  outlierRepetitions: number[];
}

export interface ConsistencyCheck {
  maxMseSpread: number;
  maxR2Spread: number;
  maxCoefSpread: number;
  isConsistent: boolean;
}

export interface RepeatedExperimentResult {
  experimentId: string;
  startedAtIso: string;
  completedAtIso: string;
  config: ExperimentConfig;
  deviceInfo: DeviceConfigurationSnapshot;
  warmupRun: SingleRunResult;
  measuredRuns: SingleRunResult[];
  stats: {
    initTimeMs: MetricSummaryStats;
    transferTimeMs: MetricSummaryStats;
    gpuExecutionTimeMs: MetricSummaryStats;
    gpuTimestampMs: MetricSummaryStats | null;
    readbackTimeMs: MetricSummaryStats;
    totalTimeMs: MetricSummaryStats;
  };
  consistency: ConsistencyCheck;
}

export interface MathValidationCase {
  id: string;
  title: string;
  description: string;
  config: ExperimentConfig;
  maxCoefErrorTolerance: number;
  maxMseTolerance: number | null;
  minR2Threshold: number;
}

export interface MathValidationCaseResult {
  testCase: MathValidationCase;
  passed: boolean;
  failureReasons: string[];
  run: SingleRunResult;
}
