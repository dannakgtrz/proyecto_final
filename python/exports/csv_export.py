"""Exportación de resultados de TensorFlow Python a CSV, JSON de configuración e informe MD."""

from __future__ import annotations

import csv
import json
import os
import platform
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from python.benchmarking.benchmark_runner import ConfigBenchmarkSummary, PythonRunRecord
from python.models.linear_regression_tf import TensorFlowDeviceReport

PYTHON_CSV_HEADERS = [
    "stage",
    "experiment_id",
    "stage6_experiment_id",
    "config_index",
    "timestamp_iso",
    "implementation",
    "implementation_id",
    "backend",
    "device_used",
    "device_type",
    "loss_mode",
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
    "rmse",
    "r2",
    "intercept_estimated",
    "intercept_true",
    "max_coef_error_vs_true",
    "mae_coef_error_vs_true",
    "residual_mean",
    "residual_std",
    "converged",
    "mse_diff_vs_stage6_webgpu",
    "r2_diff_vs_stage6_webgpu",
    "max_coef_diff_vs_numpy_f64",
    "max_pred_diff_vs_numpy_f64",
    "init_time_ms",
    "graph_traced_cold",
    "cold_graph_trace_ms",
    "data_prep_time_ms",
    "transfer_time_ms",
    "training_time_ms",
    "readback_time_ms",
    "total_time_ms",
    "wall_clock_total_ms",
    "python_version",
    "tensorflow_version",
    "cpu_logical_cores",
    "platform_os",
]


def _fmt_float(val: Optional[float], digits: int = 4) -> str:
    if val is None:
        return ""
    return f"{val:.{digits}f}"


def _fmt_metric(val: Optional[float]) -> str:
    if val is None:
        return ""
    if val == 0.0:
        return "0"
    if abs(val) < 1e-4 or abs(val) >= 1e6:
        return f"{val:.6e}"
    return f"{val:.8f}"


