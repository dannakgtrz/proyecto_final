// Lógica de cálculo para Regresión Lineal Simple (y = mx + b):
// - Conjuntos de datos de prueba reproducibles.
// - Referencia en CPU (TypeScript / JavaScript en precisión float64).
// - Implementación en GPU (WebGPU + 4 pasos de cómputo en WGSL en precisión float32).
// - Validación numérica entre ambos procedimientos.

import shaderCode from "../shaders/linearRegression.wgsl?raw";
import type {
  LinearRegressionDataset,
  LinearRegressionResult,
  RegressionCoefficients,
  RegressionValidation,
} from "../types/linearRegression";

// Debe coincidir con @workgroup_size(64, 1, 1) en linearRegression.wgsl.
export const REGRESSION_WORKGROUP_SIZE = 64;

// Tolerancia absoluta para comparar resultados de GPU (f32) frente a CPU (f64).
export const DEFAULT_TOLERANCE = 1e-4;

// 6 floats de 32 bits en RegressionStats: meanX, meanY, sumSxy, sumSxx, slope, intercept.
const STATS_FIELD_COUNT = 6;
const STATS_BYTE_LENGTH = STATS_FIELD_COUNT * Float32Array.BYTES_PER_ELEMENT; // 24 bytes

// Params uniform: 4 enteros u32 (count, numWorkgroups, _pad0, _pad1) = 16 bytes.
const PARAMS_BYTE_LENGTH = 4 * Uint32Array.BYTES_PER_ELEMENT; // 16 bytes

/**
 * Conjunto de datos base (10 observaciones) con relación lineal y dispersión ligera,
 * diseñado para verificar fácilmente todos los cálculos intermedios y finales.
 */
export function createBaseDataset(): LinearRegressionDataset {
  return {
    id: "base",
    name: "Conjunto base (10 observaciones)",
    description:
      "Observaciones sintéticas con tendencia lineal positiva y ligera dispersión alrededor de y ≈ 2.5x + 1.5.",
    xLabel: "X",
    yLabel: "Y",
    x: new Float32Array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]),
    y: new Float32Array([3.8, 6.4, 8.9, 11.2, 14.1, 16.3, 18.8, 21.6, 23.9, 26.5]),
  };
}

/**
 * Conjunto de datos ampliado (1,000 observaciones) determinista para comprobar
 * la reducción paralela distribuida en múltiples grupos de trabajo (16 workgroups).
 */
export function createExtendedDataset(count = 1000): LinearRegressionDataset {
  const x = new Float32Array(count);
  const y = new Float32Array(count);

  for (let i = 0; i < count; i++) {
    const xi = (i + 1) * 0.1;
    // Relación determinista: y = 2.5x + 1.5 + pequeña perturbación periódica
    const noise = 0.3 * Math.sin(i * 0.7);
    x[i] = xi;
    y[i] = 2.5 * xi + 1.5 + noise;
  }

  return {
    id: "extended",
    name: `Conjunto ampliado (${count.toLocaleString("es")} observaciones)`,
    description:
      "Serie determinista generada a partir de y = 2.5x + 1.5 + 0.3·sen(0.7i) para validar la reducción en múltiples workgroups.",
    xLabel: "X",
    yLabel: "Y",
    x,
    y,
  };
}

/**
 * Formatea la ecuación final de regresión lineal: y = mx + b (o y = mx - |b|).
 */
export function formatLinearEquation(slope: number, intercept: number, decimals = 4): string {
  const mText = slope.toFixed(decimals);
  const sign = intercept < 0 ? "-" : "+";
  const bText = Math.abs(intercept).toFixed(decimals);
  return `y = ${mText}x ${sign} ${bText}`;
}

/**
 * Valida las precondiciones de los vectores de entrada antes de ejecutar el algoritmo.
 */
