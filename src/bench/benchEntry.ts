// Punto de entrada del arnés automatizado (bench.html). No forma parte de la UI:
// expone funciones en window.__bench que scripts/webgpu-harness.mjs invoca desde
// Chrome/Chromium controlado por Playwright. Todas las funciones devuelven objetos
// planos (serializables) con resultados reales; nada se estima ni se simula.

import { createMathValidationSuite, generateSyntheticDataset } from "../utils/syntheticDataset";
import {
  readDeviceMemoryLimits,
  runMathValidationSuite,
  runSingleLinearRegressionExperiment,
  snapshotDeviceConfiguration,
} from "../utils/linearRegressionExperiment";
import { runSingleTfjsLinearRegression } from "../utils/tfjsLinearRegression";
import { getTfjsVersion } from "../utils/tfjsBackends";
import { initializeWebGPU } from "../utils/webgpuDevice";
import { cpuGradientDescentF64 } from "./cpuReference";
import type { ExperimentConfig, SingleRunResult, SyntheticDataset } from "../types/experiments";
import type { TfjsBackendName } from "../types/comparison";

type Row = Record<string, string | number | boolean | null>;

async function getContext() {
  const init = await initializeWebGPU();
  if (!init.ok) throw new Error(`WebGPU no disponible (${init.stage}): ${init.message}`);
  return init.context;
}

function maxAbsDiff(a: ArrayLike<number>, b: ArrayLike<number>): number {
  let m = 0;
  for (let k = 0; k < a.length; k++) m = Math.max(m, Math.abs(a[k] - b[k]));
  return m;
}

function maxAbs(a: ArrayLike<number>): number {
  let m = 0;
  for (let k = 0; k < a.length; k++) m = Math.max(m, Math.abs(a[k]));
  return m;
}

function webgpuRow(run: SingleRunResult, extra: Row = {}): Row {
  const t = run.timings;
  return {
    implementation: "WebGPU nativo (WGSL)",
    run_type: run.runType,
    repetition_number: run.repetitionNumber,
    samples_n: run.config.sampleCount,
    features_d: run.config.featureCount,
    epochs: run.config.epochs,
    learning_rate: run.config.learningRate,
    workgroup_size: run.workgroupSize,
    row_blocks: run.rowBlocks,
    shared_memory_bytes_per_workgroup: 3 * run.workgroupSize * 4,
    mse: run.metrics.mse,
    r2: run.metrics.r2,
    initial_mse: run.metrics.initialMse,
    max_coef_error_vs_reference: run.metrics.maxCoefficientError,
    converged: run.metrics.converged,
    init_time_ms: t.initTimeMs,
    pipelines_compiled_cold: t.pipelinesCompiledCold,
    cold_pipeline_compile_ms: t.coldPipelineCompileMs,
    transfer_time_ms: t.transferTimeMs,
    gpu_execution_time_ms: t.gpuExecutionTimeMs,
    ms_per_epoch: t.gpuExecutionTimeMs / run.config.epochs,
    gpu_timestamp_ms: t.gpuTimestampMs,
    readback_time_ms: t.readbackTimeMs,
    total_time_ms: t.totalTimeMs,
    gpu_vendor: run.deviceInfo.vendor,
    gpu_architecture: run.deviceInfo.architecture,
    timestamp_query_enabled: run.deviceInfo.timestampQueryEnabled,
    user_agent: run.deviceInfo.userAgent,
    ...extra,
  };
}

/** Información del adaptador realmente usado (para registrar el entorno de cada campaña). */
async function env(): Promise<Row> {
  const ctx = await getContext();
  const snap = snapshotDeviceConfiguration(ctx);
  const info = (ctx.adapter as GPUAdapter & { info?: { isFallbackAdapter?: boolean } }).info;
  return {
    vendor: snap.vendor,
    architecture: snap.architecture,
    description: snap.description,
    is_fallback_adapter: info?.isFallbackAdapter ?? null,
    timestamp_query: snap.timestampQueryEnabled,
    max_buffer_size: snap.maxBufferSize,
    max_storage_binding: snap.maxStorageBufferBindingSize,
    max_invocations_per_workgroup: snap.maxComputeInvocationsPerWorkgroup,
    max_workgroup_storage_bytes: ctx.device.limits.maxComputeWorkgroupStorageSize,
    user_agent: snap.userAgent,
    tfjs_version: getTfjsVersion(),
  };
}

