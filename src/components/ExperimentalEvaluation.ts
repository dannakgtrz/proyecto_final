// Componente de interfaz para la Etapa 5:
// "Evaluación experimental de regresión lineal en WebGPU"
// Permite generar datasets sintéticos reproducibles, ejecutar validación matemática,
// entrenar y repetir experimentos con medición por fases (A–E), visualizar tablas y
// gráficas SVG y exportar resultados reales en formato CSV.

import {
  DATASET_SIZE_PRESETS,
  FEATURE_COUNT_PRESETS,
  type CoefficientComparison,
  type DeviceMemoryLimits,
  type ExperimentConfig,
  type MathValidationCaseResult,
  type MetricSummaryStats,
  type RepeatedExperimentResult,
  type SingleRunResult,
  type SyntheticDataset,
} from "../types/experiments";
import {
  downloadExperimentsCsv,
  repeatedResultToCsvRows,
  type CsvExportRow,
} from "../utils/csvExport";
import {
  renderLossCurveSvg,
  renderRepetitionsSvg,
  renderTimingBreakdownSvg,
} from "../utils/experimentCharts";
import {
  createExperimentId,
  runRepeatedLinearRegressionExperiment,
} from "../utils/experimentStats";
import {
  readDeviceMemoryLimits,
  runMathValidationSuite,
  runSingleLinearRegressionExperiment,
} from "../utils/linearRegressionExperiment";
import {
  createMathValidationSuite,
  estimateExperimentMemory,
  formatBytes,
  generateSyntheticDataset,
  validateExperimentConfig,
} from "../utils/syntheticDataset";
import { describeError, escapeHtml } from "../utils/text";
import { initializeWebGPU } from "../utils/webgpuDevice";

function fmtSci(value: number): string {
  if (!Number.isFinite(value)) return String(value);
  if (value === 0) return "0.000000";
  const abs = Math.abs(value);
  if (abs < 1e-4 || abs >= 1e6) return value.toExponential(3);
  return value.toFixed(6);
}

function fmtMs(value: number | null): string {
  if (value === null || !Number.isFinite(value)) return "No disponible";
  return `${value.toFixed(3)} ms`;
}

function fmtCoef(value: number): string {
  if (!Number.isFinite(value)) return String(value);
  return value.toFixed(6);
}

function configMatchesDataset(config: ExperimentConfig, ds: SyntheticDataset | null): boolean {
  if (!ds) return false;
  return (
    ds.sampleCount === config.sampleCount &&
    ds.featureCount === config.featureCount &&
    ds.seed === config.seed &&
    ds.noiseStd === config.noiseStd
  );
}

function renderCoefficientRows(items: CoefficientComparison[]): string {
  return items
    .map(
      (c) => `
      <tr>
        <td><code>${escapeHtml(c.label)}</code></td>
        <td class="num"><code>${fmtCoef(c.trueValue)}</code></td>
        <td class="num"><code>${fmtCoef(c.estimatedValue)}</code></td>
        <td class="num"><code>${fmtSci(c.absoluteError)}</code></td>
        <td class="num"><code>${c.relativeError !== null ? `${(c.relativeError * 100).toFixed(4)}%` : "—"}</code></td>
      </tr>
    `,
    )
    .join("");
}

function renderCoefficientsSection(comparisons: CoefficientComparison[]): string {
  const showAllDirectly = comparisons.length <= 12;

  if (showAllDirectly) {
    return `
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Coeficiente</th>
              <th class="num">Real (β)</th>
              <th class="num">Estimado (β̂)</th>
              <th class="num">|β̂ − β|</th>
              <th class="num">Error relativo</th>
            </tr>
          </thead>
          <tbody>${renderCoefficientRows(comparisons)}</tbody>
        </table>
      </div>
    `;
  }

  // Para D grande (50 o 100): muestra β₀, los primeros 5 y los 5 con mayor error + tabla completa desplegable.
  const firstSix = comparisons.slice(0, 6);
  const topErrors = [...comparisons]
    .sort((a, b) => b.absoluteError - a.absoluteError)
    .slice(0, 5);
  const highlightedIds = new Set<number>([...firstSix.map((c) => c.index), ...topErrors.map((c) => c.index)]);
  const highlighted = comparisons.filter((c) => highlightedIds.has(c.index));

  return `
    <p class="exp-note" style="margin-top:0;margin-bottom:0.6rem;">
      Se muestran el intercepto, las primeras características y los 5 coeficientes con mayor error absoluto (de ${comparisons.length} parámetros totales).
    </p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Coeficiente</th>
            <th class="num">Real (β)</th>
            <th class="num">Estimado (β̂)</th>
            <th class="num">|β̂ − β|</th>
            <th class="num">Error relativo</th>
          </tr>
        </thead>
        <tbody>${renderCoefficientRows(highlighted)}</tbody>
      </table>
    </div>
    <details class="exp-details">
      <summary>Mostrar los ${comparisons.length} coeficientes completos</summary>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Coeficiente</th>
              <th class="num">Real (β)</th>
              <th class="num">Estimado (β̂)</th>
              <th class="num">|β̂ − β|</th>
              <th class="num">Error relativo</th>
            </tr>
          </thead>
          <tbody>${renderCoefficientRows(comparisons)}</tbody>
        </table>
      </div>
    </details>
  `;
}

