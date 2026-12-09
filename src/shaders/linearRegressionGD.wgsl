// ============================================================================
// Shader de Cómputo WGSL: Regresión Lineal Múltiple Vectorizada con
// Descenso de Gradiente por Lotes (Batch Gradient Descent) — Etapa 5
// ============================================================================
// Modelo matemático:
//   ŷᵢ = β₀ + Σ_{j=1..D} βⱼ · x_{i,j}
//
// Función de pérdida (Error Cuadrático Medio):
//   MSE(β) = (1 / N) · Σ_{i=0..N-1} (ŷᵢ - yᵢ)²
//
// Gradientes:
//   ∂MSE / ∂β₀ = (2 / N) · Σ_{i=0..N-1} (ŷᵢ - yᵢ)
//   ∂MSE / ∂βⱼ = (2 / N) · Σ_{i=0..N-1} (ŷᵢ - yᵢ) · x_{i,j}
//
// Disposición en memoria:
//   - matrixX almacenada en orden por columnas (column-major): X[j * N + i]
//     para garantizar accesos coalescentes entre hilos adyacentes en GPU.
//   - weights tiene longitud D + 1: weights[0] = β₀, weights[1..D] = β₁..β_D.
//   - Todos los pases comparten un único Bind Group con 1 uniform + 7 storage
//     buffers (dentro del límite mínimo WebGPU de 8 storage buffers por etapa).

// Tamaño de workgroup como constante sobreescribible en la creación del pipeline
// (GPUProgrammableStage.constants). Debe ser potencia de 2 (reducción en árbol)
// y <= maxComputeInvocationsPerWorkgroup. Valor por defecto 256 = configuración
// usada en todas las campañas experimentales de las Etapas 5–8.
override WORKGROUP_SIZE: u32 = 256u;

// Uniform Buffer (32 bytes, alineado a 16 bytes).
struct Params {
    sampleCount: u32,    // N: número de muestras
    featureCount: u32,   // D: número de características
    rowBlocks: u32,      // W: bloques de filas (1..256) para grid-stride
    epochs: u32,         // E: total de épocas de entrenamiento
    learningRate: f32,   // η: tasa de aprendizaje
    _pad0: u32,
    _pad1: u32,
    _pad2: u32,
};

// Estado de entrenamiento y métricas finales calculadas en GPU (48 bytes = 12 valores de 32 bits).
struct MetricsState {
    currentEpoch: u32,   // Contador de época incrementado en GPU (sin round-trip CPU)
    _pad0: u32,
    _pad1: u32,
    _pad2: u32,
    finalSse: f32,       // Σ (ŷᵢ - yᵢ)² con los coeficientes finales
    finalSumRes: f32,    // Σ (yᵢ - ŷᵢ)
    finalSumY: f32,      // Σ yᵢ
    finalSst: f32,       // Σ (yᵢ - ȳ)² en forma centrada (evita cancelación en f32)
    finalMse: f32,       // finalSse / N
    finalR2: f32,        // 1 - (finalSse / finalSst)
    finalMeanY: f32,     // ȳ
    finalMeanRes: f32,   // Media de residuales (yᵢ - ŷᵢ)
};

@group(0) @binding(0) var<uniform> params: Params;
@group(0) @binding(1) var<storage, read> matrixX: array<f32>;
@group(0) @binding(2) var<storage, read> vectorY: array<f32>;
@group(0) @binding(3) var<storage, read_write> weights: array<f32>;
@group(0) @binding(4) var<storage, read_write> residuals: array<f32>;
@group(0) @binding(5) var<storage, read_write> partialSums: array<f32>;
@group(0) @binding(6) var<storage, read_write> lossHistory: array<f32>;
@group(0) @binding(7) var<storage, read_write> metricsState: MetricsState;

// Memoria compartida por workgroup para reducciones en árbol O(log₂ WG) pasos
// (8 pasos con WG = 256). Uso: 3 · WG · 4 bytes por workgroup (3 KiB con WG = 256).
var<workgroup> sharedA: array<f32, WORKGROUP_SIZE>;
var<workgroup> sharedB: array<f32, WORKGROUP_SIZE>;
var<workgroup> sharedC: array<f32, WORKGROUP_SIZE>;