function validateInputVectors(x: Float32Array, y: Float32Array): void {
  if (x.length !== y.length) {
    throw new Error(
      `Los vectores X e Y deben tener la misma longitud (X: ${x.length}, Y: ${y.length}).`,
    );
  }
  if (x.length < 2) {
    throw new Error("Se requieren al menos 2 observaciones para ajustar una regresión lineal.");
  }
}

/**
 * Cálculo de referencia en CPU (JavaScript/TypeScript convencional, precisión float64).
 * Implementa las mismas ecuaciones de mínimos cuadrados ordinarios (OLS).
 */
export function cpuLinearRegression(
  x: Float32Array,
  y: Float32Array,
): RegressionCoefficients {
  validateInputVectors(x, y);
  const n = x.length;

  let sumX = 0;
  let sumY = 0;
  for (let i = 0; i < n; i++) {
    sumX += x[i];
    sumY += y[i];
  }
  const meanX = sumX / n;
  const meanY = sumY / n;

  let sumSxy = 0;
  let sumSxx = 0;
  for (let i = 0; i < n; i++) {
    const dx = x[i] - meanX;
    const dy = y[i] - meanY;
    sumSxy += dx * dy;
    sumSxx += dx * dx;
  }

  if (sumSxx === 0) {
    throw new Error(
      "Todos los valores de X son idénticos (Sxx = 0); la pendiente m no está definida.",
    );
  }

  const slope = sumSxy / sumSxx;
  const intercept = meanY - slope * meanX;

  return { meanX, meanY, sumSxy, sumSxx, slope, intercept };
}

/**
 * Compara los cuatro estadísticos clave (x̄, ȳ, m, b) entre WebGPU y CPU.
 */
export function validateRegressionResults(
  gpu: RegressionCoefficients,
  cpu: RegressionCoefficients,
  tolerance = DEFAULT_TOLERANCE,
): RegressionValidation {
  const diffMeanX = Math.abs(gpu.meanX - cpu.meanX);
  const diffMeanY = Math.abs(gpu.meanY - cpu.meanY);
  const diffSlope = Math.abs(gpu.slope - cpu.slope);
  const diffIntercept = Math.abs(gpu.intercept - cpu.intercept);
  const maxDiff = Math.max(diffMeanX, diffMeanY, diffSlope, diffIntercept);

  const isFiniteAll =
    Number.isFinite(gpu.meanX) &&
    Number.isFinite(gpu.meanY) &&
    Number.isFinite(gpu.slope) &&
    Number.isFinite(gpu.intercept);

  const isValid = isFiniteAll && maxDiff <= tolerance;

  return {
    isValid,
    tolerance,
    diffMeanX,
    diffMeanY,
    diffSlope,
    diffIntercept,
    maxDiff,
  };
}

/**
 * Ejecuta el modelo matemático completo de regresión lineal simple en la GPU
 * utilizando WebGPU y el shader WGSL de 4 pasos.
 */
