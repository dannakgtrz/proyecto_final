"""Consolidación trazable de resultados experimentales de las Etapas 5, 6 y 7.

Lee los CSV originales de la Etapa 5 y Etapa 6 en modo solo lectura (sin alterarlos)
y los integra con el CSV de TensorFlow Python (Etapa 7) en dos salidas limpias:
  1. `consolidated_all_runs_stages5_6_7.csv` (todas las corridas individuales).
  2. `consolidated_summary_comparison.csv` (resumen estadístico por configuración e implementación).
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Optional

from python.benchmarking.experiment_stats import compute_summary_stats

HARDWARE_SUMMARY = "Intel Core i5-1334U (10C/12T), Intel Iris Xe (gen-12lp), 16 GB RAM, Windows 11"

ALL_RUNS_HEADERS = [
    "stage",
    "experiment_id",
    "timestamp_iso",
    "implementation",
    "implementation_id",
    "backend",
    "device_category",
    "device_detail",
    "samples_n",
    "features_d",
    "epochs",
    "learning_rate",
    "noise_std",
    "seed",
    "run_type",
    "repetition_number",
    "is_outlier_total_ms",
    "mse",
    "r2",
    "init_time_ms",
    "data_prep_time_ms",
    "transfer_time_ms",
    "training_time_ms",
    "gpu_timestamp_ms",
    "readback_time_ms",
    "total_time_ms",
    "hardware",
    "software_version",
]

SUMMARY_HEADERS = [
    "stage",
    "samples_n",
    "features_d",
    "epochs",
    "learning_rate",
    "noise_std",
    "seed",
    "implementation",
    "implementation_id",
    "backend",
    "device_category",
    "device_detail",
    "status",
    "repetitions",
    "mse",
    "r2",
    "train_mean_ms",
    "train_median_ms",
    "train_std_ms",
    "total_mean_ms",
    "total_median_ms",
    "total_std_ms",
    "warmup_total_ms",
    "outliers_iqr_total",
    "speedup_train_vs_webgpu",
    "speedup_total_vs_webgpu",
    "hardware",
    "software_version",
]


def _safe_float(val: str) -> Optional[float]:
    val = (val or "").strip()
    if not val:
        return None
    try:
        return float(val)
    except ValueError:
        return None


def _fmt_opt(val: Optional[float], digits: int = 4) -> str:
    if val is None:
        return ""
    return f"{val:.{digits}f}"


def _read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def consolidate_all_stages(
    stage5_csv: Path,
    stage6_csv: Path,
    stage7_csv: Path,
    out_all_runs_csv: Path,
    out_summary_csv: Path,
) -> tuple[list[dict], list[dict]]:
    """Consolida Etapas 5, 6 y 7 sin modificar los archivos CSV de origen."""
    unified_runs: list[dict] = []

    # 1. Etapa 5 (WebGPU nativo validación y escalamiento)
    if stage5_csv.exists():
        for r in _read_csv_rows(stage5_csv):
            unified_runs.append(
                {
                    "stage": "stage5",
                    "experiment_id": r["experiment_id"],
                    "timestamp_iso": r["timestamp_iso"],
                    "implementation": "WebGPU nativo (Etapa 5)",
                    "implementation_id": "webgpu-native-s5",
                    "backend": "webgpu (WGSL)",
                    "device_category": "GPU",
                    "device_detail": f"{r.get('gpu_vendor', '')} {r.get('gpu_architecture', '')}".strip() or "GPU WebGPU",
                    "samples_n": int(r["samples_n"]),
                    "features_d": int(r["features_d"]),
                    "epochs": int(r["epochs"]),
                    "learning_rate": float(r["learning_rate"]),
                    "noise_std": float(r["noise_std"]),
                    "seed": int(r["seed"]),
                    "run_type": r["run_type"],
                    "repetition_number": int(r["repetition_number"]),
                    "is_outlier_total_ms": r["is_outlier_total_ms"],
                    "mse": r["mse"],
                    "r2": r["r2"],
                    "init_time_ms": r["init_time_ms"],
                    "data_prep_time_ms": "0.0000",
                    "transfer_time_ms": r["transfer_time_ms"],
                    "training_time_ms": r["gpu_execution_time_ms"],
                    "gpu_timestamp_ms": r.get("gpu_timestamp_ms", ""),
                    "readback_time_ms": r["readback_time_ms"],
                    "total_time_ms": r["total_time_ms"],
                    "hardware": HARDWARE_SUMMARY,
                    "software_version": "Chrome 158 / WebGPU WGSL",
                }
            )

    # 2. Etapa 6 (WebGPU nativo vs TensorFlow.js CPU/WebGL/WebGPU)
    if stage6_csv.exists():
        for r in _read_csv_rows(stage6_csv):
            impl_id = r["implementation_id"]
            is_cpu = impl_id == "tfjs-cpu"
            device_cat = "CPU" if is_cpu else "GPU"
            device_det = (
                "JS Main Thread CPU"
                if is_cpu
                else f"{r.get('hardware_gpu_vendor', '')} {r.get('hardware_gpu_architecture', '')}".strip() or "GPU Browser"
            )
            sw_ver = (
                "Chrome 158 / WebGPU WGSL"
                if impl_id == "webgpu-native"
                else f"Chrome 158 / TensorFlow.js {r.get('tfjs_version', '4.22.0')}"
            )
            unified_runs.append(
                {
                    "stage": "stage6",
                    "experiment_id": r["experiment_id"],
                    "timestamp_iso": r["timestamp_iso"],
                    "implementation": r["implementation"],
                    "implementation_id": impl_id,
                    "backend": r["backend_active"],
                    "device_category": device_cat,
                    "device_detail": device_det,
                    "samples_n": int(r["samples_n"]),
                    "features_d": int(r["features_d"]),
                    "epochs": int(r["epochs"]),
                    "learning_rate": float(r["learning_rate"]),
                    "noise_std": float(r["noise_std"]),
                    "seed": int(r["seed"]),
                    "run_type": r["run_type"],
                    "repetition_number": int(r["repetition_number"]),
                    "is_outlier_total_ms": r["is_outlier_total_ms"],
                    "mse": r["mse"],
                    "r2": r["r2"],
                    "init_time_ms": r["init_time_ms"],
                    "data_prep_time_ms": r["data_prep_time_ms"],
                    "transfer_time_ms": r["transfer_time_ms"],
                    "training_time_ms": r["training_time_ms"],
                    "gpu_timestamp_ms": r.get("gpu_timestamp_ms", ""),
                    "readback_time_ms": r["readback_time_ms"],
                    "total_time_ms": r["total_time_ms"],
                    "hardware": HARDWARE_SUMMARY,
                    "software_version": sw_ver,
                }
            )

    # 3. Etapa 7 (TensorFlow Python)
    if stage7_csv.exists():
        for r in _read_csv_rows(stage7_csv):
            unified_runs.append(
                {
                    "stage": "stage7",
                    "experiment_id": r["experiment_id"],
                    "timestamp_iso": r["timestamp_iso"],
                    "implementation": r["implementation"],
                    "implementation_id": r["implementation_id"],
                    "backend": r["backend"],
                    "device_category": r["device_type"],
                    "device_detail": f"{r['device_used']} ({r['cpu_logical_cores']} hilos)",
                    "samples_n": int(r["samples_n"]),
                    "features_d": int(r["features_d"]),
                    "epochs": int(r["epochs"]),
                    "learning_rate": float(r["learning_rate"]),
                    "noise_std": float(r["noise_std"]),
                    "seed": int(r["seed"]),
                    "run_type": r["run_type"],
                    "repetition_number": int(r["repetition_number"]),
                    "is_outlier_total_ms": r["is_outlier_total_ms"],
                    "mse": r["mse"],
                    "r2": r["r2"],
                    "init_time_ms": r["init_time_ms"],
                    "data_prep_time_ms": r["data_prep_time_ms"],
                    "transfer_time_ms": r["transfer_time_ms"],
                    "training_time_ms": r["training_time_ms"],
                    "gpu_timestamp_ms": "",
                    "readback_time_ms": r["readback_time_ms"],
                    "total_time_ms": r["total_time_ms"],
                    "hardware": HARDWARE_SUMMARY,
                    "software_version": f"Python {r['python_version']} / TensorFlow {r['tensorflow_version']}",
                }
            )

    # Escribir CSV consolidado de todas las corridas
    out_all_runs_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_all_runs_csv.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=ALL_RUNS_HEADERS)
        writer.writeheader()
        writer.writerows(unified_runs)

    # Construir tabla resumen por (stage, N, D, E, lr, noise, seed, implementation_id)
    groups: dict[tuple, list[dict]] = {}
    group_order: list[tuple] = []
    for row in unified_runs:
        key = (
            row["stage"],
            row["samples_n"],
            row["features_d"],
            row["epochs"],
            row["learning_rate"],
            row["noise_std"],
            row["seed"],
            row["implementation_id"],
        )
        if key not in groups:
            groups[key] = []
            group_order.append(key)
        groups[key].append(row)

    # Referencia de WebGPU nativo por (N, D, E, noise, seed) para calcular speedup relativo
    native_ref: dict[tuple, tuple[float, float]] = {}
    for key in group_order:
        if key[0] == "stage6" and key[7] == "webgpu-native":
            reps = [r for r in groups[key] if r["run_type"] == "repetition"]
            if reps:
                tr_med = compute_summary_stats([float(r["training_time_ms"]) for r in reps]).median
                tot_med = compute_summary_stats([float(r["total_time_ms"]) for r in reps]).median
                native_ref[(key[1], key[2], key[3], key[5], key[6])] = (tr_med, tot_med)

    summary_rows: list[dict] = []
    for key in group_order:
        items = groups[key]
        reps = [r for r in items if r["run_type"] == "repetition"]
        warmups = [r for r in items if r["run_type"] == "warmup"]
        target = reps if reps else items
        first = target[-1]

        tr_stats = compute_summary_stats([float(r["training_time_ms"]) for r in target])
        tot_stats = compute_summary_stats([float(r["total_time_ms"]) for r in target])
        wu_ms = _safe_float(warmups[0]["total_time_ms"]) if warmups else None

        ref_key = (key[1], key[2], key[3], key[5], key[6])
        sp_train: Optional[float] = None
        sp_total: Optional[float] = None
        if ref_key in native_ref and key[0] in ("stage6", "stage7"):
            ref_tr, ref_tot = native_ref[ref_key]
            # Speedup de WebGPU nativo sobre esta implementación (>1 = WebGPU nativo más rápido; <1 = esta implementación más rápida)
            sp_train = tr_stats.median / ref_tr if ref_tr > 0 else None
            sp_total = tot_stats.median / ref_tot if ref_tot > 0 else None

        summary_rows.append(
            {
                "stage": first["stage"],
                "samples_n": first["samples_n"],
                "features_d": first["features_d"],
                "epochs": first["epochs"],
                "learning_rate": first["learning_rate"],
                "noise_std": first["noise_std"],
                "seed": first["seed"],
                "implementation": first["implementation"],
                "implementation_id": first["implementation_id"],
                "backend": first["backend"],
                "device_category": first["device_category"],
                "device_detail": first["device_detail"],
                "status": "ok",
                "repetitions": len(reps) if reps else len(target),
                "mse": first["mse"],
                "r2": first["r2"],
                "train_mean_ms": _fmt_opt(tr_stats.mean),
                "train_median_ms": _fmt_opt(tr_stats.median),
                "train_std_ms": _fmt_opt(tr_stats.std_dev),
                "total_mean_ms": _fmt_opt(tot_stats.mean),
                "total_median_ms": _fmt_opt(tot_stats.median),
                "total_std_ms": _fmt_opt(tot_stats.std_dev),
                "warmup_total_ms": _fmt_opt(wu_ms),
                "outliers_iqr_total": ";".join(map(str, tot_stats.outlier_repetitions)),
                "speedup_train_vs_webgpu": _fmt_opt(sp_train, 4),
                "speedup_total_vs_webgpu": _fmt_opt(sp_total, 4),
                "hardware": first["hardware"],
                "software_version": first["software_version"],
            }
        )

    with out_summary_csv.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=SUMMARY_HEADERS)
        writer.writeheader()
        writer.writerows(summary_rows)

    return unified_runs, summary_rows
