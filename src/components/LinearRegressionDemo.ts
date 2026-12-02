// Componente de interfaz para la Etapa 4: Regresión Lineal Simple en WebGPU.
// Muestra datos de entrada, número de observaciones, pendiente (m), intersección (b),
// ecuación final y = mx + b y validación numérica GPU (WGSL f32) frente a CPU (JS f64).

import type { LinearRegressionDataset, LinearRegressionResult } from "../types/linearRegression";
import { describeError, escapeHtml } from "../utils/text";
import { initializeWebGPU } from "../utils/webgpuDevice";
import {
  createBaseDataset,
  createExtendedDataset,
  executeLinearRegressionWebGPU,
} from "../utils/linearRegression";

function formatNumber(value: number, decimals = 6): string {
  return value.toFixed(decimals);
}

function formatInputValue(value: number): string {
  return Number.isInteger(value) ? String(value) : value.toFixed(2);
}

/**
 * Construye una tabla académica con los pares (X, Y) de entrada.
 * Para conjuntos pequeños muestra todas las observaciones; para conjuntos grandes
 * presenta las primeras 5 y las últimas 3 con un indicador de omisión.
 */
function renderInputDataTable(dataset: LinearRegressionDataset): string {
  const n = dataset.x.length;
  const rows: string[] = [];

  if (n <= 15) {
    for (let i = 0; i < n; i++) {
      rows.push(`
        <tr>
          <td class="num">${i + 1}</td>
          <td class="num"><code>${formatInputValue(dataset.x[i])}</code></td>
          <td class="num"><code>${formatInputValue(dataset.y[i])}</code></td>
        </tr>
      `);
    }
  } else {
    for (let i = 0; i < 5; i++) {
      rows.push(`
        <tr>
          <td class="num">${i + 1}</td>
          <td class="num"><code>${formatInputValue(dataset.x[i])}</code></td>
          <td class="num"><code>${formatInputValue(dataset.y[i])}</code></td>
        </tr>
      `);
    }
    rows.push(`
      <tr class="lr-ellipsis-row">
        <td colspan="3">… ${(n - 8).toLocaleString("es")} observaciones intermedias omitidas …</td>
      </tr>
    `);
    for (let i = n - 3; i < n; i++) {
      rows.push(`
        <tr>
          <td class="num">${i + 1}</td>
          <td class="num"><code>${formatInputValue(dataset.x[i])}</code></td>
          <td class="num"><code>${formatInputValue(dataset.y[i])}</code></td>
        </tr>
      `);
    }
  }

  return `
    <div class="table-wrap lr-table-wrap">
      <table>
        <thead>
          <tr>
            <th class="num">#</th>
            <th class="num">${escapeHtml(dataset.xLabel)}</th>
            <th class="num">${escapeHtml(dataset.yLabel)}</th>
          </tr>
        </thead>
        <tbody>${rows.join("")}</tbody>
      </table>
    </div>
  `;
}