// ============================================================================
// PASE 1 (por época y evaluación final): Predicción y error eᵢ = ŷᵢ - yᵢ
// ============================================================================
// Despacho: (rowBlocks, 1, 1) con bucle grid-stride sobre las N muestras.
@compute @workgroup_size(WORKGROUP_SIZE, 1, 1)
fn forwardAndResiduals(
    @builtin(global_invocation_id) global_id: vec3<u32>,
) {
    let n: u32 = params.sampleCount;
    let d: u32 = params.featureCount;
    let totalThreads: u32 = params.rowBlocks * WORKGROUP_SIZE;
    let bias: f32 = weights[0u];

    var i: u32 = global_id.x;
    loop {
        if (i >= n) {
            break;
        }
        var pred: f32 = bias;
        var j: u32 = 0u;
        loop {
            if (j >= d) {
                break;
            }
            pred = fma(matrixX[j * n + i], weights[j + 1u], pred);
            j = j + 1u;
        }
        residuals[i] = pred - vectorY[i];
        i = i + totalThreads;
    }
}

// ============================================================================
// PASE 2 (por época): Reducción paralela de gradientes y suma de errores²
// ============================================================================
// Despacho 2D: (rowBlocks, D + 2, 1)
//   - wg_id.y == 0        : Σ eᵢ                   (para gradiente de β₀)
//   - 1 <= wg_id.y <= D   : Σ eᵢ · X[(j)·N + i]    (para gradiente de βⱼ)
//   - wg_id.y == D + 1    : Σ eᵢ²                  (para MSE de la época actual)
@compute @workgroup_size(WORKGROUP_SIZE, 1, 1)
fn reduceGradientsAndLoss(
    @builtin(local_invocation_id) local_id: vec3<u32>,
    @builtin(workgroup_id) wg_id: vec3<u32>,
) {
    let lid: u32 = local_id.x;
    let n: u32 = params.sampleCount;
    let d: u32 = params.featureCount;
    let paramIdx: u32 = wg_id.y;
    let totalThreads: u32 = params.rowBlocks * WORKGROUP_SIZE;

    var acc: f32 = 0.0;
    var i: u32 = wg_id.x * WORKGROUP_SIZE + lid;

    if (paramIdx == 0u) {
        loop {
            if (i >= n) {
                break;
            }
            acc = acc + residuals[i];
            i = i + totalThreads;
        }
    } else if (paramIdx <= d) {
        let colOffset: u32 = (paramIdx - 1u) * n;
        loop {
            if (i >= n) {
                break;
            }
            acc = fma(residuals[i], matrixX[colOffset + i], acc);
            i = i + totalThreads;
        }
    } else {
        loop {
            if (i >= n) {
                break;
            }
            let e: f32 = residuals[i];
            acc = fma(e, e, acc);
            i = i + totalThreads;
        }
    }

    sharedA[lid] = acc;
    workgroupBarrier();

    var stride: u32 = WORKGROUP_SIZE / 2u;
    loop {
        if (stride == 0u) {
            break;
        }
        if (lid < stride) {
            sharedA[lid] = sharedA[lid] + sharedA[lid + stride];
        }
        workgroupBarrier();
        stride = stride / 2u;
    }

    if (lid == 0u) {
        partialSums[paramIdx * params.rowBlocks + wg_id.x] = sharedA[0u];
    }
}

