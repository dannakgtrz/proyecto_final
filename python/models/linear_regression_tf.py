"""Implementación de Regresión Lineal Multivariable por Descenso de Gradiente por Lotes
en TensorFlow Python (tf.float32), sin Keras ni optimizadores adaptativos.

Equivalencia matemática con Etapas 5 (WebGPU WGSL) y 6 (TensorFlow.js):
  - Modelo: ŷ = X·β + β₀ = (X^T)^T·β + β₀
  - Inicialización: β₀ = 0, β₁..β_D = 0 en tf.float32
  - Por defecto `loss_mode="mse"` minimiza MSE = (1/N) Σ (ŷᵢ - yᵢ)² con gradiente (2/N) X^T (ŷ - y),
    manteniendo equivalencia 1:1 época a época con Etapas 5 y 6 (J = ½·MSE disponible vía `loss_mode="half_mse"`).
  - Separación explícita de tiempos con time.perf_counter(): inicialización/compilación de grafo,
    preparación de tensores, transferencia (cuando aplique a GPU), entrenamiento, recuperación y total.
"""

from __future__ import annotations

import gc
import os
import platform
import time
from dataclasses import dataclass
from typing import Literal, Optional

import numpy as np
import tensorflow as tf

from python.datasets.dataset_loader import SAMPLE_PREDICTIONS_READBACK, SyntheticDatasetPy

LossMode = Literal["mse", "half_mse"]


@dataclass
class TensorFlowDeviceReport:
    """Información real del entorno y dispositivos detectados por TensorFlow Python."""

    python_version: str
    tensorflow_version: str
    platform_info: str
    built_with_cuda: bool
    onednn_enabled: bool
    physical_cpus: list[str]
    physical_gpus: list[str]
    logical_devices: list[str]
    selected_device: str
    device_type: Literal["CPU", "GPU"]
    gpu_unavailable_reason: Optional[str]


@dataclass
class TfTimingBreakdown:
    """Desglose de fases de tiempo en milisegundos (time.perf_counter)."""

    init_time_ms: float
    graph_traced_cold: bool
    cold_graph_trace_ms: float
    data_prep_time_ms: float
    transfer_time_ms: Optional[float]
    training_time_ms: float
    readback_time_ms: float
    total_time_ms: float
    wall_clock_total_ms: float
    phase_separation_note: str


@dataclass
class TfTrainingRunResult:
    """Resultado completo de una ejecución individual en TensorFlow Python."""

    device_used: str
    device_type: Literal["CPU", "GPU"]
    loss_mode: LossMode
    estimated_coefficients: np.ndarray  # [β₀, β₁, ..., β_D] float32
    loss_history: np.ndarray  # (epochs,) float32
    final_sse: float
    final_sst: float
    final_mse: float
    final_r2: float
    final_mean_residual: float
    sample_err: np.ndarray  # (min(N, 32),) float32 donde e = ŷ - y
    timings: TfTimingBreakdown


def detect_tensorflow_devices() -> TensorFlowDeviceReport:
    """Inspecciona los dispositivos reales detectados por TensorFlow sin asumir CUDA/GPU."""
    physical_cpus = [d.name for d in tf.config.list_physical_devices("CPU")]
    physical_gpus = [d.name for d in tf.config.list_physical_devices("GPU")]
    logical = [f"{d.name} ({d.device_type})" for d in tf.config.list_logical_devices()]
    built_cuda = bool(tf.test.is_built_with_cuda())
    onednn_env = os.environ.get("TF_ENABLE_ONEDNN_OPTS", "1")
    onednn_enabled = onednn_env != "0"

    if physical_gpus:
        selected = "/GPU:0"
        dev_type: Literal["CPU", "GPU"] = "GPU"
        reason = None
    else:
        selected = "/CPU:0"
        dev_type = "CPU"
        if platform.system() == "Windows":
            reason = (
                "TensorFlow >= 2.11 no ofrece soporte nativo de GPU en Windows y la GPU del equipo "
                "es Intel Iris Xe (sin CUDA). Se ejecuta de forma estable y reproducible en CPU con oneDNN."
            )
        else:
            reason = "TensorFlow no detectó ninguna GPU compatible; ejecución configurada en CPU."

    return TensorFlowDeviceReport(
        python_version=platform.python_version(),
        tensorflow_version=tf.__version__,
        platform_info=platform.platform(),
        built_with_cuda=built_cuda,
        onednn_enabled=onednn_enabled,
        physical_cpus=physical_cpus,
        physical_gpus=physical_gpus,
        logical_devices=logical,
        selected_device=selected,
        device_type=dev_type,
        gpu_unavailable_reason=reason,
    )


