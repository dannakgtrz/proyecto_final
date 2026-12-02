// ============================================================================
// Shader de Cómputo WGSL: Regresión Lineal Simple por Mínimos Cuadrados (OLS)
// ============================================================================
// Modelo matemático:  y = m * x + b
//
// Fórmulas ejecutadas íntegramente en la GPU en 4 pasos secuenciales:
//   1. reduceXY                    : Sumas parciales de X e Y por workgroup.
//   2. computeMeans                : Media de X (x̄) y media de Y (ȳ).
//   3. reduceCovarianceAndVariance : Sumas parciales de (xᵢ - x̄)(yᵢ - ȳ) y (xᵢ - x̄)².
//   4. computeSlopeAndIntercept    : Sxy, Sxx, pendiente m = Sxy / Sxx e intersección b = ȳ - m·x̄.
//
// Se emplea la forma centrada (xᵢ - x̄) en lugar de Σxᵢyᵢ - n·x̄·ȳ para evitar
// pérdida de precisión (cancelación catastrófica) en aritmética de punto flotante f32.

// Parámetros de despacho pasados desde la CPU mediante un Uniform Buffer.
// Se rellena a 16 bytes para cumplir con la alineación estándar de buffers uniformes.
struct Params {
    count: u32,          // Número total de observaciones (n)
    numWorkgroups: u32,  // Cantidad de workgroups despachados en los pasos de reducción
    _pad0: u32,
    _pad1: u32,
};

// Resultados calculados por la GPU (6 valores f32 = 24 bytes contiguos).
struct RegressionStats {
    meanX: f32,      // Media de X (x̄)
    meanY: f32,      // Media de Y (ȳ)
    sumSxy: f32,     // Numerador de la pendiente: Σ (xᵢ - x̄)(yᵢ - ȳ)
    sumSxx: f32,     // Denominador de la pendiente: Σ (xᵢ - x̄)²
    slope: f32,      // Pendiente calculada (m)
    intercept: f32,  // Intersección con el eje Y (b)
};

// ----------------------------------------------------------------------------
// Recursos compartidos en el Bind Group 0:
// Todos los puntos de entrada comparten el mismo layout sin solapamiento.
// ----------------------------------------------------------------------------
@group(0) @binding(0) var<uniform> params: Params;
@group(0) @binding(1) var<storage, read> vectorX: array<f32>;
@group(0) @binding(2) var<storage, read> vectorY: array<f32>;
@group(0) @binding(3) var<storage, read_write> partialA: array<f32>;
@group(0) @binding(4) var<storage, read_write> partialB: array<f32>;
@group(0) @binding(5) var<storage, read_write> stats: RegressionStats;

// Memoria compartida rápida dentro de cada grupo de trabajo (64 hilos por workgroup).
// Se utiliza para realizar reducciones paralelas en árbol O(log₂ 64) = 6 pasos.
const WORKGROUP_SIZE: u32 = 64u;
var<workgroup> sharedA: array<f32, 64>;
var<workgroup> sharedB: array<f32, 64>;

// ============================================================================
// PASO 1: Reducción paralela por workgroup de X e Y
// ============================================================================
@compute @workgroup_size(64, 1, 1)
fn reduceXY(
    @builtin(global_invocation_id) global_id: vec3<u32>,
    @builtin(local_invocation_id) local_id: vec3<u32>,
    @builtin(workgroup_id) wg_id: vec3<u32>,
) {
    let gid: u32 = global_id.x;
    let lid: u32 = local_id.x;

    // Cada hilo carga un par (xᵢ, yᵢ). Los hilos fuera del tamaño n cargan 0.0
    // para que no alteren la suma y todos los hilos lleguen a workgroupBarrier().
    if (gid < params.count) {
        sharedA[lid] = vectorX[gid];
        sharedB[lid] = vectorY[gid];
    } else {
        sharedA[lid] = 0.0;
        sharedB[lid] = 0.0;
    }
    workgroupBarrier();

    // Reducción paralela en árbol en memoria compartida (32 -> 16 -> 8 -> 4 -> 2 -> 1).
    var stride: u32 = WORKGROUP_SIZE / 2u;
    loop {
        if (stride == 0u) {
            break;
        }
        if (lid < stride) {
            sharedA[lid] = sharedA[lid] + sharedA[lid + stride];
            sharedB[lid] = sharedB[lid] + sharedB[lid + stride];
        }
        workgroupBarrier();
        stride = stride / 2u;
    }

    // El hilo 0 de cada workgroup guarda la suma parcial de su bloque.
    if (lid == 0u) {
        partialA[wg_id.x] = sharedA[0u];
        partialB[wg_id.x] = sharedB[0u];
    }
}

