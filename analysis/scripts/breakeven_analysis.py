"""Sección 10 — Análisis de punto de equilibrio (Break-Even Point).

Evalúa los 5 pares obligatorios:
  1. WebGPU nativo vs. TensorFlow.js WebGPU
  2. WebGPU nativo vs. TensorFlow.js WebGL
  3. WebGPU nativo vs. TensorFlow.js CPU
  4. WebGPU nativo vs. TensorFlow Python CPU
  5. TensorFlow.js WebGPU vs. TensorFlow Python CPU

Condiciones metodológicas estrictas:
- Compara configuraciones con D y épocas equivalentes (o normalizadas a ms/época cuando
  las épocas cambian a lo largo del eje de escala, indicándolo explícitamente).
- Usa exclusivamente medianas medidas reales.
- Cuando ocurre un cambio de ventaja entre dos puntos medidos consecutivos [x1, x2],
  identifica el intervalo exacto y estima el cruce mediante interpolación log-lineal
  estrictamente DENTRO de [x1, x2], etiquetándolo explícitamente como estimación
  interpolada (nunca como medición directa).
- NUNCA extrapola fuera del rango experimental.
- Si no ocurre cambio de signo en el rango evaluado, documenta "No observado dentro del rango evaluado".
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from analysis.scripts.normalize_results import (
    IMPLEMENTATION_META,
    build_normalized_datasets,
)

BREAKEVEN_PAIRS: list[tuple[str, str]] = [
    ("webgpu-native", "tfjs-webgpu"),
    ("webgpu-native", "tfjs-webgl"),
    ("webgpu-native", "tfjs-cpu"),
    ("webgpu-native", "tf-python-cpu"),
    ("tfjs-webgpu", "tf-python-cpu"),
]

# Ejes controlados (dimensión fija, eje variable, configs ordenadas)
BREAKEVEN_SLICES: list[dict[str, Any]] = [
    {
        "slice_id": "N_D2_E100_exact",
        "slice_label": "Variación de N (D = 2, E = 100 estrictas: 1k–100k)",
        "axis_name": "N (muestras)",
        "axis_col": "samples_n",
        "config_indices": [1, 2, 3],
        "use_per_epoch": False,
        "unit_train": "ms",
        "unit_total": "ms",
    },
    {
        "slice_id": "N_D2_all_norm",
        "slice_label": "Variación de N (D = 2, rango completo 1k–1M, normalizado ms/época)",
        "axis_name": "N (muestras)",
        "axis_col": "samples_n",
        "config_indices": [1, 2, 3, 4],
        "use_per_epoch": True,
        "unit_train": "ms/época",
        "unit_total": "ms/época",
    },
    {
        "slice_id": "D_N10k_E100_exact",
        "slice_label": "Variación de D (N = 10,000, E = 100 estrictas: D = 2–100)",
        "axis_name": "D (características)",
        "axis_col": "features_d",
        "config_indices": [2, 5, 6, 7],
        "use_per_epoch": False,
        "unit_train": "ms",
        "unit_total": "ms",
    },
    {
        "slice_id": "D_N100k_E50_exact",
        "slice_label": "Variación de D (N = 100,000, E = 50 estrictas: D = 50–100)",
        "axis_name": "D (características)",
        "axis_col": "features_d",
        "config_indices": [8, 9],
        "use_per_epoch": False,
        "unit_train": "ms",
        "unit_total": "ms",
    },
    {
        "slice_id": "D_N1M_norm",
        "slice_label": "Variación de D (N = 1,000,000, D = 2–100, normalizado ms/época)",
        "axis_name": "D (características)",
        "axis_col": "features_d",
        "config_indices": [4, 10, 11, 12],
        "use_per_epoch": True,
        "unit_train": "ms/época",
        "unit_total": "ms/época",
    },
]


def log_linear_crossing(x1: float, y_a1: float, y_b1: float, x2: float, y_a2: float, y_b2: float) -> float | None:
    """Interpolación log-lineal del punto x* en [x1, x2] donde y_a(x*) == y_b(x*).

    Opera sobre d(x) = log10(y_a(x)) - log10(y_b(x)) como función lineal de log10(x).
    Devuelve None si no hay cambio de signo estricto o si algún valor no es positivo.
    """
    if min(x1, x2, y_a1, y_b1, y_a2, y_b2) <= 0:
        return None
    d1 = np.log10(y_a1 / y_b1)
    d2 = np.log10(y_a2 / y_b2)
    if d1 == 0.0:
        return float(x1)
    if d2 == 0.0:
        return float(x2)
    if d1 * d2 > 0:
        return None
    frac = abs(d1) / (abs(d1) + abs(d2))
    log_x_star = np.log10(x1) + frac * (np.log10(x2) - np.log10(x1))
    return float(10.0 ** log_x_star)


def _evaluate_pair_on_slice(
    df_measured: pd.DataFrame,
    impl_a: str,
    impl_b: str,
    sl: dict[str, Any],
    metric_col: str,
    metric_label: str,
) -> list[dict[str, Any]]:
    name_a = IMPLEMENTATION_META[impl_a]["short_name"]
    name_b = IMPLEMENTATION_META[impl_b]["short_name"]
    pair_label = f"{name_a} vs. {name_b}"
    axis_col = sl["axis_col"]
    use_per_ep = sl["use_per_epoch"]
    unit = sl["unit_train"] if metric_col == "training_time_ms" else sl["unit_total"]

    points: list[dict[str, Any]] = []
    for ci in sl["config_indices"]:
        sa = df_measured[(df_measured["config_index"] == ci) & (df_measured["implementation_id"] == impl_a)]
        sb = df_measured[(df_measured["config_index"] == ci) & (df_measured["implementation_id"] == impl_b)]
        if sa.empty or sb.empty:
            continue
        x_val = float(sa[axis_col].iloc[0])
        ep = int(sa["epochs"].iloc[0])
        va = float(sa[metric_col].median())
        vb = float(sb[metric_col].median())
        if use_per_ep:
            va = va / ep
            vb = vb / ep
        points.append(
            {
                "config_code": str(sa["config_code"].iloc[0]),
                "x": x_val,
                "epochs": ep,
                "n_reps": int(min(len(sa), len(sb))),
                "val_a": va,
                "val_b": vb,
                "faster": name_a if va < vb else (name_b if vb < va else "Empate"),
            }
        )

    if len(points) < 2:
        return [
            {
                "pair": pair_label,
                "impl_a": impl_a,
                "impl_b": impl_b,
                "metric": metric_label,
                "unit": unit,
                "slice_id": sl["slice_id"],
                "slice_label": sl["slice_label"],
                "axis_name": sl["axis_name"],
                "points_compared": len(points),
                "min_n_reps": points[0]["n_reps"] if points else 0,
                "crossing_observed": False,
                "crossing_status": "Datos insuficientes (< 2 puntos comunes por configuraciones omitidas)",
                "bracket_interval": "N/A",
                "direction_of_change": "N/A",
                "interpolated_breakeven_estimate": np.nan,
                "interpolation_method": "No aplica (sin cruce o < 2 puntos)",
                "dominant_in_range": points[0]["faster"] if points else "No evaluable",
            }
        ]

    # Buscar todos los cruces entre puntos consecutivos
    crossings: list[dict[str, Any]] = []
    for i in range(len(points) - 1):
        p1, p2 = points[i], points[i + 1]
        x_star = log_linear_crossing(p1["x"], p1["val_a"], p1["val_b"], p2["x"], p2["val_a"], p2["val_b"])
        if x_star is not None:
            direction = f"{p1['faster']} (en {int(p1['x']):,}) → {p2['faster']} (en {int(p2['x']):,})"
            crossings.append(
                {
                    "pair": pair_label,
                    "impl_a": impl_a,
                    "impl_b": impl_b,
                    "metric": metric_label,
                    "unit": unit,
                    "slice_id": sl["slice_id"],
                    "slice_label": sl["slice_label"],
                    "axis_name": sl["axis_name"],
                    "points_compared": len(points),
                    "min_n_reps": min(p1["n_reps"], p2["n_reps"]),
                    "crossing_observed": True,
                    "crossing_status": "Cruce observado dentro del rango experimental",
                    "bracket_interval": f"[{int(p1['x']):,}, {int(p2['x']):,}] ({p1['config_code']}–{p2['config_code']})",
                    "direction_of_change": direction,
                    "interpolated_breakeven_estimate": round(x_star, 1),
                    "interpolation_method": (
                        "Interpolación log-lineal estrictamente dentro del intervalo medido "
                        "(estimación analítica, NO medición directa; sin extrapolación)."
                    ),
                    "dominant_in_range": f"Cambia en el intervalo [{int(p1['x']):,}, {int(p2['x']):,}]",
                }
            )

    if crossings:
        return crossings

    # Sin cruce en todo el rango evaluado
    first_winner = points[0]["faster"]
    x_min, x_max = int(points[0]["x"]), int(points[-1]["x"])
    return [
        {
            "pair": pair_label,
            "impl_a": impl_a,
            "impl_b": impl_b,
            "metric": metric_label,
            "unit": unit,
            "slice_id": sl["slice_id"],
            "slice_label": sl["slice_label"],
            "axis_name": sl["axis_name"],
            "points_compared": len(points),
            "min_n_reps": min(p["n_reps"] for p in points),
            "crossing_observed": False,
            "crossing_status": "No observado dentro del rango evaluado",
            "bracket_interval": f"Evaluado en [{x_min:,}, {x_max:,}] sin cambio de ventaja",
            "direction_of_change": f"{first_winner} mantuvo menor tiempo en todo el rango",
            "interpolated_breakeven_estimate": np.nan,
            "interpolation_method": "No aplica (sin cruce; prohibida la extrapolación fuera del rango medido)",
            "dominant_in_range": first_winner,
        }
    ]


def run_breakeven_analysis(df_measured: pd.DataFrame) -> dict[str, Any]:
    """Ejecuta el análisis completo de break-even point para los 5 pares obligatorios."""
    all_rows: list[dict[str, Any]] = []
    for impl_a, impl_b in BREAKEVEN_PAIRS:
        for sl in BREAKEVEN_SLICES:
            for metric_col, metric_label in [
                ("training_time_ms", "Tiempo de entrenamiento"),
                ("total_time_ms", "Tiempo total comparable (parcial)"),
            ]:
                all_rows.extend(_evaluate_pair_on_slice(df_measured, impl_a, impl_b, sl, metric_col, metric_label))

    df_all = pd.DataFrame(all_rows)
    df_crossings = df_all[df_all["crossing_observed"]].copy().reset_index(drop=True)

    # Tabla concisa (resumen de los 5 pares × 2 métricas en series principales N y D)
    primary_slice_ids = ["N_D2_all_norm", "D_N10k_E100_exact", "D_N100k_E50_exact", "D_N1M_norm"]
    df_primary = df_all[df_all["slice_id"].isin(primary_slice_ids)].copy().reset_index(drop=True)

    return {
        "breakeven_full": df_all,
        "breakeven_primary": df_primary,
        "breakeven_crossings_only": df_crossings,
    }


if __name__ == "__main__":
    norm = build_normalized_datasets()
    be = run_breakeven_analysis(norm["measured_runs"])
    print("=== CRUCES OBSERVADOS DENTRO DEL RANGO EXPERIMENTAL ===")
    cols = ["pair", "metric", "slice_id", "bracket_interval", "direction_of_change", "interpolated_breakeven_estimate"]
    print(be["breakeven_crossings_only"][cols].to_string(index=False))
    print("\nTotal evaluaciones par×eje×métrica:", len(be["breakeven_full"]))
    print("Total cruces detectados:", len(be["breakeven_crossings_only"]))