// ============================================================================
// PASE 3 (por época): Consolidación, actualización de pesos y registro de MSE
// ============================================================================
// Despacho: (D + 2, 1, 1)
@compute @workgroup_size(WORKGROUP_SIZE, 1, 1)
fn updateWeightsAndRecordLoss(
    @builtin(local_invocation_id) local_id: vec3<u32>,
    @builtin(workgroup_id) wg_id: vec3<u32>,
) {
    let lid: u32 = local_id.x;
    let paramIdx: u32 = wg_id.x;
    let rowBlocks: u32 = params.rowBlocks;
    let baseOffset: u32 = paramIdx * rowBlocks;

    var acc: f32 = 0.0;
    var idx: u32 = lid;
    loop {
        if (idx >= rowBlocks) {
            break;
        }
        acc = acc + partialSums[baseOffset + idx];
        idx = idx + WORKGROUP_SIZE;
    }

    sharedA[lid] = acc;
    workgroupBarrier();

    var stride: u32 = WORKGROUP_SIZE / 2u;
    loop {
        if (stride == 0u) {
            break;
        }
        if (lid < stride) {
            sharedA[lid] = sharedA[lid] + sharedA[lid + stride];
        }
        workgroupBarrier();
        stride = stride / 2u;
    }

    if (lid == 0u) {
        let nFloat: f32 = f32(params.sampleCount);
        let total: f32 = sharedA[0u];
        if (paramIdx <= params.featureCount) {
            let grad: f32 = (2.0 / nFloat) * total;
            weights[paramIdx] = weights[paramIdx] - params.learningRate * grad;
        } else {
            let mse: f32 = total / nFloat;
            let ep: u32 = metricsState.currentEpoch;
            if (ep < params.epochs) {
                lossHistory[ep] = mse;
            }
            metricsState.currentEpoch = ep + 1u;
        }
    }
}

// ============================================================================
// EVALUACIÓN FINAL (una sola vez tras completar las E épocas)
// ============================================================================
// Pase 4: Reducción paralela de Y para obtener ȳ (necesario para SST centrado).
// Despacho: (rowBlocks, 1, 1)
@compute @workgroup_size(WORKGROUP_SIZE, 1, 1)
fn evalReduceY(
    @builtin(local_invocation_id) local_id: vec3<u32>,
    @builtin(workgroup_id) wg_id: vec3<u32>,
) {
    let lid: u32 = local_id.x;
    let n: u32 = params.sampleCount;
    let totalThreads: u32 = params.rowBlocks * WORKGROUP_SIZE;

    var accY: f32 = 0.0;
    var i: u32 = wg_id.x * WORKGROUP_SIZE + lid;
    loop {
        if (i >= n) {
            break;
        }
        accY = accY + vectorY[i];
        i = i + totalThreads;
    }

    sharedA[lid] = accY;
    workgroupBarrier();

    var stride: u32 = WORKGROUP_SIZE / 2u;
    loop {
        if (stride == 0u) {
            break;
        }
        if (lid < stride) {
            sharedA[lid] = sharedA[lid] + sharedA[lid + stride];
        }
        workgroupBarrier();
        stride = stride / 2u;
    }

    if (lid == 0u) {
        partialSums[wg_id.x] = sharedA[0u];
    }
}

// Pase 5: Consolida Σ yᵢ y calcula ȳ.
// Despacho: (1, 1, 1)
@compute @workgroup_size(WORKGROUP_SIZE, 1, 1)
fn evalComputeMeanY(
    @builtin(local_invocation_id) local_id: vec3<u32>,
) {
    let lid: u32 = local_id.x;
    let rowBlocks: u32 = params.rowBlocks;

    var accY: f32 = 0.0;
    var idx: u32 = lid;
    loop {
        if (idx >= rowBlocks) {
            break;
        }
        accY = accY + partialSums[idx];
        idx = idx + WORKGROUP_SIZE;
    }

    sharedA[lid] = accY;
    workgroupBarrier();

    var stride: u32 = WORKGROUP_SIZE / 2u;
    loop {
        if (stride == 0u) {
            break;
        }
        if (lid < stride) {
            sharedA[lid] = sharedA[lid] + sharedA[lid + stride];
        }
        workgroupBarrier();
        stride = stride / 2u;
    }

    if (lid == 0u) {
        let totalY: f32 = sharedA[0u];
        metricsState.finalSumY = totalY;
        metricsState.finalMeanY = totalY / f32(params.sampleCount);
    }
}

