"""Motor de benchmarking experimental de la Etapa 7 (TensorFlow Python).

Lee las configuraciones exactas (N, D, épocas, tasa de aprendizaje, ruido, semilla y
repeticiones) directamente del CSV comparativo de la Etapa 6 sin modificarlo, ejecuta
cada configuración con protocolo warm-up + k repeticiones y verifica equivalencia
matemática y consistencia entre corridas.
"""

from __future__ import annotations

import csv
import gc
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import numpy as np

from python.benchmarking.experiment_stats import SummaryStats, compute_summary_stats
from python.benchmarking.metrics import (
    ModelMetricsSummary,
    ReferenceEquivalenceReport,
    compare_against_numpy_reference,
    compute_model_metrics,
)
from python.datasets.dataset_loader import generate_synthetic_dataset
from python.models.linear_regression_reference import numpy_gradient_descent_reference
from python.models.linear_regression_tf import (
    LossMode,
    TensorFlowDeviceReport,
    TfTrainingRunResult,
    detect_tensorflow_devices,
    run_tf_linear_regression,
)


@dataclass
class BenchmarkConfigSpec:
    """Configuración experimental trazable leída directamente de la Etapa 6."""

    config_index: int
    stage6_experiment_id: str
    sample_count: int
    feature_count: int
    epochs: int
    learning_rate: float
    noise_std: float
    seed: int
    repetitions: int
    # Métricas reales de WebGPU nativo registradas en Etapa 6 (para contraste de equivalencia)
    stage6_native_mse: Optional[float] = None
    stage6_native_r2: Optional[float] = None
    stage6_native_max_coef_err: Optional[float] = None


@dataclass
class PythonRunRecord:
    """Registro individual de una ejecución (warm-up o repetición) en TensorFlow Python."""

    experiment_id: str
    stage6_experiment_id: str
    config_index: int
    timestamp_iso: str
    implementation: str
    implementation_id: str
    backend: str
    device_used: str
    device_type: str
    loss_mode: LossMode
    sample_count: int
    feature_count: int
    epochs: int
    learning_rate: float
    noise_std: float
    seed: int
    run_type: str  # "warmup" | "repetition"
    repetition_number: int
    is_outlier_total_ms: bool
    metrics: ModelMetricsSummary
    timings: TfTrainingRunResult
    mse_diff_vs_stage6_webgpu: Optional[float]
    r2_diff_vs_stage6_webgpu: Optional[float]
    numpy_ref_equivalence: Optional[ReferenceEquivalenceReport]


@dataclass
class ConfigBenchmarkSummary:
    """Resumen completo de una configuración ejecutada en TensorFlow Python."""

    config: BenchmarkConfigSpec
    experiment_id: str
    status: str  # "ok" | "skipped" | "failed"
    error_message: Optional[str]
    dataset_generation_ms: float
    warmup_record: Optional[PythonRunRecord]
    measured_records: list[PythonRunRecord]
    stats_init: Optional[SummaryStats]
    stats_prep: Optional[SummaryStats]
    stats_transfer: Optional[SummaryStats]
    stats_train: Optional[SummaryStats]
    stats_readback: Optional[SummaryStats]
    stats_total: Optional[SummaryStats]
    max_mse_spread: float
    max_r2_spread: float
    max_coef_spread: float
    is_consistent: bool
    first_run_vs_median_ratio: Optional[float]


def load_configs_from_stage6_csv(stage6_csv_path: Path) -> list[BenchmarkConfigSpec]:
    """Extrae exactamente las configuraciones (N, D, épocas, repeticiones) del CSV de Etapa 6."""
    if not stage6_csv_path.exists():
        raise FileNotFoundError(f"No se encontró el CSV de la Etapa 6: {stage6_csv_path}")

    order: list[str] = []
    meta: dict[str, dict] = {}
    reps_per_exp: dict[str, dict[str, int]] = {}

    with stage6_csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            exp_id = row["experiment_id"]
            if exp_id not in meta:
                order.append(exp_id)
                meta[exp_id] = {
                    "N": int(row["samples_n"]),
                    "D": int(row["features_d"]),
                    "E": int(row["epochs"]),
                    "lr": float(row["learning_rate"]),
                    "noise": float(row["noise_std"]),
                    "seed": int(row["seed"]),
                    "native_mse": None,
                    "native_r2": None,
                    "native_coef_err": None,
                }
                reps_per_exp[exp_id] = {}

            impl = row["implementation_id"]
            if row["run_type"] == "repetition":
                reps_per_exp[exp_id][impl] = reps_per_exp[exp_id].get(impl, 0) + 1
                if impl == "webgpu-native":
                    meta[exp_id]["native_mse"] = float(row["mse"])
                    meta[exp_id]["native_r2"] = float(row["r2"])
                    meta[exp_id]["native_coef_err"] = float(row["max_coef_error_vs_true"])

    specs: list[BenchmarkConfigSpec] = []
    for idx, exp_id in enumerate(order, start=1):
        m = meta[exp_id]
        rep_counts = reps_per_exp[exp_id]
        reps = rep_counts.get("webgpu-native") or max(rep_counts.values(), default=3)
        specs.append(
            BenchmarkConfigSpec(
                config_index=idx,
                stage6_experiment_id=exp_id,
                sample_count=m["N"],
                feature_count=m["D"],
                epochs=m["E"],
                learning_rate=m["lr"],
                noise_std=m["noise"],
                seed=m["seed"],
                repetitions=reps,
                stage6_native_mse=m["native_mse"],
                stage6_native_r2=m["native_r2"],
                stage6_native_max_coef_err=m["native_coef_err"],
            )
        )
    return specs


