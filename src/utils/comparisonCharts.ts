// Gráficas SVG académicas para la Etapa 6 (Comparación WebGPU vs. TensorFlow.js).
// Representan exclusivamente mediciones reales obtenidas durante la sesión:
//   1. Tiempo de ejecución por tamaño de dataset (N).
//   2. Comparación de tiempos por backend (entrenamiento y total).
//   3. Comparación de MSE.
//   4. Comparación de R².
//   5. Escalamiento según el número de características (D).

import type {
  ComparisonExperimentResult,
  ImplementationBenchmarkResult,
  ImplementationId,
} from "../types/comparison";
import { escapeHtml } from "./text";

const SERIES_STYLE: Record<ImplementationId, { label: string; color: string }> = {
  "webgpu-native": { label: "WebGPU nativo (WGSL)", color: "#1f3a5f" },
  "tfjs-webgpu": { label: "TF.js WebGPU", color: "#2e8b57" },
  "tfjs-webgl": { label: "TF.js WebGL", color: "#c26d1f" },
  "tfjs-cpu": { label: "TF.js CPU", color: "#8a2c3c" },
};

const ORDERED_IMPL_IDS: readonly ImplementationId[] = [
  "webgpu-native",
  "tfjs-webgpu",
  "tfjs-webgl",
  "tfjs-cpu",
];

function fmtVal(value: number): string {
  if (!Number.isFinite(value)) return "—";
  if (value === 0) return "0";
  const abs = Math.abs(value);
  if (abs < 1e-4 || abs >= 1e5) return value.toExponential(2);
  if (abs >= 100) return value.toFixed(1);
  if (abs >= 1) return value.toFixed(2);
  return value.toFixed(5);
}

function getOkResults(comparison: ComparisonExperimentResult): ImplementationBenchmarkResult[] {
  return comparison.results.filter((r) => r.status === "ok" && r.stats && r.measuredRuns.length > 0);
}

/**
 * Gráfica 2: Comparación de tiempos por backend (mediana de entrenamiento y mediana total).
 */
export function renderBackendTimingComparisonSvg(comparison: ComparisonExperimentResult): string {
  const ok = getOkResults(comparison);
  if (ok.length === 0) {
    return `<p class="muted">No hay ejecuciones exitosas para graficar tiempos por backend.</p>`;
  }

  const maxMs = Math.max(...ok.map((r) => r.stats!.totalTimeMs.median), 1e-3);
  const width = 680;
  const padL = 165;
  const padR = 135;
  const padT = 14;
  const groupH = 48;
  const height = padT + ok.length * groupH + 14;
  const barAreaW = width - padL - padR;

  const rows = ok
    .map((entry, idx) => {
      const y = padT + idx * groupH;
      const style = SERIES_STYLE[entry.implementation];
      const trainMed = entry.stats!.trainingTimeMs.median;
      const totalMed = entry.stats!.totalTimeMs.median;
      const trainW = Math.max(2, (trainMed / maxMs) * barAreaW);
      const totalW = Math.max(2, (totalMed / maxMs) * barAreaW);

      return `
        <text x="${padL - 10}" y="${y + 18}" text-anchor="end" font-size="11.5" font-weight="600" fill="#1d2733">${escapeHtml(style.label)}</text>
        <text x="${padL - 10}" y="${y + 32}" text-anchor="end" font-size="10" fill="#5b6776">activo: ${escapeHtml(entry.backendActive ?? "—")}</text>

        <rect x="${padL}" y="${y + 4}" width="${barAreaW}" height="14" rx="2" fill="#eef1f6" />
        <rect x="${padL}" y="${y + 4}" width="${trainW.toFixed(1)}" height="14" rx="2" fill="${style.color}" />
        <text x="${padL + barAreaW + 8}" y="${y + 15}" font-size="10.8" fill="#1d2733">Entren.: ${trainMed.toFixed(2)} ms</text>

        <rect x="${padL}" y="${y + 22}" width="${barAreaW}" height="14" rx="2" fill="#eef1f6" />
        <rect x="${padL}" y="${y + 22}" width="${totalW.toFixed(1)}" height="14" rx="2" fill="${style.color}" fill-opacity="0.45" />
        <text x="${padL + barAreaW + 8}" y="${y + 33}" font-size="10.8" fill="#5b6776">Total: ${totalMed.toFixed(2)} ms</text>
      `;
    })
    .join("");

  return `
    <div class="exp-chart-box">
      <div class="exp-chart-caption">
        <span>Comparación de tiempos por backend (mediana de ${comparison.config.repetitions} repeticiones)</span>
        <span>N = ${comparison.config.sampleCount.toLocaleString("es")}, D = ${comparison.config.featureCount}, E = ${comparison.config.epochs}</span>
      </div>
      <svg viewBox="0 0 ${width} ${height}" class="exp-svg" role="img" aria-label="Comparación de tiempos de entrenamiento y total por backend">
        ${rows}
      </svg>
      <div class="exp-chart-legend">
        <span><i class="exp-dot" style="background:#1f3a5f"></i>Barra superior: tiempo de entrenamiento (mediana)</span>
        <span><i class="exp-dot" style="background:#1f3a5f;opacity:0.45"></i>Barra inferior: tiempo total (mediana)</span>
      </div>
    </div>
  `;
}

