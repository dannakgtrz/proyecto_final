"""Secciones 15, 16 y 17 — Orquestador reproducible del análisis integral de la Etapa 8.

Ejecuta todo el pipeline en modo de solo lectura sobre los CSV originales de las
Etapas 5, 6 y 7, y regenera de manera determinista:
- Datasets consolidados normalizados (analysis/results/)
- 12 tablas en formato CSV y Markdown (analysis/tables/)
- 12 gráficas científicas PNG a 300 DPI (analysis/charts/)
- Configuración reproducible con versiones y huellas SHA-256 (analysis/config/analysis_config.json)
- Resúmenes estructurados JSON y reporte técnico consolidado (analysis/results/)

Uso:
    python -m analysis.scripts.generate_final_report
"""

from __future__ import annotations

import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np
import pandas as pd
import scipy
import sklearn

from analysis.scripts.breakeven_analysis import run_breakeven_analysis
from analysis.scripts.chart_generator import generate_all_charts
from analysis.scripts.descriptive_analysis import run_descriptive_analysis
from analysis.scripts.load_results import ROOT_DIR, SOURCE_FILES, compute_sha256, load_and_audit_sources
from analysis.scripts.normalize_results import build_normalized_datasets
from analysis.scripts.performance_analysis import run_performance_analysis
from analysis.scripts.scalability_analysis import run_scalability_analysis
from analysis.scripts.speedup_analysis import run_speedup_analysis
from analysis.scripts.statistical_tests import ALPHA, BOOTSTRAP_RESAMPLES, BOOTSTRAP_SEED, run_inferential_tests


def _fmt_cell(val: Any, col: str) -> str:
    if val is None or (isinstance(val, float) and np.isnan(val)) or pd.isna(val):
        if col in ("transfer_explicit_median_ms", "gpu_timestamp_median_ms", "data_prep_median_ms"):
            return "N/A"
        return "OMITIDO" if ("speedup" in col or col.startswith(("tfjs_", "webgpu_", "tf_python_"))) else "N/A"
    if isinstance(val, (bool, np.bool_)):
        return "Sí" if bool(val) else "No"
    if isinstance(val, (int, np.integer)):
        return f"{int(val):,}"
    if isinstance(val, (float, np.floating)):
        v = float(val)
        if col in ("delta_mse_vs_webgpu", "delta_r2_vs_webgpu", "mse_rep_spread", "r2_rep_spread",
                   "max_coef_diff_vs_webgpu", "max_pred_diff_vs_webgpu",
                   "max_coef_diff_vs_numpy_f64", "max_pred_diff_vs_numpy_f64"):
            return "0.000e+00" if v == 0.0 else f"{v:.3e}"
        if "mse" in col or "r2" in col or "coef_error" in col or "intercept" in col:
            return f"{v:.6f}"
        if "p_value" in col or "p_min" in col:
            return f"{v:.4f}"
        if "ns_per_est_op" in col or "gflops" in col or "alpha" in col or "rank_biserial" in col or "cliffs" in col:
            return f"{v:.3f}"
        if "pct" in col or "cv_" in col or "share" in col or "increase" in col:
            return f"{v:.2f}%"
        if "ratio" in col or "speedup" in col:
            return f"{v:.2f}×"
        return f"{v:.2f}"
    return str(val).replace("|", "\\|").replace("\n", " ")


def _df_to_markdown_table(
    df: pd.DataFrame,
    title: str,
    subtitle: str,
    columns: list[str] | None = None,
) -> str:
    sub = df[columns].copy() if columns is not None else df.copy()
    lines = [f"# {title}", "", f"> {subtitle}", ""]
    if sub.empty:
        lines.append("_Sin registros en esta tabla._")
        return "\n".join(lines) + "\n"

    headers = list(sub.columns)
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for _, row in sub.iterrows():
        cells = [_fmt_cell(row[c], c) for c in headers]
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    return "\n".join(lines)


def _export_table_pair(
    df: pd.DataFrame,
    tables_dir: Path,
    stem: str,
    title: str,
    subtitle: str,
    md_columns: list[str] | None = None,
    extra_md_appendix: str = "",
) -> dict[str, str]:
    csv_path = tables_dir / f"{stem}.csv"
    md_path = tables_dir / f"{stem}.md"
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    md_content = _df_to_markdown_table(df, title, subtitle, columns=md_columns)
    if extra_md_appendix:
        md_content += "\n" + extra_md_appendix.strip() + "\n"
    md_path.write_text(md_content, encoding="utf-8")
    return {"csv": str(csv_path), "md": str(md_path), "rows": int(len(df))}


