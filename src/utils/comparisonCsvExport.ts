// Exportación CSV (RFC 4180, BOM UTF-8) para la Etapa 6: Comparación WebGPU vs. TensorFlow.js.
// Utiliza un prefijo de archivo independiente ("comparison_webgpu_vs_tfjs_...")
// para conservar intactos los archivos CSV generados en la Etapa 5.

import type {
  ComparisonExperimentResult,
  ComparisonRunRecord,
  EquivalenceComparison,
} from "../types/comparison";

export interface ComparisonCsvRow {
  run: ComparisonRunRecord;
  isOutlierTotalMs: boolean;
  equivalence: EquivalenceComparison | null;
  gpuVendor: string;
  gpuArchitecture: string;
}

const COMPARISON_CSV_HEADERS = [
  "experiment_id",
  "timestamp_iso",
  "execution_order",
  "implementation",
  "implementation_id",
  "backend_requested",
  "backend_active",
  "samples_n",
  "features_d",
  "epochs",
  "learning_rate",
  "noise_std",
  "seed",
  "run_type",
  "repetition_number",
  "is_outlier_total_ms",
  "mse",
  "r2",
  "max_coef_error_vs_true",
  "mae_coef_error_vs_true",
  "max_coef_diff_vs_webgpu",
  "max_pred_diff_vs_webgpu",
  "converged",
  "init_time_ms",
  "data_prep_time_ms",
  "transfer_time_ms",
  "training_time_ms",
  "gpu_timestamp_ms",
  "readback_time_ms",
  "total_time_ms",
  "wall_clock_total_ms",
  "tensor_count_delta",
  "tensor_bytes_delta",
  "hardware_gpu_vendor",
  "hardware_gpu_architecture",
  "hardware_concurrency",
  "browser_user_agent",
  "tfjs_version",
] as const;

function escapeCsvCell(value: string | number | boolean | null | undefined): string {
  if (value === null || value === undefined) return "";
  const str = String(value);
  if (str.includes(",") || str.includes('"') || str.includes("\n") || str.includes("\r")) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

function fmtMs(value: number | null): string {
  if (value === null || !Number.isFinite(value)) return "";
  return value.toFixed(4);
}

function fmtMetric(value: number | null): string {
  if (value === null || !Number.isFinite(value)) return "";
  if (value === 0) return "0";
  if (Math.abs(value) < 1e-4 || Math.abs(value) >= 1e6) {
    return value.toExponential(6);
  }
  return value.toFixed(8);
}

/**
 * Convierte un resultado completo de comparación en filas listas para CSV,
 * incluyendo warm-up y todas las repeticiones medidas (sin eliminar atípicos).
 */
export function comparisonResultToCsvRows(
  comparison: ComparisonExperimentResult,
): ComparisonCsvRow[] {
  const nativeDevice =
    comparison.results.find((r) => r.implementation === "webgpu-native")?.warmupRun?.deviceInfo ??
    null;
  const gpuVendor = nativeDevice?.vendor ?? "";
  const gpuArchitecture = nativeDevice?.architecture ?? "";

  const rows: ComparisonCsvRow[] = [];
  for (const entry of comparison.results) {
    if (entry.status !== "ok") continue;
    const outlierSet = new Set(entry.stats?.totalTimeMs.outlierRepetitions ?? []);

    if (entry.warmupRun) {
      rows.push({
        run: entry.warmupRun,
        isOutlierTotalMs: false,
        equivalence: entry.equivalenceVsWebGPU,
        gpuVendor: entry.warmupRun.deviceInfo?.vendor ?? gpuVendor,
        gpuArchitecture: entry.warmupRun.deviceInfo?.architecture ?? gpuArchitecture,
      });
    }

    for (const repRun of entry.measuredRuns) {
      rows.push({
        run: repRun,
        isOutlierTotalMs: outlierSet.has(repRun.repetitionNumber),
        equivalence: entry.equivalenceVsWebGPU,
        gpuVendor: repRun.deviceInfo?.vendor ?? gpuVendor,
        gpuArchitecture: repRun.deviceInfo?.architecture ?? gpuArchitecture,
      });
    }
  }
  return rows;
}

/**
 * Serializa registros comparativos reales a texto CSV (RFC 4180 con BOM UTF-8).
 */
export function buildComparisonCsv(rows: ComparisonCsvRow[]): string {
  const lines: string[] = [COMPARISON_CSV_HEADERS.join(",")];

  for (const row of rows) {
    const { run, isOutlierTotalMs, equivalence, gpuVendor, gpuArchitecture } = row;
    const values: Array<string | number | boolean | null> = [
      run.experimentId,
      run.timestampIso,
      run.executionOrder,
      run.framework,
      run.implementation,
      run.backendRequested,
      run.backendActive,
      run.config.sampleCount,
      run.config.featureCount,
      run.config.epochs,
      run.config.learningRate,
      run.config.noiseStd,
      run.config.seed,
      run.runType,
      run.repetitionNumber,
      isOutlierTotalMs,
      fmtMetric(run.metrics.mse),
      Number.isFinite(run.metrics.r2) ? run.metrics.r2.toFixed(8) : "",
      fmtMetric(run.metrics.maxCoefficientError),
      fmtMetric(run.metrics.maeCoefficientError),
      equivalence ? fmtMetric(equivalence.maxCoefDiff) : run.implementation === "webgpu-native" ? "0" : "",
      equivalence ? fmtMetric(equivalence.maxPredictionDiff) : run.implementation === "webgpu-native" ? "0" : "",
      run.metrics.converged,
      fmtMs(run.timings.initTimeMs),
      fmtMs(run.timings.dataPrepTimeMs),
      fmtMs(run.timings.transferTimeMs),
      fmtMs(run.timings.trainingTimeMs),
      fmtMs(run.timings.gpuTimestampMs),
      fmtMs(run.timings.readbackTimeMs),
      fmtMs(run.timings.totalTimeMs),
      fmtMs(run.timings.wallClockTotalMs),
      run.tensorCountDelta,
      run.tensorBytesDelta,
      gpuVendor,
      gpuArchitecture,
      run.hardwareConcurrency,
      run.userAgent,
      run.tfjsVersion,
    ];
    lines.push(values.map(escapeCsvCell).join(","));
  }

  return `\uFEFF${lines.join("\r\n")}\r\n`;
}

/**
 * Descarga el archivo CSV comparativo de la Etapa 6 sin tocar el CSV de la Etapa 5.
 */
export function downloadComparisonCsv(rows: ComparisonCsvRow[], filename?: string): string {
  if (rows.length === 0) {
    throw new Error("No hay resultados comparativos reales para exportar a CSV.");
  }
  const csv = buildComparisonCsv(rows);
  const stamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
  const safeFilename = filename ?? `comparison_webgpu_vs_tfjs_${stamp}.csv`;

  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = safeFilename;
  link.style.display = "none";
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);

  return safeFilename;
}