def _build_gd_concrete_function(device_name: str):
    """Construye y devuelve una función @tf.function compilada para descenso de gradiente por lotes.

    Usa una firma dinámica [None, None] para trazar el grafo una sola vez y reutilizarlo
    a través de todas las repeticiones sin sobrecarga de bucle Python por época.
    """

    @tf.function(
        input_signature=[
            tf.TensorSpec(shape=[None, None], dtype=tf.float32),
            tf.TensorSpec(shape=[None, 1], dtype=tf.float32),
            tf.TensorSpec(shape=[], dtype=tf.int32),
            tf.TensorSpec(shape=[], dtype=tf.float32),
            tf.TensorSpec(shape=[], dtype=tf.float32),
            tf.TensorSpec(shape=[], dtype=tf.int32),
        ]
    )
    def _train_and_evaluate(
        x_t: tf.Tensor,
        y_col: tf.Tensor,
        epochs: tf.Tensor,
        learning_rate: tf.Tensor,
        grad_scale: tf.Tensor,
        sample_count_read: tf.Tensor,
    ):
        with tf.device(device_name):
            d = tf.shape(x_t)[0]
            n_int = tf.shape(x_t)[1]
            n_float = tf.cast(n_int, tf.float32)
            scale_over_n = grad_scale / n_float

            w = tf.zeros([d, 1], dtype=tf.float32)
            b = tf.constant(0.0, dtype=tf.float32)
            loss_ta = tf.TensorArray(dtype=tf.float32, size=epochs, dynamic_size=False)

            for ep in tf.range(epochs):
                # ŷ = (X^T)^T · w + b = X · w + b  → forma [N, 1]
                pred = tf.linalg.matmul(x_t, w, transpose_a=True) + b
                err = pred - y_col  # e = ŷ - y
                mse_ep = tf.reduce_mean(tf.square(err))
                loss_ta = loss_ta.write(ep, mse_ep)

                # Gradientes exactos de MSE (grad_scale=2.0) o J=½MSE (grad_scale=1.0)
                grad_w = tf.linalg.matmul(x_t, err) * scale_over_n
                grad_b = tf.reduce_mean(err) * grad_scale

                w = w - learning_rate * grad_w
                b = b - learning_rate * grad_b

            loss_history = loss_ta.stack()

            # Evaluación final centrada (evita cancelación catastrófica en float32)
            final_pred = tf.linalg.matmul(x_t, w, transpose_a=True) + b
            final_err = final_pred - y_col
            final_sse = tf.reduce_sum(tf.square(final_err))
            final_mse = final_sse / n_float
            mean_y = tf.reduce_mean(y_col)
            final_sst = tf.reduce_sum(tf.square(y_col - mean_y))
            final_r2 = tf.where(final_sst > 0.0, 1.0 - (final_sse / final_sst), 0.0)
            final_mean_res = tf.reduce_mean(-final_err)
            sample_err = tf.reshape(final_err[:sample_count_read, 0], [-1])

            return (
                w,
                b,
                loss_history,
                final_sse,
                final_sst,
                final_mse,
                final_r2,
                final_mean_res,
                sample_err,
            )

    return _train_and_evaluate


# Caché de grafos compilados por dispositivo para separar el trazado inicial (warm-up)
# de las repeticiones medidas.
_GRAPH_CACHE: dict[str, object] = {}


def clear_tf_graph_cache() -> None:
    """Limpia la caché de grafos compilados (útil para forzar medición en frío)."""
    _GRAPH_CACHE.clear()


def _sync_device(device_type: Literal["CPU", "GPU"]) -> None:
    """Sincroniza el ejecutor de TensorFlow cuando se utiliza GPU asíncrona."""
    if device_type == "GPU":
        tf.context.async_wait()


