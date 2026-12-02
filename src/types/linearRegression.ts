// Tipos de datos para la Etapa 4: Regresión Lineal Simple en WebGPU.

export interface LinearRegressionDataset {
  id: "base" | "extended";
  name: string;
  description: string;
  xLabel: string;
  yLabel: string;
  x: Float32Array;
  y: Float32Array;
}

// Estadísticos y parámetros calculados para el modelo y = mx + b.
export interface RegressionCoefficients {
  meanX: number;
  meanY: number;
  sumSxy: number;
  sumSxx: number;
  slope: number;     // m
  intercept: number; // b
}

// Resultado de la comparación numérica entre GPU (f32) y CPU (f64).
export interface RegressionValidation {
  isValid: boolean;
  tolerance: number;
  diffMeanX: number;
  diffMeanY: number;
  diffSlope: number;
  diffIntercept: number;
  maxDiff: number;
}

// Resultado completo de una ejecución de regresión lineal en WebGPU.
export interface LinearRegressionResult {
  dataset: LinearRegressionDataset;
  observationCount: number;
  gpu: RegressionCoefficients;
  cpu: RegressionCoefficients;
  equation: string;
  validation: RegressionValidation;
  workgroupsPerPass: number;
  workgroupSize: number;
  executionTimeMs: number;
}
