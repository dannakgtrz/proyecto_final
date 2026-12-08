// Componente de interfaz para la Etapa 6:
// "Comparación de rendimiento: WebGPU vs. TensorFlow.js"
// Detecta backends reales de TensorFlow.js, permite seleccionar implementaciones y
// parámetros equivalentes, ejecuta secuencialmente con protocolo warm-up + repeticiones,
// muestra tablas comparativas, equivalencia matemática, 5 gráficas SVG reales y exporta CSV.

import {
  IMPLEMENTATION_CATALOG,
  type ComparisonExperimentResult,
  type ImplementationBenchmarkResult,
  type ImplementationId,
  type TfjsBackendProbeReport,
} from "../types/comparison";
import {
  DATASET_SIZE_PRESETS,
  FEATURE_COUNT_PRESETS,
  type DeviceMemoryLimits,
  type ExperimentConfig,
  type SyntheticDataset,
} from "../types/experiments";
import {
  renderBackendTimingComparisonSvg,
  renderMseComparisonSvg,
  renderR2ComparisonSvg,
  renderScalingByFeaturesSvg,
  renderTimeByDatasetSizeSvg,
} from "../utils/comparisonCharts";
import {
  comparisonResultToCsvRows,
  downloadComparisonCsv,
  type ComparisonCsvRow,
} from "../utils/comparisonCsvExport";
import {
  checkImplementationPreflight,
  runFrameworkComparison,
} from "../utils/comparisonRunner";
import { readDeviceMemoryLimits } from "../utils/linearRegressionExperiment";
import { validateExperimentConfig } from "../utils/syntheticDataset";
import { describeError, escapeHtml } from "../utils/text";
import { detectTfjsBackends, getTfjsVersion, TFJS_BACKENDS } from "../utils/tfjsBackends";
import { initializeWebGPU } from "../utils/webgpuDevice";

const SELECTABLE_IMPLEMENTATIONS: readonly ImplementationId[] = [
  "webgpu-native",
  "tfjs-webgpu",
  "tfjs-webgl",
  "tfjs-cpu",
];

function fmtSci(value: number | null): string {
  if (value === null || !Number.isFinite(value)) return "—";
  if (value === 0) return "0.000000";
  const abs = Math.abs(value);
  if (abs < 1e-4 || abs >= 1e6) return value.toExponential(3);
  return value.toFixed(6);
}

function fmtMs(value: number | null): string {
  if (value === null || !Number.isFinite(value)) return "—";
  return `${value.toFixed(2)} ms`;
}

function renderBackendProbeTable(report: TfjsBackendProbeReport | null): string {
  if (!report) {
    return `<p class="muted">Verificando backends disponibles de TensorFlow.js…</p>`;
  }

  const rows = TFJS_BACKENDS.map((name) => {
    const st = report.backends[name];
    const badge = st.available
      ? `<span class="badge badge--ok">Disponible</span>`
      : `<span class="badge badge--failed">No disponible</span>`;
    const activeText = st.verifiedActiveBackend ?? "—";
    const infoText = st.available ? st.details : st.error ?? "Sin detalles";
    return `
      <tr>
        <td><strong><code>${escapeHtml(name)}</code></strong></td>
        <td>${badge}</td>
        <td><code>${escapeHtml(activeText)}</code></td>
        <td class="num"><code>${st.initTimeMs !== null ? `${st.initTimeMs.toFixed(2)} ms` : "—"}</code></td>
        <td>${escapeHtml(infoText)}</td>
      </tr>
    `;
  }).join("");

  return `
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Backend TF.js</th>
            <th>Estado real</th>
            <th>Backend verificado</th>
            <th class="num">Init sonda</th>
            <th>Detalles / causa de indisponibilidad</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    </div>
    <p class="exp-note">
      Versión oficial instalada: <code>@tensorflow/tfjs-core ${escapeHtml(report.tfjsVersion)}</code> (con <code>backend-cpu</code>, <code>backend-webgl</code> y <code>backend-webgpu</code>). Cada backend se comprobó mediante inicialización explícita (<code>setBackend</code> + <code>ready</code>), verificación de <code>getBackend()</code> y prueba funcional con 0 fugas de tensores.
    </p>
  `;
}

