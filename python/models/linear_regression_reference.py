"""Implementación de referencia independiente en NumPy (float64) para validación matemática.

Permite contrastar la implementación de TensorFlow (float32), WebGPU nativo (float32)
y TensorFlow.js (float32) frente a:
  1. Descenso de gradiente por lotes en doble precisión (float64).
  2. Solución analítica de mínimos cuadrados ordinarios (OLS vía np.linalg.lstsq).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np

from python.datasets.dataset_loader import SAMPLE_PREDICTIONS_READBACK, SyntheticDatasetPy

LossMode = Literal["mse", "half_mse"]


@dataclass
class ReferenceRegressionResult:
    """Resultado numérico de referencia en precisión float64."""

    coefficients: np.ndarray  # [β₀, β₁, ..., β_D] float64
    mse: float
    r2: float
    mean_residual: float
    loss_history: np.ndarray
    sample_predictions: np.ndarray
    sample_residuals: np.ndarray


def numpy_gradient_descent_reference(
    dataset: SyntheticDatasetPy,
    epochs: int,
    learning_rate: float,
    loss_mode: LossMode = "mse",
) -> ReferenceRegressionResult:
    """Descenso de gradiente por lotes exacto en float64 para validación numérica."""
    n = dataset.sample_count
    d = dataset.feature_count
    x_t = dataset.x_t.astype(np.float64)  # (D, N)
    y = dataset.y.astype(np.float64)  # (N,)

    w = np.zeros(d, dtype=np.float64)
    b = 0.0
    grad_scale = 2.0 if loss_mode == "mse" else 1.0
    loss_history = np.empty(epochs, dtype=np.float64)

    for ep in range(epochs):
        pred = x_t.T @ w + b
        err = pred - y
        loss_history[ep] = float(np.mean(err * err))
        grad_w = (grad_scale / n) * (x_t @ err)
        grad_b = grad_scale * float(np.mean(err))
        w = w - learning_rate * grad_w
        b = b - learning_rate * grad_b

    final_pred = x_t.T @ w + b
    final_err = final_pred - y
    final_sse = float(np.sum(final_err * final_err))
    final_mse = final_sse / n
    y_mean = float(np.mean(y))
    final_sst = float(np.sum((y - y_mean) ** 2))
    final_r2 = 1.0 - (final_sse / final_sst) if final_sst > 0.0 else 0.0
    mean_res = float(np.mean(-final_err))

    sample_n = min(n, SAMPLE_PREDICTIONS_READBACK)
    coeffs = np.concatenate(([b], w))
    return ReferenceRegressionResult(
        coefficients=coeffs,
        mse=final_mse,
        r2=final_r2,
        mean_residual=mean_res,
        loss_history=loss_history,
        sample_predictions=final_pred[:sample_n].copy(),
        sample_residuals=(-final_err[:sample_n]).copy(),
    )


def numpy_ols_reference(dataset: SyntheticDatasetPy) -> tuple[np.ndarray, float, float]:
    """Solución analítica OLS en float64 para verificar convergencia al óptimo global."""
    n = dataset.sample_count
    x_mat = dataset.x_t.T.astype(np.float64)  # (N, D)
    design = np.hstack([np.ones((n, 1), dtype=np.float64), x_mat])
    y = dataset.y.astype(np.float64)
    coeffs, _, _, _ = np.linalg.lstsq(design, y, rcond=None)
    pred = design @ coeffs
    err = pred - y
    sse = float(np.sum(err * err))
    mse = sse / n
    sst = float(np.sum((y - np.mean(y)) ** 2))
    r2 = 1.0 - (sse / sst) if sst > 0.0 else 0.0
    return coeffs, mse, r2