def _build_json_safe(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): _build_json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_build_json_safe(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        v = float(obj)
        return None if (np.isnan(v) or np.isinf(v)) else v
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, float) and (np.isnan(obj) or np.isinf(obj)):
        return None
    if isinstance(obj, Path):
        return str(obj)
    return obj


def run_full_analysis_pipeline(base_dir: Path | None = None) -> dict[str, Any]:
    """Ejecuta íntegramente el análisis de la Etapa 8 y exporta todos los artefactos."""
    root = base_dir if base_dir is not None else ROOT_DIR
    analysis_dir = root / "analysis"
    charts_dir = analysis_dir / "charts"
    tables_dir = analysis_dir / "tables"
    results_dir = analysis_dir / "results"
    config_dir = analysis_dir / "config"
    for d in (charts_dir, tables_dir, results_dir, config_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Auditoría de CSV originales (huellas SHA-256 antes de correr)
    source_bundle = load_and_audit_sources()
    checksums_before = dict(source_bundle["audit"]["source_checksums"])

    # 2. Normalización
    norm = build_normalized_datasets(source_bundle=source_bundle, output_dir=results_dir)

    # 3. Descriptivo + Atípicos + Calidad matemática
    desc = run_descriptive_analysis(norm["measured_runs"], norm["stage5_runs"])

    # 4. Rendimiento (Entrenamiento, Total + Fases, Warm-up, CPU vs GPU, Omitidos/Limitaciones)
    perf = run_performance_analysis(norm["measured_runs"], norm["warmup_runs"], desc["descriptive_all_phases"])

    # 5. Speedup
    speedup = run_speedup_analysis(norm["measured_runs"])

    # 6. Escalabilidad (N y D)
    scale = run_scalability_analysis(norm["measured_runs"])

    # 7. Break-even point
    breakeven = run_breakeven_analysis(norm["measured_runs"])

    # 8. Pruebas inferenciales e IC 95%
    infer = run_inferential_tests(norm["measured_runs"])

    # 9. Exportar las 12 tablas obligatorias en CSV y Markdown (Sección 15)
    tables_manifest: dict[str, Any] = {}

    # Tabla 1: Resumen estadístico por implementación y configuración (entrenamiento y total)
    impl_sum_md = _df_to_markdown_table(
        desc["implementation_summary"],
        "Resumen Global por Implementación (Repeticiones Medidas)",
        "Unidades: ms y %. Excluye warm-ups; conserva valores atípicos Tukey IQR.",
    )
    tables_manifest["01_descriptive_stats"] = _export_table_pair(
        desc["descriptive_main"],
        tables_dir,
        "01_descriptive_stats",
        "Tabla 1. Estadísticas Descriptivas Completas por Implementación y Configuración",
        "Unidades: ms (varianza en ms², CV en %). Repeticiones medidas (excluyendo warm-ups): n=5 en C01–C03 y C05–C07; n=3 en C04 y C08–C12. Atípicos Tukey IQR conservados.",
        md_columns=[
            "config_code", "config_label", "implementation_short", "metric_key", "n_valid",
            "mean_ms", "median_ms", "std_dev_ms", "variance_ms2", "min_ms", "max_ms",
            "range_ms", "q1_ms", "q3_ms", "iqr_ms", "cv_pct", "outlier_count",
        ],
        extra_md_appendix=impl_sum_md,
    )

    # Tabla 2: Calidad matemática (MSE, R², ΔMSE, ΔR², coeficientes e intercepto)
    tables_manifest["02_mathematical_quality"] = _export_table_pair(
        desc["mathematical_quality"],
        tables_dir,
        "02_mathematical_quality",
        "Tabla 2. Comparación de Calidad Matemática y Equivalencia Numérica",
        "Unidades: MSE en unidades de y², R² adimensional, errores de coeficientes en unidades de β. Repeticiones medidas: n=5 (C01–C03, C05–C07) y n=3 (C04, C08–C12). Referencia: WebGPU Nativo (y NumPy float64 en Etapa 7 para N·D ≤ 2M).",
        md_columns=[
            "config_code", "config_label", "implementation", "n_valid", "all_converged",
            "mse_median", "r2_median", "delta_mse_vs_webgpu", "delta_r2_vs_webgpu",
            "max_coef_error_vs_true", "max_coef_diff_vs_webgpu", "max_pred_diff_vs_webgpu",
            "intercept_estimated", "max_coef_diff_vs_numpy_f64",
        ],
    )

    # Tabla 3: Tiempo de entrenamiento
    tables_manifest["03_training_time_comparison"] = _export_table_pair(
        perf["training_comparison"],
        tables_dir,
        "03_training_time_comparison",
        "Tabla 3. Comparación de Tiempo de Entrenamiento por Configuración (Mediana e IQR)",
        "Unidades: milisegundos (ms). Repeticiones medidas por celda: columna n_reps (n=5 o n=3). Celdas OMITIDO / N/A corresponden a guardias preventivas documentadas (nunca imputadas como 0).",
        md_columns=[
            "config_code", "config_label", "n_reps",
            "webgpu_native_median_ms", "webgpu_native_iqr_ms",
            "tfjs_webgpu_median_ms", "tfjs_webgl_median_ms",
            "tfjs_cpu_median_ms", "tf_python_cpu_median_ms",
            "fastest_implementation", "ratio_second_over_first",
        ],
    )

    # Tabla 4: Tiempo total + desglose de fases
    phases_md = _df_to_markdown_table(
        perf["phase_breakdown"],
        "Desglose Detallado por Fases (Mediana en ms y % sobre Total)",
        "Fases no comparables se mantienen separadas: transfer_explicit solo existe en WebGPU nativo; TF.js GPU acopla la transferencia diferida dentro de training_median_ms; CPU opera en RAM.",
        columns=[
            "config_code", "implementation", "n_valid", "init_median_ms", "data_prep_median_ms",
            "transfer_explicit_median_ms", "training_median_ms", "gpu_timestamp_median_ms",
            "readback_median_ms", "total_median_ms", "training_share_pct", "overhead_share_pct",
        ],
    )
    tables_manifest["04_total_time_comparison"] = _export_table_pair(
        perf["total_comparison"],
        tables_dir,
        "04_total_time_comparison",
        "Tabla 4. Comparación de Tiempo Total por Configuración (Comparabilidad Parcial)",
        "Unidades: milisegundos (ms). Repeticiones medidas: columna n_reps (n=5 o n=3). Nota: WebGPU nativo incluye transferencia explícita CPU→GPU por separado; TF.js GPU la acopla al entrenamiento; TF.js CPU y TF Python CPU operan en RAM.",
        md_columns=[
            "config_code", "config_label", "n_reps",
            "webgpu_native_median_ms", "tfjs_webgpu_median_ms",
            "tfjs_webgl_median_ms", "tfjs_cpu_median_ms",
            "tf_python_cpu_median_ms", "fastest_implementation", "ratio_second_over_first",
        ],
        extra_md_appendix=phases_md,
    )

    # Tabla 5: Speedup por configuración + resumen metodológico
    sp_summary_md = _df_to_markdown_table(
        speedup["speedup_summary_table"],
        "Resumen Metodológico del Speedup (Sin Promedio Aritmético Indiscriminado entre Escalas)",
        speedup["methodology_note"],
        columns=[
            "compared_implementation", "metric", "configs_comparable",
            "worst_speedup_webgpu_x", "median_speedup_x", "geometric_mean_speedup_x",
            "best_speedup_webgpu_x", "pct_configs_webgpu_faster", "pct_configs_compared_faster",
        ],
    )
    tables_manifest["05_speedup_by_config"] = _export_table_pair(
        speedup["speedup_long"],
        tables_dir,
        "05_speedup_by_config",
        "Tabla 5. Speedup respecto a WebGPU Nativo por Configuración (Speedup = T_comparada / T_WebGPU)",
        "Unidades: adimensional (×); tiempos base en ms. Speedup > 1× indica WebGPU Nativo más rápido; Speedup < 1× indica la implementación comparada más rápida. Repeticiones por celda en n_reps_webgpu y n_reps_compared.",
        md_columns=[
            "config_code", "config_label", "n_reps_webgpu", "compared_implementation",
            "status", "webgpu_train_median_ms", "compared_train_median_ms",
            "speedup_training_x", "training_advantage",
            "speedup_total_comparable_x", "total_advantage",
        ],
        extra_md_appendix=sp_summary_md,
    )

    # Tabla 6: Escalabilidad según N
    tables_manifest["06_scalability_by_n"] = _export_table_pair(
        scale["scalability_by_n_all"],
        tables_dir,
        "06_scalability_by_n",
        "Tabla 6. Escalabilidad según el Número de Muestras N",
        f"Unidades: ms, ms/época, ns/(muestra·época), ns/Op_est, GFLOP/s estimados y %. Repeticiones en n_valid. {scale['ops_formula_note']}",
        md_columns=[
            "slice_name", "implementation", "config_code", "samples_n", "features_d", "epochs",
            "n_valid", "train_median_ms", "train_ms_per_epoch", "train_ns_per_sample_epoch",
            "train_ns_per_est_op", "est_effective_gflops", "pct_increase_train_ms_per_epoch",
            "empirical_scaling_exponent_alpha",
        ],
    )

    # Tabla 7: Escalabilidad según D
    tables_manifest["07_scalability_by_d"] = _export_table_pair(
        scale["scalability_by_d_all"],
        tables_dir,
        "07_scalability_by_d",
        "Tabla 7. Escalabilidad según el Número de Características D",
        f"Unidades: ms, ms/época, ns/(muestra·época), ns/Op_est, GFLOP/s estimados y %. Repeticiones en n_valid. Serie principal N=10,000 mantiene E=100 estrictamente constantes; N=100k y N=1M normalizan a ms/época.",
        md_columns=[
            "slice_name", "implementation", "config_code", "samples_n", "features_d", "epochs",
            "n_valid", "train_median_ms", "train_ms_per_epoch", "train_ns_per_sample_epoch",
            "train_ns_per_est_op", "est_effective_gflops", "pct_increase_train_ms_per_epoch",
            "empirical_scaling_exponent_alpha",
        ],
    )

    # Tabla 8: Break-even point
    tables_manifest["08_breakeven_analysis"] = _export_table_pair(
        breakeven["breakeven_primary"],
        tables_dir,
        "08_breakeven_analysis",
        "Tabla 8. Análisis de Punto de Equilibrio (Break-Even Point) entre los Cinco Pares Obligatorios",
        "Unidades: muestras N o características D; tiempos comparados en ms (épocas constantes) o ms/época (normalizado). Mínimo de repeticiones por punto en min_n_reps. Las estimaciones interpoladas log-lineales se restringen estrictamente a intervalos medidos (sin extrapolación y nunca presentadas como medición directa).",
        md_columns=[
            "pair", "metric", "slice_label", "min_n_reps", "crossing_status",
            "bracket_interval", "direction_of_change", "interpolated_breakeven_estimate",
            "dominant_in_range",
        ],
    )

    # Tabla 9: Análisis de warm-up
    tables_manifest["09_warmup_analysis"] = _export_table_pair(
        perf["warmup_analysis"],
        tables_dir,
        "09_warmup_analysis",
        "Tabla 9. Análisis de Warm-up e Inicialización frente a Repeticiones Medidas",
        "Unidades: ms y razón adimensional (×). Cada fila compara 1 ejecución de warm-up (rep 0) frente a la mediana de n_measured_reps repeticiones posteriores (n=5 o n=3).",
        md_columns=[
            "config_code", "config_label", "implementation", "n_measured_reps",
            "warmup_converged", "warmup_init_ms", "warmup_train_ms",
            "measured_train_median_ms", "train_warmup_ratio",
            "warmup_total_ms", "measured_total_median_ms", "total_warmup_ratio",
            "total_warmup_overhead_ms",
        ],
    )

    # Tabla 10: Valores atípicos Tukey IQR
    tables_manifest["10_outliers_tukey_iqr"] = _export_table_pair(
        desc["outliers"],
        tables_dir,
        "10_outliers_tukey_iqr",
        "Tabla 10. Registro Íntegro de Valores Atípicos Detectados mediante Tukey IQR (Conservados)",
        "Unidades: ms. Criterio Tukey IQR: x < Q1 − 1.5·IQR o x > Q3 + 1.5·IQR. Repeticiones por grupo en n_valid. Todos los atípicos se conservan en los cálculos (sin eliminación automática).",
        md_columns=[
            "config_code", "config_label", "implementation", "metric_key", "n_valid",
            "repetition_number", "measured_value_ms", "median_ms", "q1_ms", "q3_ms",
            "iqr_ms", "lower_fence_ms", "upper_fence_ms", "deviation_direction",
        ],
    )

    # Tabla 11: Configuraciones omitidas y limitaciones
    tables_manifest["11_omitted_and_limitations"] = _export_table_pair(
        perf["omitted_and_limitations"],
        tables_dir,
        "11_omitted_and_limitations",
        "Tabla 11. Registro de Configuraciones Omitidas y Limitaciones Metodológicas/Técnicas",
        "Unidades: MiB (matriz X en float32) y operaciones N×D×E. Las omisiones nunca se interpretan como rendimiento cero ni se imputan.",
        md_columns=[
            "entry_type", "config_code", "config_label", "implementation",
            "matrix_x_mib", "limitation_category", "threshold_or_condition",
            "statistical_handling",
        ],
    )

    # Tabla 12: Resultados de pruebas inferenciales (Nivel B + Nivel A + resumen IC 95%)
    mw_performed_summary = infer["mann_whitney_per_config"][
        infer["mann_whitney_per_config"]["test_performed"]
    ].copy()
    mw_md = _df_to_markdown_table(
        mw_performed_summary,
        "Nivel A: Pruebas Mann-Whitney U Exactas por Configuración (Solo n = 5; Omitidas Justificadamente en n = 3)",
        "Para n1=n2=3 el valor p mínimo bilateral exacto es 0.10 (> α=0.05), por lo que las 48 comparaciones con n=3 se omiten justificadamente y se reportan de forma descriptiva.",
        columns=[
            "config_code", "pair", "metric_key", "n_a", "n_b",
            "observed_ratio_b_over_a", "cliffs_delta_b_vs_a",
            "p_value_raw", "p_value_holm_family", "statistical_evidence",
        ],
    )
    tables_manifest["12_inferential_tests"] = _export_table_pair(
        infer["paired_wilcoxon_across_configs"],
        tables_dir,
        "12_inferential_tests",
        "Tabla 12. Pruebas Inferenciales No Paramétricas (Wilcoxon Pareado entre Configuraciones + Holm-Bonferroni)",
        "Unidades: adimensional (log-razón T_B/T_A y correlación rango-biserial r_rb). Número de configuraciones emparejadas en n_paired_configs (m ∈ {7, 11, 12}). Incluye ajuste Holm-Bonferroni por familia de 5 pares.",
        md_columns=[
            "pair", "metric_label", "n_paired_configs", "a_faster_configs", "b_faster_configs",
            "observed_median_ratio_b_over_a", "practical_difference", "p_value_raw",
            "p_value_holm", "effect_size_rank_biserial", "statistical_evidence",
        ],
        extra_md_appendix=mw_md,
    )

    # Exportar también CSV auxiliares detallados en analysis/results/
    desc["descriptive_all_phases"].to_csv(results_dir / "descriptive_all_phases.csv", index=False, encoding="utf-8-sig")
    perf["phase_breakdown"].to_csv(results_dir / "phase_breakdown.csv", index=False, encoding="utf-8-sig")
    perf["cpu_vs_gpu"].to_csv(results_dir / "cpu_vs_gpu_summary.csv", index=False, encoding="utf-8-sig")
    speedup["speedup_summary_table"].to_csv(results_dir / "speedup_summary.csv", index=False, encoding="utf-8-sig")
    breakeven["breakeven_full"].to_csv(results_dir / "breakeven_full.csv", index=False, encoding="utf-8-sig")
    infer["confidence_intervals"].to_csv(results_dir / "confidence_intervals_95.csv", index=False, encoding="utf-8-sig")
    infer["mann_whitney_per_config"].to_csv(results_dir / "mann_whitney_per_config.csv", index=False, encoding="utf-8-sig")
    desc["stage5_traceability"].to_csv(results_dir / "stage5_webgpu_traceability.csv", index=False, encoding="utf-8-sig")

    # 10. Generar las 12 gráficas científicas finales (300 DPI)
    chart_paths = generate_all_charts(
        norm=norm,
        desc=desc,
        perf=perf,
        speedup=speedup,
        scale=scale,
        breakeven=breakeven,
        infer=infer,
        out_dir=charts_dir,
    )

    # 11. Verificar integridad SHA-256 de los archivos fuente DESPUÉS del análisis
    checksums_after = {k: compute_sha256(p) for k, p in SOURCE_FILES.items()}
    sources_untouched = checksums_before == checksums_after
    if not sources_untouched:
        raise RuntimeError("ERROR CRÍTICO: se alteró la huella SHA-256 de al menos un archivo fuente original.")

    # 12. Guardar analysis_config.json y resumen maestro JSON
    try:
        from importlib import metadata as importlib_metadata
        tf_ver = importlib_metadata.version("tensorflow")
    except Exception:
        tf_ver = "No disponible"

    analysis_config = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "stage": "Etapa 8 - Análisis Estadístico Integral, Comparación de Rendimiento y Conclusiones Experimentales",
        "read_only_sources_verified": sources_untouched,
        "reproduction_command": "python -m analysis.scripts.generate_final_report",
        "python_runtime": {
            "python_version": sys.version.split()[0],
            "platform": platform.platform(),
            "libraries": {
                "numpy": np.__version__,
                "pandas": pd.__version__,
                "scipy": scipy.__version__,
                "matplotlib": matplotlib.__version__,
                "scikit_learn": sklearn.__version__,
                "tensorflow_installed_in_venv": tf_ver,
            },
        },
        "historical_experiment_environment": {
            "cpu": "13th Gen Intel Core i5-1334U (10 cores / 12 threads)",
            "gpu": "Intel Iris Xe Graphics (gen-12lp, iGPU memoria unificada)",
            "ram": "16 GB",
            "os": "Windows 11 Home 64-bit",
            "browser_stages_5_6": "Chrome / HeadlessChrome 158.0.0.0",
            "tfjs_version_stage_6": "4.22.0",
            "python_version_stage_7": "3.12.10",
            "tensorflow_python_version_stage_7": "2.21.0 (CPU:0 oneDNN, sin GPU CUDA)",
        },
        "statistical_parameters": {
            "alpha": ALPHA,
            "iqr_quantile_method": "linear (R-7)",
            "tukey_fence_multiplier": 1.5,
            "std_ddof": 1,
            "outliers_removed": False,
            "warmups_excluded_from_main_stats": True,
            "bootstrap_resamples": BOOTSTRAP_RESAMPLES,
            "bootstrap_seed": BOOTSTRAP_SEED,
            "bootstrap_min_n": 5,
            "multiple_testing_correction": "Holm-Bonferroni",
            "speedup_formula": "T_comparada / T_WebGPU",
            "estimated_ops_per_epoch_formula": "4*N*D + 4*N + 2*(D + 1)",
            "chart_dpi": 300,
        },
        "source_files_sha256": checksums_after,
        "generated_tables": tables_manifest,
        "generated_charts": chart_paths,
    }

    (config_dir / "analysis_config.json").write_text(
        json.dumps(_build_json_safe(analysis_config), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    master_summary = {
        "audit": source_bundle["audit"],
        "quality_summary": desc["quality_summary"],
        "speedup_summary": speedup["speedup_summary"],
        "warmup_summary_by_impl": perf["warmup_summary_by_impl"],
        "inferential_methodology": infer["methodology_summary"],
        "counts": {
            "normalized_all_runs": int(len(norm["all_runs"])),
            "normalized_comparison_runs": int(len(norm["comparison_runs"])),
            "measured_runs": int(len(norm["measured_runs"])),
            "warmup_runs": int(len(norm["warmup_runs"])),
            "tukey_outliers_detected_and_preserved": int(len(desc["outliers"])),
            "breakeven_crossings_detected": int(len(breakeven["breakeven_crossings_only"])),
            "omitted_and_limitation_entries": int(len(perf["omitted_and_limitations"])),
            "tables_exported_pairs": len(tables_manifest),
            "charts_generated": len(chart_paths),
        },
    }
    (results_dir / "master_analysis_summary.json").write_text(
        json.dumps(_build_json_safe(master_summary), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    return {
        "config": analysis_config,
        "summary": master_summary,
        "tables": tables_manifest,
        "charts": chart_paths,
    }


if __name__ == "__main__":
    result = run_full_analysis_pipeline()
    print("=== PIPELINE ETAPA 8 COMPLETADO ===")
    print("Fuentes originales intactas (SHA-256):", result["config"]["read_only_sources_verified"])
    print("Conteos clave:", json.dumps(result["summary"]["counts"], indent=2, ensure_ascii=False))
    print(f"Tablas generadas ({len(result['tables'])} pares CSV+MD):", list(result["tables"].keys()))
    print(f"Gráficas generadas ({len(result['charts'])} PNG @ 300 DPI):")
    for p in result["charts"]:
        print("  -", Path(p).name, f"({Path(p).stat().st_size / 1024:.1f} KB)")