function renderDatasetSummary(ds: SyntheticDataset): string {
  const previewCoefs: string[] = [];
  const limit = Math.min(ds.trueCoefficients.length, 6);
  for (let k = 0; k < limit; k++) {
    const label = k === 0 ? "β₀" : `β${k}`;
    previewCoefs.push(`${label}=${ds.trueCoefficients[k].toFixed(2)}`);
  }
  if (ds.trueCoefficients.length > limit) {
    previewCoefs.push(`… (+${ds.trueCoefficients.length - limit} más)`);
  }

  return `
    <div class="exp-panel">
      <h3>Dataset sintético activo</h3>
      <dl class="info-list">
        <div class="info-row">
          <dt>Dimensiones (N × D)</dt>
          <dd><strong>${ds.sampleCount.toLocaleString("es")}</strong> muestras × <strong>${ds.featureCount}</strong> característica(s)</dd>
        </div>
        <div class="info-row">
          <dt>Semilla reproducible y ruido (σ)</dt>
          <dd><code>seed = ${ds.seed}</code> · <code>σ = ${ds.noiseStd}</code> (${ds.noiseStd === 0 ? "sin ruido" : "ruido gaussiano controlado"})</dd>
        </div>
        <div class="info-row">
          <dt>Memoria y disposición</dt>
          <dd>X: ${formatBytes(ds.byteLengthX)}, Y: ${formatBytes(ds.byteLengthY)} · layout <code>${ds.layout}</code> (<code>f32</code>)</dd>
        </div>
        <div class="info-row">
          <dt>Tiempo de generación en CPU</dt>
          <dd>${ds.generationTimeMs.toFixed(2)} ms <span class="muted-note">(excluido de las mediciones GPU)</span></dd>
        </div>
        <div class="info-row">
          <dt>Coeficientes reales conocidos</dt>
          <dd><code>${escapeHtml(previewCoefs.join(", "))}</code></dd>
        </div>
        <div class="info-row">
          <dt>Distribución de Y</dt>
          <dd>Media <code>${ds.yMean.toFixed(4)}</code> · Desv. estándar <code>${ds.yStd.toFixed(4)}</code></dd>
        </div>
      </dl>
    </div>
  `;
}

function renderMathSuiteResults(results: MathValidationCaseResult[]): string {
  const passedCount = results.filter((r) => r.passed).length;
  const allPassed = passedCount === results.length;

  const rows = results
    .map(({ testCase, passed, failureReasons, run }) => {
      const badge = passed
        ? `<span class="badge badge--ok">Validado</span>`
        : `<span class="badge badge--failed">Fallo</span>`;
      const coefSummary = run.metrics.coefficientComparisons
        .map((c) => `${c.label.split(" ")[0]}: ${c.trueValue.toFixed(2)} → ${c.estimatedValue.toFixed(5)}`)
        .join("<br>");
      const failText =
        failureReasons.length > 0
          ? `<div class="muted-note" style="color:#8a1f1f;">${escapeHtml(failureReasons.join(" "))}</div>`
          : "";
      return `
        <tr>
          <td>
            <strong>${escapeHtml(testCase.title)}</strong>
            <div class="muted-note">${escapeHtml(testCase.description)}</div>
            ${failText}
          </td>
          <td>${badge}</td>
          <td><code>${coefSummary}</code></td>
          <td class="num"><code>${fmtSci(run.metrics.maxCoefficientError)}</code><div class="muted-note">tol ≤ ${testCase.maxCoefErrorTolerance.toExponential(0)}</div></td>
          <td class="num"><code>${fmtSci(run.metrics.mse)}</code></td>
          <td class="num"><code>${run.metrics.r2.toFixed(6)}</code></td>
        </tr>
      `;
    })
    .join("");

  return `
    <h3 class="exp-section-title">Validación matemática controlada (datasets sintéticos con coeficientes conocidos)</h3>
    <div class="exp-banner ${allPassed ? "exp-banner--ok" : "exp-banner--failed"}">
      <strong>${passedCount} de ${results.length} pruebas matemáticas superadas</strong>
      <p>Verifica la exactitud del modelo en WebGPU desde el caso simple y = β₀ + β₁x (sin ruido y con ruido controlado) hasta el caso multivariable D = 2.</p>
    </div>
    <div class="exp-panel">
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Caso de prueba</th>
              <th>Estado</th>
              <th>Coeficientes (Real → Estimado)</th>
              <th class="num">Error máx. |β̂−β|</th>
              <th class="num">MSE</th>
              <th class="num">R²</th>
            </tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    </div>
  `;
}

