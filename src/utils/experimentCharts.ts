// Gráficas SVG sencillas, deterministas y de estética académica para la Etapa 5.
// Sin librerías externas: SVG puro con etiquetas numéricas claras y accesibles.

import type {
  RepeatedExperimentResult,
  TimingBreakdown,
} from "../types/experiments";
import { escapeHtml } from "./text";

function formatAxisValue(value: number): string {
  if (!Number.isFinite(value)) return "—";
  if (value === 0) return "0";
  const abs = Math.abs(value);
  if (abs >= 1e4 || abs < 1e-3) return value.toExponential(1);
  if (abs >= 100) return value.toFixed(0);
  if (abs >= 1) return value.toFixed(2);
  return value.toFixed(4);
}

/**
 * Gráfica SVG 1: Curva de convergencia (MSE por época).
 * Emplea escala logarítmica en el eje Y cuando el rango abarca >= 2 órdenes de magnitud
 * para visualizar con claridad la convergencia hacia tolerancias pequeñas.
 */
export function renderLossCurveSvg(lossHistory: Float32Array, finalMse: number): string {
  const totalPoints = lossHistory.length + 1; // época 0 .. época E (final)
  const values: number[] = [];
  for (let i = 0; i < lossHistory.length; i++) {
    values.push(lossHistory[i]);
  }
  values.push(finalMse);

  const finiteValues = values.filter((v) => Number.isFinite(v) && v >= 0);
  if (finiteValues.length === 0) {
    return `<p class="muted">No es posible graficar la curva de pérdida porque el entrenamiento generó valores no finitos (divergencia).</p>`;
  }

  const maxRaw = Math.max(...finiteValues);
  const positiveValues = finiteValues.filter((v) => v > 0);
  const minPos = positiveValues.length > 0 ? Math.min(...positiveValues) : 0;
  const useLogScale = minPos > 0 && maxRaw / minPos >= 100;

  // Submuestreo ligero si hay miles de épocas para mantener un SVG liviano.
  const maxRenderedPoints = 220;
  const sampled: Array<{ epoch: number; raw: number }> = [];
  if (totalPoints <= maxRenderedPoints) {
    for (let i = 0; i < totalPoints; i++) {
      if (Number.isFinite(values[i])) {
        sampled.push({ epoch: i, raw: values[i] });
      }
    }
  } else {
    for (let s = 0; s < maxRenderedPoints; s++) {
      const idx = Math.min(
        totalPoints - 1,
        Math.round((s * (totalPoints - 1)) / (maxRenderedPoints - 1)),
      );
      if (Number.isFinite(values[idx])) {
        sampled.push({ epoch: idx, raw: values[idx] });
      }
    }
  }

  const width = 680;
  const height = 220;
  const padL = 68;
  const padR = 20;
  const padT = 18;
  const padB = 36;
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;

  const yFloor = useLogScale ? Math.max(minPos * 0.5, 1e-14) : 0;
  const yMaxTransformed = useLogScale ? Math.log10(Math.max(maxRaw, yFloor * 10)) : Math.max(maxRaw, 1e-9);
  const yMinTransformed = useLogScale ? Math.log10(yFloor) : 0;
  const ySpan = Math.max(yMaxTransformed - yMinTransformed, 1e-9);

  const xScale = (epoch: number): number =>
    padL + (totalPoints > 1 ? (epoch / (totalPoints - 1)) * plotW : 0);

  const yScale = (raw: number): number => {
    const transformed = useLogScale ? Math.log10(Math.max(raw, yFloor)) : raw;
    const ratio = (transformed - yMinTransformed) / ySpan;
    return padT + plotH - Math.max(0, Math.min(1, ratio)) * plotH;
  };

  const polylinePoints = sampled
    .map((pt) => `${xScale(pt.epoch).toFixed(1)},${yScale(pt.raw).toFixed(1)}`)
    .join(" ");

  const yTicks = 4;
  const gridLines: string[] = [];
  for (let t = 0; t <= yTicks; t++) {
    const frac = t / yTicks;
    const yPos = padT + plotH - frac * plotH;
    const valTransformed = yMinTransformed + frac * ySpan;
    const labelVal = useLogScale ? Math.pow(10, valTransformed) : valTransformed;
    gridLines.push(`
      <line x1="${padL}" y1="${yPos.toFixed(1)}" x2="${width - padR}" y2="${yPos.toFixed(1)}" stroke="#e3e7ee" stroke-width="1" />
      <text x="${padL - 8}" y="${(yPos + 4).toFixed(1)}" text-anchor="end" font-size="11" fill="#5b6776">${escapeHtml(formatAxisValue(labelVal))}</text>
    `);
  }

  const lastEpoch = totalPoints - 1;
  const midEpoch = Math.round(lastEpoch / 2);

  return `
    <div class="exp-chart-box">
      <div class="exp-chart-caption">
        <span>Curva de convergencia: MSE por época ${useLogScale ? "(escala log₁₀)" : "(escala lineal)"}</span>
        <span>MSE inicial: <code>${escapeHtml(formatAxisValue(values[0]))}</code> → MSE final: <code>${escapeHtml(formatAxisValue(finalMse))}</code></span>
      </div>
      <svg viewBox="0 0 ${width} ${height}" class="exp-svg" role="img" aria-label="Curva de convergencia de MSE por época">
        ${gridLines.join("")}
        <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + plotH}" stroke="#9aa5b1" stroke-width="1" />
        <line x1="${padL}" y1="${padT + plotH}" x2="${width - padR}" y2="${padT + plotH}" stroke="#9aa5b1" stroke-width="1" />
        <polyline fill="none" stroke="#1f3a5f" stroke-width="2.2" points="${polylinePoints}" />
        <text x="${padL}" y="${height - 10}" text-anchor="start" font-size="11" fill="#5b6776">Época 0</text>
        <text x="${(padL + plotW / 2).toFixed(1)}" y="${height - 10}" text-anchor="middle" font-size="11" fill="#5b6776">Época ${midEpoch}</text>
        <text x="${width - padR}" y="${height - 10}" text-anchor="end" font-size="11" fill="#5b6776">Época ${lastEpoch}</text>
      </svg>
    </div>
  `;
}

