"""Sección 8 — Cálculo riguroso del Speedup respecto a WebGPU nativo.

Definición obligatoria:
    Speedup = T_comparada / T_WebGPU

Interpretación:
- Speedup > 1.0: WebGPU nativo fue más rápido.
- Speedup == 1.0: tiempos equivalentes.
- Speedup < 1.0: la implementación comparada fue más rápida.

Metodología de resumen:
- No se promedian indiscriminadamente speedups aritméticos de escalas muy distintas.
- Se reportan mínimo (peor para WebGPU), máximo (mejor para WebGPU), mediana, media
  geométrica (correcta para razones multiplicativas entre escalas heterogéneas según
  Fleming & Wallace, 1986), media aritmética únicamente estratificada por régimen de
  tamaño, y porcentajes de configuraciones ganadas por cada implementación.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from analysis.scripts.normalize_results import (
    CANONICAL_CONFIGS,
    IMPLEMENTATION_META,
    build_normalized_datasets,
    format_config_label,
)

COMPARED_IMPLS = ["tfjs-webgpu", "tfjs-webgl", "tfjs-cpu", "tf-python-cpu"]


def _size_regime(n: int, d: int) -> str:
    elems = n * d
    if elems <= 100_000:
        return "Pequeño (N·D ≤ 10⁵)"
    if elems <= 5_000_000:
        return "Mediano (10⁵ < N·D ≤ 5×10⁶)"
    return "Grande (N·D > 5×10⁶)"


def _summarize_speedup_series(df_sub: pd.DataFrame, col: str) -> dict[str, Any]:
    valid = df_sub[df_sub[col].notna()].copy()
    n_cfg = int(len(valid))
    if n_cfg == 0:
        return {
            "configs_comparable": 0,
            "best_speedup_webgpu": np.nan,
            "best_speedup_config": "N/A",
            "worst_speedup_webgpu": np.nan,
            "worst_speedup_config": "N/A",
            "median_speedup": np.nan,
            "geometric_mean_speedup": np.nan,
            "webgpu_faster_count": 0,
            "compared_faster_count": 0,
            "pct_configs_webgpu_faster": np.nan,
            "pct_configs_compared_faster": np.nan,
        }

    vals = valid[col].to_numpy(dtype=np.float64)
    idx_max = valid[col].idxmax()
    idx_min = valid[col].idxmin()
    gmean = float(np.exp(np.mean(np.log(vals))))
    wg_wins = int((vals > 1.0).sum())
    comp_wins = int((vals < 1.0).sum())
    ties = int((vals == 1.0).sum())

    # Media aritmética estratificada por régimen de escala (evita sesgo entre escalas heterogéneas)
    regime_means: dict[str, float] = {}
    for reg, grp in valid.groupby("size_regime"):
        regime_means[str(reg)] = float(grp[col].mean())

    return {
        "configs_comparable": n_cfg,
        "best_speedup_webgpu": float(valid.loc[idx_max, col]),
        "best_speedup_config": f"{valid.loc[idx_max, 'config_code']} ({valid.loc[idx_max, 'config_label']})",
        "worst_speedup_webgpu": float(valid.loc[idx_min, col]),
        "worst_speedup_config": f"{valid.loc[idx_min, 'config_code']} ({valid.loc[idx_min, 'config_label']})",
        "median_speedup": float(np.median(vals)),
        "geometric_mean_speedup": gmean,
        "stratified_arithmetic_means": regime_means,
        "webgpu_faster_count": wg_wins,
        "compared_faster_count": comp_wins,
        "ties_count": ties,
        "pct_configs_webgpu_faster": float(wg_wins / n_cfg * 100.0),
        "pct_configs_compared_faster": float(comp_wins / n_cfg * 100.0),
    }


def run_speedup_analysis(df_measured: pd.DataFrame) -> dict[str, Any]:
    """Calcula tablas de speedup por configuración y resúmenes metodológicos."""
    long_rows: list[dict[str, Any]] = []
    wide_train_rows: list[dict[str, Any]] = []
    wide_total_rows: list[dict[str, Any]] = []

    for cfg in CANONICAL_CONFIGS:
        ci = cfg["config_index"]
        n = cfg["samples_n"]
        d = cfg["features_d"]
        e = cfg["epochs"]
        code = cfg["config_code"]
        label = format_config_label(n, d, e)
        regime = _size_regime(n, d)

        wg = df_measured[
            (df_measured["config_index"] == ci)
            & (df_measured["implementation_id"] == "webgpu-native")
        ]
        wg_tr = float(wg["training_time_ms"].median())
        wg_tot = float(wg["total_time_ms"].median())
        wg_n = int(len(wg))

        w_tr: dict[str, Any] = {
            "config_index": ci,
            "config_code": code,
            "config_label": label,
            "samples_n": n,
            "features_d": d,
            "epochs": e,
            "n_reps": wg_n,
            "size_regime": regime,
            "webgpu_train_median_ms": wg_tr,
        }
        w_tot: dict[str, Any] = {
            "config_index": ci,
            "config_code": code,
            "config_label": label,
            "samples_n": n,
            "features_d": d,
            "epochs": e,
            "n_reps": wg_n,
            "size_regime": regime,
            "webgpu_total_median_ms": wg_tot,
        }

        for impl_id in COMPARED_IMPLS:
            sub = df_measured[
                (df_measured["config_index"] == ci)
                & (df_measured["implementation_id"] == impl_id)
            ]
            col_key = impl_id.replace("-", "_")
            if sub.empty:
                w_tr[f"speedup_{col_key}_x"] = np.nan
                w_tot[f"speedup_{col_key}_x"] = np.nan
                long_rows.append(
                    {
                        "config_index": ci,
                        "config_code": code,
                        "config_label": label,
                        "samples_n": n,
                        "features_d": d,
                        "epochs": e,
                        "size_regime": regime,
                        "n_reps_webgpu": wg_n,
                        "n_reps_compared": 0,
                        "compared_impl_id": impl_id,
                        "compared_implementation": IMPLEMENTATION_META[impl_id]["short_name"],
                        "status": "OMITIDO",
                        "webgpu_train_median_ms": wg_tr,
                        "compared_train_median_ms": np.nan,
                        "speedup_training_x": np.nan,
                        "training_advantage": "OMITIDO",
                        "webgpu_total_median_ms": wg_tot,
                        "compared_total_median_ms": np.nan,
                        "speedup_total_comparable_x": np.nan,
                        "total_advantage": "OMITIDO",
                    }
                )
                continue

            comp_tr = float(sub["training_time_ms"].median())
            comp_tot = float(sub["total_time_ms"].median())
            sp_tr = comp_tr / wg_tr
            sp_tot = comp_tot / wg_tot

            w_tr[f"speedup_{col_key}_x"] = sp_tr
            w_tot[f"speedup_{col_key}_x"] = sp_tot

            long_rows.append(
                {
                    "config_index": ci,
                    "config_code": code,
                    "config_label": label,
                    "samples_n": n,
                    "features_d": d,
                    "epochs": e,
                    "size_regime": regime,
                    "n_reps_webgpu": wg_n,
                    "n_reps_compared": int(len(sub)),
                    "compared_impl_id": impl_id,
                    "compared_implementation": IMPLEMENTATION_META[impl_id]["short_name"],
                    "status": "MEDIDO",
                    "webgpu_train_median_ms": wg_tr,
                    "compared_train_median_ms": comp_tr,
                    "speedup_training_x": sp_tr,
                    "training_advantage": "WebGPU Nativo" if sp_tr > 1.0 else ("Equivalente" if sp_tr == 1.0 else IMPLEMENTATION_META[impl_id]["short_name"]),
                    "webgpu_total_median_ms": wg_tot,
                    "compared_total_median_ms": comp_tot,
                    "speedup_total_comparable_x": sp_tot,
                    "total_advantage": "WebGPU Nativo" if sp_tot > 1.0 else ("Equivalente" if sp_tot == 1.0 else IMPLEMENTATION_META[impl_id]["short_name"]),
                }
            )

        wide_train_rows.append(w_tr)
        wide_total_rows.append(w_tot)

    df_long = pd.DataFrame(long_rows)
    df_wide_train = pd.DataFrame(wide_train_rows)
    df_wide_total = pd.DataFrame(wide_total_rows)

    summary_rows: list[dict[str, Any]] = []
    summary_dict: dict[str, Any] = {}
    for impl_id in COMPARED_IMPLS:
        sub = df_long[df_long["compared_impl_id"] == impl_id]
        st_tr = _summarize_speedup_series(sub, "speedup_training_x")
        st_tot = _summarize_speedup_series(sub, "speedup_total_comparable_x")
        summary_dict[impl_id] = {"training": st_tr, "total_comparable": st_tot}

        for metric_tag, st in [("Tiempo de entrenamiento", st_tr), ("Tiempo total comparable (parcial)", st_tot)]:
            summary_rows.append(
                {
                    "compared_impl_id": impl_id,
                    "compared_implementation": IMPLEMENTATION_META[impl_id]["short_name"],
                    "metric": metric_tag,
                    "configs_comparable": st["configs_comparable"],
                    "best_speedup_webgpu_x": st["best_speedup_webgpu"],
                    "best_speedup_config": st["best_speedup_config"],
                    "worst_speedup_webgpu_x": st["worst_speedup_webgpu"],
                    "worst_speedup_config": st["worst_speedup_config"],
                    "median_speedup_x": st["median_speedup"],
                    "geometric_mean_speedup_x": st["geometric_mean_speedup"],
                    "webgpu_faster_count": st["webgpu_faster_count"],
                    "compared_faster_count": st["compared_faster_count"],
                    "pct_configs_webgpu_faster": st["pct_configs_webgpu_faster"],
                    "pct_configs_compared_faster": st["pct_configs_compared_faster"],
                }
            )

    df_summary = pd.DataFrame(summary_rows)

    return {
        "speedup_long": df_long,
        "speedup_wide_training": df_wide_train,
        "speedup_wide_total": df_wide_total,
        "speedup_summary_table": df_summary,
        "speedup_summary": summary_dict,
        "methodology_note": (
            "Se usa Speedup = T_comparada / T_WebGPU sobre medianas por configuración. "
            "Para agregar razones entre escalas que varían en varios órdenes de magnitud (1k×2 a 1M×100), "
            "se reportan mediana y media geométrica (invariante al marco de referencia) junto con el rango "
            "[mín, máx] y porcentajes de configuraciones ganadas; se evita el promedio aritmético global "
            "indiscriminado de razones."
        ),
    }


if __name__ == "__main__":
    norm = build_normalized_datasets()
    res = run_speedup_analysis(norm["measured_runs"])
    print("=== SPEEDUP ENTRENAMIENTO (T_comp / T_WebGPU) ===")
    print(res["speedup_wide_training"][["config_code", "config_label", "speedup_tfjs_webgpu_x", "speedup_tfjs_webgl_x", "speedup_tfjs_cpu_x", "speedup_tf_python_cpu_x"]].to_string(index=False))
    print("\n=== RESUMEN SPEEDUP ===")
    print(res["speedup_summary_table"][["compared_implementation", "metric", "configs_comparable", "worst_speedup_webgpu_x", "median_speedup_x", "geometric_mean_speedup_x", "best_speedup_webgpu_x", "pct_configs_webgpu_faster"]].to_string(index=False))