function renderPrimaryComparisonTable(comparison: ComparisonExperimentResult): string {
  const rows = comparison.results
    .map((entry) => {
      if (entry.status !== "ok" || !entry.stats || entry.measuredRuns.length === 0) {
        const cls = entry.status === "skipped" ? "cmp-status-skipped" : "cmp-status-failed";
        const label = entry.status === "skipped" ? "Omitido" : "Error";
        return `
          <tr class="${cls}">
            <td><strong>${escapeHtml(entry.framework)}</strong></td>
            <td><code>${escapeHtml(entry.backendRequested)}</code></td>
            <td colspan="4"><strong>${label}:</strong> ${escapeHtml(entry.errorMessage ?? "No ejecutado")}</td>
          </tr>
        `;
      }

      const lastRun = entry.measuredRuns[entry.measuredRuns.length - 1];
      const trainStats = entry.stats.trainingTimeMs;
      const totalStats = entry.stats.totalTimeMs;
      const speedupLabel =
        entry.speedupTotalVsWebGPU !== null && entry.implementation !== "webgpu-native"
          ? ` <span class="muted-note">(${entry.speedupTotalVsWebGPU.toFixed(2)}× vs nativo)</span>`
          : "";

      return `
        <tr>
          <td><strong>${escapeHtml(entry.framework)}</strong> <span class="muted-note">#${entry.executionOrder}</span></td>
          <td><code>${escapeHtml(entry.backendActive ?? entry.backendRequested)}</code></td>
          <td class="num"><code>${fmtSci(lastRun.metrics.mse)}</code></td>
          <td class="num"><code>${Number.isFinite(lastRun.metrics.r2) ? lastRun.metrics.r2.toFixed(6) : "—"}</code></td>
          <td class="num">
            <strong><code>${trainStats.median.toFixed(2)} ms</code></strong>
            <div class="muted-note">media ${trainStats.mean.toFixed(2)} ± ${trainStats.stdDev.toFixed(2)}</div>
          </td>
          <td class="num">
            <strong><code>${totalStats.median.toFixed(2)} ms</code></strong>${speedupLabel}
            <div class="muted-note">media ${totalStats.mean.toFixed(2)} ± ${totalStats.stdDev.toFixed(2)}</div>
          </td>
        </tr>
      `;
    })
    .join("");

  return `
    <div class="exp-panel">
      <h3>Tabla comparativa principal (mediana ± desv. estándar de ${comparison.config.repetitions} repeticiones medidas)</h3>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Implementación</th>
              <th>Backend</th>
              <th class="num">MSE</th>
              <th class="num">R²</th>
              <th class="num">Tiempo de entrenamiento</th>
              <th class="num">Tiempo total</th>
            </tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
      <p class="exp-note">
        Orden de ejecución secuencial registrado: <code>${comparison.executionSequence.join(" → ")}</code>. Dataset compartido generado una sola vez en CPU en <code>${comparison.datasetGenerationTimeMs.toFixed(2)} ms</code> (excluido de los tiempos de entrenamiento y total).
      </p>
    </div>
  `;
}