/**
 * Gráfica 3: Comparación de MSE entre implementaciones.
 */
export function renderMseComparisonSvg(comparison: ComparisonExperimentResult): string {
  const ok = getOkResults(comparison);
  if (ok.length === 0) return "";

  const values = ok.map((r) => r.measuredRuns[r.measuredRuns.length - 1].metrics.mse);
  const finite = values.filter((v) => Number.isFinite(v) && v >= 0);
  const maxVal = Math.max(...finite, 1e-15);

  const width = 680;
  const padL = 165;
  const padR = 125;
  const padT = 12;
  const rowH = 30;
  const height = padT + ok.length * rowH + 10;
  const barAreaW = width - padL - padR;

  const rows = ok
    .map((entry, idx) => {
      const y = padT + idx * rowH;
      const mse = values[idx];
      const style = SERIES_STYLE[entry.implementation];
      const w = Number.isFinite(mse) ? Math.max(3, (mse / maxVal) * barAreaW) : barAreaW;
      return `
        <text x="${padL - 10}" y="${y + 15}" text-anchor="end" font-size="11.5" fill="#1d2733">${escapeHtml(style.label)}</text>
        <rect x="${padL}" y="${y + 3}" width="${barAreaW}" height="16" rx="3" fill="#eef1f6" />
        <rect x="${padL}" y="${y + 3}" width="${w.toFixed(1)}" height="16" rx="3" fill="${style.color}" />
        <text x="${padL + barAreaW + 8}" y="${y + 15}" font-size="11" fill="#1d2733">${escapeHtml(fmtVal(mse))}</text>
      `;
    })
    .join("");

  return `
    <div class="exp-chart-box">
      <div class="exp-chart-caption">
        <span>Comparación de MSE final por implementación</span>
        <span>Menor es mejor (datos idénticos, seed = ${comparison.config.seed})</span>
      </div>
      <svg viewBox="0 0 ${width} ${height}" class="exp-svg" role="img" aria-label="Comparación de MSE por implementación">
        ${rows}
      </svg>
    </div>
  `;
}

/**
 * Gráfica 4: Comparación de R² entre implementaciones.
 */
export function renderR2ComparisonSvg(comparison: ComparisonExperimentResult): string {
  const ok = getOkResults(comparison);
  if (ok.length === 0) return "";

  const values = ok.map((r) => r.measuredRuns[r.measuredRuns.length - 1].metrics.r2);
  const width = 680;
  const padL = 165;
  const padR = 110;
  const padT = 12;
  const rowH = 30;
  const height = padT + ok.length * rowH + 10;
  const barAreaW = width - padL - padR;

  const rows = ok
    .map((entry, idx) => {
      const y = padT + idx * rowH;
      const r2 = values[idx];
      const style = SERIES_STYLE[entry.implementation];
      const clamped = Number.isFinite(r2) ? Math.max(0, Math.min(1, r2)) : 0;
      const w = Math.max(3, clamped * barAreaW);
      return `
        <text x="${padL - 10}" y="${y + 15}" text-anchor="end" font-size="11.5" fill="#1d2733">${escapeHtml(style.label)}</text>
        <rect x="${padL}" y="${y + 3}" width="${barAreaW}" height="16" rx="3" fill="#eef1f6" />
        <rect x="${padL}" y="${y + 3}" width="${w.toFixed(1)}" height="16" rx="3" fill="${style.color}" />
        <text x="${padL + barAreaW + 8}" y="${y + 15}" font-size="11" fill="#1d2733">${Number.isFinite(r2) ? r2.toFixed(6) : "—"}</text>
      `;
    })
    .join("");

  return `
    <div class="exp-chart-box">
      <div class="exp-chart-caption">
        <span>Comparación de coeficiente de determinación (R²) por implementación</span>
        <span>Óptimo = 1.000000</span>
      </div>
      <svg viewBox="0 0 ${width} ${height}" class="exp-svg" role="img" aria-label="Comparación de R² por implementación">
        ${rows}
      </svg>
    </div>
  `;
}