/**
 * Gráfica SVG 2: Desglose de tiempos por fase (A. Inicialización, B. Transferencia,
 * C. Ejecución GPU, D. Recuperación).
 */
export function renderTimingBreakdownSvg(timings: TimingBreakdown, title = "Distribución del tiempo total por fase"): string {
  const phases = [
    { label: "A. Inicialización", ms: timings.initTimeMs, color: "#4a6fa5" },
    { label: "B. Transferencia CPU→GPU", ms: timings.transferTimeMs, color: "#2d7d9a" },
    { label: "C. Ejecución en GPU", ms: timings.gpuExecutionTimeMs, color: "#1f3a5f" },
    { label: "D. Recuperación GPU→CPU", ms: timings.readbackTimeMs, color: "#6c7a89" },
  ];

  const total = Math.max(timings.totalTimeMs, 1e-6);
  const maxPhase = Math.max(...phases.map((p) => p.ms), 1e-6);

  const width = 680;
  const rowH = 34;
  const padL = 195;
  const padR = 125;
  const padT = 14;
  const height = padT + phases.length * rowH + 10;
  const barAreaW = width - padL - padR;

  const rowsSvg = phases
    .map((phase, idx) => {
      const y = padT + idx * rowH;
      const barW = Math.max(2, (phase.ms / maxPhase) * barAreaW);
      const pct = (phase.ms / total) * 100;
      return `
        <text x="${padL - 10}" y="${y + 16}" text-anchor="end" font-size="12" fill="#1d2733">${escapeHtml(phase.label)}</text>
        <rect x="${padL}" y="${y + 4}" width="${barAreaW}" height="18" rx="3" fill="#eef1f6" />
        <rect x="${padL}" y="${y + 4}" width="${barW.toFixed(1)}" height="18" rx="3" fill="${phase.color}" />
        <text x="${padL + barAreaW + 8}" y="${y + 17}" text-anchor="start" font-size="11.5" fill="#1d2733">${phase.ms.toFixed(2)} ms (${pct.toFixed(1)}%)</text>
      `;
    })
    .join("");

  return `
    <div class="exp-chart-box">
      <div class="exp-chart-caption">
        <span>${escapeHtml(title)}</span>
        <span>Total: <code>${timings.totalTimeMs.toFixed(2)} ms</code></span>
      </div>
      <svg viewBox="0 0 ${width} ${height}" class="exp-svg" role="img" aria-label="Desglose de tiempo por fase">
        ${rowsSvg}
      </svg>
    </div>
  `;
}

/**
 * Gráfica SVG 3: Tiempos totales por repetición (warm-up separado + repeticiones 1..k),
 * líneas de referencia de media y mediana, y marcación visual de atípicos IQR sin eliminarlos.
 */