function renderEquivalenceTable(comparison: ComparisonExperimentResult): string {
  const okEntries = comparison.results.filter(
    (r) => r.status === "ok" && r.measuredRuns.length > 0,
  );
  if (okEntries.length === 0) return "";

  const rows = okEntries
    .map((entry) => {
      const lastRun = entry.measuredRuns[entry.measuredRuns.length - 1];
      const eq = entry.equivalenceVsWebGPU;
      const leakText =
        entry.maxTensorLeak === null
          ? "N/A (buffers destruidos en finally)"
          : entry.maxTensorLeak === 0
            ? "0 tensores (limpio)"
            : `${entry.maxTensorLeak} tensor(es)`;

      if (entry.implementation === "webgpu-native") {
        return `
          <tr>
            <td><strong>${escapeHtml(entry.framework)}</strong> (<code>${escapeHtml(entry.backendActive ?? "")}</code>)</td>
            <td class="num"><code>${fmtSci(lastRun.metrics.maxCoefficientError)}</code></td>
            <td class="num"><em>Referencia</em></td>
            <td class="num"><em>Referencia</em></td>
            <td class="num"><em>Referencia</em></td>
            <td><span class="badge badge--ok">Referencia</span></td>
            <td>${escapeHtml(leakText)}</td>
          </tr>
        `;
      }

      const badge = !eq
        ? `<span class="badge badge--skipped">Sin referencia nativa</span>`
        : eq.withinTolerance
          ? `<span class="badge badge--ok">Equivalente</span>`
          : `<span class="badge badge--warn">Revisar diferencia</span>`;

      return `
        <tr>
          <td><strong>${escapeHtml(entry.framework)}</strong> (<code>${escapeHtml(entry.backendActive ?? "")}</code>)</td>
          <td class="num"><code>${fmtSci(lastRun.metrics.maxCoefficientError)}</code></td>
          <td class="num"><code>${eq ? fmtSci(eq.mseDiff) : "—"}</code></td>
          <td class="num"><code>${eq ? fmtSci(eq.maxCoefDiff) : "—"}</code></td>
          <td class="num"><code>${eq ? fmtSci(eq.maxPredictionDiff) : "—"}</code></td>
          <td>${badge}</td>
          <td>${escapeHtml(leakText)}</td>
        </tr>
      `;
    })
    .join("");

  return `
    <div class="exp-panel">
      <h3>Equivalencia matemática y control de memoria de tensores</h3>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Implementación</th>
              <th class="num">|β̂ − β_real| máx</th>
              <th class="num">|ΔMSE| vs nativo</th>
              <th class="num">|Δβ̂| máx vs nativo</th>
              <th class="num">|Δŷ| máx vs nativo</th>
              <th>Equivalencia</th>
              <th>Control de fugas</th>
            </tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
      <p class="exp-note">
        Todos los modelos emplean exactamente el mismo <code>Float32Array</code> de entrada, inicialización en cero, pérdida MSE y descenso de gradiente por lotes en aritmética IEEE-754 <code>f32</code>.
      </p>
    </div>
  `;
}