/** (1) Suite de validación matemática existente (Etapa 5). */
async function mathSuite(): Promise<Row[]> {
  const results = await runMathValidationSuite(createMathValidationSuite());
  return results.map((r) => ({
    case_id: r.testCase.id,
    passed: r.passed,
    failure_reasons: r.failureReasons.join(" | "),
    samples_n: r.testCase.config.sampleCount,
    features_d: r.testCase.config.featureCount,
    epochs: r.testCase.config.epochs,
    learning_rate: r.testCase.config.learningRate,
    mse: r.run.metrics.mse,
    r2: r.run.metrics.r2,
    max_coef_error_vs_true: r.run.metrics.maxCoefficientError,
    coef_tolerance: r.testCase.maxCoefErrorTolerance,
  }));
}

/**
 * (2) Verificación cruzada WGSL (float32, GPU) vs. referencia CPU float64 con la misma regla,
 * mismo dataset y mismos hiperparámetros, para cada tamaño de workgroup solicitado.
 */
async function crossCheck(
  cases: Array<Pick<ExperimentConfig, "sampleCount" | "featureCount" | "epochs" | "learningRate">>,
  workgroupSizes: number[],
): Promise<Row[]> {
  const ctx = await getContext();
  const limits = readDeviceMemoryLimits(ctx.device);
  const rows: Row[] = [];
  for (const c of cases) {
    const config: ExperimentConfig = { ...c, noiseStd: 0.1, seed: 42, repetitions: 1 };
    const ds = generateSyntheticDataset(config, limits);
    const ref = cpuGradientDescentF64(ds.x, ds.y, c.sampleCount, c.featureCount, c.epochs, c.learningRate);
    for (const wg of workgroupSizes) {
      const run = await runSingleLinearRegressionExperiment(
        ds,
        { ...config, workgroupSize: wg },
        { experimentId: `xcheck_${c.sampleCount}x${c.featureCount}_wg${wg}`, runType: "single", repetitionNumber: 0, webgpuContext: ctx },
      );
      const coefDiff = maxAbsDiff(run.metrics.estimatedCoefficients, ref.coefficients);
      const coefScale = 1 + maxAbs(ref.coefficients);
      let lossRel = 0;
      for (let ep = 0; ep < c.epochs; ep++) {
        const r = ref.lossHistory[ep];
        lossRel = Math.max(lossRel, Math.abs(run.metrics.lossHistory[ep] - r) / Math.max(r, 1e-12));
      }
      rows.push({
        samples_n: c.sampleCount,
        features_d: c.featureCount,
        epochs: c.epochs,
        learning_rate: c.learningRate,
        workgroup_size: wg,
        gpu_mse: run.metrics.mse,
        ref_f64_mse: ref.finalMse,
        mse_rel_diff: Math.abs(run.metrics.mse - ref.finalMse) / Math.max(ref.finalMse, 1e-12),
        gpu_r2: run.metrics.r2,
        ref_f64_r2: ref.finalR2,
        max_coef_abs_diff_vs_f64: coefDiff,
        max_coef_rel_diff_vs_f64: coefDiff / coefScale,
        max_loss_history_rel_diff: lossRel,
        // Tolerancias float32 (ε ≈ 1.19e-7) acumuladas en E épocas y sumas de hasta N·D términos.
        passed: coefDiff / coefScale <= 1e-3 && lossRel <= 1e-2,
      });
    }
  }
  return rows;
}