// Pase 6: Reducción paralela de SSE = Σ eᵢ², Σ (yᵢ - ŷᵢ) y SST = Σ (yᵢ - ȳ)².
// Reutiliza los primeros 3 * rowBlocks elementos de partialSums (D >= 1 ⇒ D + 2 >= 3).
// Despacho: (rowBlocks, 1, 1)
@compute @workgroup_size(WORKGROUP_SIZE, 1, 1)
fn evalReduceFinalStats(
    @builtin(local_invocation_id) local_id: vec3<u32>,
    @builtin(workgroup_id) wg_id: vec3<u32>,
) {
    let lid: u32 = local_id.x;
    let n: u32 = params.sampleCount;
    let rowBlocks: u32 = params.rowBlocks;
    let totalThreads: u32 = rowBlocks * WORKGROUP_SIZE;
    let meanY: f32 = metricsState.finalMeanY;

    var accSse: f32 = 0.0;
    var accRes: f32 = 0.0;
    var accSst: f32 = 0.0;
    var i: u32 = wg_id.x * WORKGROUP_SIZE + lid;
    loop {
        if (i >= n) {
            break;
        }
        let e: f32 = residuals[i]; // e = ŷᵢ - yᵢ
        let dy: f32 = vectorY[i] - meanY;
        accSse = fma(e, e, accSse);
        accRes = accRes - e; // rᵢ = yᵢ - ŷᵢ = -e
        accSst = fma(dy, dy, accSst);
        i = i + totalThreads;
    }

    sharedA[lid] = accSse;
    sharedB[lid] = accRes;
    sharedC[lid] = accSst;
    workgroupBarrier();

    var stride: u32 = WORKGROUP_SIZE / 2u;
    loop {
        if (stride == 0u) {
            break;
        }
        if (lid < stride) {
            sharedA[lid] = sharedA[lid] + sharedA[lid + stride];
            sharedB[lid] = sharedB[lid] + sharedB[lid + stride];
            sharedC[lid] = sharedC[lid] + sharedC[lid + stride];
        }
        workgroupBarrier();
        stride = stride / 2u;
    }

    if (lid == 0u) {
        partialSums[wg_id.x] = sharedA[0u];
        partialSums[rowBlocks + wg_id.x] = sharedB[0u];
        partialSums[2u * rowBlocks + wg_id.x] = sharedC[0u];
    }
}

// Pase 7: Consolidación final de MSE, R² y media de residuales en GPU.
// Despacho: (1, 1, 1)
@compute @workgroup_size(WORKGROUP_SIZE, 1, 1)
fn evalFinalizeMetrics(
    @builtin(local_invocation_id) local_id: vec3<u32>,
) {
    let lid: u32 = local_id.x;
    let rowBlocks: u32 = params.rowBlocks;

    var accSse: f32 = 0.0;
    var accRes: f32 = 0.0;
    var accSst: f32 = 0.0;
    var idx: u32 = lid;
    loop {
        if (idx >= rowBlocks) {
            break;
        }
        accSse = accSse + partialSums[idx];
        accRes = accRes + partialSums[rowBlocks + idx];
        accSst = accSst + partialSums[2u * rowBlocks + idx];
        idx = idx + WORKGROUP_SIZE;
    }

    sharedA[lid] = accSse;
    sharedB[lid] = accRes;
    sharedC[lid] = accSst;
    workgroupBarrier();

    var stride: u32 = WORKGROUP_SIZE / 2u;
    loop {
        if (stride == 0u) {
            break;
        }
        if (lid < stride) {
            sharedA[lid] = sharedA[lid] + sharedA[lid + stride];
            sharedB[lid] = sharedB[lid] + sharedB[lid + stride];
            sharedC[lid] = sharedC[lid] + sharedC[lid + stride];
        }
        workgroupBarrier();
        stride = stride / 2u;
    }

    if (lid == 0u) {
        let nFloat: f32 = f32(params.sampleCount);
        let totalSse: f32 = sharedA[0u];
        let totalRes: f32 = sharedB[0u];
        let totalSst: f32 = sharedC[0u];

        metricsState.finalSse = totalSse;
        metricsState.finalSumRes = totalRes;
        metricsState.finalSst = totalSst;
        metricsState.finalMse = totalSse / nFloat;
        metricsState.finalMeanRes = totalRes / nFloat;
        if (totalSst > 0.0) {
            metricsState.finalR2 = 1.0 - (totalSse / totalSst);
        } else {
            metricsState.finalR2 = 0.0;
        }
    }
}
