"""Sección 4 — Normalización y homologación de datos experimentales (Etapas 5, 6 y 7).

Construye un esquema tabular común para las 5 implementaciones sin modificar los
CSV originales y sin combinar campos que representan mediciones metodológicamente
distintas (p. ej., transferencia explícita vs. diferida, CPU vs. GPU, GPUQuerySet
vs. tiempo medido desde el host).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from analysis.scripts.load_results import load_and_audit_sources

# Orden canónico de las 12 configuraciones controladas (Etapas 6 y 7)
CANONICAL_CONFIGS: list[dict[str, Any]] = [
    {"config_index": 1, "config_code": "C01", "samples_n": 1000, "features_d": 2, "epochs": 100, "expected_reps": 5},
    {"config_index": 2, "config_code": "C02", "samples_n": 10000, "features_d": 2, "epochs": 100, "expected_reps": 5},
    {"config_index": 3, "config_code": "C03", "samples_n": 100000, "features_d": 2, "epochs": 100, "expected_reps": 5},
    {"config_index": 4, "config_code": "C04", "samples_n": 1000000, "features_d": 2, "epochs": 50, "expected_reps": 3},
    {"config_index": 5, "config_code": "C05", "samples_n": 10000, "features_d": 10, "epochs": 100, "expected_reps": 5},
    {"config_index": 6, "config_code": "C06", "samples_n": 10000, "features_d": 50, "epochs": 100, "expected_reps": 5},
    {"config_index": 7, "config_code": "C07", "samples_n": 10000, "features_d": 100, "epochs": 100, "expected_reps": 5},
    {"config_index": 8, "config_code": "C08", "samples_n": 100000, "features_d": 50, "epochs": 50, "expected_reps": 3},
    {"config_index": 9, "config_code": "C09", "samples_n": 100000, "features_d": 100, "epochs": 50, "expected_reps": 3},
    {"config_index": 10, "config_code": "C10", "samples_n": 1000000, "features_d": 10, "epochs": 50, "expected_reps": 3},
    {"config_index": 11, "config_code": "C11", "samples_n": 1000000, "features_d": 50, "epochs": 30, "expected_reps": 3},
    {"config_index": 12, "config_code": "C12", "samples_n": 1000000, "features_d": 100, "epochs": 30, "expected_reps": 3},
]

IMPLEMENTATION_ORDER = [
    "webgpu-native",
    "tfjs-webgpu",
    "tfjs-webgl",
    "tfjs-cpu",
    "tf-python-cpu",
]

IMPLEMENTATION_META: dict[str, dict[str, str]] = {
    "webgpu-native": {
        "display_name": "WebGPU Nativo (WGSL)",
        "short_name": "WebGPU Nativo",
        "backend": "webgpu-wgsl",
        "device_category": "GPU",
        "device": "Intel Iris Xe (GPU integrada, WebGPU)",
        "runtime_family": "Navegador (Chrome 158)",
        "transfer_semantics": "Explícita CPU→GPU (writeBuffer medido por separado)",
    },
    "tfjs-webgpu": {
        "display_name": "TensorFlow.js WebGPU",
        "short_name": "TF.js WebGPU",
        "backend": "webgpu",
        "device_category": "GPU",
        "device": "Intel Iris Xe (GPU integrada, WebGPU)",
        "runtime_family": "Navegador (Chrome 158)",
        "transfer_semantics": "Diferida (acoplada al primer kernel dentro de training_time_ms; no expuesta por separado)",
    },
    "tfjs-webgl": {
        "display_name": "TensorFlow.js WebGL",
        "short_name": "TF.js WebGL",
        "backend": "webgl",
        "device_category": "GPU",
        "device": "Intel Iris Xe (GPU integrada, WebGL2/ANGLE)",
        "runtime_family": "Navegador (Chrome 158)",
        "transfer_semantics": "Diferida en texturas WebGL (acoplada a training_time_ms; no expuesta por separado)",
    },
    "tfjs-cpu": {
        "display_name": "TensorFlow.js CPU",
        "short_name": "TF.js CPU",
        "backend": "cpu",
        "device_category": "CPU",
        "device": "Intel Core i5-1334U (hilo principal JS)",
        "runtime_family": "Navegador (Chrome 158)",
        "transfer_semantics": "No aplica (opera en RAM del hilo principal de JavaScript)",
    },
    "tf-python-cpu": {
        "display_name": "TensorFlow Python CPU (oneDNN)",
        "short_name": "TF Python CPU",
        "backend": "tensorflow-cpu-onednn",
        "device_category": "CPU",
        "device": "Intel Core i5-1334U (/CPU:0, oneDNN multi-hilo)",
        "runtime_family": "Nativo (Python 3.12.10)",
        "transfer_semantics": "No aplica (opera directamente en RAM de CPU sin bus discreto)",
    },
}

CONFIG_LOOKUP: dict[tuple[int, int, int], dict[str, Any]] = {
    (c["samples_n"], c["features_d"], c["epochs"]): c for c in CANONICAL_CONFIGS
}


def format_config_label(n: int, d: int, epochs: int) -> str:
    """Etiqueta corta legible para gráficas y tablas, p. ej. '100k×50 (50e)'."""
    if n >= 1_000_000:
        n_str = f"{n // 1_000_000}M"
    elif n >= 1_000:
        n_str = f"{n // 1_000}k"
    else:
        n_str = str(n)
    return f"{n_str}×{d} ({epochs}e)"


def _to_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if pd.isna(val):
        return False
    return str(val).strip().lower() == "true"


def _to_float_or_nan(val: Any) -> float:
    if val is None or pd.isna(val) or str(val).strip() == "":
        return float("nan")
    return float(val)


def _normalize_stage5(df5: pd.DataFrame) -> pd.DataFrame:
    meta = IMPLEMENTATION_META["webgpu-native"]
    rows: list[dict[str, Any]] = []
    for idx, r in df5.iterrows():
        n = int(r["samples_n"])
        d = int(r["features_d"])
        e = int(r["epochs"])
        run_type = str(r["run_type"]).strip().lower()
        cfg_match = CONFIG_LOOKUP.get((n, d, e))
        # En Etapa 5 las configuraciones con sigma=0 o single no forman parte de la matriz controlada de 12 configs de Etapas 6-7
        in_controlled = False
        rows.append(
            {
                "record_uid": f"S5_{idx:04d}",
                "experiment_id": str(r["experiment_id"]),
                "stage": "Etapa 5",
                "stage_num": 5,
                "in_controlled_comparison": in_controlled,
                "config_index": cfg_match["config_index"] if (cfg_match and abs(float(r["noise_std"]) - 0.1) < 1e-9 and run_type != "single") else np.nan,
                "config_code": cfg_match["config_code"] if (cfg_match and abs(float(r["noise_std"]) - 0.1) < 1e-9 and run_type != "single") else "S5-ONLY",
                "config_label": format_config_label(n, d, e),
                "timestamp_iso": str(r["timestamp_iso"]),
                "implementation_id": "webgpu-native",
                "implementation": meta["display_name"],
                "implementation_short": meta["short_name"],
                "backend": meta["backend"],
                "device_category": meta["device_category"],
                "device": meta["device"],
                "samples_n": n,
                "features_d": d,
                "epochs": e,
                "learning_rate": float(r["learning_rate"]),
                "noise_std": float(r["noise_std"]),
                "seed": int(r["seed"]),
                "run_type": run_type,
                "is_warmup": run_type == "warmup",
                "repetition_number": int(r["repetition_number"]),
                "converged": _to_bool(r["converged"]),
                "mse": _to_float_or_nan(r["mse"]),
                "r2": _to_float_or_nan(r["r2"]),
                "intercept_estimated": np.nan,
                "intercept_true": np.nan,
                "max_coef_error_vs_true": _to_float_or_nan(r["max_coef_error"]),
                "mae_coef_error_vs_true": _to_float_or_nan(r["mae_coef_error"]),
                "max_coef_diff_vs_webgpu": np.nan,
                "max_pred_diff_vs_webgpu": np.nan,
                "max_coef_diff_vs_numpy_f64": np.nan,
                "max_pred_diff_vs_numpy_f64": np.nan,
                "init_time_ms": _to_float_or_nan(r["init_time_ms"]),
                "data_prep_time_ms": np.nan,
                "transfer_time_ms": _to_float_or_nan(r["transfer_time_ms"]),
                "training_time_ms": _to_float_or_nan(r["gpu_execution_time_ms"]),
                "gpu_timestamp_ms": _to_float_or_nan(r["gpu_timestamp_ms"]),
                "readback_time_ms": _to_float_or_nan(r["readback_time_ms"]),
                "total_time_ms": _to_float_or_nan(r["total_time_ms"]),
                "wall_clock_total_ms": _to_float_or_nan(r["wall_clock_total_ms"]),
                "cold_compile_or_trace_ms": _to_float_or_nan(r["cold_pipeline_compile_ms"]),
                "tensor_count_delta": np.nan,
                "tensor_bytes_delta": np.nan,
                "hardware": f"Intel Core i5-1334U ({int(r['hardware_concurrency'])} hilos) / Intel Iris Xe ({r['gpu_architecture']})",
                "runtime_env": f"Chrome 158 ({r['user_agent']})",
                "framework_version": "WebGPU WGSL nativo (Vite 8.3.8 / TS 7.0.2)",
                "transfer_semantics": meta["transfer_semantics"],
                "phase_comparability_note": "Fase A (init), B (transferencia explícita CPU→GPU), C (cómputo GPU host), C_ts (GPUQuerySet separado), D (readback), E (total A+B+C+D). Etapa 5 incluye series exploratorias con σ=0 y corridas single.",
            }
        )
    return pd.DataFrame(rows)


def _normalize_stage6(df6: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for idx, r in df6.iterrows():
        impl_id = str(r["implementation_id"]).strip()
        meta = IMPLEMENTATION_META[impl_id]
        n = int(r["samples_n"])
        d = int(r["features_d"])
        e = int(r["epochs"])
        cfg = CONFIG_LOOKUP[(n, d, e)]
        run_type = str(r["run_type"]).strip().lower()
        is_warmup = run_type == "warmup"
        # NOTA DE AUDITORÍA: en Etapa 6, comparisonCsvExport.ts escribe la equivalencia
        # calculada sobre las repeticiones medidas en todas las filas del grupo (incluido warmup).
        # Para la fila 180 (warmup no convergente de tfjs-webgl), limpiamos diff_vs_webgpu en el
        # campo normalizado de warm-up para no propagar una equivalencia de repeticiones medidas a
        # un warm-up divergente, preservando el CSV fuente intacto.
        converged = _to_bool(r["converged"])
        coef_diff_wg = _to_float_or_nan(r["max_coef_diff_vs_webgpu"])
        pred_diff_wg = _to_float_or_nan(r["max_pred_diff_vs_webgpu"])
        if is_warmup and not converged:
            coef_diff_wg = float("nan")
            pred_diff_wg = float("nan")

        if impl_id == "webgpu-native":
            fw_ver = "WebGPU WGSL nativo (Chrome 158)"
            phase_note = "WebGPU nativo: transfer_time_ms explícito (CPU→GPU) y gpu_timestamp_ms separado de training_time_ms (host). total_time_ms = init + transfer + training + readback."
        elif impl_id == "tfjs-cpu":
            fw_ver = f"TensorFlow.js {r['tfjs_version']} (cpu)"
            phase_note = "TF.js CPU: opera en RAM JS sin transferencia GPU (transfer_time_ms = NaN). total_time_ms = init + data_prep + training + readback."
        else:
            fw_ver = f"TensorFlow.js {r['tfjs_version']} ({r['backend_active']})"
            phase_note = f"TF.js {r['backend_active']}: subida diferida CPU→GPU acoplada dentro de training_time_ms (transfer_time_ms = NaN). Comparación de fase de transferencia no directa con WebGPU nativo."

        rows.append(
            {
                "record_uid": f"S6_{idx:04d}",
                "experiment_id": str(r["experiment_id"]),
                "stage": "Etapa 6",
                "stage_num": 6,
                "in_controlled_comparison": True,
                "config_index": cfg["config_index"],
                "config_code": cfg["config_code"],
                "config_label": format_config_label(n, d, e),
                "timestamp_iso": str(r["timestamp_iso"]),
                "implementation_id": impl_id,
                "implementation": meta["display_name"],
                "implementation_short": meta["short_name"],
                "backend": str(r["backend_active"]).strip(),
                "device_category": meta["device_category"],
                "device": meta["device"],
                "samples_n": n,
                "features_d": d,
                "epochs": e,
                "learning_rate": float(r["learning_rate"]),
                "noise_std": float(r["noise_std"]),
                "seed": int(r["seed"]),
                "run_type": run_type,
                "is_warmup": is_warmup,
                "repetition_number": int(r["repetition_number"]),
                "converged": converged,
                "mse": _to_float_or_nan(r["mse"]),
                "r2": _to_float_or_nan(r["r2"]),
                "intercept_estimated": np.nan,
                "intercept_true": np.nan,
                "max_coef_error_vs_true": _to_float_or_nan(r["max_coef_error_vs_true"]),
                "mae_coef_error_vs_true": _to_float_or_nan(r["mae_coef_error_vs_true"]),
                "max_coef_diff_vs_webgpu": coef_diff_wg,
                "max_pred_diff_vs_webgpu": pred_diff_wg,
                "max_coef_diff_vs_numpy_f64": np.nan,
                "max_pred_diff_vs_numpy_f64": np.nan,
                "init_time_ms": _to_float_or_nan(r["init_time_ms"]),
                "data_prep_time_ms": _to_float_or_nan(r["data_prep_time_ms"]),
                "transfer_time_ms": _to_float_or_nan(r["transfer_time_ms"]),
                "training_time_ms": _to_float_or_nan(r["training_time_ms"]),
                "gpu_timestamp_ms": _to_float_or_nan(r["gpu_timestamp_ms"]),
                "readback_time_ms": _to_float_or_nan(r["readback_time_ms"]),
                "total_time_ms": _to_float_or_nan(r["total_time_ms"]),
                "wall_clock_total_ms": _to_float_or_nan(r["wall_clock_total_ms"]),
                "cold_compile_or_trace_ms": np.nan,
                "tensor_count_delta": _to_float_or_nan(r["tensor_count_delta"]),
                "tensor_bytes_delta": _to_float_or_nan(r["tensor_bytes_delta"]),
                "hardware": f"Intel Core i5-1334U ({int(r['hardware_concurrency'])} hilos) / Intel Iris Xe ({r['hardware_gpu_architecture']})",
                "runtime_env": f"Chrome 158 ({r['browser_user_agent']})",
                "framework_version": fw_ver,
                "transfer_semantics": meta["transfer_semantics"],
                "phase_comparability_note": phase_note,
            }
        )
    return pd.DataFrame(rows)


def _normalize_stage7(df7: pd.DataFrame) -> pd.DataFrame:
    meta = IMPLEMENTATION_META["tf-python-cpu"]
    rows: list[dict[str, Any]] = []
    for idx, r in df7.iterrows():
        n = int(r["samples_n"])
        d = int(r["features_d"])
        e = int(r["epochs"])
        cfg = CONFIG_LOOKUP[(n, d, e)]
        run_type = str(r["run_type"]).strip().lower()
        rows.append(
            {
                "record_uid": f"S7_{idx:04d}",
                "experiment_id": str(r["experiment_id"]),
                "stage": "Etapa 7",
                "stage_num": 7,
                "in_controlled_comparison": True,
                "config_index": int(r["config_index"]),
                "config_code": cfg["config_code"],
                "config_label": format_config_label(n, d, e),
                "timestamp_iso": str(r["timestamp_iso"]),
                "implementation_id": "tf-python-cpu",
                "implementation": meta["display_name"],
                "implementation_short": meta["short_name"],
                "backend": str(r["backend"]).strip(),
                "device_category": meta["device_category"],
                "device": f"Intel Core i5-1334U ({r['device_used']}, oneDNN)",
                "samples_n": n,
                "features_d": d,
                "epochs": e,
                "learning_rate": float(r["learning_rate"]),
                "noise_std": float(r["noise_std"]),
                "seed": int(r["seed"]),
                "run_type": run_type,
                "is_warmup": run_type == "warmup",
                "repetition_number": int(r["repetition_number"]),
                "converged": _to_bool(r["converged"]),
                "mse": _to_float_or_nan(r["mse"]),
                "r2": _to_float_or_nan(r["r2"]),
                "intercept_estimated": _to_float_or_nan(r["intercept_estimated"]),
                "intercept_true": _to_float_or_nan(r["intercept_true"]),
                "max_coef_error_vs_true": _to_float_or_nan(r["max_coef_error_vs_true"]),
                "mae_coef_error_vs_true": _to_float_or_nan(r["mae_coef_error_vs_true"]),
                "max_coef_diff_vs_webgpu": np.nan,
                "max_pred_diff_vs_webgpu": np.nan,
                "max_coef_diff_vs_numpy_f64": _to_float_or_nan(r["max_coef_diff_vs_numpy_f64"]),
                "max_pred_diff_vs_numpy_f64": _to_float_or_nan(r["max_pred_diff_vs_numpy_f64"]),
                "init_time_ms": _to_float_or_nan(r["init_time_ms"]),
                "data_prep_time_ms": _to_float_or_nan(r["data_prep_time_ms"]),
                "transfer_time_ms": np.nan,
                "training_time_ms": _to_float_or_nan(r["training_time_ms"]),
                "gpu_timestamp_ms": np.nan,
                "readback_time_ms": _to_float_or_nan(r["readback_time_ms"]),
                "total_time_ms": _to_float_or_nan(r["total_time_ms"]),
                "wall_clock_total_ms": _to_float_or_nan(r["wall_clock_total_ms"]),
                "cold_compile_or_trace_ms": _to_float_or_nan(r["cold_graph_trace_ms"]),
                "tensor_count_delta": np.nan,
                "tensor_bytes_delta": np.nan,
                "hardware": f"Intel Core i5-1334U ({int(r['cpu_logical_cores'])} hilos) / CPU:0 oneDNN (sin GPU CUDA)",
                "runtime_env": f"Python {r['python_version']} / {r['platform_os']}",
                "framework_version": f"TensorFlow {r['tensorflow_version']} (CPU oneDNN)",
                "transfer_semantics": meta["transfer_semantics"],
                "phase_comparability_note": "TF Python CPU: opera en RAM sin transferencia CPU→GPU (transfer_time_ms = NaN). En C01 warm-up incluye trazado en frío de @tf.function. total_time_ms = init + data_prep + training + readback.",
            }
        )
    return pd.DataFrame(rows)


def build_normalized_datasets(
    source_bundle: dict[str, Any] | None = None,
    output_dir: Path | None = None,
) -> dict[str, pd.DataFrame]:
    """Construye los datasets normalizados (346 totales y 276 de comparación controlada)."""
    if source_bundle is None:
        source_bundle = load_and_audit_sources()

    norm_s5 = _normalize_stage5(source_bundle["df_stage5"])
    norm_s6 = _normalize_stage6(source_bundle["df_stage6"])
    norm_s7 = _normalize_stage7(source_bundle["df_stage7"])

    df_all = pd.concat([norm_s5, norm_s6, norm_s7], ignore_index=True)
    df_comparison = df_all[df_all["in_controlled_comparison"]].copy().reset_index(drop=True)
    df_measured = df_comparison[~df_comparison["is_warmup"]].copy().reset_index(drop=True)
    df_warmups = df_comparison[df_comparison["is_warmup"]].copy().reset_index(drop=True)

    # Verificación estricta de conteos
    assert len(df_all) == 346, f"Se esperaban 346 filas normalizadas, se obtuvieron {len(df_all)}"
    assert len(df_comparison) == 276, f"Se esperaban 276 filas de comparación (216+60), se obtuvieron {len(df_comparison)}"
    assert len(df_measured) == 222, f"Se esperaban 222 repeticiones medidas (174+48), se obtuvieron {len(df_measured)}"
    assert len(df_warmups) == 54, f"Se esperaban 54 warm-ups (42+12), se obtuvieron {len(df_warmups)}"

    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        df_all.to_csv(output_dir / "normalized_all_runs.csv", index=False, encoding="utf-8-sig")
        df_comparison.to_csv(output_dir / "normalized_comparison_runs.csv", index=False, encoding="utf-8-sig")

    return {
        "all_runs": df_all,
        "comparison_runs": df_comparison,
        "measured_runs": df_measured,
        "warmup_runs": df_warmups,
        "stage5_runs": norm_s5,
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    res = build_normalized_datasets(output_dir=root / "analysis" / "results")
    for k, df in res.items():
        print(f"{k}: {len(df)} filas × {len(df.columns)} columnas")