/** (3) Barrido de tamaño de workgroup / benchmark WebGPU sobre datos sintéticos. */
async function workgroupSweep(
  cases: Array<Pick<ExperimentConfig, "sampleCount" | "featureCount" | "epochs" | "learningRate">>,
  workgroupSizes: number[],
  warmups: number,
  repetitions: number,
): Promise<Row[]> {
  const ctx = await getContext();
  const limits = readDeviceMemoryLimits(ctx.device);
  const rows: Row[] = [];
  for (const c of cases) {
    const config: ExperimentConfig = { ...c, noiseStd: 0.1, seed: 42, repetitions };
    const ds = generateSyntheticDataset(config, limits);
    // Orden intercalado (round-robin) de los tamaños para no sesgar por deriva térmica.
    for (let w = 0; w < warmups; w++) {
      for (const wg of workgroupSizes) {
        const run = await runSingleLinearRegressionExperiment(ds, { ...config, workgroupSize: wg }, {
          experimentId: `wg_${c.sampleCount}x${c.featureCount}`, runType: "warmup", repetitionNumber: 0, webgpuContext: ctx,
        });
        rows.push(webgpuRow(run));
      }
    }
    for (let r = 1; r <= repetitions; r++) {
      for (const wg of workgroupSizes) {
        const run = await runSingleLinearRegressionExperiment(ds, { ...config, workgroupSize: wg }, {
          experimentId: `wg_${c.sampleCount}x${c.featureCount}`, runType: "repetition", repetitionNumber: r, webgpuContext: ctx,
        });
        rows.push(webgpuRow(run));
      }
    }
  }
  return rows;
}

/** Carga un dataset real exportado por python/datasets/real_datasets.py (servido por Vite). */
async function loadRealDataset(name: string): Promise<{ ds: SyntheticDataset; meta: Record<string, unknown> }> {
  const meta = (await (await fetch(`/datasets/real/${name}.json`)).json()) as Record<string, unknown>;
  const n = meta.sample_count as number;
  const d = meta.feature_count as number;
  const buf = await (await fetch(`/datasets/real/${meta.binary_file as string}`)).arrayBuffer();
  const all = new Float32Array(buf);
  if (all.length !== (d + 1) * n) throw new Error(`Tamaño inesperado de ${name}: ${all.length}`);
  const x = all.slice(0, d * n);
  const y = all.slice(d * n);
  let sum = 0;
  for (let i = 0; i < n; i++) sum += y[i];
  const yMean = sum / n;
  let ss = 0;
  for (let i = 0; i < n; i++) ss += (y[i] - yMean) ** 2;
  const ds: SyntheticDataset = {
    id: `real_${name}`,
    sampleCount: n,
    featureCount: d,
    seed: -1,
    noiseStd: 0,
    generationTimeMs: 0,
    layout: "column-major",
    x,
    y,
    // Para datos reales los "coeficientes verdaderos" son el óptimo OLS float64.
    trueCoefficients: new Float32Array(meta.ols_reference_coefficients_f64 as number[]),
    yMean,
    yStd: Math.sqrt(ss / n),
    byteLengthX: x.byteLength,
    byteLengthY: y.byteLength,
  };
  return { ds, meta };
}