/**
 * Gráfica genérica multi-serie (usada para Gráfica 1: escalamiento por N y Gráfica 5: escalamiento por D)
 * construida únicamente con las comparaciones reales ejecutadas en la sesión.
 */
function renderMultiSeriesScalingSvg(
  title: string,
  subtitle: string,
  xAxisTitle: string,
  xValues: number[],
  formatX: (x: number) => string,
  seriesMap: Map<ImplementationId, Map<number, number>>,
): string {
  const activeSeries = ORDERED_IMPL_IDS.filter((id) => (seriesMap.get(id)?.size ?? 0) > 0);
  if (xValues.length === 0 || activeSeries.length === 0) {
    return `
      <div class="exp-chart-box">
        <div class="exp-chart-caption"><span>${escapeHtml(title)}</span></div>
        <p class="muted">Ejecuta comparaciones con distintos valores de ${escapeHtml(xAxisTitle)} para construir esta gráfica con datos reales.</p>
      </div>
    `;
  }

  let maxY = 1;
  for (const id of activeSeries) {
    const pts = seriesMap.get(id)!;
    for (const y of pts.values()) {
      if (Number.isFinite(y) && y > maxY) maxY = y;
    }
  }
  maxY *= 1.15;

  const width = 680;
  const height = 235;
  const padL = 68;
  const padR = 24;
  const padT = 18;
  const padB = 40;
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;

  const xPos = (idx: number): number =>
    xValues.length === 1 ? padL + plotW / 2 : padL + (idx / (xValues.length - 1)) * plotW;
  const yPos = (val: number): number => padT + plotH - (val / maxY) * plotH;

  const gridLines: string[] = [];
  for (let t = 0; t <= 4; t++) {
    const val = (maxY * t) / 4;
    const y = yPos(val);
    gridLines.push(`
      <line x1="${padL}" y1="${y.toFixed(1)}" x2="${width - padR}" y2="${y.toFixed(1)}" stroke="#e3e7ee" stroke-width="1" />
      <text x="${padL - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="11" fill="#5b6776">${val.toFixed(1)}</text>
    `);
  }

  const xTicks = xValues
    .map(
      (xv, idx) =>
        `<text x="${xPos(idx).toFixed(1)}" y="${padT + plotH + 18}" text-anchor="middle" font-size="11" fill="#5b6776">${escapeHtml(formatX(xv))}</text>`,
    )
    .join("");

  const seriesSvg = activeSeries
    .map((id) => {
      const style = SERIES_STYLE[id];
      const map = seriesMap.get(id)!;
      const coords: Array<{ x: number; y: number; val: number }> = [];
      xValues.forEach((xv, idx) => {
        const val = map.get(xv);
        if (val !== undefined && Number.isFinite(val)) {
          coords.push({ x: xPos(idx), y: yPos(val), val });
        }
      });
      const poly =
        coords.length >= 2
          ? `<polyline fill="none" stroke="${style.color}" stroke-width="2.2" points="${coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ")}" />`
          : "";
      const dots = coords
        .map(
          (c) => `
          <circle cx="${c.x.toFixed(1)}" cy="${c.y.toFixed(1)}" r="4" fill="${style.color}" />
          <text x="${c.x.toFixed(1)}" y="${(c.y - 7).toFixed(1)}" text-anchor="middle" font-size="9.5" fill="${style.color}">${c.val.toFixed(1)}</text>
        `,
        )
        .join("");
      return poly + dots;
    })
    .join("");

  const legend = activeSeries
    .map(
      (id) =>
        `<span><i class="exp-dot" style="background:${SERIES_STYLE[id].color}"></i>${escapeHtml(SERIES_STYLE[id].label)}</span>`,
    )
    .join("");

  return `
    <div class="exp-chart-box">
      <div class="exp-chart-caption">
        <span>${escapeHtml(title)}</span>
        <span>${escapeHtml(subtitle)}</span>
      </div>
      <svg viewBox="0 0 ${width} ${height}" class="exp-svg" role="img" aria-label="${escapeHtml(title)}">
        ${gridLines.join("")}
        <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + plotH}" stroke="#9aa5b1" stroke-width="1" />
        <line x1="${padL}" y1="${padT + plotH}" x2="${width - padR}" y2="${padT + plotH}" stroke="#9aa5b1" stroke-width="1" />
        ${xTicks}
        ${seriesSvg}
        <text x="${(padL + plotW / 2).toFixed(1)}" y="${height - 5}" text-anchor="middle" font-size="11" fill="#5b6776">${escapeHtml(xAxisTitle)}</text>
      </svg>
      <div class="exp-chart-legend">${legend}</div>
    </div>
  `;
}