export function renderRepetitionsSvg(result: RepeatedExperimentResult): string {
  const outlierSet = new Set(result.stats.totalTimeMs.outlierRepetitions);
  const bars = [
    {
      label: "Warm-up",
      ms: result.warmupRun.timings.totalTimeMs,
      isWarmup: true,
      isOutlier: false,
    },
    ...result.measuredRuns.map((run) => ({
      label: `Rep ${run.repetitionNumber}`,
      ms: run.timings.totalTimeMs,
      isWarmup: false,
      isOutlier: outlierSet.has(run.repetitionNumber),
    })),
  ];

  const maxVal = Math.max(...bars.map((b) => b.ms), result.stats.totalTimeMs.mean, 1e-3) * 1.15;
  const width = 680;
  const height = 225;
  const padL = 62;
  const padR = 20;
  const padT = 20;
  const padB = 42;
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;

  const yScale = (ms: number): number => padT + plotH - (ms / maxVal) * plotH;
  const slotW = plotW / bars.length;
  const barW = Math.max(12, Math.min(48, slotW * 0.62));

  const gridLines: string[] = [];
  for (let t = 0; t <= 4; t++) {
    const val = (maxVal * t) / 4;
    const y = yScale(val);
    gridLines.push(`
      <line x1="${padL}" y1="${y.toFixed(1)}" x2="${width - padR}" y2="${y.toFixed(1)}" stroke="#e3e7ee" stroke-width="1" />
      <text x="${padL - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="11" fill="#5b6776">${val.toFixed(1)}</text>
    `);
  }

  const barsSvg = bars
    .map((bar, idx) => {
      const cx = padL + slotW * idx + slotW / 2;
      const x = cx - barW / 2;
      const y = yScale(bar.ms);
      const h = Math.max(2, padT + plotH - y);
      const fill = bar.isWarmup ? "#9aa5b1" : bar.isOutlier ? "#c0392b" : "#1f3a5f";
      return `
        <rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${barW.toFixed(1)}" height="${h.toFixed(1)}" rx="3" fill="${fill}" />
        <text x="${cx.toFixed(1)}" y="${(y - 5).toFixed(1)}" text-anchor="middle" font-size="10.5" fill="#1d2733">${bar.ms.toFixed(1)}</text>
        <text x="${cx.toFixed(1)}" y="${padT + plotH + 16}" text-anchor="middle" font-size="10.5" fill="#5b6776">${escapeHtml(bar.label)}</text>
      `;
    })
    .join("");

  const meanY = yScale(result.stats.totalTimeMs.mean);
  const medianY = yScale(result.stats.totalTimeMs.median);

  return `
    <div class="exp-chart-box">
      <div class="exp-chart-caption">
        <span>Tiempo total (ms): Warm-up separado vs. repeticiones medidas</span>
        <span>Media: <code>${result.stats.totalTimeMs.mean.toFixed(2)} ms</code> · Mediana: <code>${result.stats.totalTimeMs.median.toFixed(2)} ms</code></span>
      </div>
      <svg viewBox="0 0 ${width} ${height}" class="exp-svg" role="img" aria-label="Tiempos totales de repeticiones experimentales">
        ${gridLines.join("")}
        <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + plotH}" stroke="#9aa5b1" stroke-width="1" />
        <line x1="${padL}" y1="${padT + plotH}" x2="${width - padR}" y2="${padT + plotH}" stroke="#9aa5b1" stroke-width="1" />
        ${barsSvg}
        <line x1="${padL + slotW}" y1="${meanY.toFixed(1)}" x2="${width - padR}" y2="${meanY.toFixed(1)}" stroke="#2e8b57" stroke-width="1.6" stroke-dasharray="5,4" />
        <line x1="${padL + slotW}" y1="${medianY.toFixed(1)}" x2="${width - padR}" y2="${medianY.toFixed(1)}" stroke="#b86b00" stroke-width="1.6" stroke-dasharray="2,3" />
      </svg>
      <div class="exp-chart-legend">
        <span><i class="exp-dot" style="background:#9aa5b1"></i>Warm-up (compilación en frío, excluido de estadísticos)</span>
        <span><i class="exp-dot" style="background:#1f3a5f"></i>Repetición medida</span>
        <span><i class="exp-dot" style="background:#c0392b"></i>Atípico IQR (conservado)</span>
        <span><i class="exp-line" style="border-color:#2e8b57"></i>Media</span>
        <span><i class="exp-line" style="border-color:#b86b00;border-style:dotted"></i>Mediana</span>
      </div>
    </div>
  `;
}
