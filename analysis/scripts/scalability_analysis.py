"""Sección 9 — Análisis de escalabilidad en dos dimensiones independientes:
  A. Escalabilidad según el número de muestras N (D constante).
  B. Escalabilidad según el número de características D (N constante).

Indicadores complementarios (definidos de forma idéntica para las 5 implementaciones):
- Tiempo por época: ms / época.
- Tiempo por muestra y época: ns / (muestra · época).
- Operaciones aritméticas estimadas por época en Batch GD multivariable:
    Ops_epoca = 4·N·D + 4·N + 2·(D + 1)
  (2·N·D para ŷ = Xβ + β₀, 3·N para residuales y MSE, 2·N·D + N para gradiente X^T e y ∑e,
   2·(D+1) para actualización de parámetros).
- Tiempo por operación estimada: ns / Op_est y rendimiento efectivo (GFLOP/s estimados).
- Incremento porcentual de tiempo al pasar entre niveles consecutivos de N o D,
  normalizado por época cuando el número de épocas cambia entre configuraciones.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from analysis.scripts.normalize_results import (
    IMPLEMENTATION_META,
    IMPLEMENTATION_ORDER,
    build_normalized_datasets,
    format_config_label,
)


def estimate_ops_per_epoch(n: int, d: int) -> int:
    """Número estimado de operaciones en punto flotante por época de Batch GD."""
    return int(4 * n * d + 4 * n + 2 * (d + 1))


def _build_scaling_series(
    df_measured: pd.DataFrame,
    slice_name: str,
    fixed_dim_label: str,
    vary_col: str,
    config_indices: list[int],
) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for impl_id in IMPLEMENTATION_ORDER:
        meta = IMPLEMENTATION_META[impl_id]
        prev_row: dict[str, Any] | None = None

        for ci in config_indices:
            sub = df_measured[
                (df_measured["config_index"] == ci)
                & (df_measured["implementation_id"] == impl_id)
            ]
            if sub.empty:
                continue

            n = int(sub["samples_n"].iloc[0])
            d = int(sub["features_d"].iloc[0])
            e = int(sub["epochs"].iloc[0])
            code = str(sub["config_code"].iloc[0])
            label = format_config_label(n, d, e)
            n_reps = int(len(sub))

            tr_med = float(sub["training_time_ms"].median())
            tot_med = float(sub["total_time_ms"].median())
            tr_per_ep = tr_med / e
            tot_per_ep = tot_med / e
            ns_per_sample_ep = (tr_med * 1e6) / (n * e)
            ops_ep = estimate_ops_per_epoch(n, d)
            ns_per_op = (tr_med * 1e6) / (ops_ep * e)
            est_gflops = (ops_ep * e) / (tr_med * 1e6) if tr_med > 0 else np.nan

            vary_val = n if vary_col == "samples_n" else d

            if prev_row is None:
                step_label = "Base"
                epochs_changed = False
                pct_inc_raw_train = np.nan
                pct_inc_tr_per_ep = np.nan
                pct_inc_tot_per_ep = np.nan
                empirical_exponent = np.nan
                factor_size = np.nan
            else:
                prev_val = prev_row[vary_col]
                prev_e = prev_row["epochs"]
                epochs_changed = e != prev_e
                step_label = f"{prev_val:,} → {vary_val:,}"
                factor_size = vary_val / prev_val
                # Solo reportar % incremento en tiempo bruto cuando épocas son idénticas
                pct_inc_raw_train = (
                    ((tr_med - prev_row["train_median_ms"]) / prev_row["train_median_ms"]) * 100.0
                    if not epochs_changed
                    else np.nan
                )
                pct_inc_tr_per_ep = (
                    ((tr_per_ep - prev_row["train_ms_per_epoch"]) / prev_row["train_ms_per_epoch"]) * 100.0
                )
                pct_inc_tot_per_ep = (
                    ((tot_per_ep - prev_row["total_ms_per_epoch"]) / prev_row["total_ms_per_epoch"]) * 100.0
                )
                empirical_exponent = (
                    float(np.log(tr_per_ep / prev_row["train_ms_per_epoch"]) / np.log(factor_size))
                    if (tr_per_ep > 0 and prev_row["train_ms_per_epoch"] > 0 and factor_size > 1.0)
                    else np.nan
                )

            cur = {
                "slice_name": slice_name,
                "fixed_dimension": fixed_dim_label,
                "config_index": ci,
                "config_code": code,
                "config_label": label,
                "samples_n": n,
                "features_d": d,
                "epochs": e,
                "n_valid": n_reps,
                "implementation_id": impl_id,
                "implementation": meta["short_name"],
                "device_category": meta["device_category"],
                "train_median_ms": tr_med,
                "total_median_ms": tot_med,
                "train_ms_per_epoch": tr_per_ep,
                "total_ms_per_epoch": tot_per_ep,
                "train_ns_per_sample_epoch": ns_per_sample_ep,
                "est_ops_per_epoch": ops_ep,
                "train_ns_per_est_op": ns_per_op,
                "est_effective_gflops": est_gflops,
                "step_transition": step_label,
                "size_multiplier": factor_size,
                "epochs_changed_in_step": epochs_changed,
                "pct_increase_raw_train": pct_inc_raw_train,
                "pct_increase_train_ms_per_epoch": pct_inc_tr_per_ep,
                "pct_increase_total_ms_per_epoch": pct_inc_tot_per_ep,
                "empirical_scaling_exponent_alpha": empirical_exponent,
                "normalization_note": (
                    "Épocas cambiaron respecto al paso anterior: usar ms/época (no tiempo bruto)"
                    if epochs_changed
                    else "Épocas constantes en el paso: tiempo bruto y ms/época son directamente comparables"
                    if prev_row is not None
                    else "Nivel base de la serie"
                ),
            }
            rows.append(cur)
            prev_row = cur

    return pd.DataFrame(rows)


def run_scalability_analysis(df_measured: pd.DataFrame) -> dict[str, Any]:
    """Ejecuta el análisis completo de escalabilidad según N (A) y según D (B)."""
    # A. Escalabilidad según N (serie principal D=2: C01, C02, C03, C04; más series D=50 y D=100 normalizadas)
    df_scale_n_d2 = _build_scaling_series(
        df_measured,
        slice_name="Serie principal por N (D = 2)",
        fixed_dim_label="D = 2 (E=100 en 1k–100k; E=50 en 1M)",
        vary_col="samples_n",
        config_indices=[1, 2, 3, 4],
    )
    df_scale_n_d50 = _build_scaling_series(
        df_measured,
        slice_name="Serie complementaria por N (D = 50)",
        fixed_dim_label="D = 50 (E=100 en 10k; E=50 en 100k; E=30 en 1M)",
        vary_col="samples_n",
        config_indices=[6, 8, 11],
    )
    df_scale_n_d100 = _build_scaling_series(
        df_measured,
        slice_name="Serie complementaria por N (D = 100)",
        fixed_dim_label="D = 100 (E=100 en 10k; E=50 en 100k; E=30 en 1M)",
        vary_col="samples_n",
        config_indices=[7, 9, 12],
    )
    df_scale_n_all = pd.concat([df_scale_n_d2, df_scale_n_d50, df_scale_n_d100], ignore_index=True)

    # B. Escalabilidad según D (serie principal N=10,000, E=100 estricto: C02, C05, C06, C07; más N=1,000,000 normalizada)
    df_scale_d_n10k = _build_scaling_series(
        df_measured,
        slice_name="Serie principal por D (N = 10,000, E = 100 constantes)",
        fixed_dim_label="N = 10,000, E = 100 (constantes)",
        vary_col="features_d",
        config_indices=[2, 5, 6, 7],
    )
    df_scale_d_n100k = _build_scaling_series(
        df_measured,
        slice_name="Serie complementaria por D (N = 100,000)",
        fixed_dim_label="N = 100,000 (E=100 en D=2; E=50 en D=50, 100)",
        vary_col="features_d",
        config_indices=[3, 8, 9],
    )
    df_scale_d_n1m = _build_scaling_series(
        df_measured,
        slice_name="Serie complementaria por D (N = 1,000,000)",
        fixed_dim_label="N = 1,000,000 (E=50 en D=2, 10; E=30 en D=50, 100)",
        vary_col="features_d",
        config_indices=[4, 10, 11, 12],
    )
    df_scale_d_all = pd.concat([df_scale_d_n10k, df_scale_d_n100k, df_scale_d_n1m], ignore_index=True)

    return {
        "scalability_by_n_primary_d2": df_scale_n_d2,
        "scalability_by_n_all": df_scale_n_all,
        "scalability_by_d_primary_n10k": df_scale_d_n10k,
        "scalability_by_d_all": df_scale_d_all,
        "ops_formula_note": (
            "Ops_epoca = 4·N·D + 4·N + 2·(D+1). El exponente empírico α = log(T2/T1)/log(S2/S1) "
            "sobre ms/época caracteriza el régimen: α < 0.7 (dominado por sobrecarga fija/latencia de despacho), "
            "0.7 ≤ α ≤ 1.15 (escalamiento cuasi-lineal esperado en O(N·D)), α > 1.15 (saturación de caché/memoria)."
        ),
    }


if __name__ == "__main__":
    norm = build_normalized_datasets()
    sc = run_scalability_analysis(norm["measured_runs"])
    print("=== ESCALABILIDAD POR N (D=2) ===")
    print(sc["scalability_by_n_primary_d2"][["implementation", "samples_n", "epochs", "train_ms_per_epoch", "train_ns_per_sample_epoch", "pct_increase_train_ms_per_epoch", "empirical_scaling_exponent_alpha"]].to_string(index=False))
    print("\n=== ESCALABILIDAD POR D (N=10,000, E=100) ===")
    print(sc["scalability_by_d_primary_n10k"][["implementation", "features_d", "epochs", "train_ms_per_epoch", "est_effective_gflops", "pct_increase_train_ms_per_epoch", "empirical_scaling_exponent_alpha"]].to_string(index=False))