function renderPhasesAndWarmupTable(comparison: ComparisonExperimentResult): string {
  const okEntries = comparison.results.filter(
    (r) => r.status === "ok" && r.stats && r.warmupRun,
  );
  if (okEntries.length === 0) return "";

  const rows = okEntries
    .map((entry: ImplementationBenchmarkResult) => {
      const st = entry.stats!;
      const wu = entry.warmupRun!;
      const ratioText =
        entry.firstRunVsMedianRatio !== null
          ? `${entry.firstRunVsMedianRatio.toFixed(2)}×`
          : "—";
      const outliers =
        st.totalTimeMs.outlierRepetitions.length > 0
          ? `Rep. ${st.totalTimeMs.outlierRepetitions.join(", ")} (conservados)`
          : st.totalTimeMs.count < 4
            ? "Req. ≥ 4 rep."
            : "Ninguno";

      return `
        <tr>
          <td><strong>${escapeHtml(entry.framework)}</strong> (<code>${escapeHtml(entry.backendActive ?? "")}</code>)</td>
          <td class="num"><code>${st.initTimeMs.median.toFixed(2)}</code></td>
          <td class="num"><code>${st.dataPrepTimeMs.median.toFixed(2)}</code></td>
          <td class="num"><code>${st.transferTimeMs ? st.transferTimeMs.median.toFixed(2) : "Acoplada / N/A"}</code></td>
          <td class="num"><code>${st.trainingTimeMs.median.toFixed(2)}</code></td>
          <td class="num"><code>${st.gpuTimestampMs ? st.gpuTimestampMs.median.toFixed(2) : "—"}</code></td>
          <td class="num"><code>${st.readbackTimeMs.median.toFixed(2)}</code></td>
          <td class="num"><code>${wu.timings.totalTimeMs.toFixed(2)}</code> <span class="muted-note">(${ratioText})</span></td>
          <td>${escapeHtml(outliers)}</td>
        </tr>
      `;
    })
    .join("");

  const notes = okEntries
    .map(
      (e) =>
        `<li><strong>${escapeHtml(e.framework)} (${escapeHtml(e.backendActive ?? "")}):</strong> ${escapeHtml(e.warmupRun!.timings.phaseSeparationNote)}</li>`,
    )
    .join("");

  // Detalle individual de warm-up y repeticiones
  const detailRows: string[] = [];
  for (const entry of okEntries) {
    const outlierSet = new Set(entry.stats!.totalTimeMs.outlierRepetitions);
    const allRuns = [entry.warmupRun!, ...entry.measuredRuns];
    for (const run of allRuns) {
      const isOutlier = run.runType === "repetition" && outlierSet.has(run.repetitionNumber);
      const rowCls =
        run.runType === "warmup"
          ? "exp-row-warmup"
          : isOutlier
            ? "exp-row-outlier"
            : "";
      detailRows.push(`
        <tr class="${rowCls}">
          <td>${escapeHtml(entry.framework)} (<code>${escapeHtml(run.backendActive)}</code>)</td>
          <td>${run.runType === "warmup" ? "Warm-up" : `Rep. ${run.repetitionNumber}`}${isOutlier ? " (Atípico IQR)" : ""}</td>
          <td class="num"><code>${run.timings.initTimeMs.toFixed(2)}</code></td>
          <td class="num"><code>${run.timings.dataPrepTimeMs.toFixed(2)}</code></td>
          <td class="num"><code>${run.timings.transferTimeMs !== null ? run.timings.transferTimeMs.toFixed(2) : "—"}</code></td>
          <td class="num"><code>${run.timings.trainingTimeMs.toFixed(2)}</code></td>
          <td class="num"><code>${run.timings.readbackTimeMs.toFixed(2)}</code></td>
          <td class="num"><strong><code>${run.timings.totalTimeMs.toFixed(2)}</code></strong></td>
          <td class="num"><code>${fmtSci(run.metrics.mse)}</code></td>
        </tr>
      `);
    }
  }

  return `
    <div class="exp-panel">
      <h3>Desglose metodológico de fases (mediana en ms), warm-up vs. repeticiones y atípicos IQR</h3>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Implementación</th>
              <th class="num">Init</th>
              <th class="num">Prep.</th>
              <th class="num">Transf.</th>
              <th class="num">Entren. (host)</th>
              <th class="num">GPU TS</th>
              <th class="num">Lectura</th>
              <th class="num">Warm-up (vs med.)</th>
              <th>Atípicos IQR</th>
            </tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
      <ul class="cmp-preflight-list" style="margin-top:0.75rem;">${notes}</ul>

      <details class="exp-details">
        <summary>Ver registro individual de todas las ejecuciones (${detailRows.length} corridas: warm-up + repeticiones)</summary>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Implementación</th>
                <th>Corrida</th>
                <th class="num">Init (ms)</th>
                <th class="num">Prep. (ms)</th>
                <th class="num">Transf. (ms)</th>
                <th class="num">Entren. (ms)</th>
                <th class="num">Lect. (ms)</th>
                <th class="num">Total (ms)</th>
                <th class="num">MSE</th>
              </tr>
            </thead>
            <tbody>${detailRows.join("")}</tbody>
          </table>
        </div>
      </details>
    </div>
  `;
}