function renderSingleRunDetail(run: SingleRunResult, headingLabel: string): string {
  const { metrics, timings, config, deviceInfo } = run;
  const stabilityBadge = metrics.converged
    ? `<span class="badge badge--ok">Convergente y estable</span>`
    : metrics.isNumericallyStable
      ? `<span class="badge badge--warn">Estable sin reducción de pérdida</span>`
      : Number.isFinite(metrics.mse)
        ? `<span class="badge badge--failed">Inestable / Divergente (explosión numérica)</span>`
        : `<span class="badge badge--failed">Inestable / Divergente (NaN/Inf)</span>`;

  const totalForPct = Math.max(timings.totalTimeMs, 1e-6);
  const pct = (ms: number): string => `${((ms / totalForPct) * 100).toFixed(1)}%`;

  const predRows = metrics.predictionsSample
    .slice(0, 10)
    .map(
      (p) => `
      <tr>
        <td class="num">${p.sampleIndex + 1}</td>
        <td class="num"><code>${p.firstFeatureX.toFixed(4)}</code></td>
        <td class="num"><code>${p.actualY.toFixed(5)}</code></td>
        <td class="num"><code>${p.predictedY.toFixed(5)}</code></td>
        <td class="num"><code>${fmtSci(p.residual)}</code></td>
      </tr>
    `,
    )
    .join("");

  const adapterLabel =
    [deviceInfo.vendor, deviceInfo.architecture, deviceInfo.device, deviceInfo.description]
      .filter((s) => s.trim().length > 0)
      .join(" · ") || "No proporcionado por el navegador";

  return `
    <h3 class="exp-section-title">${escapeHtml(headingLabel)}</h3>

    <div class="exp-two-col">
      <div class="exp-panel" style="margin-bottom:0;">
        <h3>Calidad del modelo y estabilidad</h3>
        <dl class="info-list">
          <div class="info-row">
            <dt>Estado del entrenamiento</dt>
            <dd>${stabilityBadge}</dd>
          </div>
          <div class="info-row">
            <dt>MSE final (y RMSE)</dt>
            <dd><code>${fmtSci(metrics.mse)}</code> <span class="muted-note">(RMSE: ${fmtSci(metrics.rmse)})</span></dd>
          </div>
          <div class="info-row">
            <dt>Coeficiente de determinación (R²)</dt>
            <dd><strong><code>${Number.isFinite(metrics.r2) ? metrics.r2.toFixed(6) : String(metrics.r2)}</code></strong></dd>
          </div>
          <div class="info-row">
            <dt>Error máx. / MAE de coeficientes</dt>
            <dd><code>${fmtSci(metrics.maxCoefficientError)}</code> / <code>${fmtSci(metrics.maeCoefficientError)}</code></dd>
          </div>
          <div class="info-row">
            <dt>Reducción de MSE (época 0 → ${config.epochs})</dt>
            <dd><code>${fmtSci(metrics.initialMse)}</code> → <code>${fmtSci(metrics.finalMse)}</code> (${(metrics.lossReductionRatio * 100).toFixed(2)}%)</dd>
          </div>
          <div class="info-row">
            <dt>Residuales (media ± desv. est.)</dt>
            <dd><code>${fmtSci(metrics.residualSummary.mean)}</code> ± <code>${fmtSci(metrics.residualSummary.std)}</code></dd>
          </div>
        </dl>
      </div>

      <div class="exp-panel" style="margin-bottom:0;">
        <h3>Condiciones del experimento y dispositivo</h3>
        <dl class="info-list">
          <div class="info-row">
            <dt>Identificador</dt>
            <dd><code>${escapeHtml(run.experimentId)}</code></dd>
          </div>
          <div class="info-row">
            <dt>Dataset</dt>
            <dd>N = ${config.sampleCount.toLocaleString("es")}, D = ${config.featureCount}, σ = ${config.noiseStd}, seed = ${config.seed}</dd>
          </div>
          <div class="info-row">
            <dt>Hiperparámetros</dt>
            <dd>${config.epochs} épocas · η = ${config.learningRate}</dd>
          </div>
          <div class="info-row">
            <dt>Despacho WebGPU</dt>
            <dd>${run.rowBlocks} bloques × ${run.workgroupSize} hilos/workgroup</dd>
          </div>
          <div class="info-row">
            <dt>Adaptador GPU</dt>
            <dd>${escapeHtml(adapterLabel)}</dd>
          </div>
          <div class="info-row">
            <dt>Límites activos / Timestamps</dt>
            <dd>maxStorage: ${formatBytes(deviceInfo.maxStorageBufferBindingSize)} · timestamp-query: ${deviceInfo.timestampQueryEnabled ? "Sí" : "No"}</dd>
          </div>
        </dl>
      </div>
    </div>

    ${renderLossCurveSvg(metrics.lossHistory, metrics.finalMse)}

    <h3 class="exp-section-title">Medición de rendimiento desglosada (Fases A–E)</h3>
    <div class="exp-panel">
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Fase</th>
              <th>Operaciones incluidas</th>
              <th class="num">Tiempo</th>
              <th class="num">% Total</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>A. Inicialización</strong></td>
              <td>
                Contexto WebGPU, creación de buffers y bindGroup
                ${timings.pipelinesCompiledCold
                  ? `<span class="muted-note">(incluye compilación en frío de shader/pipelines: ${timings.coldPipelineCompileMs.toFixed(3)} ms)</span>`
                  : `<span class="muted-note">(pipelines WGSL previamente compilados y reutilizados; compilación = 0 ms)</span>`}
              </td>
              <td class="num"><code>${fmtMs(timings.initTimeMs)}</code></td>
              <td class="num">${pct(timings.initTimeMs)}</td>
            </tr>
            <tr>
              <td><strong>B. Transferencia CPU→GPU</strong></td>
              <td><code>writeBuffer()</code> de params, matriz X, vector Y, pesos iniciales y estado + espera <code>onSubmittedWorkDone()</code></td>
              <td class="num"><code>${fmtMs(timings.transferTimeMs)}</code></td>
              <td class="num">${pct(timings.transferTimeMs)}</td>
            </tr>
            <tr>
              <td><strong>C. Ejecución en GPU</strong></td>
              <td>Codificación y envío de ${config.epochs} épocas (3 pases/época) + evaluación final (5 pases) + espera <code>onSubmittedWorkDone()</code></td>
              <td class="num"><code>${fmtMs(timings.gpuExecutionTimeMs)}</code></td>
              <td class="num">${pct(timings.gpuExecutionTimeMs)}</td>
            </tr>
            <tr>
              <td><strong>C'. GPU Timestamp Query</strong></td>
              <td>${escapeHtml(timings.gpuTimestampNote)}</td>
              <td class="num"><code>${fmtMs(timings.gpuTimestampMs)}</code></td>
              <td class="num">—</td>
            </tr>
            <tr>
              <td><strong>D. Recuperación GPU→CPU</strong></td>
              <td><code>copyBufferToBuffer()</code> a staging + <code>mapAsync(READ)</code> + lectura de pesos, historial, métricas y muestra + <code>unmap()</code></td>
              <td class="num"><code>${fmtMs(timings.readbackTimeMs)}</code></td>
              <td class="num">${pct(timings.readbackTimeMs)}</td>
            </tr>
            <tr>
              <td><strong>E. Tiempo total (A+B+C+D)</strong></td>
              <td>Suma exacta de las fases instrumentadas <span class="muted-note">(reloj continuo de pared: ${timings.wallClockTotalMs.toFixed(3)} ms)</span></td>
              <td class="num"><strong><code>${fmtMs(timings.totalTimeMs)}</code></strong></td>
              <td class="num"><strong>100.0%</strong></td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="exp-note">
        <strong>Nota metodológica sobre <code>performance.now()</code>:</strong> las fases medidas en CPU sincronizadas con <code>device.queue.onSubmittedWorkDone()</code> representan tiempo de pared (<em>wall-clock</em>) e incluyen la sobrecarga de codificación, cola, IPC del navegador y controlador gráfico; además, los navegadores reducen la resolución del reloj por seguridad (mitigaciones Spectre). No equivalen al tiempo exclusivo del silicio GPU.
      </p>
    </div>

    ${renderTimingBreakdownSvg(timings)}

    <h3 class="exp-section-title">Coeficientes reales vs. estimados</h3>
    <div class="exp-panel">
      ${renderCoefficientsSection(metrics.coefficientComparisons)}
    </div>

    <h3 class="exp-section-title">Muestra de predicciones y residuales (primeras ${Math.min(10, metrics.predictionsSample.length)} observaciones)</h3>
    <div class="exp-panel">
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th class="num">#</th>
              <th class="num">x₁</th>
              <th class="num">y real</th>
              <th class="num">ŷ predicho</th>
              <th class="num">Residual (y − ŷ)</th>
            </tr>
          </thead>
          <tbody>${predRows}</tbody>
        </table>
      </div>
      <p class="exp-note">
        Resumen sobre las ${config.sampleCount.toLocaleString("es")} observaciones en GPU: media de residuales = <code>${fmtSci(metrics.residualSummary.mean)}</code>, desv. estándar = <code>${fmtSci(metrics.residualSummary.std)}</code>. En la muestra recuperada (${metrics.residualSummary.sampleCountShown} obs.): mín = <code>${fmtSci(metrics.residualSummary.sampleMin)}</code>, máx = <code>${fmtSci(metrics.residualSummary.sampleMax)}</code>.
      </p>
    </div>
  `;
}