export async function executeLinearRegressionWebGPU(
  device: GPUDevice,
  dataset: LinearRegressionDataset,
  tolerance = DEFAULT_TOLERANCE,
): Promise<LinearRegressionResult> {
  const { x, y } = dataset;
  validateInputVectors(x, y);

  // 1. Referencia en CPU (también verifica que Sxx != 0).
  const cpu = cpuLinearRegression(x, y);

  const observationCount = x.length;
  const dataByteLength = x.byteLength;
  const workgroupsPerPass = Math.ceil(observationCount / REGRESSION_WORKGROUP_SIZE);
  const partialByteLength = workgroupsPerPass * Float32Array.BYTES_PER_ELEMENT;

  // 2. Creación de buffers en la GPU con permisos mínimos necesarios:
  // - paramsBuffer (UNIFORM): parámetros count y numWorkgroups.
  const paramsBuffer = device.createBuffer({
    label: "Linear Regression Params Uniform Buffer",
    size: PARAMS_BYTE_LENGTH,
    usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST,
  });

  // - bufferX / bufferY (STORAGE de solo lectura para el shader).
  const bufferX = device.createBuffer({
    label: "Linear Regression X Buffer",
    size: dataByteLength,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
  });

  const bufferY = device.createBuffer({
    label: "Linear Regression Y Buffer",
    size: dataByteLength,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST,
  });

  // - partialBufferA / partialBufferB: almacenan sumas parciales por workgroup
  //   (reutilizados entre las fases de medias y de covarianza/varianza).
  const partialBufferA = device.createBuffer({
    label: "Linear Regression Partial Sums A Buffer",
    size: partialByteLength,
    usage: GPUBufferUsage.STORAGE,
  });

  const partialBufferB = device.createBuffer({
    label: "Linear Regression Partial Sums B Buffer",
    size: partialByteLength,
    usage: GPUBufferUsage.STORAGE,
  });

  // - statsBuffer: almacena [meanX, meanY, sumSxy, sumSxx, slope, intercept] en VRAM.
  const statsBuffer = device.createBuffer({
    label: "Linear Regression Stats Output Buffer",
    size: STATS_BYTE_LENGTH,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC,
  });

  // - stagingBuffer: buffer mapeable para leer los 6 floats finales desde la CPU.
  const stagingBuffer = device.createBuffer({
    label: "Linear Regression Staging Readback Buffer",
    size: STATS_BYTE_LENGTH,
    usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
  });

  try {
    const startTime = performance.now();

    // 3. Transferencia de parámetros y datos de entrada CPU -> GPU.
    const paramsData = new Uint32Array([observationCount, workgroupsPerPass, 0, 0]);
    device.queue.writeBuffer(paramsBuffer, 0, paramsData);
    device.queue.writeBuffer(bufferX, 0, x);
    device.queue.writeBuffer(bufferY, 0, y);

    // 4. Compilación del shader WGSL con los 4 puntos de entrada.
    const shaderModule = device.createShaderModule({
      label: "Linear Regression WGSL Module",
      code: shaderCode,
    });

    // 5. Layout compartido para todos los pasos del pipeline de cómputo.
    const bindGroupLayout = device.createBindGroupLayout({
      label: "Linear Regression Bind Group Layout",
      entries: [
        { binding: 0, visibility: GPUShaderStage.COMPUTE, buffer: { type: "uniform" } },
        { binding: 1, visibility: GPUShaderStage.COMPUTE, buffer: { type: "read-only-storage" } },
        { binding: 2, visibility: GPUShaderStage.COMPUTE, buffer: { type: "read-only-storage" } },
        { binding: 3, visibility: GPUShaderStage.COMPUTE, buffer: { type: "storage" } },
        { binding: 4, visibility: GPUShaderStage.COMPUTE, buffer: { type: "storage" } },
        { binding: 5, visibility: GPUShaderStage.COMPUTE, buffer: { type: "storage" } },
      ],
    });

    const pipelineLayout = device.createPipelineLayout({
      label: "Linear Regression Pipeline Layout",
      bindGroupLayouts: [bindGroupLayout],
    });

    // 6. Creación de los 4 Compute Pipelines (uno por paso matemático).
    const reduceXYPipeline = device.createComputePipeline({
      label: "Pass 1: reduceXY",
      layout: pipelineLayout,
      compute: { module: shaderModule, entryPoint: "reduceXY" },
    });

    const computeMeansPipeline = device.createComputePipeline({
      label: "Pass 2: computeMeans",
      layout: pipelineLayout,
      compute: { module: shaderModule, entryPoint: "computeMeans" },
    });

    const reduceCovVarPipeline = device.createComputePipeline({
      label: "Pass 3: reduceCovarianceAndVariance",
      layout: pipelineLayout,
      compute: { module: shaderModule, entryPoint: "reduceCovarianceAndVariance" },
    });

    const computeParamsPipeline = device.createComputePipeline({
      label: "Pass 4: computeSlopeAndIntercept",
      layout: pipelineLayout,
      compute: { module: shaderModule, entryPoint: "computeSlopeAndIntercept" },
    });

    // 7. Vinculación de los buffers reales mediante un único Bind Group.
    const bindGroup = device.createBindGroup({
      label: "Linear Regression Bind Group",
      layout: bindGroupLayout,
      entries: [
        { binding: 0, resource: { buffer: paramsBuffer } },
        { binding: 1, resource: { buffer: bufferX } },
        { binding: 2, resource: { buffer: bufferY } },
        { binding: 3, resource: { buffer: partialBufferA } },
        { binding: 4, resource: { buffer: partialBufferB } },
        { binding: 5, resource: { buffer: statsBuffer } },
      ],
    });

    // 8. Codificación de los 4 pasos de cómputo en un único CommandEncoder.
    // Cada Compute Pass garantiza la sincronización de memoria antes del siguiente.
    const commandEncoder = device.createCommandEncoder({
      label: "Linear Regression Command Encoder",
    });

    // Paso 1: Sumas parciales de X e Y
    const pass1 = commandEncoder.beginComputePass({ label: "Pass 1: Reduce X and Y" });
    pass1.setPipeline(reduceXYPipeline);
    pass1.setBindGroup(0, bindGroup);
    pass1.dispatchWorkgroups(workgroupsPerPass);
    pass1.end();

    // Paso 2: Cálculo de meanX y meanY en GPU
    const pass2 = commandEncoder.beginComputePass({ label: "Pass 2: Compute Means" });
    pass2.setPipeline(computeMeansPipeline);
    pass2.setBindGroup(0, bindGroup);
    pass2.dispatchWorkgroups(1);
    pass2.end();

    // Paso 3: Sumas parciales de (x - meanX)(y - meanY) y (x - meanX)^2
    const pass3 = commandEncoder.beginComputePass({
      label: "Pass 3: Reduce Sxy and Sxx",
    });
    pass3.setPipeline(reduceCovVarPipeline);
    pass3.setBindGroup(0, bindGroup);
    pass3.dispatchWorkgroups(workgroupsPerPass);
    pass3.end();

    // Paso 4: Cálculo final de Sxy, Sxx, pendiente (m) e intersección (b) en GPU
    const pass4 = commandEncoder.beginComputePass({
      label: "Pass 4: Compute Slope and Intercept",
    });
    pass4.setPipeline(computeParamsPipeline);
    pass4.setBindGroup(0, bindGroup);
    pass4.dispatchWorkgroups(1);
    pass4.end();

    // 9. Copia del buffer de resultados al staging buffer y envío a la cola GPU.
    commandEncoder.copyBufferToBuffer(statsBuffer, 0, stagingBuffer, 0, STATS_BYTE_LENGTH);
    device.queue.submit([commandEncoder.finish()]);

    // 10. Lectura asíncrona de los resultados desde la GPU.
    await stagingBuffer.mapAsync(GPUMapMode.READ);
    const rawResults = new Float32Array(stagingBuffer.getMappedRange().slice(0));
    stagingBuffer.unmap();

    const executionTimeMs = performance.now() - startTime;

    const gpu: RegressionCoefficients = {
      meanX: rawResults[0],
      meanY: rawResults[1],
      sumSxy: rawResults[2],
      sumSxx: rawResults[3],
      slope: rawResults[4],
      intercept: rawResults[5],
    };

    const validation = validateRegressionResults(gpu, cpu, tolerance);
    const equation = formatLinearEquation(gpu.slope, gpu.intercept);

    return {
      dataset,
      observationCount,
      gpu,
      cpu,
      equation,
      validation,
      workgroupsPerPass,
      workgroupSize: REGRESSION_WORKGROUP_SIZE,
      executionTimeMs,
    };
  } finally {
    // 11. Liberación inmediata de todos los buffers de VRAM.
    paramsBuffer.destroy();
    bufferX.destroy();
    bufferY.destroy();
    partialBufferA.destroy();
    partialBufferB.destroy();
    statsBuffer.destroy();
    stagingBuffer.destroy();
  }
}