// ============================================================================
// PASO 2: Consolidación de sumas parciales y cálculo de las medias (x̄, ȳ)
// ============================================================================
// Se despacha con 1 solo workgroup de 64 hilos. Mediante un bucle con salto
// (grid-stride loop), soporta cualquier cantidad de sumas parciales.
@compute @workgroup_size(64, 1, 1)
fn computeMeans(@builtin(local_invocation_id) local_id: vec3<u32>) {
    let lid: u32 = local_id.x;

    var accX: f32 = 0.0;
    var accY: f32 = 0.0;
    var idx: u32 = lid;
    loop {
        if (idx >= params.numWorkgroups) {
            break;
        }
        accX = accX + partialA[idx];
        accY = accY + partialB[idx];
        idx = idx + WORKGROUP_SIZE;
    }

    sharedA[lid] = accX;
    sharedB[lid] = accY;
    workgroupBarrier();

    var stride: u32 = WORKGROUP_SIZE / 2u;
    loop {
        if (stride == 0u) {
            break;
        }
        if (lid < stride) {
            sharedA[lid] = sharedA[lid] + sharedA[lid + stride];
            sharedB[lid] = sharedB[lid] + sharedB[lid + stride];
        }
        workgroupBarrier();
        stride = stride / 2u;
    }

    if (lid == 0u) {
        let n: f32 = f32(params.count);
        stats.meanX = sharedA[0u] / n;
        stats.meanY = sharedB[0u] / n;
    }
}

// ============================================================================
// PASO 3: Cálculo paralelo y reducción de (xᵢ - x̄)(yᵢ - ȳ) y (xᵢ - x̄)²
// ============================================================================
// Lee stats.meanX y stats.meanY calculados en el Paso 2.
@compute @workgroup_size(64, 1, 1)
fn reduceCovarianceAndVariance(
    @builtin(global_invocation_id) global_id: vec3<u32>,
    @builtin(local_invocation_id) local_id: vec3<u32>,
    @builtin(workgroup_id) wg_id: vec3<u32>,
) {
    let gid: u32 = global_id.x;
    let lid: u32 = local_id.x;

    if (gid < params.count) {
        let dx: f32 = vectorX[gid] - stats.meanX;
        let dy: f32 = vectorY[gid] - stats.meanY;
        sharedA[lid] = dx * dy;  // Contribución a Sxy
        sharedB[lid] = dx * dx;  // Contribución a Sxx
    } else {
        sharedA[lid] = 0.0;
        sharedB[lid] = 0.0;
    }
    workgroupBarrier();

    var stride: u32 = WORKGROUP_SIZE / 2u;
    loop {
        if (stride == 0u) {
            break;
        }
        if (lid < stride) {
            sharedA[lid] = sharedA[lid] + sharedA[lid + stride];
            sharedB[lid] = sharedB[lid] + sharedB[lid + stride];
        }
        workgroupBarrier();
        stride = stride / 2u;
    }

    if (lid == 0u) {
        partialA[wg_id.x] = sharedA[0u];
        partialB[wg_id.x] = sharedB[0u];
    }
}

// ============================================================================
// PASO 4: Cálculo final en GPU de la pendiente (m) y la intersección (b)
// ============================================================================
@compute @workgroup_size(64, 1, 1)
fn computeSlopeAndIntercept(@builtin(local_invocation_id) local_id: vec3<u32>) {
    let lid: u32 = local_id.x;

    var accSxy: f32 = 0.0;
    var accSxx: f32 = 0.0;
    var idx: u32 = lid;
    loop {
        if (idx >= params.numWorkgroups) {
            break;
        }
        accSxy = accSxy + partialA[idx];
        accSxx = accSxx + partialB[idx];
        idx = idx + WORKGROUP_SIZE;
    }

    sharedA[lid] = accSxy;
    sharedB[lid] = accSxx;
    workgroupBarrier();

    var stride: u32 = WORKGROUP_SIZE / 2u;
    loop {
        if (stride == 0u) {
            break;
        }
        if (lid < stride) {
            sharedA[lid] = sharedA[lid] + sharedA[lid + stride];
            sharedB[lid] = sharedB[lid] + sharedB[lid + stride];
        }
        workgroupBarrier();
        stride = stride / 2u;
    }

    if (lid == 0u) {
        let totalSxy: f32 = sharedA[0u];
        let totalSxx: f32 = sharedB[0u];

        var m: f32 = 0.0;
        if (totalSxx != 0.0) {
            m = totalSxy / totalSxx;
        }
        let b: f32 = stats.meanY - m * stats.meanX;

        stats.sumSxy = totalSxy;
        stats.sumSxx = totalSxx;
        stats.slope = m;
        stats.intercept = b;
    }
}