function renderSummaryStatsRow(label: string, stats: MetricSummaryStats | null): string {
  if (!stats) {
    return `
      <tr>
        <td>${escapeHtml(label)}</td>
        <td colspan="6" class="muted">No disponible en este dispositivo/navegador</td>
      </tr>
    `;
  }
  const outliersText =
    stats.outlierRepetitions.length > 0
      ? `Rep. ${stats.outlierRepetitions.join(", ")} (conservados)`
      : stats.count < 4
        ? "Requiere ≥ 4 rep."
        : "Ninguno";

  return `
    <tr>
      <td><strong>${escapeHtml(label)}</strong></td>
      <td class="num"><code>${stats.mean.toFixed(3)}</code></td>
      <td class="num"><code>${stats.median.toFixed(3)}</code></td>
      <td class="num"><code>${stats.stdDev.toFixed(3)}</code></td>
      <td class="num"><code>${stats.min.toFixed(3)}</code></td>
      <td class="num"><code>${stats.max.toFixed(3)}</code></td>
      <td>${escapeHtml(outliersText)}</td>
    </tr>
  `;
}

function renderRepeatedResults(result: RepeatedExperimentResult): string {
  const outlierSet = new Set(result.stats.totalTimeMs.outlierRepetitions);
  const { consistency } = result;
  const consistencyBadge = consistency.isConsistent
    ? `<span class="badge badge--ok">Consistente</span>`
    : `<span class="badge badge--warn">Variación detectada</span>`;

  const runRows: string[] = [];

  // Fila de warm-up claramente diferenciada
  const w = result.warmupRun;
  runRows.push(`
    <tr class="exp-row-warmup">
      <td><strong>Warm-up</strong> <span class="muted-note">(excluido de media/mediana)</span></td>
      <td class="num"><code>${w.timings.initTimeMs.toFixed(3)}</code><div class="muted-note">compil.: ${w.timings.coldPipelineCompileMs.toFixed(2)}</div></td>
      <td class="num"><code>${w.timings.transferTimeMs.toFixed(3)}</code></td>
      <td class="num"><code>${w.timings.gpuExecutionTimeMs.toFixed(3)}</code></td>
      <td class="num"><code>${w.timings.gpuTimestampMs !== null ? w.timings.gpuTimestampMs.toFixed(3) : "—"}</code></td>
      <td class="num"><code>${w.timings.readbackTimeMs.toFixed(3)}</code></td>
      <td class="num"><strong><code>${w.timings.totalTimeMs.toFixed(3)}</code></strong></td>
      <td class="num"><code>${fmtSci(w.metrics.mse)}</code></td>
      <td>Calentamiento</td>
    </tr>
  `);

  for (const run of result.measuredRuns) {
    const isOutlier = outlierSet.has(run.repetitionNumber);
    runRows.push(`
      <tr class="${isOutlier ? "exp-row-outlier" : ""}">
        <td>Repetición ${run.repetitionNumber}</td>
        <td class="num"><code>${run.timings.initTimeMs.toFixed(3)}</code></td>
        <td class="num"><code>${run.timings.transferTimeMs.toFixed(3)}</code></td>
        <td class="num"><code>${run.timings.gpuExecutionTimeMs.toFixed(3)}</code></td>
        <td class="num"><code>${run.timings.gpuTimestampMs !== null ? run.timings.gpuTimestampMs.toFixed(3) : "—"}</code></td>
        <td class="num"><code>${run.timings.readbackTimeMs.toFixed(3)}</code></td>
        <td class="num"><strong><code>${run.timings.totalTimeMs.toFixed(3)}</code></strong></td>
        <td class="num"><code>${fmtSci(run.metrics.mse)}</code></td>
        <td>${isOutlier ? `<span class="badge badge--warn">Atípico IQR</span>` : "Normal"}</td>
      </tr>
    `);
  }

  return `
    <h3 class="exp-section-title">Análisis de repeticiones (1 warm-up + ${result.measuredRuns.length} repeticiones medidas)</h3>
    <div class="exp-panel">
      <dl class="info-list" style="margin-bottom:1rem;">
        <div class="info-row">
          <dt>Consistencia numérica entre repeticiones</dt>
          <dd>${consistencyBadge} <span class="muted-note">(dispersión máx. coef: ${fmtSci(consistency.maxCoefSpread)}, MSE: ${fmtSci(consistency.maxMseSpread)}, R²: ${fmtSci(consistency.maxR2Spread)})</span></dd>
        </div>
        <div class="info-row">
          <dt>Compilación en frío (registrada solo en warm-up)</dt>
          <dd><code>${w.timings.coldPipelineCompileMs.toFixed(3)} ms</code> <span class="muted-note">(no mezclada con las ${result.measuredRuns.length} repeticiones medidas)</span></dd>
        </div>
      </dl>

      <div class="table-wrap" style="margin-bottom:1rem;">
        <table>
          <thead>
            <tr>
              <th>Métrica de tiempo (ms)</th>
              <th class="num">Media</th>
              <th class="num">Mediana</th>
              <th class="num">Desv. Est. (s)</th>
              <th class="num">Mín</th>
              <th class="num">Máx</th>
              <th>Atípicos (Tukey IQR)</th>
            </tr>
          </thead>
          <tbody>
            ${renderSummaryStatsRow("A. Inicialización (recursos)", result.stats.initTimeMs)}
            ${renderSummaryStatsRow("B. Transferencia CPU→GPU", result.stats.transferTimeMs)}
            ${renderSummaryStatsRow("C. Ejecución en GPU (host-sync)", result.stats.gpuExecutionTimeMs)}
            ${renderSummaryStatsRow("C'. GPU Timestamps (QuerySet)", result.stats.gpuTimestampMs)}
            ${renderSummaryStatsRow("D. Recuperación GPU→CPU", result.stats.readbackTimeMs)}
            ${renderSummaryStatsRow("E. Tiempo total", result.stats.totalTimeMs)}
          </tbody>
        </table>
      </div>

      <h3 style="margin-top:1rem;">Registro individual de cada ejecución</h3>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Ejecución</th>
              <th class="num">Init (ms)</th>
              <th class="num">Transf. (ms)</th>
              <th class="num">GPU (ms)</th>
              <th class="num">TS GPU (ms)</th>
              <th class="num">Lect. (ms)</th>
              <th class="num">Total (ms)</th>
              <th class="num">MSE</th>
              <th>Observación</th>
            </tr>
          </thead>
          <tbody>${runRows.join("")}</tbody>
        </table>
      </div>
      <p class="exp-note">
        Los valores atípicos se detectan mediante el criterio de Tukey (fuera de [Q₁ − 1.5·IQR, Q₃ + 1.5·IQR]) sobre las repeticiones medidas y se conservan en el cálculo y en la exportación CSV para transparencia experimental.
      </p>
    </div>

    ${renderRepetitionsSvg(result)}
  `;
}