function renderResultsHtml(res: LinearRegressionResult): string {
  const { gpu, cpu, validation } = res;
  const badge = validation.isValid
    ? `<span class="badge badge--ok">Equivalente (≤ ${validation.tolerance.toExponential(0)})</span>`
    : `<span class="badge badge--failed">Discrepancia fuera de tolerancia</span>`;

  return `
    <div class="lr-status-banner ${validation.isValid ? "lr-status-banner--ok" : "lr-status-banner--failed"}">
      <strong>${validation.isValid ? "Regresión lineal calculada en GPU y validada frente a CPU" : "Discrepancia detectada entre GPU y CPU"}</strong>
      <p>Se ejecutaron los 4 pasos de cómputo en WGSL (medias, sumas centradas, pendiente e intersección) y se compararon con la referencia en JavaScript.</p>
    </div>

    <div class="lr-equation-box">
      <div class="lr-equation-label">Ecuación final de regresión lineal (WebGPU)</div>
      <div class="lr-equation-value">${escapeHtml(res.equation)}</div>
      <div class="lr-equation-params">
        <span><strong>Observaciones (n):</strong> ${res.observationCount.toLocaleString("es")}</span>
        <span><strong>Pendiente (m):</strong> <code>${formatNumber(gpu.slope, 6)}</code></span>
        <span><strong>Intersección (b):</strong> <code>${formatNumber(gpu.intercept, 6)}</code></span>
      </div>
    </div>

    <div class="card lr-summary-card">
      <dl class="info-list">
        <div class="info-row">
          <dt>Conjunto de datos</dt>
          <dd>${escapeHtml(res.dataset.name)}</dd>
        </div>
        <div class="info-row">
          <dt>Número de observaciones (n)</dt>
          <dd><strong>${res.observationCount.toLocaleString("es")}</strong></dd>
        </div>
        <div class="info-row">
          <dt>Validación GPU vs CPU</dt>
          <dd>${badge}</dd>
        </div>
        <div class="info-row">
          <dt>Error absoluto máximo (|GPU − CPU|)</dt>
          <dd><code>${validation.maxDiff.toExponential(2)}</code> <span class="muted-note">(tolerancia: ${validation.tolerance.toExponential(0)})</span></dd>
        </div>
        <div class="info-row">
          <dt>Despacho GPU (pasos de reducción)</dt>
          <dd>${res.workgroupsPerPass} workgroup(s) × ${res.workgroupSize} hilos · 4 compute passes</dd>
        </div>
        <div class="info-row">
          <dt>Tiempo de prueba (CPU-GPU-CPU)</dt>
          <dd>${res.executionTimeMs.toFixed(2)} ms <span class="muted-note">(medición local de prueba, no benchmark formal)</span></dd>
        </div>
      </dl>
    </div>

    <h3 class="block-title">Comparación numérica: WebGPU (WGSL f32) vs Referencia CPU (JS f64)</h3>
    <div class="card lr-card">
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Parámetro</th>
              <th class="num">WebGPU (f32)</th>
              <th class="num">Referencia CPU (f64)</th>
              <th class="num">|GPU − CPU|</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Media de X (x̄)</td>
              <td class="num"><code>${formatNumber(gpu.meanX, 6)}</code></td>
              <td class="num"><code>${formatNumber(cpu.meanX, 6)}</code></td>
              <td class="num"><code>${validation.diffMeanX.toExponential(2)}</code></td>
            </tr>
            <tr>
              <td>Media de Y (ȳ)</td>
              <td class="num"><code>${formatNumber(gpu.meanY, 6)}</code></td>
              <td class="num"><code>${formatNumber(cpu.meanY, 6)}</code></td>
              <td class="num"><code>${validation.diffMeanY.toExponential(2)}</code></td>
            </tr>
            <tr>
              <td>Pendiente (m)</td>
              <td class="num"><code>${formatNumber(gpu.slope, 6)}</code></td>
              <td class="num"><code>${formatNumber(cpu.slope, 6)}</code></td>
              <td class="num"><code>${validation.diffSlope.toExponential(2)}</code></td>
            </tr>
            <tr>
              <td>Intersección (b)</td>
              <td class="num"><code>${formatNumber(gpu.intercept, 6)}</code></td>
              <td class="num"><code>${formatNumber(cpu.intercept, 6)}</code></td>
              <td class="num"><code>${validation.diffIntercept.toExponential(2)}</code></td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="lr-footnote">
        Sumas centradas en GPU: S<sub>xy</sub> = <code>${formatNumber(gpu.sumSxy, 4)}</code>,
        S<sub>xx</sub> = <code>${formatNumber(gpu.sumSxx, 4)}</code>.
        Las pequeñas diferencias (del orden de 10<sup>−7</sup> a 10<sup>−5</sup>) se deben a la aritmética IEEE-754 de 32 bits en GPU frente a 64 bits en JavaScript.
      </p>
    </div>

    <h3 class="block-title">Datos de entrada (${res.observationCount.toLocaleString("es")} observaciones)</h3>
    <div class="card lr-card">
      <p class="lr-dataset-desc">${escapeHtml(res.dataset.description)}</p>
      ${renderInputDataTable(res.dataset)}
    </div>
  `;
}

export function mountLinearRegressionDemo(container: HTMLElement): void {
  container.innerHTML = `
    <div class="lr-header">
      <div>
        <h2>Regresión Lineal Simple en WebGPU</h2>
        <p class="subtitle">Cálculo de x̄, ȳ, pendiente (m) e intersección (b) mediante shaders WGSL (y = mx + b).</p>
      </div>
      <div class="lr-actions">
        <button type="button" class="btn" id="lr-run-base-btn">Ejecutar caso base (10 datos)</button>
        <button type="button" class="btn btn--secondary" id="lr-run-ext-btn">Ejecutar prueba (1,000 datos)</button>
      </div>
    </div>
    <div id="lr-output"></div>
  `;

  const output = container.querySelector<HTMLDivElement>("#lr-output");
  const baseBtn = container.querySelector<HTMLButtonElement>("#lr-run-base-btn");
  const extBtn = container.querySelector<HTMLButtonElement>("#lr-run-ext-btn");

  if (!output || !baseBtn || !extBtn) return;

  async function runDataset(dataset: LinearRegressionDataset): Promise<void> {
    if (!output || !baseBtn || !extBtn) return;

    baseBtn.disabled = true;
    extBtn.disabled = true;
    output.innerHTML = `<div class="lr-loading"><p class="muted">Calculando regresión lineal en GPU (${dataset.x.length.toLocaleString("es")} observaciones)…</p></div>`;

    try {
      const initRes = await initializeWebGPU();
      if (!initRes.ok) {
        output.innerHTML = `
          <div class="lr-status-banner lr-status-banner--failed">
            <strong>WebGPU no está disponible para calcular la regresión lineal.</strong>
            <p>${escapeHtml(initRes.message)}</p>
          </div>
        `;
        return;
      }

      const result = await executeLinearRegressionWebGPU(initRes.context.device, dataset);
      output.innerHTML = renderResultsHtml(result);
    } catch (error) {
      output.innerHTML = `
        <div class="lr-status-banner lr-status-banner--failed">
          <strong>Error durante el cálculo de regresión lineal en WebGPU.</strong>
          <p>${escapeHtml(describeError(error))}</p>
        </div>
      `;
    } finally {
      baseBtn.disabled = false;
      extBtn.disabled = false;
    }
  }

  baseBtn.addEventListener("click", () => void runDataset(createBaseDataset()));
  extBtn.addEventListener("click", () => void runDataset(createExtendedDataset(1000)));

  // Ejecución inicial automática con el conjunto base de 10 observaciones.
  void runDataset(createBaseDataset());
}