/** (4) Datasets reales: WebGPU nativo + TF.js (backends indicados), mismo protocolo. */
async function realDatasets(
  names: string[],
  epochs: number,
  learningRate: number,
  tfjsBackends: TfjsBackendName[],
  warmups: number,
  repetitions: number,
): Promise<Row[]> {
  const ctx = await getContext();
  const rows: Row[] = [];
  for (const name of names) {
    const { ds, meta } = await loadRealDataset(name);
    const config: ExperimentConfig = {
      sampleCount: ds.sampleCount,
      featureCount: ds.featureCount,
      epochs,
      learningRate,
      noiseStd: 0,
      seed: -1,
      repetitions,
    };
    const ref = cpuGradientDescentF64(ds.x, ds.y, ds.sampleCount, ds.featureCount, epochs, learningRate);
    const common = (mse: number, coef: ArrayLike<number>): Row => ({
      dataset: name,
      ols_mse: meta.ols_reference_mse as number,
      ols_r2: meta.ols_reference_r2 as number,
      ref_f64_gd_mse: ref.finalMse,
      mse_rel_diff_vs_f64_gd: Math.abs(mse - ref.finalMse) / ref.finalMse,
      max_coef_diff_vs_f64_gd: maxAbsDiff(coef, ref.coefficients),
    });
    for (let k = 0; k < warmups + repetitions; k++) {
      const runType = k < warmups ? "warmup" : "repetition";
      const rep = k < warmups ? 0 : k - warmups + 1;
      const run = await runSingleLinearRegressionExperiment(ds, config, {
        experimentId: `real_${name}`, runType, repetitionNumber: rep, webgpuContext: ctx,
      });
      rows.push(webgpuRow(run, common(run.metrics.mse, run.metrics.estimatedCoefficients)));
      for (const backend of tfjsBackends) {
        const rec = await runSingleTfjsLinearRegression(ds, config, {
          experimentId: `real_${name}_${backend}`, backend, executionOrder: 0, runType, repetitionNumber: rep, isColdRun: k === 0,
        });
        const t = rec.timings;
        rows.push({
          implementation: `TensorFlow.js (${rec.backendActive})`,
          run_type: runType,
          repetition_number: rep,
          samples_n: ds.sampleCount,
          features_d: ds.featureCount,
          epochs,
          learning_rate: learningRate,
          workgroup_size: null,
          row_blocks: null,
          shared_memory_bytes_per_workgroup: null,
          mse: rec.metrics.mse,
          r2: rec.metrics.r2,
          initial_mse: rec.metrics.initialMse,
          max_coef_error_vs_reference: rec.metrics.maxCoefficientError,
          converged: rec.metrics.converged,
          init_time_ms: t.initTimeMs,
          pipelines_compiled_cold: null,
          cold_pipeline_compile_ms: null,
          transfer_time_ms: t.transferTimeMs,
          gpu_execution_time_ms: t.trainingTimeMs,
          ms_per_epoch: t.trainingTimeMs / epochs,
          gpu_timestamp_ms: t.gpuTimestampMs,
          readback_time_ms: t.readbackTimeMs,
          total_time_ms: t.totalTimeMs,
          gpu_vendor: null,
          gpu_architecture: null,
          timestamp_query_enabled: null,
          user_agent: rec.userAgent,
          ...common(rec.metrics.mse, rec.metrics.estimatedCoefficients),
        });
      }
    }
  }
  return rows;
}

/** (5) Historial de pérdida por época (curva de convergencia) WGSL vs referencia float64. */
async function convergence(
  c: Pick<ExperimentConfig, "sampleCount" | "featureCount" | "epochs" | "learningRate">,
): Promise<Row[]> {
  const ctx = await getContext();
  const config: ExperimentConfig = { ...c, noiseStd: 0.1, seed: 42, repetitions: 1 };
  const ds = generateSyntheticDataset(config, readDeviceMemoryLimits(ctx.device));
  const run = await runSingleLinearRegressionExperiment(ds, config, {
    experimentId: "convergence", runType: "single", repetitionNumber: 0, webgpuContext: ctx,
  });
  const ref = cpuGradientDescentF64(ds.x, ds.y, c.sampleCount, c.featureCount, c.epochs, c.learningRate);
  return Array.from(run.metrics.lossHistory, (mse, ep) => ({
    epoch: ep + 1,
    samples_n: c.sampleCount,
    features_d: c.featureCount,
    webgpu_mse: mse,
    ref_f64_mse: ref.lossHistory[ep],
  }));
}

declare global {
  interface Window {
    __bench: Record<string, (...args: never[]) => Promise<unknown>>;
    __benchReady: boolean;
  }
}

window.__bench = { env, mathSuite, crossCheck, workgroupSweep, realDatasets, convergence } as unknown as Window["__bench"];
window.__benchReady = true;
document.body.textContent = "Arnés WebGPU listo (window.__bench).";