function renderSessionHistory(rows: CsvExportRow[]): string {
  if (rows.length === 0) {
    return `
      <div class="exp-panel">
        <h3>Historial experimental de la sesión (Exportación CSV)</h3>
        <p class="muted">Aún no se ha ejecutado ningún experimento. Ejecuta un entrenamiento, repetición o prueba matemática para acumular registros reales exportables a CSV.</p>
      </div>
    `;
  }

  const recentRows = rows.slice(-25).reverse();
  const tableRows = recentRows
    .map(
      ({ run, isOutlierTotalMs }) => `
      <tr class="${run.runType === "warmup" ? "exp-row-warmup" : isOutlierTotalMs ? "exp-row-outlier" : ""}">
        <td><code>${escapeHtml(run.experimentId)}</code></td>
        <td>${escapeHtml(run.runType)}${run.runType === "repetition" ? ` #${run.repetitionNumber}` : ""}</td>
        <td class="num">${run.config.sampleCount.toLocaleString("es")}</td>
        <td class="num">${run.config.featureCount}</td>
        <td class="num">${run.config.epochs}</td>
        <td class="num"><code>${fmtSci(run.metrics.mse)}</code></td>
        <td class="num"><code>${Number.isFinite(run.metrics.r2) ? run.metrics.r2.toFixed(5) : "—"}</code></td>
        <td class="num"><code>${run.timings.gpuExecutionTimeMs.toFixed(2)}</code></td>
        <td class="num"><strong><code>${run.timings.totalTimeMs.toFixed(2)}</code></strong></td>
      </tr>
    `,
    )
    .join("");

  return `
    <div class="exp-panel">
      <div class="exp-history-header">
        <h3>Historial experimental real (${rows.length} registro${rows.length === 1 ? "" : "s"} listo${rows.length === 1 ? "" : "s"} para CSV)</h3>
        <span class="muted-note">Mostrando los últimos ${recentRows.length} registros</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID Experimento</th>
              <th>Tipo</th>
              <th class="num">N</th>
              <th class="num">D</th>
              <th class="num">Épocas</th>
              <th class="num">MSE</th>
              <th class="num">R²</th>
              <th class="num">GPU (ms)</th>
              <th class="num">Total (ms)</th>
            </tr>
          </thead>
          <tbody>${tableRows}</tbody>
        </table>
      </div>
    </div>
  `;
}

export function mountExperimentalEvaluation(container: HTMLElement): void {
  const sampleOptionsHtml = DATASET_SIZE_PRESETS.map(
    (opt) => `<option value="${opt.value}" ${opt.value === 10_000 ? "selected" : ""}>${escapeHtml(opt.label)}</option>`,
  ).join("");

  const featureOptionsHtml = FEATURE_COUNT_PRESETS.map(
    (opt) => `<option value="${opt.value}" ${opt.value === 2 ? "selected" : ""}>${escapeHtml(opt.label)}</option>`,
  ).join("");

  container.innerHTML = `
    <div class="exp-header">
      <h2>Evaluación experimental de regresión lineal en WebGPU</h2>
      <p class="subtitle">
        Validación matemática, escalamiento con datasets sintéticos reproducibles, desglose de tiempos (A–E), análisis de repeticiones y exportación CSV (Descenso de Gradiente vectorizado en WGSL).
      </p>
    </div>

    <div class="exp-panel">
      <h3>Configuración del experimento</h3>
      <div class="exp-form-grid">
        <div class="exp-field">
          <label for="exp-samples">Número de muestras (N)</label>
          <select id="exp-samples">${sampleOptionsHtml}</select>
        </div>
        <div class="exp-field">
          <label for="exp-features">Características (D)</label>
          <select id="exp-features">${featureOptionsHtml}</select>
        </div>
        <div class="exp-field">
          <label for="exp-epochs">Épocas</label>
          <input type="number" id="exp-epochs" min="1" max="5000" step="10" value="200" />
        </div>
        <div class="exp-field">
          <label for="exp-lr">Tasa de aprendizaje (η)</label>
          <input type="number" id="exp-lr" min="0.0001" max="10" step="0.01" value="0.1" />
        </div>
        <div class="exp-field">
          <label for="exp-noise">Ruido gaussiano (σ)</label>
          <input type="number" id="exp-noise" min="0" max="100" step="0.05" value="0" />
        </div>
        <div class="exp-field">
          <label for="exp-seed">Semilla reproducible</label>
          <input type="number" id="exp-seed" step="1" value="42" />
        </div>
        <div class="exp-field">
          <label for="exp-reps">Repeticiones medidas (+1 warm-up)</label>
          <input type="number" id="exp-reps" min="1" max="30" step="1" value="5" />
        </div>
      </div>

      <div id="exp-memory-bar" class="exp-memory-bar">Calculando requisitos de memoria…</div>

      <div class="exp-actions">
        <button type="button" class="btn btn--secondary" id="exp-generate-btn">Generar dataset sintético</button>
        <button type="button" class="btn" id="exp-train-btn">Ejecutar entrenamiento</button>
        <button type="button" class="btn" id="exp-repeat-btn">Repetir experimento</button>
        <button type="button" class="btn btn--secondary" id="exp-math-suite-btn">Validación matemática</button>
        <button type="button" class="btn btn--secondary" id="exp-export-csv-btn" disabled>Exportar CSV (0)</button>
        <button type="button" class="btn btn--secondary" id="exp-clear-history-btn" disabled>Limpiar historial</button>
      </div>
    </div>

    <div id="exp-status" class="exp-status"></div>
    <div id="exp-dataset-output"></div>
    <div id="exp-math-output"></div>
    <div id="exp-results-output"></div>
    <div id="exp-history-output"></div>
  `;

  const samplesEl = container.querySelector<HTMLSelectElement>("#exp-samples");
  const featuresEl = container.querySelector<HTMLSelectElement>("#exp-features");
  const epochsEl = container.querySelector<HTMLInputElement>("#exp-epochs");
  const lrEl = container.querySelector<HTMLInputElement>("#exp-lr");
  const noiseEl = container.querySelector<HTMLInputElement>("#exp-noise");
  const seedEl = container.querySelector<HTMLInputElement>("#exp-seed");
  const repsEl = container.querySelector<HTMLInputElement>("#exp-reps");

  const memoryBar = container.querySelector<HTMLDivElement>("#exp-memory-bar");
  const generateBtn = container.querySelector<HTMLButtonElement>("#exp-generate-btn");
  const trainBtn = container.querySelector<HTMLButtonElement>("#exp-train-btn");
  const repeatBtn = container.querySelector<HTMLButtonElement>("#exp-repeat-btn");
  const mathSuiteBtn = container.querySelector<HTMLButtonElement>("#exp-math-suite-btn");
  const exportCsvBtn = container.querySelector<HTMLButtonElement>("#exp-export-csv-btn");
  const clearHistoryBtn = container.querySelector<HTMLButtonElement>("#exp-clear-history-btn");

  const statusOut = container.querySelector<HTMLDivElement>("#exp-status");
  const datasetOut = container.querySelector<HTMLDivElement>("#exp-dataset-output");
  const mathOut = container.querySelector<HTMLDivElement>("#exp-math-output");
  const resultsOut = container.querySelector<HTMLDivElement>("#exp-results-output");
  const historyOut = container.querySelector<HTMLDivElement>("#exp-history-output");

  if (
    !samplesEl ||
    !featuresEl ||
    !epochsEl ||
    !lrEl ||
    !noiseEl ||
    !seedEl ||
    !repsEl ||
    !memoryBar ||
    !generateBtn ||
    !trainBtn ||
    !repeatBtn ||
    !mathSuiteBtn ||
    !exportCsvBtn ||
    !clearHistoryBtn ||
    !statusOut ||
    !datasetOut ||
    !mathOut ||
    !resultsOut ||
    !historyOut
  ) {
    return;
  }

  let deviceLimits: DeviceMemoryLimits | null = null;
  let webgpuUnavailableMessage: string | null = null;
  let currentDataset: SyntheticDataset | null = null;
  let isBusy = false;
  const sessionCsvRows: CsvExportRow[] = [];

  function readConfigFromForm(): ExperimentConfig {
    return {
      sampleCount: Number.parseInt(samplesEl!.value, 10),
      featureCount: Number.parseInt(featuresEl!.value, 10),
      epochs: Number.parseInt(epochsEl!.value, 10),
      learningRate: Number.parseFloat(lrEl!.value),
      noiseStd: Number.parseFloat(noiseEl!.value),
      seed: Number.parseInt(seedEl!.value, 10),
      repetitions: Number.parseInt(repsEl!.value, 10),
    };
  }

  function updateCsvControls(): void {
    exportCsvBtn!.textContent = `Exportar CSV (${sessionCsvRows.length})`;
    exportCsvBtn!.disabled = isBusy || sessionCsvRows.length === 0;
    clearHistoryBtn!.disabled = isBusy || sessionCsvRows.length === 0;
    historyOut!.innerHTML = renderSessionHistory(sessionCsvRows);
  }

  function setBusy(busy: boolean): void {
    isBusy = busy;
    generateBtn!.disabled = busy;
    mathSuiteBtn!.disabled = busy || webgpuUnavailableMessage !== null;
    updateMemoryPreview();
    updateCsvControls();
  }

  function setStatus(kind: "info" | "ok" | "warn" | "failed" | "clear", title: string, detail = ""): void {
    if (kind === "clear") {
      statusOut!.innerHTML = "";
      return;
    }
    statusOut!.innerHTML = `
      <div class="exp-banner exp-banner--${kind}">
        <strong>${escapeHtml(title)}</strong>
        ${detail ? `<p>${escapeHtml(detail)}</p>` : ""}
      </div>
    `;
  }

  function updateMemoryPreview(): void {
    const config = readConfigFromForm();
    const configErrors = validateExperimentConfig(config);
    const estimate = estimateExperimentMemory(config, deviceLimits);

    const limitInfo = deviceLimits
      ? ` · Límite dispositivo: maxStorage=${formatBytes(deviceLimits.maxStorageBufferBindingSize)}, maxBuffer=${formatBytes(deviceLimits.maxBufferSize)}`
      : webgpuUnavailableMessage
        ? " · WebGPU no disponible en este navegador"
        : " · Consultando límites WebGPU…";

    if (configErrors.length > 0) {
      memoryBar!.className = "exp-memory-bar exp-memory-bar--error";
      memoryBar!.textContent = `Parámetros inválidos: ${configErrors.join(" ")}`;
      trainBtn!.disabled = true;
      repeatBtn!.disabled = true;
      generateBtn!.disabled = true;
      return;
    }

    if (estimate.exceedsDeviceLimits) {
      memoryBar!.className = "exp-memory-bar exp-memory-bar--error";
      memoryBar!.textContent = `Excede límites del dispositivo/memoria: ${estimate.limitErrors.join(" ")}`;
      trainBtn!.disabled = true;
      repeatBtn!.disabled = true;
      generateBtn!.disabled = isBusy || estimate.estimatedCpuBytes > 1_073_741_824;
      return;
    }

    if (webgpuUnavailableMessage) {
      memoryBar!.className = "exp-memory-bar exp-memory-bar--error";
      memoryBar!.textContent = `WebGPU no disponible: ${webgpuUnavailableMessage}`;
      trainBtn!.disabled = true;
      repeatBtn!.disabled = true;
      return;
    }

    if (estimate.warnings.length > 0) {
      memoryBar!.className = "exp-memory-bar exp-memory-bar--warn";
      memoryBar!.textContent = `Estimación VRAM: ${formatBytes(estimate.totalGpuBytes)} (matriz X: ${formatBytes(estimate.xBufferBytes)})${limitInfo}. Aviso: ${estimate.warnings.join(" ")}`;
    } else {
      memoryBar!.className = "exp-memory-bar";
      memoryBar!.textContent = `Estimación VRAM: ${formatBytes(estimate.totalGpuBytes)} (matriz X: ${formatBytes(estimate.xBufferBytes)}, Y: ${formatBytes(estimate.yBufferBytes)})${limitInfo}.`;
    }

    trainBtn!.disabled = isBusy;
    repeatBtn!.disabled = isBusy;
    generateBtn!.disabled = isBusy;
  }

  function ensureDatasetForConfig(config: ExperimentConfig): SyntheticDataset {
    if (configMatchesDataset(config, currentDataset) && currentDataset) {
      return currentDataset;
    }
    // Libera referencia previa antes de reservar un dataset potencialmente grande.
    currentDataset = null;
    const generated = generateSyntheticDataset(config, deviceLimits);
    currentDataset = generated;
    datasetOut!.innerHTML = renderDatasetSummary(generated);
    return generated;
  }

  async function initDeviceLimitsPreview(): Promise<void> {
    const initRes = await initializeWebGPU();
    if (initRes.ok) {
      deviceLimits = readDeviceMemoryLimits(initRes.context.device);
      webgpuUnavailableMessage = null;
    } else {
      deviceLimits = null;
      webgpuUnavailableMessage = initRes.message;
    }
    updateMemoryPreview();
    mathSuiteBtn!.disabled = isBusy || webgpuUnavailableMessage !== null;
  }

  for (const input of [samplesEl, featuresEl, epochsEl, lrEl, noiseEl, seedEl, repsEl]) {
    input.addEventListener("change", updateMemoryPreview);
    input.addEventListener("input", updateMemoryPreview);
  }

  generateBtn.addEventListener("click", () => {
    const config = readConfigFromForm();
    const configErrors = validateExperimentConfig(config);
    if (configErrors.length > 0) {
      setStatus("failed", "Configuración inválida", configErrors.join(" "));
      return;
    }

    setBusy(true);
    setStatus(
      "info",
      "Generando dataset sintético reproducible…",
      `N = ${config.sampleCount.toLocaleString("es")}, D = ${config.featureCount}, semilla = ${config.seed}.`,
    );

    setTimeout(() => {
      try {
        currentDataset = null;
        const ds = generateSyntheticDataset(config, deviceLimits);
        currentDataset = ds;
        datasetOut!.innerHTML = renderDatasetSummary(ds);
        setStatus(
          "ok",
          "Dataset sintético generado correctamente.",
          `N = ${ds.sampleCount.toLocaleString("es")} × D = ${ds.featureCount} (${formatBytes(ds.byteLengthX)}) generado en ${ds.generationTimeMs.toFixed(2)} ms.`,
        );
      } catch (error) {
        setStatus("failed", "No se pudo generar el dataset sintético.", describeError(error));
      } finally {
        setBusy(false);
      }
    }, 0);
  });

  trainBtn.addEventListener("click", () => {
    void (async () => {
      const config = readConfigFromForm();
      const configErrors = validateExperimentConfig(config);
      if (configErrors.length > 0) {
        setStatus("failed", "Configuración inválida", configErrors.join(" "));
        return;
      }

      setBusy(true);
      setStatus(
        "info",
        "Ejecutando entrenamiento en WebGPU…",
        `N = ${config.sampleCount.toLocaleString("es")}, D = ${config.featureCount}, ${config.epochs} épocas, η = ${config.learningRate}.`,
      );

      try {
        // Permite pintar el estado antes de operaciones largas de generación/GPU.
        await new Promise((resolve) => setTimeout(resolve, 0));
        const ds = ensureDatasetForConfig(config);
        const experimentId = createExperimentId(config);
        const result = await runSingleLinearRegressionExperiment(ds, config, {
          experimentId,
          runType: "single",
          repetitionNumber: 0,
        });

        sessionCsvRows.push({ run: result, isOutlierTotalMs: false });
        resultsOut!.innerHTML = renderSingleRunDetail(
          result,
          "Resultados de la ejecución individual en WebGPU",
        );

        if (result.metrics.converged) {
          setStatus(
            "ok",
            "Entrenamiento completado en WebGPU.",
            `MSE = ${fmtSci(result.metrics.mse)}, R² = ${result.metrics.r2.toFixed(6)}, Tiempo total = ${result.timings.totalTimeMs.toFixed(2)} ms.`,
          );
        } else {
          setStatus(
            "warn",
            "Entrenamiento finalizado con advertencia de estabilidad.",
            "Revisa la tasa de aprendizaje (η) y la curva de pérdida: el modelo no redujo el MSE o divergió numéricamente.",
          );
        }
      } catch (error) {
        setStatus("failed", "Error durante el entrenamiento en WebGPU.", describeError(error));
      } finally {
        setBusy(false);
      }
    })();
  });

  repeatBtn.addEventListener("click", () => {
    void (async () => {
      const config = readConfigFromForm();
      const configErrors = validateExperimentConfig(config);
      if (configErrors.length > 0) {
        setStatus("failed", "Configuración inválida", configErrors.join(" "));
        return;
      }

      setBusy(true);
      setStatus(
        "info",
        `Preparando experimento repetido (1 warm-up + ${config.repetitions} repeticiones)…`,
        `N = ${config.sampleCount.toLocaleString("es")}, D = ${config.featureCount}, ${config.epochs} épocas.`,
      );

      try {
        await new Promise((resolve) => setTimeout(resolve, 0));
        const ds = ensureDatasetForConfig(config);

        const repeated = await runRepeatedLinearRegressionExperiment(ds, config, {
          onProgress(label, step, totalSteps) {
            setStatus("info", `${label} (${step}/${totalSteps})`);
          },
        });

        sessionCsvRows.push(...repeatedResultToCsvRows(repeated));

        const lastRun = repeated.measuredRuns[repeated.measuredRuns.length - 1];
        resultsOut!.innerHTML =
          renderRepeatedResults(repeated) +
          renderSingleRunDetail(
            lastRun,
            `Detalle del modelo entrenado (última repetición medida #${lastRun.repetitionNumber})`,
          );

        setStatus(
          "ok",
          `Experimento repetido completado (${repeated.measuredRuns.length} mediciones + 1 warm-up).`,
          `Media total: ${repeated.stats.totalTimeMs.mean.toFixed(2)} ms · Mediana: ${repeated.stats.totalTimeMs.median.toFixed(2)} ms · DE: ${repeated.stats.totalTimeMs.stdDev.toFixed(2)} ms.`,
        );
      } catch (error) {
        setStatus("failed", "Error durante las repeticiones experimentales.", describeError(error));
      } finally {
        setBusy(false);
      }
    })();
  });

  mathSuiteBtn.addEventListener("click", () => {
    void (async () => {
      setBusy(true);
      setStatus(
        "info",
        "Ejecutando batería de validación matemática controlada…",
        "Evaluando y = β₀ + β₁x (sin ruido y con ruido controlado) y D = 2 sin ruido.",
      );

      try {
        await new Promise((resolve) => setTimeout(resolve, 0));
        const suite = createMathValidationSuite();
        const suiteResults = await runMathValidationSuite(suite);

        for (const item of suiteResults) {
          sessionCsvRows.push({ run: item.run, isOutlierTotalMs: false });
        }

        mathOut!.innerHTML = renderMathSuiteResults(suiteResults);
        const passed = suiteResults.filter((r) => r.passed).length;
        setStatus(
          passed === suiteResults.length ? "ok" : "failed",
          `Validación matemática completada: ${passed}/${suiteResults.length} casos superados.`,
          "Los registros reales de las pruebas se añadieron al historial exportable en CSV.",
        );
      } catch (error) {
        setStatus("failed", "Error en la batería de validación matemática.", describeError(error));
      } finally {
        setBusy(false);
      }
    })();
  });

  exportCsvBtn.addEventListener("click", () => {
    try {
      const filename = downloadExperimentsCsv(sessionCsvRows);
      setStatus(
        "ok",
        "Resultados experimentales exportados a CSV.",
        `Archivo descargado: ${filename} (${sessionCsvRows.length} registros reales).`,
      );
    } catch (error) {
      setStatus("failed", "No se pudo exportar el archivo CSV.", describeError(error));
    }
  });

  clearHistoryBtn.addEventListener("click", () => {
    sessionCsvRows.length = 0;
    updateCsvControls();
    setStatus("info", "Historial de exportación CSV limpiado.");
  });

  updateCsvControls();
  updateMemoryPreview();
  void initDeviceLimitsPreview();
}
