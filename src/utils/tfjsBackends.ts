// Integración y gestión oficial de backends de TensorFlow.js (CPU, WebGL, WebGPU).
// Registra los paquetes oficiales de TensorFlow.js 4.22.0, verifica la disponibilidad
// real de cada backend sin asumir soporte ni confundir respaldos automáticos,
// y provee sincronización y lectura de memoria de tensores.

import * as tf from "@tensorflow/tfjs-core";
import "@tensorflow/tfjs-backend-cpu";
import "@tensorflow/tfjs-backend-webgl";
import "@tensorflow/tfjs-backend-webgpu";

import type {
  TfjsBackendName,
  TfjsBackendProbeReport,
  TfjsBackendStatus,
  TfjsMemorySnapshot,
} from "../types/comparison";
import { describeError } from "./text";

export const TFJS_BACKENDS: readonly TfjsBackendName[] = ["cpu", "webgl", "webgpu"] as const;

interface InternalWebGPUBackendLike {
  device?: GPUDevice;
}

interface InternalWebGLBackendLike {
  gpgpu?: {
    gl?: WebGLRenderingContext | WebGL2RenderingContext;
  };
}

/**
 * Devuelve la versión real instalada de @tensorflow/tfjs-core.
 */
export function getTfjsVersion(): string {
  return tf.version_core;
}

/**
 * Devuelve el nombre del backend realmente activo en TensorFlow.js en este momento.
 */
export function getActiveTfjsBackend(): string | null {
  const active = tf.getBackend();
  return active ? active : null;
}

/**
 * Captura el estado actual de memoria de tensores de TensorFlow.js
 * para verificar que no existan fugas tras cada experimento.
 */
export function readTfjsMemorySnapshot(): TfjsMemorySnapshot {
  if (!tf.getBackend()) {
    return { numTensors: 0, numBytes: 0, numDataBuffers: 0 };
  }
  const mem = tf.memory();
  return {
    numTensors: mem.numTensors,
    numBytes: mem.numBytes,
    numDataBuffers: mem.numDataBuffers,
  };
}

/**
 * Inspecciona metadatos y límites técnicos del backend actualmente activo
 * (sin inventar datos si no están expuestos).
 */
function inspectActiveBackendDetails(backendName: TfjsBackendName): {
  details: string;
  limits: TfjsBackendStatus["limits"];
} {
  if (backendName === "cpu") {
    return {
      details: "Ejecución secuencial en hilo principal JavaScript (Float32).",
      limits: {},
    };
  }

  if (backendName === "webgl") {
    const raw = tf.backend() as unknown as InternalWebGLBackendLike | undefined;
    const gl = raw?.gpgpu?.gl;
    if (gl) {
      const maxTex = gl.getParameter(gl.MAX_TEXTURE_SIZE) as number | null;
      const version = gl.getParameter(gl.VERSION) as string | null;
      const isWebGL2 =
        typeof WebGL2RenderingContext !== "undefined" && gl instanceof WebGL2RenderingContext;
      const floatColorBuf = isWebGL2
        ? Boolean(gl.getExtension("EXT_color_buffer_float"))
        : Boolean(gl.getExtension("OES_texture_float"));
      return {
        details: `${version ?? "WebGL"} · MAX_TEXTURE_SIZE=${maxTex ?? "?"} · Float32 render=${floatColorBuf ? "Sí" : "Limitado"}`,
        limits: { maxTextureSize: typeof maxTex === "number" ? maxTex : null },
      };
    }
    return {
      details: "Backend WebGL activo (sin detalles de contexto expuestos).",
      limits: {},
    };
  }

  // backendName === "webgpu"
  const raw = tf.backend() as unknown as InternalWebGPUBackendLike | undefined;
  const device = raw?.device;
  if (device) {
    const maxBuf = device.limits.maxBufferSize;
    const maxStorage = device.limits.maxStorageBufferBindingSize;
    const hasTs = device.features.has("timestamp-query");
    return {
      details: `GPUDevice TF.js activo · maxBuffer=${(maxBuf / (1024 * 1024)).toFixed(0)} MiB · maxStorage=${(maxStorage / (1024 * 1024)).toFixed(0)} MiB · timestamp-query=${hasTs ? "Sí" : "No"}`,
      limits: {
        maxBufferSize: maxBuf,
        maxStorageBufferBindingSize: maxStorage,
      },
    };
  }

  return {
    details: "Backend WebGPU de TensorFlow.js activo.",
    limits: {},
  };
}

/**
 * Inicializa y activa explícitamente un backend de TensorFlow.js, comprobando
 * que el backend realmente activo coincida con el solicitado (sin silenciosos fallbacks).
 */
