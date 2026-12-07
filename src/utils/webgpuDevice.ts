// Paso B: obtener el adaptador y el dispositivo GPU.
//
//   navigator.gpu ──requestAdapter()──▶ GPUAdapter ──requestDevice()──▶ GPUDevice
//
// - El adaptador representa la GPU física (o una implementación por software).
// - El dispositivo es la conexión lógica que usaremos para trabajar con la GPU.

import type { FailureStage, InitResult, WebGPUContext } from "../types/webgpu";
import { describeError } from "./text";
import { checkWebGPUSupport } from "./webgpuSupport";

// Guardamos el contexto en una variable del módulo para no inicializar
// WebGPU más de una vez. Solo se guardan inicializaciones exitosas.
let cachedContext: WebGPUContext | null = null;

function fail(
  stage: FailureStage,
  message: string,
  adapter: GPUAdapter | null = null,
): InitResult {
  return { ok: false, stage, message, adapter };
}

// Límites mínimos por defecto de la especificación WebGPU y techo objetivo
// para soportar datasets grandes (p. ej. N=1,000,000 y D=100 en f32 ≈ 381.5 MiB).
const DEFAULT_MAX_BUFFER_SIZE = 268_435_456; // 256 MiB
const DEFAULT_MAX_STORAGE_BINDING_SIZE = 134_217_728; // 128 MiB
const TARGET_BUFFER_CEILING_BYTES = 536_870_912; // 512 MiB

function buildRequestedLimits(adapter: GPUAdapter): Record<string, number> {
  const limits: Record<string, number> = {};

  const targetBufferSize = Math.min(adapter.limits.maxBufferSize, TARGET_BUFFER_CEILING_BYTES);
  if (targetBufferSize > DEFAULT_MAX_BUFFER_SIZE) {
    limits.maxBufferSize = targetBufferSize;
  }

  const effectiveMaxBuffer = limits.maxBufferSize ?? adapter.limits.maxBufferSize;
  const targetStorageBinding = Math.min(
    adapter.limits.maxStorageBufferBindingSize,
    TARGET_BUFFER_CEILING_BYTES,
    effectiveMaxBuffer,
  );
  if (targetStorageBinding > DEFAULT_MAX_STORAGE_BINDING_SIZE) {
    limits.maxStorageBufferBindingSize = targetStorageBinding;
  }

  return limits;
}

async function requestDeviceWithFallback(adapter: GPUAdapter): Promise<GPUDevice> {
  const requiredFeatures: GPUFeatureName[] = adapter.features.has("timestamp-query")
    ? ["timestamp-query"]
    : [];
  const requiredLimits = buildRequestedLimits(adapter);
  const hasCustomLimits = Object.keys(requiredLimits).length > 0;

  // Intento 1: solicitar timestamp-query (si el adaptador la soporta) y límites ampliados.
  if (requiredFeatures.length > 0 || hasCustomLimits) {
    try {
      return await adapter.requestDevice({
        requiredFeatures,
        requiredLimits: hasCustomLimits ? requiredLimits : undefined,
      });
    } catch {
      // Fallback si el navegador o controlador rechaza timestamp-query o los límites ampliados.
    }
  }

  // Intento 2: solo límites ampliados sin timestamp-query.
  if (hasCustomLimits) {
    try {
      return await adapter.requestDevice({ requiredLimits });
    } catch {
      // Fallback final a los valores por defecto de WebGPU.
    }
  }

  // Intento 3: configuración por defecto de la especificación.
  return await adapter.requestDevice();
}

export async function initializeWebGPU(): Promise<InitResult> {
  // 0. Si ya hay un dispositivo válido, lo reutilizamos.
  if (cachedContext) {
    return { ok: true, context: cachedContext, reused: true };
  }

  // 1. ¿Existe navigator.gpu?
  const support = checkWebGPUSupport();
  if (!support.supported) {
    return fail("support", support.message);
  }
  const gpu = navigator.gpu;

  // 2. Solicitar el adaptador. Devuelve null si no hay una GPU utilizable.
  let adapter: GPUAdapter | null;
  try {
    adapter = await gpu.requestAdapter();
  } catch (error) {
    return fail("adapter", `requestAdapter() lanzó un error. ${describeError(error)}`);
  }
  if (adapter === null) {
    return fail(
      "adapter",
      "requestAdapter() devolvió null: el navegador no encontró un adaptador gráfico compatible (controlador no compatible, GPU deshabilitada o lista de bloqueo del navegador).",
    );
  }

  // 3. Solicitar el dispositivo activando timestamp-query (si existe) y mayores
  //    límites de buffer soportados por el adaptador, con respaldo seguro.
  const adapterSupportsTimestampQuery = adapter.features.has("timestamp-query");
  let device: GPUDevice;
  try {
    device = await requestDeviceWithFallback(adapter);
  } catch (error) {
    return fail("device", `requestDevice() lanzó un error. ${describeError(error)}`, adapter);
  }

  // 4. Si el dispositivo se pierde (por ejemplo, se reinicia el controlador),
  //    se borra la caché para que el siguiente diagnóstico lo cree de nuevo.
  void device.lost.then((info) => {
    console.warn(`Dispositivo WebGPU perdido (${info.reason}): ${info.message}`);
    if (cachedContext?.device === device) {
      cachedContext = null;
    }
  });

  const timestampQueryEnabled = device.features.has("timestamp-query");
  cachedContext = {
    gpu,
    adapter,
    device,
    timestampQueryEnabled,
    adapterSupportsTimestampQuery,
  };
  return { ok: true, context: cachedContext, reused: false };
}