/**
 * Gráfica 1: Tiempo total (mediana, ms) según el tamaño del dataset (N).
 * Toma el valor de D del experimento más reciente para mantener comparación justa a D fijo.
 */
export function renderTimeByDatasetSizeSvg(history: ComparisonExperimentResult[]): string {
  if (history.length === 0) {
    return renderMultiSeriesScalingSvg(
      "Tiempo total de ejecución por tamaño de dataset (N)",
      "Mediana (ms)",
      "Número de muestras (N)",
      [],
      String,
      new Map(),
    );
  }

  const refD = history[history.length - 1].config.featureCount;
  const matching = history.filter((h) => h.config.featureCount === refD);
  const nSet = new Set<number>();
  const seriesMap = new Map<ImplementationId, Map<number, number>>();

  for (const exp of matching) {
    nSet.add(exp.config.sampleCount);
    for (const r of getOkResults(exp)) {
      if (!seriesMap.has(r.implementation)) seriesMap.set(r.implementation, new Map());
      seriesMap.get(r.implementation)!.set(exp.config.sampleCount, r.stats!.totalTimeMs.median);
    }
  }

  const xValues = [...nSet].sort((a, b) => a - b);
  return renderMultiSeriesScalingSvg(
    `Tiempo total por tamaño de dataset (N) — D = ${refD}`,
    xValues.length === 1
      ? "Mediana (ms) · ejecuta otros tamaños N con el mismo D para ver la curva completa"
      : `Mediana (ms) sobre ${xValues.length} tamaños reales medidos`,
    "Número de muestras (N)",
    xValues,
    (n) => n.toLocaleString("es"),
    seriesMap,
  );
}

/**
 * Gráfica 5: Escalamiento del tiempo total (mediana, ms) según el número de características (D).
 * Toma el valor de N del experimento más reciente para mantener comparación justa a N fijo.
 */
export function renderScalingByFeaturesSvg(history: ComparisonExperimentResult[]): string {
  if (history.length === 0) {
    return renderMultiSeriesScalingSvg(
      "Escalamiento según el número de características (D)",
      "Mediana (ms)",
      "Número de características (D)",
      [],
      String,
      new Map(),
    );
  }

  const refN = history[history.length - 1].config.sampleCount;
  const matching = history.filter((h) => h.config.sampleCount === refN);
  const dSet = new Set<number>();
  const seriesMap = new Map<ImplementationId, Map<number, number>>();

  for (const exp of matching) {
    dSet.add(exp.config.featureCount);
    for (const r of getOkResults(exp)) {
      if (!seriesMap.has(r.implementation)) seriesMap.set(r.implementation, new Map());
      seriesMap.get(r.implementation)!.set(exp.config.featureCount, r.stats!.totalTimeMs.median);
    }
  }

  const xValues = [...dSet].sort((a, b) => a - b);
  return renderMultiSeriesScalingSvg(
    `Escalamiento por número de características (D) — N = ${refN.toLocaleString("es")}`,
    xValues.length === 1
      ? "Mediana (ms) · ejecuta otros valores de D con el mismo N para ver la curva completa"
      : `Mediana (ms) sobre ${xValues.length} dimensionalidades reales medidas`,
    "Número de características (D)",
    xValues,
    (d) => `D=${d}`,
    seriesMap,
  );
}