export async function activateTfjsBackend(
  backend: TfjsBackendName,
): Promise<{
  ok: boolean;
  activeBackend: string | null;
  initTimeMs: number;
  details: string;
  limits: TfjsBackendStatus["limits"];
  error: string | null;
}> {
  const registered = Boolean(tf.findBackendFactory(backend));
  if (!registered) {
    return {
      ok: false,
      activeBackend: getActiveTfjsBackend(),
      initTimeMs: 0,
      details: "",
      limits: {},
      error: `El backend "${backend}" no está registrado en TensorFlow.js.`,
    };
  }

  const start = performance.now();
  try {
    const switched = await tf.setBackend(backend);
    await tf.ready();
    const initTimeMs = performance.now() - start;
    const active = getActiveTfjsBackend();

    if (!switched || active !== backend) {
      return {
        ok: false,
        activeBackend: active,
        initTimeMs,
        details: "",
        limits: {},
        error: `TensorFlow.js no pudo activar "${backend}" (backend realmente activo: "${active ?? "ninguno"}").`,
      };
    }

    const { details, limits } = inspectActiveBackendDetails(backend);
    return {
      ok: true,
      activeBackend: active,
      initTimeMs,
      details,
      limits,
      error: null,
    };
  } catch (error) {
    const initTimeMs = performance.now() - start;
    return {
      ok: false,
      activeBackend: getActiveTfjsBackend(),
      initTimeMs,
      details: "",
      limits: {},
      error: `Error inicializando backend "${backend}": ${describeError(error)}`,
    };
  }
}

/**
 * Envía los comandos WebGL acumulados al controlador sin bloquear la CPU,
 * evitando lotes excesivos que puedan disparar TDR de Windows en datasets grandes.
 */
export function flushWebGLQueueIfActive(): void {
  if (tf.getBackend() !== "webgl") return;
  const raw = tf.backend() as unknown as InternalWebGLBackendLike | undefined;
  raw?.gpgpu?.gl?.flush();
}

/**
 * Espera a que la cola de ejecución del backend activo de TensorFlow.js haya
 * completado cualquier operación pendiente antes o después de una medición.
 */
export async function drainTfjsBackend(backend: TfjsBackendName): Promise<void> {
  if (tf.getBackend() !== backend) return;

  if (backend === "webgpu") {
    const raw = tf.backend() as unknown as InternalWebGPUBackendLike | undefined;
    if (raw?.device?.queue?.onSubmittedWorkDone) {
      await raw.device.queue.onSubmittedWorkDone();
      return;
    }
  }

  if (backend === "webgl") {
    const raw = tf.backend() as unknown as InternalWebGLBackendLike | undefined;
    raw?.gpgpu?.gl?.finish();
    // Lectura mínima de 1 escalar (4 bytes) como barrera explícita de sincronización WebGL.
    const barrier = tf.scalar(0);
    try {
      await barrier.data();
    } finally {
      barrier.dispose();
    }
  }
}

/**
 * Prueba secuencialmente la disponibilidad real de los backends cpu, webgl y webgpu
 * en el navegador actual, verificando con una operación real mínima (1+1=2) que cada
 * backend no solo inicializa sino que ejecuta cómputo sin error.
 */
export async function detectTfjsBackends(): Promise<TfjsBackendProbeReport> {
  const checkedAtIso = new Date().toISOString();
  const statuses = {} as Record<TfjsBackendName, TfjsBackendStatus>;

  for (const backend of TFJS_BACKENDS) {
    const registered = Boolean(tf.findBackendFactory(backend));
    const activation = await activateTfjsBackend(backend);

    if (!activation.ok) {
      statuses[backend] = {
        backend,
        available: false,
        registered,
        verifiedActiveBackend: activation.activeBackend,
        initTimeMs: activation.initTimeMs,
        details: "",
        error: activation.error,
        limits: {},
      };
      continue;
    }

    // Prueba funcional mínima de cómputo (1 + 1 = 2) asegurando 0 fugas de tensores.
    const beforeTensors = tf.memory().numTensors;
    try {
      const sumTensor = tf.tidy(() => tf.add(tf.scalar(1), tf.scalar(1)));
      const data = await sumTensor.data();
      sumTensor.dispose();

      if (Math.abs(data[0] - 2) > 1e-5) {
        throw new Error(`Prueba de cómputo devolvió ${data[0]} en lugar de 2.`);
      }
      if (tf.memory().numTensors !== beforeTensors) {
        throw new Error("Se detectó fuga de tensores en la prueba de verificación.");
      }

      statuses[backend] = {
        backend,
        available: true,
        registered,
        verifiedActiveBackend: getActiveTfjsBackend(),
        initTimeMs: activation.initTimeMs,
        details: activation.details,
        error: null,
        limits: activation.limits,
      };
    } catch (error) {
      statuses[backend] = {
        backend,
        available: false,
        registered,
        verifiedActiveBackend: getActiveTfjsBackend(),
        initTimeMs: activation.initTimeMs,
        details: activation.details,
        error: `Falló la prueba funcional en "${backend}": ${describeError(error)}`,
        limits: activation.limits,
      };
    }
  }

  return {
    tfjsVersion: getTfjsVersion(),
    checkedAtIso,
    activeBackendAfterProbe: getActiveTfjsBackend(),
    backends: statuses,
  };
}
