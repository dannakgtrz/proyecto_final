"""Punto de entrada CLI de la Etapa 7: TensorFlow Python y comparación integrada.

Uso recomendado desde C:\\proyecto_final (con el entorno virtual activado):
  python -m python.main --inspect
  python -m python.main --run-all
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from python.benchmarking.benchmark_runner import (
    load_configs_from_stage6_csv,
    run_benchmark_campaign,
)
from python.exports.consolidate_results import consolidate_all_stages
from python.exports.csv_export import (
    export_experiment_config_json,
    export_markdown_report,
    export_python_results_csv,
)
from python.models.linear_regression_tf import detect_tensorflow_devices
from python.visualizations.comparison_charts import generate_all_comparison_charts

DEFAULT_STAGE5_CSV = (
    ROOT_DIR / "results" / "webgpu_linear_regression_results_2026-12-07T22-18-56.csv"
)
DEFAULT_STAGE6_CSV = (
    ROOT_DIR / "results" / "comparison_webgpu_vs_tfjs_2026-12-08T01-32-18.csv"
)
PYTHON_RESULTS_DIR = ROOT_DIR / "python" / "results"


def print_environment_summary() -> None:
    rep = detect_tensorflow_devices()
    print("=== Inspección de Entorno TensorFlow Python (Etapa 7) ===")
    print(f"Python:           {rep.python_version}")
    print(f"TensorFlow:       {rep.tensorflow_version}")
    print(f"Plataforma:       {rep.platform_info}")
    print(f"CUDA compilado:   {rep.built_with_cuda}")
    print(f"oneDNN activo:    {rep.onednn_enabled}")
    print(f"CPUs físicas:     {rep.physical_cpus}")
    print(f"GPUs físicas:     {rep.physical_gpus}")
    print(f"Dispositivo uso:  {rep.selected_device} ({rep.device_type})")
    if rep.gpu_unavailable_reason:
        print(f"Nota GPU:         {rep.gpu_unavailable_reason}")


def run_full_pipeline(loss_mode: str = "mse") -> None:
    print_environment_summary()
    configs = load_configs_from_stage6_csv(DEFAULT_STAGE6_CSV)
    print(f"\nSe cargaron {len(configs)} configuraciones exactas desde {DEFAULT_STAGE6_CSV.name}.\n")

    device_report, summaries = run_benchmark_campaign(
        configs=configs,
        loss_mode="half_mse" if loss_mode == "half_mse" else "mse",
    )

    py_csv = PYTHON_RESULTS_DIR / "tf_python_experiments.csv"
    cfg_json = PYTHON_RESULTS_DIR / "experiment_config.json"
    all_runs_csv = PYTHON_RESULTS_DIR / "consolidated_all_runs_stages5_6_7.csv"
    summary_csv = PYTHON_RESULTS_DIR / "consolidated_summary_comparison.csv"
    md_report = PYTHON_RESULTS_DIR / "stage7_results_report.md"
    charts_dir = PYTHON_RESULTS_DIR / "charts"

    py_rows = export_python_results_csv(summaries, device_report, py_csv)
    export_experiment_config_json(
        summaries, device_report, DEFAULT_STAGE5_CSV, DEFAULT_STAGE6_CSV, cfg_json
    )
    all_runs, summary_rows = consolidate_all_stages(
        DEFAULT_STAGE5_CSV, DEFAULT_STAGE6_CSV, py_csv, all_runs_csv, summary_csv
    )
    export_markdown_report(summaries, device_report, summary_rows, md_report)
    charts = generate_all_comparison_charts(summary_csv, all_runs_csv, charts_dir)

    print("\n=== Exportaciones completadas ===")
    print(f"- CSV Python:      {py_csv} ({py_rows} filas)")
    print(f"- JSON config:     {cfg_json}")
    print(f"- CSV consolidado: {all_runs_csv} ({len(all_runs)} filas totales)")
    print(f"- CSV resumen:     {summary_csv} ({len(summary_rows)} resúmenes)")
    print(f"- Informe MD:      {md_report}")
    print(f"- Gráficas PNG:    {len(charts)} archivos en {charts_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Etapa 7: Regresión lineal en TensorFlow Python y comparación integrada."
    )
    parser.add_argument("--inspect", action="store_true", help="Muestra dispositivos y entorno.")
    parser.add_argument(
        "--run-all",
        action="store_true",
        help="Ejecuta las 12 configuraciones, consolida Etapas 5-7 y genera las 8 gráficas PNG.",
    )
    parser.add_argument(
        "--loss-mode",
        choices=["mse", "half_mse"],
        default="mse",
        help="Función de pérdida: 'mse' (2/N, equivalente 1:1 a Etapas 5-6) o 'half_mse' (1/N).",
    )
    args = parser.parse_args()

    if args.inspect and not args.run_all:
        print_environment_summary()
        return

    if args.run_all:
        run_full_pipeline(loss_mode=args.loss_mode)
        return

    parser.print_help()


if __name__ == "__main__":
    main()
