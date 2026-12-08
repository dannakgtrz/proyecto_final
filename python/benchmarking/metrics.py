"""Cálculo de métricas matemáticas y comparación de equivalencia numérica."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

import numpy as np

from python.datasets.dataset_loader import SyntheticDatasetPy
from python.models.linear_regression_reference import ReferenceRegressionResult
from python.models.linear_regression_tf import TfTrainingRunResult


@dataclass
class ModelMetricsSummary:
    """Resumen completo de calidad matemática del modelo entrenado."""

    mse: float
    rmse: float
    r2: float
    initial_mse: float
    final_mse: float
    loss_reduction_ratio: float
    intercept_estimated: float
    intercept_true: float
    intercept_abs_error: float
    max_coef_error_vs_true: float
    mae_coef_error_vs_true: float
    rmse_coef_error_vs_true: float
    residual_mean: float
    residual_std: float
    sample_residual_min: float
    sample_residual_max: float
    sample_residual_max_abs: float
    is_numerically_stable: bool
    converged: bool


@dataclass
class ReferenceEquivalenceReport:
    """Diferencias numéricas frente a la referencia independiente NumPy float64."""

    mse_diff: float
    r2_diff: float
    max_coef_diff: float
    mae_coef_diff: float
    max_prediction_diff: float
    mae_prediction_diff: float
    within_tolerance: bool
    tolerance: float


def compute_model_metrics(
    dataset: SyntheticDatasetPy,
    run: TfTrainingRunResult,
) -> ModelMetricsSummary:
    """Calcula MSE, RMSE, R², errores de coeficientes, residuales y estabilidad."""
    est = run.estimated_coefficients.astype(np.float64)
    true_c = dataset.true_coefficients.astype(np.float64)
    abs_err = np.abs(est - true_c)

    max_coef_err = float(np.max(abs_err))
    mae_coef_err = float(np.mean(abs_err))
    rmse_coef_err = float(np.sqrt(np.mean(abs_err * abs_err)))

    loss_hist = run.loss_history.astype(np.float64)
    initial_mse = float(loss_hist[0]) if loss_hist.size > 0 else float(run.final_mse)
    final_mse = float(run.final_mse)
    loss_reduction = (
        (initial_mse - final_mse) / initial_mse
        if math.isfinite(initial_mse) and initial_mse > 0.0 and math.isfinite(final_mse)
        else 0.0
    )

    all_weights_finite = bool(np.all(np.isfinite(est)))
    all_loss_finite = bool(np.all(np.isfinite(loss_hist)))
    is_stable = (
        all_weights_finite
        and all_loss_finite
        and math.isfinite(final_mse)
        and math.isfinite(run.final_r2)
        and final_mse < 1e20
    )
    converged = is_stable and (
        final_mse == 0.0 if initial_mse == 0.0 else final_mse <= initial_mse * 1.0001
    )

    # En GPU/TF guardamos e = ŷ - y, por lo que residual r = y - ŷ = -e
    sample_res = -run.sample_err.astype(np.float64)
    res_var = max(0.0, final_mse - run.final_mean_residual * run.final_mean_residual)

    return ModelMetricsSummary(
        mse=final_mse,
        rmse=math.sqrt(max(0.0, final_mse)),
        r2=float(run.final_r2),
        initial_mse=initial_mse,
        final_mse=final_mse,
        loss_reduction_ratio=loss_reduction,
        intercept_estimated=float(est[0]),
        intercept_true=float(true_c[0]),
        intercept_abs_error=float(abs_err[0]),
        max_coef_error_vs_true=max_coef_err,
        mae_coef_error_vs_true=mae_coef_err,
        rmse_coef_error_vs_true=rmse_coef_err,
        residual_mean=float(run.final_mean_residual),
        residual_std=math.sqrt(res_var),
        sample_residual_min=float(np.min(sample_res)) if sample_res.size > 0 else 0.0,
        sample_residual_max=float(np.max(sample_res)) if sample_res.size > 0 else 0.0,
        sample_residual_max_abs=float(np.max(np.abs(sample_res))) if sample_res.size > 0 else 0.0,
        is_numerically_stable=is_stable,
        converged=converged,
    )


def compare_against_numpy_reference(
    dataset: SyntheticDatasetPy,
    run: TfTrainingRunResult,
    ref: ReferenceRegressionResult,
    tolerance: float = 1e-4,
) -> ReferenceEquivalenceReport:
    """Evalúa diferencias numéricas entre TensorFlow (f32) y NumPy (f64)."""
    est = run.estimated_coefficients.astype(np.float64)
    coef_diffs = np.abs(est - ref.coefficients)

    sample_n = min(len(run.sample_err), len(ref.sample_predictions))
    tf_sample_pred = dataset.y[:sample_n].astype(np.float64) + run.sample_err[:sample_n].astype(np.float64)
    pred_diffs = np.abs(tf_sample_pred - ref.sample_predictions[:sample_n])

    mse_diff = abs(float(run.final_mse) - float(ref.mse))
    r2_diff = abs(float(run.final_r2) - float(ref.r2))
    max_coef_diff = float(np.max(coef_diffs))
    mae_coef_diff = float(np.mean(coef_diffs))
    max_pred_diff = float(np.max(pred_diffs)) if pred_diffs.size > 0 else 0.0
    mae_pred_diff = float(np.mean(pred_diffs)) if pred_diffs.size > 0 else 0.0

    within = (
        math.isfinite(mse_diff)
        and math.isfinite(r2_diff)
        and math.isfinite(max_coef_diff)
        and max_coef_diff <= tolerance
        and mse_diff <= tolerance
        and r2_diff <= tolerance
    )

    return ReferenceEquivalenceReport(
        mse_diff=mse_diff,
        r2_diff=r2_diff,
        max_coef_diff=max_coef_diff,
        mae_coef_diff=mae_coef_diff,
        max_prediction_diff=max_pred_diff,
        mae_prediction_diff=mae_pred_diff,
        within_tolerance=within,
        tolerance=tolerance,
    )
