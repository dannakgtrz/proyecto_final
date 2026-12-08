"""Secciones 5 y 6 — Análisis estadístico descriptivo, valores atípicos (Tukey IQR)
y análisis de calidad matemática (MSE, R², coeficientes, intercepto y predicciones).

Reglas metodológicas:
- Excluye warm-ups del análisis descriptivo principal (los warm-ups se analizan por separado).
- Conserva TODOS los valores atípicos en los cálculos (nunca los elimina automáticamente)
  y los reporta explícitamente mediante cercas de Tukey IQR (Q1 - 1.5·IQR, Q3 + 1.5·IQR).
- Advierte sobre la incertidumbre estadística cuando n_valid <= 5 (especialmente n = 3).
- Distingue equivalencia de datos, algoritmo, numérica y de métricas.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from analysis.scripts.normalize_results import (
    CANONICAL_CONFIGS,
    IMPLEMENTATION_META,
    IMPLEMENTATION_ORDER,
    build_normalized_datasets,
    format_config_label,
)


def compute_series_stats(values: np.ndarray, reps: np.ndarray | None = None) -> dict[str, Any]:
    """Calcula estadísticas descriptivas completas (ddof=1, cuantiles R-7) y atípicos Tukey IQR."""
    arr = np.asarray(values, dtype=np.float64)
    valid_mask = np.isfinite(arr)
    arr = arr[valid_mask]
    rep_arr = np.asarray(reps)[valid_mask] if reps is not None else np.arange(1, len(arr) + 1)

    n = int(len(arr))
    if n == 0:
        return {
            "n_valid": 0,
            "mean": np.nan,
            "median": np.nan,
            "std_dev": np.nan,
            "variance": np.nan,
            "min": np.nan,
            "max": np.nan,
            "range": np.nan,
            "q1": np.nan,
            "q3": np.nan,
            "iqr": np.nan,
            "cv_pct": np.nan,
            "lower_fence": np.nan,
            "upper_fence": np.nan,
            "outlier_count": 0,
            "outlier_reps": [],
            "outlier_details": [],
        }

    mean_v = float(np.mean(arr))
    median_v = float(np.median(arr))
    std_v = float(np.std(arr, ddof=1)) if n > 1 else 0.0
    var_v = float(np.var(arr, ddof=1)) if n > 1 else 0.0
    min_v = float(np.min(arr))
    max_v = float(np.max(arr))
    range_v = max_v - min_v
    q1 = float(np.percentile(arr, 25, method="linear"))
    q3 = float(np.percentile(arr, 75, method="linear"))
    iqr = q3 - q1
    cv_pct = (std_v / mean_v * 100.0) if abs(mean_v) > 1e-15 else np.nan
    lower_fence = q1 - 1.5 * iqr
    upper_fence = q3 + 1.5 * iqr

    outlier_details: list[dict[str, Any]] = []
    for val, rep_num in zip(arr, rep_arr):
        if val < lower_fence or val > upper_fence:
            outlier_details.append(
                {
                    "repetition_number": int(rep_num),
                    "measured_value_ms": float(val),
                    "direction": "superior (> Q3 + 1.5·IQR)" if val > upper_fence else "inferior (< Q1 - 1.5·IQR)",
                    "q1_ms": q1,
                    "q3_ms": q3,
                    "iqr_ms": iqr,
                    "lower_fence_ms": lower_fence,
                    "upper_fence_ms": upper_fence,
                }
            )

    return {
        "n_valid": n,
        "mean": mean_v,
        "median": median_v,
        "std_dev": std_v,
        "variance": var_v,
        "min": min_v,
        "max": max_v,
        "range": range_v,
        "q1": q1,
        "q3": q3,
        "iqr": iqr,
        "cv_pct": float(cv_pct) if np.isfinite(cv_pct) else np.nan,
        "lower_fence": lower_fence,
        "upper_fence": upper_fence,
        "outlier_count": len(outlier_details),
        "outlier_reps": [d["repetition_number"] for d in outlier_details],
        "outlier_details": outlier_details,
    }


def run_descriptive_analysis(df_measured: pd.DataFrame, df_stage5: pd.DataFrame | None = None) -> dict[str, Any]:
    """Calcula estadísticas descriptivas completas (Sección 5), atípicos Tukey IQR y calidad matemática (Sección 6)."""
    metrics_to_analyze = [
        ("training_time_ms", "Tiempo de entrenamiento (ms)"),
        ("total_time_ms", "Tiempo total (ms)"),
        ("init_time_ms", "Inicialización (ms)"),
        ("data_prep_time_ms", "Preparación de datos (ms)"),
        ("transfer_time_ms", "Transferencia explícita CPU→GPU (ms)"),
        ("gpu_timestamp_ms", "Cómputo GPU GPUQuerySet (ms)"),
        ("readback_time_ms", "Recuperación / Readback (ms)"),
    ]

    detailed_rows: list[dict[str, Any]] = []
    outlier_rows: list[dict[str, Any]] = []

    for cfg in CANONICAL_CONFIGS:
        ci = cfg["config_index"]
        n = cfg["samples_n"]
        d = cfg["features_d"]
        e = cfg["epochs"]
        code = cfg["config_code"]
        label = format_config_label(n, d, e)

        for impl_id in IMPLEMENTATION_ORDER:
            sub = df_measured[
                (df_measured["config_index"] == ci)
                & (df_measured["implementation_id"] == impl_id)
            ].sort_values("repetition_number")

            if sub.empty:
                continue

            meta = IMPLEMENTATION_META[impl_id]
            reps = sub["repetition_number"].to_numpy()

            for col_name, metric_label in metrics_to_analyze:
                vals = sub[col_name].to_numpy(dtype=np.float64)
                st = compute_series_stats(vals, reps=reps)
                if st["n_valid"] == 0:
                    continue

                n_val = st["n_valid"]
                sample_note = (
                    "n=3: estimación de dispersión e incertidumbre severamente limitada"
                    if n_val <= 3
                    else "n=5: muestra pequeña; dispersión e IC deben interpretarse con cautela"
                    if n_val <= 5
                    else "n>5"
                )

                detailed_rows.append(
                    {
                        "config_index": ci,
                        "config_code": code,
                        "config_label": label,
                        "samples_n": n,
                        "features_d": d,
                        "epochs": e,
                        "implementation_id": impl_id,
                        "implementation": meta["display_name"],
                        "implementation_short": meta["short_name"],
                        "device_category": meta["device_category"],
                        "metric_key": col_name,
                        "metric_label": metric_label,
                        "unit": "ms",
                        "n_valid": n_val,
                        "mean_ms": st["mean"],
                        "median_ms": st["median"],
                        "std_dev_ms": st["std_dev"],
                        "variance_ms2": st["variance"],
                        "min_ms": st["min"],
                        "max_ms": st["max"],
                        "range_ms": st["range"],
                        "q1_ms": st["q1"],
                        "q3_ms": st["q3"],
                        "iqr_ms": st["iqr"],
                        "cv_pct": st["cv_pct"],
                        "lower_fence_ms": st["lower_fence"],
                        "upper_fence_ms": st["upper_fence"],
                        "outlier_count": st["outlier_count"],
                        "outlier_repetitions": ",".join(str(x) for x in st["outlier_reps"]) if st["outlier_reps"] else "Ninguno",
                        "sample_size_note": sample_note,
                    }
                )

                if col_name in ("training_time_ms", "total_time_ms"):
                    for od in st["outlier_details"]:
                        outlier_rows.append(
                            {
                                "config_index": ci,
                                "config_code": code,
                                "config_label": label,
                                "samples_n": n,
                                "features_d": d,
                                "epochs": e,
                                "implementation_id": impl_id,
                                "implementation": meta["short_name"],
                                "metric_key": col_name,
                                "metric_label": metric_label,
                                "unit": "ms",
                                "n_valid": n_val,
                                "repetition_number": od["repetition_number"],
                                "measured_value_ms": od["measured_value_ms"],
                                "median_ms": st["median"],
                                "q1_ms": od["q1_ms"],
                                "q3_ms": od["q3_ms"],
                                "iqr_ms": od["iqr_ms"],
                                "lower_fence_ms": od["lower_fence_ms"],
                                "upper_fence_ms": od["upper_fence_ms"],
                                "deviation_direction": od["direction"],
                                "action_taken": "Conservado en los cálculos (no eliminado automáticamente)",
                            }
                        )

    df_desc_all = pd.DataFrame(detailed_rows)
    df_desc_main = df_desc_all[df_desc_all["metric_key"].isin(["training_time_ms", "total_time_ms"])].copy().reset_index(drop=True)
    df_outliers = pd.DataFrame(outlier_rows)

    # Resumen global por implementación (Tabla 1 de consulta rápida: estadísticas agregadas por implementación)
    impl_summary_rows: list[dict[str, Any]] = []
    for impl_id in IMPLEMENTATION_ORDER:
        meta = IMPLEMENTATION_META[impl_id]
        sub_tr = df_desc_main[
            (df_desc_main["implementation_id"] == impl_id)
            & (df_desc_main["metric_key"] == "training_time_ms")
        ]
        sub_tot = df_desc_main[
            (df_desc_main["implementation_id"] == impl_id)
            & (df_desc_main["metric_key"] == "total_time_ms")
        ]
        sub_raw = df_measured[df_measured["implementation_id"] == impl_id]
        out_tr = int(sub_tr["outlier_count"].sum())
        out_tot = int(sub_tot["outlier_count"].sum())
        impl_summary_rows.append(
            {
                "implementation_id": impl_id,
                "implementation": meta["display_name"],
                "device_category": meta["device_category"],
                "configs_executed": int(len(sub_tr)),
                "configs_omitted": 12 - int(len(sub_tr)),
                "measured_repetitions_total": int(len(sub_raw)),
                "converged_measured_pct": float(sub_raw["converged"].mean() * 100.0) if len(sub_raw) else np.nan,
                "train_median_min_ms": float(sub_tr["median_ms"].min()),
                "train_median_max_ms": float(sub_tr["median_ms"].max()),
                "train_cv_median_pct": float(sub_tr["cv_pct"].median()),
                "train_cv_max_pct": float(sub_tr["cv_pct"].max()),
                "total_median_min_ms": float(sub_tot["median_ms"].min()),
                "total_median_max_ms": float(sub_tot["median_ms"].max()),
                "total_cv_median_pct": float(sub_tot["cv_pct"].median()),
                "total_cv_max_pct": float(sub_tot["cv_pct"].max()),
                "outliers_training_count": out_tr,
                "outliers_total_count": out_tot,
            }
        )
    df_impl_summary = pd.DataFrame(impl_summary_rows)

    # =========================================================================
    # SECCIÓN 6: ANÁLISIS DE CALIDAD MATEMÁTICA
    # =========================================================================
    quality_rows: list[dict[str, Any]] = []
    # Referencia WebGPU nativo por configuración
    wg_ref_map: dict[int, dict[str, float]] = {}
    for cfg in CANONICAL_CONFIGS:
        ci = cfg["config_index"]
        wg_sub = df_measured[
            (df_measured["config_index"] == ci)
            & (df_measured["implementation_id"] == "webgpu-native")
        ]
        if not wg_sub.empty:
            wg_ref_map[ci] = {
                "mse": float(wg_sub["mse"].median()),
                "r2": float(wg_sub["r2"].median()),
                "max_coef_error_vs_true": float(wg_sub["max_coef_error_vs_true"].median()),
            }

    for cfg in CANONICAL_CONFIGS:
        ci = cfg["config_index"]
        n = cfg["samples_n"]
        d = cfg["features_d"]
        e = cfg["epochs"]
        code = cfg["config_code"]
        label = format_config_label(n, d, e)
        ref = wg_ref_map[ci]

        for impl_id in IMPLEMENTATION_ORDER:
            sub = df_measured[
                (df_measured["config_index"] == ci)
                & (df_measured["implementation_id"] == impl_id)
            ]
            if sub.empty:
                continue

            meta = IMPLEMENTATION_META[impl_id]
            mse_med = float(sub["mse"].median())
            mse_mean = float(sub["mse"].mean())
            mse_spread = float(sub["mse"].max() - sub["mse"].min())
            r2_med = float(sub["r2"].median())
            r2_mean = float(sub["r2"].mean())
            r2_spread = float(sub["r2"].max() - sub["r2"].min())
            delta_mse = abs(mse_med - ref["mse"])
            delta_r2 = abs(r2_med - ref["r2"])
            max_coef_err = float(sub["max_coef_error_vs_true"].median())
            mae_coef_err = float(sub["mae_coef_error_vs_true"].median())
            coef_diff_wg = float(sub["max_coef_diff_vs_webgpu"].median()) if sub["max_coef_diff_vs_webgpu"].notna().any() else np.nan
            pred_diff_wg = float(sub["max_pred_diff_vs_webgpu"].median()) if sub["max_pred_diff_vs_webgpu"].notna().any() else np.nan
            coef_diff_np64 = float(sub["max_coef_diff_vs_numpy_f64"].median()) if sub["max_coef_diff_vs_numpy_f64"].notna().any() else np.nan
            pred_diff_np64 = float(sub["max_pred_diff_vs_numpy_f64"].median()) if sub["max_pred_diff_vs_numpy_f64"].notna().any() else np.nan
            b0_est = float(sub["intercept_estimated"].median()) if sub["intercept_estimated"].notna().any() else np.nan
            b0_true = float(sub["intercept_true"].median()) if sub["intercept_true"].notna().any() else np.nan
            b0_err = abs(b0_est - b0_true) if (np.isfinite(b0_est) and np.isfinite(b0_true)) else np.nan

            # Evidencia de equivalencia numérica (nunca solo por MSE y R²)
            if impl_id == "webgpu-native":
                eq_evidence = "Referencia base (WebGPU nativo f32); error vs β reales verificado"
            elif impl_id.startswith("tfjs-"):
                eq_evidence = "Equivalencia numérica directa verificada en coeficientes (Δβ vs WebGPU) y predicciones (Δŷ)"
            else:
                if np.isfinite(coef_diff_np64):
                    eq_evidence = "Dataset bit-exacto + ΔMSE/ΔR² vs WebGPU + intercepto β₀ + Δβ y Δŷ verificados vs NumPy f64"
                else:
                    eq_evidence = "Dataset bit-exacto + ΔMSE/ΔR² vs WebGPU + intercepto β₀ + max|β̂-β_real| (NumPy f64 omitido para N·D > 2M)"

            quality_rows.append(
                {
                    "config_index": ci,
                    "config_code": code,
                    "config_label": label,
                    "samples_n": n,
                    "features_d": d,
                    "epochs": e,
                    "implementation_id": impl_id,
                    "implementation": meta["short_name"],
                    "n_valid": int(len(sub)),
                    "all_converged": bool(sub["converged"].all()),
                    "mse_median": mse_med,
                    "mse_mean": mse_mean,
                    "mse_rep_spread": mse_spread,
                    "r2_median": r2_med,
                    "r2_mean": r2_mean,
                    "r2_rep_spread": r2_spread,
                    "delta_mse_vs_webgpu": delta_mse,
                    "delta_r2_vs_webgpu": delta_r2,
                    "max_coef_error_vs_true": max_coef_err,
                    "mae_coef_error_vs_true": mae_coef_err,
                    "intercept_true": b0_true,
                    "intercept_estimated": b0_est,
                    "intercept_abs_error": b0_err,
                    "max_coef_diff_vs_webgpu": coef_diff_wg,
                    "max_pred_diff_vs_webgpu": pred_diff_wg,
                    "max_coef_diff_vs_numpy_f64": coef_diff_np64,
                    "max_pred_diff_vs_numpy_f64": pred_diff_np64,
                    "within_f32_metric_tolerance_1e6": bool(delta_mse <= 1e-6 and delta_r2 <= 1e-6),
                    "equivalence_level_note": eq_evidence,
                }
            )

    df_quality = pd.DataFrame(quality_rows)

    # Resumen por implementación de calidad matemática
    quality_summary: dict[str, Any] = {}
    for impl_id in IMPLEMENTATION_ORDER:
        sub_q = df_quality[df_quality["implementation_id"] == impl_id]
        quality_summary[impl_id] = {
            "configs_evaluated": int(len(sub_q)),
            "all_measured_converged": bool(sub_q["all_converged"].all()),
            "max_delta_mse_vs_webgpu": float(sub_q["delta_mse_vs_webgpu"].max()),
            "max_delta_r2_vs_webgpu": float(sub_q["delta_r2_vs_webgpu"].max()),
            "max_mse_rep_spread": float(sub_q["mse_rep_spread"].max()),
            "max_r2_rep_spread": float(sub_q["r2_rep_spread"].max()),
            "max_coef_error_vs_true": float(sub_q["max_coef_error_vs_true"].max()),
            "max_coef_diff_vs_webgpu": (
                float(sub_q["max_coef_diff_vs_webgpu"].max())
                if sub_q["max_coef_diff_vs_webgpu"].notna().any()
                else None
            ),
            "max_pred_diff_vs_webgpu": (
                float(sub_q["max_pred_diff_vs_webgpu"].max())
                if sub_q["max_pred_diff_vs_webgpu"].notna().any()
                else None
            ),
            "max_coef_diff_vs_numpy_f64": (
                float(sub_q["max_coef_diff_vs_numpy_f64"].max())
                if sub_q["max_coef_diff_vs_numpy_f64"].notna().any()
                else None
            ),
            "max_pred_diff_vs_numpy_f64": (
                float(sub_q["max_pred_diff_vs_numpy_f64"].max())
                if sub_q["max_pred_diff_vs_numpy_f64"].notna().any()
                else None
            ),
        }

    # Trazabilidad independiente de Etapa 5 (70 corridas exploratorias de WebGPU nativo)
    stage5_summary_rows: list[dict[str, Any]] = []
    if df_stage5 is not None and not df_stage5.empty:
        s5_reps = df_stage5[df_stage5["run_type"] == "repetition"]
        for (n, d, e, sigma), grp in s5_reps.groupby(["samples_n", "features_d", "epochs", "noise_std"], sort=True):
            st_tr = compute_series_stats(grp["training_time_ms"].to_numpy(), grp["repetition_number"].to_numpy())
            st_tot = compute_series_stats(grp["total_time_ms"].to_numpy(), grp["repetition_number"].to_numpy())
            stage5_summary_rows.append(
                {
                    "samples_n": int(n),
                    "features_d": int(d),
                    "epochs": int(e),
                    "noise_std": float(sigma),
                    "n_valid": st_tr["n_valid"],
                    "mse_median": float(grp["mse"].median()),
                    "r2_median": float(grp["r2"].median()),
                    "train_median_ms": st_tr["median"],
                    "train_iqr_ms": st_tr["iqr"],
                    "total_median_ms": st_tot["median"],
                    "total_iqr_ms": st_tot["iqr"],
                }
            )
    df_stage5_summary = pd.DataFrame(stage5_summary_rows)

    return {
        "descriptive_all_phases": df_desc_all,
        "descriptive_main": df_desc_main,
        "implementation_summary": df_impl_summary,
        "outliers": df_outliers,
        "mathematical_quality": df_quality,
        "quality_summary": quality_summary,
        "stage5_traceability": df_stage5_summary,
    }


if __name__ == "__main__":
    norm = build_normalized_datasets()
    out = run_descriptive_analysis(norm["measured_runs"], norm["stage5_runs"])
    print("Filas descriptivas principales (train+total):", len(out["descriptive_main"]))
    print("Atípicos Tukey IQR detectados:", len(out["outliers"]))
    if not out["outliers"].empty:
        print(out["outliers"][["config_code", "implementation", "metric_key", "repetition_number", "measured_value_ms", "upper_fence_ms"]].to_string(index=False))
    print("\nResumen por implementación:")
    print(out["implementation_summary"][["implementation_id", "configs_executed", "measured_repetitions_total", "train_cv_median_pct", "outliers_training_count", "outliers_total_count"]].to_string(index=False))
    print("\nResumen calidad matemática:")
    for k, v in out["quality_summary"].items():
        print(k, v)