function renderComparisonHistory(rows: ComparisonCsvRow[]): string {
  if (rows.length === 0) {
    return `
      <div class="exp-panel">
        <h3>Historial comparativo de la sesión (Exportación CSV Etapa 6)</h3>
        <p class="muted">Aún no se han ejecutado comparaciones. Al ejecutar un experimento comparativo se acumularán los registros reales aquí sin sobrescribir el CSV de la Etapa 5.</p>
      </div>
    `;
  }

  const recent = rows.slice(-24).reverse();
  const body = recent
    .map(
      ({ run, isOutlierTotalMs }) => `
      <tr class="${run.runType === "warmup" ? "exp-row-warmup" : isOutlierTotalMs ? "exp-row-outlier" : ""}">
        <td><code>${escapeHtml(run.experimentId)}</code></td>
        <td>${escapeHtml(run.framework)} (<code>${escapeHtml(run.backendActive)}</code>)</td>
        <td>${run.runType === "warmup" ? "warm-up" : `rep #${run.repetitionNumber}`}</td>
        <td class="num">${run.config.sampleCount.toLocaleString("es")}</td>
        <td class="num">${run.config.featureCount}</td>
        <td class="num"><code>${fmtSci(run.metrics.mse)}</code></td>
        <td class="num"><code>${fmtMs(run.timings.trainingTimeMs)}</code></td>
        <td class="num"><strong><code>${fmtMs(run.timings.totalTimeMs)}</code></strong></td>
      </tr>
    `,
    )
    .join("");

  return `
    <div class="exp-panel">
      <div class="exp-history-header">
        <h3>Historial comparativo real (${rows.length} registros listos para CSV)</h3>
        <span class="muted-note">Mostrando los últimos ${recent.length} registros</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID Experimento</th>
              <th>Implementación (backend)</th>
              <th>Corrida</th>
              <th class="num">N</th>
              <th class="num">D</th>
              <th class="num">MSE</th>
              <th class="num">Entren.</th>
              <th class="num">Total</th>
            </tr>
          </thead>
          <tbody>${body}</tbody>
        </table>
      </div>
    </div>
  `;
}

export function mountFrameworkComparison(container: HTMLElement): void {
  const sampleOptionsHtml = DATASET_SIZE_PRESETS.map(
    (opt) =>
      `<option value="${opt.value}" ${opt.value === 10_000 ? "selected" : ""}>${escapeHtml(opt.label)}</option>`,
  ).join("");

  const featureOptionsHtml = FEATURE_COUNT_PRESETS.map(
    (opt) =>
      `<option value="${opt.value}" ${opt.value === 10 ? "selected" : ""}>${escapeHtml(opt.label)}</option>`,
  ).join("");

  container.innerHTML = `
    <div class="cmp-header">
      <h2>Comparación de rendimiento: WebGPU vs. TensorFlow.js</h2>
      <p class="subtitle">
        Evaluación experimental equivalente (mismo dataset sintético, inicialización, pérdida MSE y descenso de gradiente por lotes) entre WebGPU nativo (WGSL) y TensorFlow.js ${escapeHtml(getTfjsVersion())} (CPU, WebGL y WebGPU).
      </p>
    </div>

    <div class="exp-panel">
      <div class="cmp-backends-bar">
        <h3>Disponibilidad real de backends de TensorFlow.js</h3>
        <button type="button" class="btn btn--secondary" id="cmp-probe-btn">Volver a verificar backends</button>
      </div>
      <div id="cmp-backends-output"><p class="muted">Verificando backends…</p></div>
    </div>

    <div class="exp-panel">
      <h3>Configuración del experimento comparativo</h3>
      <div class="exp-form-grid">
        <div class="exp-field">
          <label for="cmp-samples">Número de muestras (N)</label>
          <select id="cmp-samples">${sampleOptionsHtml}</select>
        </div>
        <div class="exp-field">
          <label for="cmp-features">Características (D)</label>
          <select id="cmp-features">${featureOptionsHtml}</select>
        </div>
        <div class="exp-field">
          <label for="cmp-epochs">Épocas</label>
          <input type="number" id="cmp-epochs" min="1" max="5000" step="10" value="100" />
        </div>
        <div class="exp-field">
          <label for="cmp-lr">Tasa de aprendizaje (η)</label>
          <input type="number" id="cmp-lr" min="0.0001" max="10" step="0.01" value="0.1" />
        </div>
        <div class="exp-field">
          <label for="cmp-noise">Ruido gaussiano (σ)</label>
          <input type="number" id="cmp-noise" min="0" max="100" step="0.05" value="0.1" />
        </div>
        <div class="exp-field">
          <label for="cmp-seed">Semilla reproducible</label>
          <input type="number" id="cmp-seed" step="1" value="42" />
        </div>
        <div class="exp-field">
          <label for="cmp-reps">Repeticiones medidas (+1 warm-up)</label>
          <input type="number" id="cmp-reps" min="1" max="30" step="1" value="5" />
        </div>
      </div>

      <fieldset class="cmp-impl-fieldset">
        <legend>Implementaciones a ejecutar secuencialmente (mismo dataset)</legend>
        <div class="cmp-checkbox-grid" id="cmp-impl-checkboxes">
          <label class="cmp-checkbox">
            <input type="checkbox" value="webgpu-native" checked />
            <span>WebGPU nativo (WGSL)</span>
          </label>
          <label class="cmp-checkbox">
            <input type="checkbox" value="tfjs-webgpu" checked />
            <span>TensorFlow.js — WebGPU</span>
          </label>
          <label class="cmp-checkbox">
            <input type="checkbox" value="tfjs-webgl" checked />
            <span>TensorFlow.js — WebGL</span>
          </label>
          <label class="cmp-checkbox">
            <input type="checkbox" value="tfjs-cpu" checked />
            <span>TensorFlow.js — CPU</span>
          </label>
        </div>
      </fieldset>

      <div id="cmp-preflight-bar" class="exp-memory-bar">Evaluando compatibilidad de la configuración…</div>

      <div class="exp-actions">
        <button type="button" class="btn" id="cmp-run-btn">Ejecutar comparación</button>
        <button type="button" class="btn btn--secondary" id="cmp-export-csv-btn" disabled>Exportar CSV comparativo (0)</button>
        <button type="button" class="btn btn--secondary" id="cmp-clear-btn" disabled>Limpiar historial</button>
      </div>
    </div>

    <div id="cmp-status" class="exp-status"></div>
    <div id="cmp-results-output"></div>
    <div id="cmp-charts-output"></div>
    <div id="cmp-history-output"></div>
  `;

  const samplesEl = container.querySelector<HTMLSelectElement>("#cmp-samples");
  const featuresEl = container.querySelector<HTMLSelectElement>("#cmp-features");
  const epochsEl = container.querySelector<HTMLInputElement>("#cmp-epochs");
  const lrEl = container.querySelector<HTMLInputElement>("#cmp-lr");
  const noiseEl = container.querySelector<HTMLInputElement>("#cmp-noise");
  const seedEl = container.querySelector<HTMLInputElement>("#cmp-seed");
  const repsEl = container.querySelector<HTMLInputElement>("#cmp-reps");

  const probeBtn = container.querySelector<HTMLButtonElement>("#cmp-probe-btn");
  const runBtn = container.querySelector<HTMLButtonElement>("#cmp-run-btn");
  const exportBtn = container.querySelector<HTMLButtonElement>("#cmp-export-csv-btn");
  const clearBtn = container.querySelector<HTMLButtonElement>("#cmp-clear-btn");

  const backendsOut = container.querySelector<HTMLDivElement>("#cmp-backends-output");
  const preflightBar = container.querySelector<HTMLDivElement>("#cmp-preflight-bar");
  const statusOut = container.querySelector<HTMLDivElement>("#cmp-status");
  const resultsOut = container.querySelector<HTMLDivElement>("#cmp-results-output");
  const chartsOut = container.querySelector<HTMLDivElement>("#cmp-charts-output");
  const historyOut = container.querySelector<HTMLDivElement>("#cmp-history-output");
  const checkboxes = [
    ...container.querySelectorAll<HTMLInputElement>("#cmp-impl-checkboxes input[type='checkbox']"),
  ];

  if (
    !samplesEl ||
    !featuresEl ||
    !epochsEl ||
    !lrEl ||
    !noiseEl ||
    !seedEl ||
    !repsEl ||
    !probeBtn ||
    !runBtn ||
    !exportBtn ||
    !clearBtn ||
    !backendsOut ||
    !preflightBar ||
    !statusOut ||
    !resultsOut ||
    !chartsOut ||
    !historyOut
  ) {
    return;
  }

  let probeReport: TfjsBackendProbeReport | null = null;
  let webgpuLimits: DeviceMemoryLimits | null = null;
  let webgpuAvailable = false;
  let sharedDataset: SyntheticDataset | null = null;
  let isBusy = false;

  const comparisonHistory: ComparisonExperimentResult[] = [];
  const csvRowsHistory: ComparisonCsvRow[] = [];

  function readConfig(): ExperimentConfig {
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

  function getSelectedImplementations(): ImplementationId[] {
    const checked = new Set(
      checkboxes.filter((cb) => cb.checked && !cb.disabled).map((cb) => cb.value as ImplementationId),
    );
    return SELECTABLE_IMPLEMENTATIONS.filter((id) => checked.has(id));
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

  function updateCsvUi(): void {
    exportBtn!.textContent = `Exportar CSV comparativo (${csvRowsHistory.length})`;
    exportBtn!.disabled = isBusy || csvRowsHistory.length === 0;
    clearBtn!.disabled = isBusy || csvRowsHistory.length === 0;
    historyOut!.innerHTML = renderComparisonHistory(csvRowsHistory);
  }

  function syncCheckboxAvailability(): void {
    for (const cb of checkboxes) {
      const id = cb.value as ImplementationId;
      let available = true;
      if (id === "webgpu-native") {
        available = webgpuAvailable;
      } else if (probeReport) {
        const backend = IMPLEMENTATION_CATALOG[id].tfjsBackend!;
        available = probeReport.backends[backend].available;
      }
      cb.disabled = !available;
      if (!available) cb.checked = false;
      cb.closest("label")?.classList.toggle("cmp-checkbox--disabled", !available);
    }
  }

  function updatePreflight(): void {
    const config = readConfig();
    const errors = validateExperimentConfig(config);
    const selected = getSelectedImplementations();

    if (errors.length > 0) {
      preflightBar!.className = "exp-memory-bar exp-memory-bar--error";
      preflightBar!.textContent = `Parámetros inválidos: ${errors.join(" ")}`;
      runBtn!.disabled = true;
      return;
    }

    if (selected.length === 0) {
      preflightBar!.className = "exp-memory-bar exp-memory-bar--warn";
      preflightBar!.textContent = "Selecciona al menos una implementación disponible para ejecutar la comparación.";
      runBtn!.disabled = true;
      return;
    }

    const notes: string[] = [];
    let executableCount = 0;
    for (const impl of selected) {
      const check = checkImplementationPreflight(impl, config, probeReport, webgpuLimits);
      if (check.allowed) {
        executableCount++;
      } else if (check.reason) {
        notes.push(`${IMPLEMENTATION_CATALOG[impl].framework} (${IMPLEMENTATION_CATALOG[impl].backendLabel}): ${check.reason}`);
      }
    }

    if (executableCount === 0) {
      preflightBar!.className = "exp-memory-bar exp-memory-bar--error";
      preflightBar!.innerHTML = `<strong>Ninguna implementación seleccionada puede ejecutar esta configuración:</strong><ul class="cmp-preflight-list">${notes.map((n) => `<li>${escapeHtml(n)}</li>`).join("")}</ul>`;
      runBtn!.disabled = true;
      return;
    }

    if (notes.length > 0) {
      preflightBar!.className = "exp-memory-bar exp-memory-bar--warn";
      preflightBar!.innerHTML = `<strong>Se ejecutarán ${executableCount} de ${selected.length} implementaciones seleccionadas (secuencialmente):</strong><ul class="cmp-preflight-list">${notes.map((n) => `<li>${escapeHtml(n)}</li>`).join("")}</ul>`;
    } else {
      preflightBar!.className = "exp-memory-bar";
      preflightBar!.textContent = `Listo para ejecutar ${executableCount} implementación(es) secuencialmente sobre un mismo dataset (N = ${config.sampleCount.toLocaleString("es")}, D = ${config.featureCount}, ${config.epochs} épocas, 1 warm-up + ${config.repetitions} repeticiones por implementación).`;
    }

    runBtn!.disabled = isBusy;
  }

  function setBusy(busy: boolean): void {
    isBusy = busy;
    probeBtn!.disabled = busy;
    updatePreflight();
    updateCsvUi();
  }

  function renderCharts(latest: ComparisonExperimentResult): void {
    chartsOut!.innerHTML = `
      <h3 class="exp-section-title">Gráficas comparativas (datos reales medidos)</h3>
      <div class="cmp-charts-grid">
        ${renderBackendTimingComparisonSvg(latest)}
        ${renderMseComparisonSvg(latest)}
        ${renderR2ComparisonSvg(latest)}
        ${renderTimeByDatasetSizeSvg(comparisonHistory)}
        ${renderScalingByFeaturesSvg(comparisonHistory)}
      </div>
    `;
  }

  async function runBackendProbe(): Promise<void> {
    setBusy(true);
    backendsOut!.innerHTML = `<p class="muted">Detectando backends de TensorFlow.js (CPU, WebGL, WebGPU)…</p>`;
    try {
      const [webgpuRes, report] = await Promise.all([initializeWebGPU(), detectTfjsBackends()]);
      if (webgpuRes.ok) {
        webgpuAvailable = true;
        webgpuLimits = readDeviceMemoryLimits(webgpuRes.context.device);
      } else {
        webgpuAvailable = false;
        webgpuLimits = null;
      }
      probeReport = report;
      backendsOut!.innerHTML = renderBackendProbeTable(report);
      syncCheckboxAvailability();
    } catch (error) {
      backendsOut!.innerHTML = `<div class="exp-banner exp-banner--failed"><strong>Error al verificar backends de TensorFlow.js</strong><p>${escapeHtml(describeError(error))}</p></div>`;
    } finally {
      setBusy(false);
    }
  }

  for (const el of [samplesEl, featuresEl, epochsEl, lrEl, noiseEl, seedEl, repsEl, ...checkboxes]) {
    el.addEventListener("change", updatePreflight);
    el.addEventListener("input", updatePreflight);
  }

  probeBtn.addEventListener("click", () => void runBackendProbe());

  runBtn.addEventListener("click", () => {
    void (async () => {
      const config = readConfig();
      const selected = getSelectedImplementations();
      if (selected.length === 0) return;

      setBusy(true);
      setStatus(
        "info",
        "Ejecutando comparación experimental secuencial…",
        `N = ${config.sampleCount.toLocaleString("es")}, D = ${config.featureCount}, ${config.epochs} épocas · Orden: ${selected.join(" → ")}`,
      );

      try {
        const { comparison, dataset } = await runFrameworkComparison(config, selected, {
          sharedDataset,
          probeReport,
          callbacks: {
            onProgress(message, step, totalSteps) {
              setStatus("info", `${message} (${step}/${totalSteps})`);
            },
          },
        });
        sharedDataset = dataset;
        comparisonHistory.push(comparison);
        csvRowsHistory.push(...comparisonResultToCsvRows(comparison));

        resultsOut!.innerHTML =
          renderPrimaryComparisonTable(comparison) +
          renderEquivalenceTable(comparison) +
          renderPhasesAndWarmupTable(comparison);

        renderCharts(comparison);

        const okCount = comparison.results.filter((r) => r.status === "ok").length;
        const skippedCount = comparison.results.filter((r) => r.status === "skipped").length;
        const failedCount = comparison.results.filter((r) => r.status === "failed").length;

        setStatus(
          failedCount > 0 ? "warn" : "ok",
          `Comparación finalizada: ${okCount} exitosa(s)${skippedCount > 0 ? `, ${skippedCount} omitida(s) por límites` : ""}${failedCount > 0 ? `, ${failedCount} con error` : ""}.`,
          `Los registros reales se añadieron al historial CSV comparativo (${csvRowsHistory.length} filas totales).`,
        );
      } catch (error) {
        setStatus("failed", "Error durante la comparación experimental.", describeError(error));
      } finally {
        setBusy(false);
      }
    })();
  });

  exportBtn.addEventListener("click", () => {
    try {
      const filename = downloadComparisonCsv(csvRowsHistory);
      setStatus(
        "ok",
        "Resultados comparativos exportados a CSV.",
        `Archivo generado: ${filename} (${csvRowsHistory.length} registros reales; el CSV de la Etapa 5 no se modifica).`,
      );
    } catch (error) {
      setStatus("failed", "Error al exportar CSV comparativo.", describeError(error));
    }
  });

  clearBtn.addEventListener("click", () => {
    comparisonHistory.length = 0;
    csvRowsHistory.length = 0;
    sharedDataset = null;
    resultsOut!.innerHTML = "";
    chartsOut!.innerHTML = "";
    updateCsvUi();
    setStatus("info", "Historial comparativo limpiado.");
  });

  updateCsvUi();
  void runBackendProbe();
}