def export_python_results_csv(
    summaries: list[ConfigBenchmarkSummary],
    device_report: TensorFlowDeviceReport,
    output_path: Path,
) -> int:
    """Exporta todas las corridas reales de TensorFlow Python a CSV (UTF-8 con BOM)."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    logical_cores = os.cpu_count() or 0
    rows_written = 0

    with output_path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(PYTHON_CSV_HEADERS)

        for summary in summaries:
            if summary.status != "ok":
                continue
            records: list[PythonRunRecord] = []
            if summary.warmup_record is not None:
                records.append(summary.warmup_record)
            records.extend(summary.measured_records)

            for rec in records:
                t = rec.timings.timings
                m = rec.metrics
                ref_eq = rec.numpy_ref_equivalence
                writer.writerow(
                    [
                        "stage7",
                        rec.experiment_id,
                        rec.stage6_experiment_id,
                        rec.config_index,
                        rec.timestamp_iso,
                        rec.implementation,
                        rec.implementation_id,
                        rec.backend,
                        rec.device_used,
                        rec.device_type,
                        rec.loss_mode,
                        rec.sample_count,
                        rec.feature_count,
                        rec.epochs,
                        rec.learning_rate,
                        rec.noise_std,
                        rec.seed,
                        rec.run_type,
                        rec.repetition_number,
                        str(rec.is_outlier_total_ms).lower(),
                        _fmt_metric(m.mse),
                        _fmt_metric(m.rmse),
                        f"{m.r2:.8f}",
                        f"{m.intercept_estimated:.8f}",
                        f"{m.intercept_true:.8f}",
                        _fmt_metric(m.max_coef_error_vs_true),
                        _fmt_metric(m.mae_coef_error_vs_true),
                        _fmt_metric(m.residual_mean),
                        _fmt_metric(m.residual_std),
                        str(m.converged).lower(),
                        _fmt_metric(rec.mse_diff_vs_stage6_webgpu),
                        _fmt_metric(rec.r2_diff_vs_stage6_webgpu),
                        _fmt_metric(ref_eq.max_coef_diff) if ref_eq else "",
                        _fmt_metric(ref_eq.max_prediction_diff) if ref_eq else "",
                        _fmt_float(t.init_time_ms),
                        str(t.graph_traced_cold).lower(),
                        _fmt_float(t.cold_graph_trace_ms),
                        _fmt_float(t.data_prep_time_ms),
                        _fmt_float(t.transfer_time_ms),
                        _fmt_float(t.training_time_ms),
                        _fmt_float(t.readback_time_ms),
                        _fmt_float(t.total_time_ms),
                        _fmt_float(t.wall_clock_total_ms),
                        device_report.python_version,
                        device_report.tensorflow_version,
                        logical_cores,
                        device_report.platform_info,
                    ]
                )
                rows_written += 1

    return rows_written


def export_experiment_config_json(
    summaries: list[ConfigBenchmarkSummary],
    device_report: TensorFlowDeviceReport,
    stage5_csv: Path,
    stage6_csv: Path,
    output_path: Path,
) -> None:
    """Guarda el manifiesto JSON reproducible de la campaña experimental de la Etapa 7."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    import matplotlib
    import numpy
    import pandas
    import sklearn

    payload = {
        "generated_at_iso": datetime.now(timezone.utc).isoformat(),
        "stage": "Etapa 7 - TensorFlow Python y comparación integrada",
        "environment": {
            "python_version": device_report.python_version,
            "tensorflow_version": device_report.tensorflow_version,
            "numpy_version": numpy.__version__,
            "pandas_version": pandas.__version__,
            "matplotlib_version": matplotlib.__version__,
            "scikit_learn_version": sklearn.__version__,
            "platform": device_report.platform_info,
            "machine": platform.machine(),
            "cpu_logical_cores": os.cpu_count(),
            "built_with_cuda": device_report.built_with_cuda,
            "onednn_enabled": device_report.onednn_enabled,
            "physical_cpus": device_report.physical_cpus,
            "physical_gpus": device_report.physical_gpus,
            "selected_device": device_report.selected_device,
            "device_type": device_report.device_type,
            "gpu_unavailable_reason": device_report.gpu_unavailable_reason,
        },
        "source_csv_references": {
            "stage5_csv": str(stage5_csv),
            "stage6_csv": str(stage6_csv),
        },
        "loss_equivalence_note": (
            "Se utilizó el gradiente exacto de MSE = (1/N) Σ (ŷ - y)² (factor 2/N) con α = 0.1 "
            "para mantener equivalencia 1:1 época a época con WebGPU nativo (Etapa 5) y TensorFlow.js (Etapa 6)."
        ),
        "configurations": [
            {
                "config_index": s.config.config_index,
                "experiment_id": s.experiment_id,
                "stage6_experiment_id": s.config.stage6_experiment_id,
                "status": s.status,
                "error_message": s.error_message,
                "sample_count": s.config.sample_count,
                "feature_count": s.config.feature_count,
                "epochs": s.config.epochs,
                "learning_rate": s.config.learning_rate,
                "noise_std": s.config.noise_std,
                "seed": s.config.seed,
                "repetitions": s.config.repetitions,
                "dataset_generation_ms": round(s.dataset_generation_ms, 4),
                "is_consistent": s.is_consistent,
                "max_mse_spread": s.max_mse_spread,
                "max_coef_spread": s.max_coef_spread,
                "first_run_vs_median_ratio": s.first_run_vs_median_ratio,
                "stats_train_ms": asdict(s.stats_train) if s.stats_train else None,
                "stats_total_ms": asdict(s.stats_total) if s.stats_total else None,
            }
            for s in summaries
        ],
    }

    output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def export_markdown_report(
    summaries: list[ConfigBenchmarkSummary],
    device_report: TensorFlowDeviceReport,
    consolidated_summary_rows: list[dict],
    output_path: Path,
) -> None:
    """Genera el informe Markdown trazable de resultados reales en python/results/."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = [
        "# Informe de Resultados Experimentales — Etapa 7 (TensorFlow Python vs. WebGPU y TensorFlow.js)",
        "",
        f"- **Fecha de generación (UTC):** `{datetime.now(timezone.utc).isoformat()}`",
        f"- **Python:** `{device_report.python_version}` | **TensorFlow:** `{device_report.tensorflow_version}`",
        f"- **Dispositivo utilizado:** `{device_report.selected_device}` (`{device_report.device_type}`, oneDNN=`{device_report.onednn_enabled}`, CUDA=`{device_report.built_with_cuda}`)",
        f"- **Nota GPU Windows:** {device_report.gpu_unavailable_reason or 'GPU disponible'}",
        "",
        "## 1. Resultados medidos de TensorFlow Python (12 configuraciones)",
        "",
        "| # | N | D | Épocas | Rep. | MSE | R² | ΔMSE vs WebGPU | Prep med (ms) | Entren. med (ms) | Total med / media ± DE (ms) | Warm-up (ms) | Atípicos IQR |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]

    for s in summaries:
        c = s.config
        if s.status != "ok" or not s.measured_records or not s.stats_total or not s.stats_train:
            lines.append(
                f"| {c.config_index} | {c.sample_count:,} | {c.feature_count} | {c.epochs} | {c.repetitions} | — | — | — | — | — | *{s.status}: {s.error_message}* | — | — |"
            )
            continue
        last = s.measured_records[-1]
        wu_tot = s.warmup_record.timings.timings.total_time_ms if s.warmup_record else 0.0
        outliers = (
            f"Rep. {', '.join(map(str, s.stats_total.outlier_repetitions))}"
            if s.stats_total.outlier_repetitions
            else ("Req. >= 4" if s.stats_total.count < 4 else "Ninguno")
        )
        dmse = (
            f"{last.mse_diff_vs_stage6_webgpu:.2e}"
            if last.mse_diff_vs_stage6_webgpu is not None
            else "—"
        )
        lines.append(
            f"| {c.config_index} | {c.sample_count:,} | {c.feature_count} | {c.epochs} | {c.repetitions} | "
            f"`{last.metrics.mse:.6f}` | `{last.metrics.r2:.6f}` | `{dmse}` | "
            f"{s.stats_prep.median:.2f} | **{s.stats_train.median:.2f}** | "
            f"**{s.stats_total.median:.2f}** / {s.stats_total.mean:.2f} ± {s.stats_total.std_dev:.2f} | "
            f"{wu_tot:.2f} | {outliers} |"
        )

    lines.extend(
        [
            "",
            "## 2. Comparación consolidada de medianas de tiempo total (ms) — Etapas 6 y 7",
            "",
            "| N | D | Ép. | WebGPU nativo (GPU) | TF.js WebGPU (GPU) | TF.js WebGL (GPU) | TF.js CPU (CPU) | TF Python (CPU oneDNN) |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )

    # Agrupar consolidated_summary_rows por (N, D, E)
    by_cfg: dict[tuple[int, int, int], dict[str, dict]] = {}
    cfg_order: list[tuple[int, int, int]] = []
    for row in consolidated_summary_rows:
        if row["stage"] not in ("stage6", "stage7"):
            continue
        key = (int(row["samples_n"]), int(row["features_d"]), int(row["epochs"]))
        if key not in by_cfg:
            by_cfg[key] = {}
            cfg_order.append(key)
        by_cfg[key][row["implementation_id"]] = row

    def _cell(entry: Optional[dict]) -> str:
        if not entry:
            return "*Omitido*"
        if entry["status"] != "ok":
            return f"*{entry['status']}*"
        tot = float(entry["total_median_ms"])
        sp = entry.get("speedup_total_vs_webgpu", "")
        if sp and entry["implementation_id"] != "webgpu-native":
            return f"**{tot:.2f}** ({float(sp):.2f}×)"
        return f"**{tot:.2f}**"

    for key in cfg_order:
        n, d, e = key
        m = by_cfg[key]
        lines.append(
            f"| {n:,} | {d} | {e} | "
            f"{_cell(m.get('webgpu-native'))} | "
            f"{_cell(m.get('tfjs-webgpu'))} | "
            f"{_cell(m.get('tfjs-webgl'))} | "
            f"{_cell(m.get('tfjs-cpu'))} | "
            f"{_cell(m.get('tf-python-cpu') or m.get('tf-python-gpu'))} |"
        )

    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
