// Exportación en formato CSV (RFC 4180) de resultados experimentales reales
// para su posterior análisis estadístico y elaboración del artículo científico.

import type { RepeatedExperimentResult, SingleRunResult } from "../types/experiments";

export interface CsvExportRow {
  run: SingleRunResult;
  isOutlierTotalMs: boolean;
}

const CSV_HEADERS = [
  "experiment_id",
  "timestamp_iso",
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
  "max_coef_error",
  "mae_coef_error",
  "converged",
  "init_time_ms",
  "pipelines_compiled_cold",
  "cold_pipeline_compile_ms",
  "transfer_time_ms",
  "gpu_execution_time_ms",
  "gpu_timestamp_ms",
  "readback_time_ms",
  "total_time_ms",
  "wall_clock_total_ms",
  "workgroup_size",
  "row_blocks",
  "gpu_vendor",
  "gpu_architecture",
  "gpu_device",
  "gpu_description",
  "timestamp_query_enabled",
  "max_buffer_size_bytes",
  "max_storage_buffer_binding_bytes",
  "hardware_concurrency",
  "user_agent",
] as const;

function escapeCsvCell(value: string | number | boolean | null | undefined): string {
  if (value === null || value === undefined) return "";
  const str = String(value);
  if (str.includes(",") || str.includes('"') || str.includes("\n") || str.includes("\r")) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

function formatFloat(value: number | null, digits = 6): string {
  if (value === null || !Number.isFinite(value)) return "";
  return value.toFixed(digits);
}

function formatScientificOrFixed(value: number): string {
  if (!Number.isFinite(value)) return "";
  if (value === 0) return "0";
  if (Math.abs(value) < 1e-4 || Math.abs(value) >= 1e6) {
    return value.toExponential(6);
  }
  return value.toFixed(8);
}

/**
 * Convierte un experimento repetido (warm-up + repeticiones medidas) en filas
 * listas para CSV, preservando la marca de atípicos sin eliminar ninguna corrida.
 */
export function repeatedResultToCsvRows(result: RepeatedExperimentResult): CsvExportRow[] {
  const outlierSet = new Set(result.stats.totalTimeMs.outlierRepetitions);
  const rows: CsvExportRow[] = [
    { run: result.warmupRun, isOutlierTotalMs: false },
  ];
  for (const run of result.measuredRuns) {
    rows.push({
      run,
      isOutlierTotalMs: outlierSet.has(run.repetitionNumber),
    });
  }
  return rows;
}

/**
 * Serializa registros experimentales reales a texto CSV con BOM UTF-8.
 */
export function buildExperimentsCsv(rows: CsvExportRow[]): string {
  const lines: string[] = [CSV_HEADERS.join(",")];

  for (const { run, isOutlierTotalMs } of rows) {
    const { config, metrics, timings, deviceInfo } = run;
    const values: Array<string | number | boolean | null> = [
      run.experimentId,
      run.timestampIso,
      config.sampleCount,
      config.featureCount,
      config.epochs,
      config.learningRate,
      config.noiseStd,
      config.seed,
      run.runType,
      run.repetitionNumber,
      isOutlierTotalMs,
      formatScientificOrFixed(metrics.mse),
      formatFloat(metrics.r2, 8),
      formatScientificOrFixed(metrics.maxCoefficientError),
      formatScientificOrFixed(metrics.maeCoefficientError),
      metrics.converged,
      formatFloat(timings.initTimeMs, 4),
      timings.pipelinesCompiledCold,
      formatFloat(timings.coldPipelineCompileMs, 4),
      formatFloat(timings.transferTimeMs, 4),
      formatFloat(timings.gpuExecutionTimeMs, 4),
      timings.gpuTimestampMs !== null ? formatFloat(timings.gpuTimestampMs, 4) : "",
      formatFloat(timings.readbackTimeMs, 4),
      formatFloat(timings.totalTimeMs, 4),
      formatFloat(timings.wallClockTotalMs, 4),
      run.workgroupSize,
      run.rowBlocks,
      deviceInfo.vendor,
      deviceInfo.architecture,
      deviceInfo.device,
      deviceInfo.description,
      deviceInfo.timestampQueryEnabled,
      deviceInfo.maxBufferSize,
      deviceInfo.maxStorageBufferBindingSize,
      deviceInfo.hardwareConcurrency,
      deviceInfo.userAgent,
    ];
    lines.push(values.map(escapeCsvCell).join(","));
  }

  // BOM UTF-8 para compatibilidad directa con Excel, LibreOffice, R y pandas.
  return `\uFEFF${lines.join("\r\n")}\r\n`;
}

/**
 * Descarga un archivo CSV generado en el navegador.
 */
export function downloadExperimentsCsv(rows: CsvExportRow[], filename?: string): string {
  if (rows.length === 0) {
    throw new Error("No hay resultados experimentales registrados para exportar.");
  }
  const csv = buildExperimentsCsv(rows);
  const stamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
  const safeFilename = filename ?? `webgpu_linear_regression_results_${stamp}.csv`;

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