def run_tf_linear_regression(
    dataset: SyntheticDatasetPy,
    epochs: int,
    learning_rate: float,
    device_report: Optional[TensorFlowDeviceReport] = None,
    loss_mode: LossMode = "mse",
    force_retrace: bool = False,
) -> TfTrainingRunResult:
    """Ejecuta una corrida completa e instrumentada en TensorFlow Python (tf.float32)."""
    if epochs < 1:
        raise ValueError("epochs debe ser >= 1.")
    if learning_rate <= 0:
        raise ValueError("learning_rate debe ser > 0.")

    report = device_report or detect_tensorflow_devices()
    device_name = report.selected_device
    device_type = report.device_type
    grad_scale_val = 2.0 if loss_mode == "mse" else 1.0
    sample_read = min(dataset.sample_count, SAMPLE_PREDICTIONS_READBACK)

    # Asegura que no exista trabajo pendiente previo antes de iniciar los cronómetros.
    _sync_device(device_type)

    wall_start = time.perf_counter()

    # =========================================================================
    # FASE 1: INICIALIZACIÓN Y TRAZADO DE GRAFO (@tf.function)
    # =========================================================================
    init_start = time.perf_counter()
    graph_traced_cold = False
    cold_trace_ms = 0.0

    if force_retrace or device_name not in _GRAPH_CACHE:
        trace_start = time.perf_counter()
        fn = _build_gd_concrete_function(device_name)
        # Se fuerza el trazado concreto con la firma fija para aislarlo en la Fase 1
        concrete_fn = fn.get_concrete_function()
        _GRAPH_CACHE[device_name] = concrete_fn
        cold_trace_ms = (time.perf_counter() - trace_start) * 1000.0
        graph_traced_cold = True
    else:
        concrete_fn = _GRAPH_CACHE[device_name]

    init_time_ms = (time.perf_counter() - init_start) * 1000.0

    # =========================================================================
    # FASE 2: PREPARACIÓN DE TENSORES (y transferencia si GPU física)
    # =========================================================================
    prep_start = time.perf_counter()
    with tf.device("/CPU:0"):
        x_cpu = tf.convert_to_tensor(dataset.x_t, dtype=tf.float32)
        y_cpu = tf.convert_to_tensor(dataset.y.reshape(-1, 1), dtype=tf.float32)
        ep_t = tf.constant(epochs, dtype=tf.int32)
        lr_t = tf.constant(learning_rate, dtype=tf.float32)
        scale_t = tf.constant(grad_scale_val, dtype=tf.float32)
        sample_t = tf.constant(sample_read, dtype=tf.int32)
    data_prep_time_ms = (time.perf_counter() - prep_start) * 1000.0

    transfer_time_ms: Optional[float] = None
    if device_type == "GPU":
        t_start = time.perf_counter()
        with tf.device(device_name):
            x_dev = tf.identity(x_cpu)
            y_dev = tf.identity(y_cpu)
        _sync_device(device_type)
        transfer_time_ms = (time.perf_counter() - t_start) * 1000.0
        phase_note = (
            "Ejecución en GPU TensorFlow Python: transferencia CPU→GPU medida con tf.identity + "
            "async_wait(); entrenamiento sincronizado con async_wait()."
        )
    else:
        x_dev = x_cpu
        y_dev = y_cpu
        phase_note = (
            "Ejecución en CPU TensorFlow Python (oneDNN): los tensores residen en RAM principal "
            "(sin transferencia CPU→GPU); trazado de grafo aislado en Fase 1 (warm-up)."
        )

    # =========================================================================
    # FASE 3: ENTRENAMIENTO (E épocas + evaluación final en grafo compilado)
    # =========================================================================
    train_start = time.perf_counter()
    (
        w_t,
        b_t,
        loss_hist_t,
        sse_t,
        sst_t,
        mse_t,
        r2_t,
        mean_res_t,
        sample_err_t,
    ) = concrete_fn(x_dev, y_dev, ep_t, lr_t, scale_t, sample_t)
    _sync_device(device_type)
    training_time_ms = (time.perf_counter() - train_start) * 1000.0

    # =========================================================================
    # FASE 4: RECUPERACIÓN DE RESULTADOS HACIA NUMPY / PYTHON
    # =========================================================================
    read_start = time.perf_counter()
    w_np = w_t.numpy().reshape(-1).astype(np.float32, copy=True)
    b_val = np.float32(b_t.numpy())
    loss_hist_np = loss_hist_t.numpy().astype(np.float32, copy=True)
    final_sse = float(sse_t.numpy())
    final_sst = float(sst_t.numpy())
    final_mse = float(mse_t.numpy())
    final_r2 = float(r2_t.numpy())
    final_mean_res = float(mean_res_t.numpy())
    sample_err_np = sample_err_t.numpy().astype(np.float32, copy=True)
    readback_time_ms = (time.perf_counter() - read_start) * 1000.0

    wall_clock_total_ms = (time.perf_counter() - wall_start) * 1000.0
    total_time_ms = (
        init_time_ms
        + data_prep_time_ms
        + (transfer_time_ms or 0.0)
        + training_time_ms
        + readback_time_ms
    )

    estimated_coefficients = np.concatenate(([b_val], w_np)).astype(np.float32)

    # Liberación explícita de tensores fuera de los cronómetros
    del (
        x_cpu,
        y_cpu,
        x_dev,
        y_dev,
        ep_t,
        lr_t,
        scale_t,
        sample_t,
        w_t,
        b_t,
        loss_hist_t,
        sse_t,
        sst_t,
        mse_t,
        r2_t,
        mean_res_t,
        sample_err_t,
    )
    gc.collect()

    return TfTrainingRunResult(
        device_used=device_name,
        device_type=device_type,
        loss_mode=loss_mode,
        estimated_coefficients=estimated_coefficients,
        loss_history=loss_hist_np,
        final_sse=final_sse,
        final_sst=final_sst,
        final_mse=final_mse,
        final_r2=final_r2,
        final_mean_residual=final_mean_res,
        sample_err=sample_err_np,
        timings=TfTimingBreakdown(
            init_time_ms=init_time_ms,
            graph_traced_cold=graph_traced_cold,
            cold_graph_trace_ms=cold_trace_ms,
            data_prep_time_ms=data_prep_time_ms,
            transfer_time_ms=transfer_time_ms,
            training_time_ms=training_time_ms,
            readback_time_ms=readback_time_ms,
            total_time_ms=total_time_ms,
            wall_clock_total_ms=wall_clock_total_ms,
            phase_separation_note=phase_note,
        ),
    )