def run_benchmark_campaign(
    configs: list[BenchmarkConfigSpec],
    device_report: Optional[TensorFlowDeviceReport] = None,
    loss_mode: LossMode = "mse",
    verify_numpy_ref_max_elements: int = 2_000_000,
) -> tuple[TensorFlowDeviceReport, list[ConfigBenchmarkSummary]]:
    """Ejecuta la campaña experimental completa en TensorFlow Python con protocolo riguroso."""
    report = device_report or detect_tensorflow_devices()
    impl_id = "tf-python-gpu" if report.device_type == "GPU" else "tf-python-cpu"
    backend_label = "gpu" if report.device_type == "GPU" else (
        "cpu (oneDNN)" if report.onednn_enabled else "cpu"
    )
    summaries: list[ConfigBenchmarkSummary] = []

    for cfg in configs:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        exp_id = f"py_N{cfg.sample_count}_D{cfg.feature_count}_E{cfg.epochs}_S{cfg.seed}_{stamp}"
        print(
            f"[Etapa 7] Config {cfg.config_index}/{len(configs)}: "
            f"N={cfg.sample_count:,}, D={cfg.feature_count}, E={cfg.epochs}, reps={cfg.repetitions}...",
            flush=True,
        )

        try:
            dataset = generate_synthetic_dataset(
                sample_count=cfg.sample_count,
                feature_count=cfg.feature_count,
                seed=cfg.seed,
                noise_std=cfg.noise_std,
            )

            # Referencia NumPy float64 cuando el tamaño lo permite de forma ágil
            numpy_ref = None
            if cfg.sample_count * cfg.feature_count <= verify_numpy_ref_max_elements:
                numpy_ref = numpy_gradient_descent_reference(
                    dataset,
                    epochs=cfg.epochs,
                    learning_rate=cfg.learning_rate,
                    loss_mode=loss_mode,
                )

            # --- Warm-up (forzando trazado en frío en la primera configuración para registrarlo) ---
            force_trace = cfg.config_index == 1
            wu_ts = datetime.now(timezone.utc).isoformat()
            wu_run = run_tf_linear_regression(
                dataset=dataset,
                epochs=cfg.epochs,
                learning_rate=cfg.learning_rate,
                device_report=report,
                loss_mode=loss_mode,
                force_retrace=force_trace,
            )
            wu_metrics = compute_model_metrics(dataset, wu_run)
            wu_ref_eq = (
                compare_against_numpy_reference(dataset, wu_run, numpy_ref)
                if numpy_ref is not None
                else None
            )
            wu_record = PythonRunRecord(
                experiment_id=exp_id,
                stage6_experiment_id=cfg.stage6_experiment_id,
                config_index=cfg.config_index,
                timestamp_iso=wu_ts,
                implementation="TensorFlow Python",
                implementation_id=impl_id,
                backend=backend_label,
                device_used=wu_run.device_used,
                device_type=wu_run.device_type,
                loss_mode=loss_mode,
                sample_count=cfg.sample_count,
                feature_count=cfg.feature_count,
                epochs=cfg.epochs,
                learning_rate=cfg.learning_rate,
                noise_std=cfg.noise_std,
                seed=cfg.seed,
                run_type="warmup",
                repetition_number=0,
                is_outlier_total_ms=False,
                metrics=wu_metrics,
                timings=wu_run,
                mse_diff_vs_stage6_webgpu=(
                    abs(wu_metrics.mse - cfg.stage6_native_mse)
                    if cfg.stage6_native_mse is not None
                    else None
                ),
                r2_diff_vs_stage6_webgpu=(
                    abs(wu_metrics.r2 - cfg.stage6_native_r2)
                    if cfg.stage6_native_r2 is not None
                    else None
                ),
                numpy_ref_equivalence=wu_ref_eq,
            )

            # --- Repeticiones medidas (1..k) ---
            measured_records: list[PythonRunRecord] = []
            for rep in range(1, cfg.repetitions + 1):
                rep_ts = datetime.now(timezone.utc).isoformat()
                rep_run = run_tf_linear_regression(
                    dataset=dataset,
                    epochs=cfg.epochs,
                    learning_rate=cfg.learning_rate,
                    device_report=report,
                    loss_mode=loss_mode,
                    force_retrace=False,
                )
                rep_metrics = compute_model_metrics(dataset, rep_run)
                rep_ref_eq = (
                    compare_against_numpy_reference(dataset, rep_run, numpy_ref)
                    if numpy_ref is not None
                    else None
                )
                measured_records.append(
                    PythonRunRecord(
                        experiment_id=exp_id,
                        stage6_experiment_id=cfg.stage6_experiment_id,
                        config_index=cfg.config_index,
                        timestamp_iso=rep_ts,
                        implementation="TensorFlow Python",
                        implementation_id=impl_id,
                        backend=backend_label,
                        device_used=rep_run.device_used,
                        device_type=rep_run.device_type,
                        loss_mode=loss_mode,
                        sample_count=cfg.sample_count,
                        feature_count=cfg.feature_count,
                        epochs=cfg.epochs,
                        learning_rate=cfg.learning_rate,
                        noise_std=cfg.noise_std,
                        seed=cfg.seed,
                        run_type="repetition",
                        repetition_number=rep,
                        is_outlier_total_ms=False,
                        metrics=rep_metrics,
                        timings=rep_run,
                        mse_diff_vs_stage6_webgpu=(
                            abs(rep_metrics.mse - cfg.stage6_native_mse)
                            if cfg.stage6_native_mse is not None
                            else None
                        ),
                        r2_diff_vs_stage6_webgpu=(
                            abs(rep_metrics.r2 - cfg.stage6_native_r2)
                            if cfg.stage6_native_r2 is not None
                            else None
                        ),
                        numpy_ref_equivalence=rep_ref_eq,
                    )
                )

            stats_init = compute_summary_stats(
                [r.timings.timings.init_time_ms for r in measured_records]
            )
            stats_prep = compute_summary_stats(
                [r.timings.timings.data_prep_time_ms for r in measured_records]
            )
            has_transfer = all(
                r.timings.timings.transfer_time_ms is not None for r in measured_records
            )
            stats_transfer = (
                compute_summary_stats(
                    [float(r.timings.timings.transfer_time_ms) for r in measured_records]
                )
                if has_transfer
                else None
            )
            stats_train = compute_summary_stats(
                [r.timings.timings.training_time_ms for r in measured_records]
            )
            stats_readback = compute_summary_stats(
                [r.timings.timings.readback_time_ms for r in measured_records]
            )
            stats_total = compute_summary_stats(
                [r.timings.timings.total_time_ms for r in measured_records]
            )

            outlier_set = set(stats_total.outlier_repetitions)
            for rec in measured_records:
                rec.is_outlier_total_ms = rec.repetition_number in outlier_set

            # Consistencia entre repeticiones
            mses = [r.metrics.mse for r in measured_records]
            r2s = [r.metrics.r2 for r in measured_records]
            coef_matrix = np.stack([r.timings.estimated_coefficients for r in measured_records])
            max_mse_spread = float(max(mses) - min(mses))
            max_r2_spread = float(max(r2s) - min(r2s))
            max_coef_spread = float(np.max(np.ptp(coef_matrix, axis=0)))
            is_consistent = (
                all(r.metrics.is_numerically_stable for r in measured_records)
                and max_mse_spread <= 1e-4
                and max_coef_spread <= 1e-4
            )
            first_ratio = (
                wu_record.timings.timings.total_time_ms / stats_total.median
                if stats_total.median > 0
                else None
            )

            dmse_val = measured_records[-1].mse_diff_vs_stage6_webgpu
            dmse_text = f"{dmse_val:.2e}" if dmse_val is not None else "N/A"
            print(
                f"   -> OK | MSE={measured_records[-1].metrics.mse:.6f} "
                f"(ΔvsWebGPU={dmse_text}) | "
                f"Train med={stats_train.median:.2f}ms | Total med={stats_total.median:.2f}ms "
                f"(media {stats_total.mean:.2f} ± {stats_total.std_dev:.2f}ms)",
                flush=True,
            )

            summaries.append(
                ConfigBenchmarkSummary(
                    config=cfg,
                    experiment_id=exp_id,
                    status="ok",
                    error_message=None,
                    dataset_generation_ms=dataset.generation_time_ms,
                    warmup_record=wu_record,
                    measured_records=measured_records,
                    stats_init=stats_init,
                    stats_prep=stats_prep,
                    stats_transfer=stats_transfer,
                    stats_train=stats_train,
                    stats_readback=stats_readback,
                    stats_total=stats_total,
                    max_mse_spread=max_mse_spread,
                    max_r2_spread=max_r2_spread,
                    max_coef_spread=max_coef_spread,
                    is_consistent=is_consistent,
                    first_run_vs_median_ratio=first_ratio,
                )
            )
            del dataset
            gc.collect()
        except Exception as exc:  # noqa: BLE001
            print(f"   -> FALLO/OMITIDO: {exc}", flush=True)
            summaries.append(
                ConfigBenchmarkSummary(
                    config=cfg,
                    experiment_id=exp_id,
                    status="failed",
                    error_message=str(exc),
                    dataset_generation_ms=0.0,
                    warmup_record=None,
                    measured_records=[],
                    stats_init=None,
                    stats_prep=None,
                    stats_transfer=None,
                    stats_train=None,
                    stats_readback=None,
                    stats_total=None,
                    max_mse_spread=0.0,
                    max_r2_spread=0.0,
                    max_coef_spread=0.0,
                    is_consistent=False,
                    first_run_vs_median_ratio=None,
                )
            )

    return report, summaries
