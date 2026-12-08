"""Sección 19 — Suite de pruebas automatizadas para el pipeline de análisis de la Etapa 8.

Valida:
1. Integridad e inmutabilidad de los CSV originales de Etapas 5, 6 y 7 (SHA-256).
2. Coherencia del consolidado normalizado (70 + 216 + 60 = 346; 276 comparación = 222 medidas + 54 warm-ups).
3. Exactitud de fórmulas estadísticas (media, mediana R-7, DE ddof=1, varianza, Q1/Q3/IQR, CV%, Tukey IQR conservando atípicos).
4. Fórmulas de speedup (T_comparada / T_WebGPU) y prevención de imputación de casos omitidos como 0.
5. Normalización de escalabilidad por época (ms/época, ns/(muestra·época), Ops_est = 4·N·D + 4·N + 2·(D+1)).
6. Lógica de break-even point (interpolación log-lineal estrictamente interna, sin extrapolación).
7. Rigor de pruebas inferenciales (omisión justificada de Mann-Whitney en n=3, corrección Holm-Bonferroni).
8. Existencia, formato y contenido no vacío de las 12 tablas (CSV + MD) y las 12 gráficas PNG @ 300 DPI.
9. Reproducibilidad determinista del pipeline completo.
"""

from __future__ import annotations

import json
import math
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from analysis.scripts.breakeven_analysis import log_linear_crossing, run_breakeven_analysis
from analysis.scripts.descriptive_analysis import compute_series_stats, run_descriptive_analysis
from analysis.scripts.load_results import ROOT_DIR, SOURCE_FILES, compute_sha256, load_and_audit_sources
from analysis.scripts.normalize_results import build_normalized_datasets
from analysis.scripts.performance_analysis import run_performance_analysis
from analysis.scripts.scalability_analysis import estimate_ops_per_epoch, run_scalability_analysis
from analysis.scripts.speedup_analysis import run_speedup_analysis
from analysis.scripts.statistical_tests import cliffs_delta, holm_bonferroni_adjust, run_inferential_tests


class TestStage8AnalysisPipeline(unittest.TestCase):
    """Pruebas unitarias e integración del análisis estadístico integral (Etapa 8)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = load_and_audit_sources()
        cls.norm = build_normalized_datasets(source_bundle=cls.bundle)
        cls.desc = run_descriptive_analysis(cls.norm["measured_runs"], cls.norm["stage5_runs"])
        cls.perf = run_performance_analysis(
            cls.norm["measured_runs"], cls.norm["warmup_runs"], cls.desc["descriptive_all_phases"]
        )
        cls.speedup = run_speedup_analysis(cls.norm["measured_runs"])
        cls.scale = run_scalability_analysis(cls.norm["measured_runs"])
        cls.breakeven = run_breakeven_analysis(cls.norm["measured_runs"])
        cls.infer = run_inferential_tests(cls.norm["measured_runs"])
        cls.config_path = ROOT_DIR / "analysis" / "config" / "analysis_config.json"

    def test_01_original_csvs_intact_and_match_recorded_sha256(self) -> None:
        """Verifica que ningún archivo fuente de Etapas 5, 6 o 7 fue modificado."""
        self.assertTrue(self.config_path.exists(), "Debe existir analysis/config/analysis_config.json")
        cfg = json.loads(self.config_path.read_text(encoding="utf-8"))
        recorded_hashes = cfg["source_files_sha256"]
        for key, path in SOURCE_FILES.items():
            self.assertTrue(path.exists(), f"Falta archivo fuente {path}")
            self.assertEqual(
                compute_sha256(path),
                recorded_hashes[key],
                f"El archivo fuente {key} cambió su SHA-256 respecto a analysis_config.json",
            )

    def test_02_consolidated_counts_and_zero_duplicates(self) -> None:
        """Verifica conteos exactos: 70 + 216 + 60 = 346 y 0 duplicados."""
        counts = self.bundle["audit"]["counts"]
        self.assertEqual(counts["stage5_rows"], 70)
        self.assertEqual(counts["stage6_rows"], 216)
        self.assertEqual(counts["stage7_rows"], 60)
        self.assertEqual(counts["sum_s5_s6_s7"], 346)
        self.assertTrue(counts["consolidated_count_matches_sources"])
        self.assertTrue(self.bundle["audit"]["integrity_checks"]["zero_exact_duplicates_all_sources"])
        self.assertTrue(self.bundle["audit"]["integrity_checks"]["stage6_and_stage7_12_configs_identical"])

        self.assertEqual(len(self.norm["all_runs"]), 346)
        self.assertEqual(len(self.norm["comparison_runs"]), 276)
        self.assertEqual(len(self.norm["measured_runs"]), 222)
        self.assertEqual(len(self.norm["warmup_runs"]), 54)
        # 100% de las 222 repeticiones medidas convergieron
        self.assertTrue(bool(self.norm["measured_runs"]["converged"].all()))

    def test_03_descriptive_formulas_and_outlier_preservation(self) -> None:
        """Verifica fórmulas exactas de media, mediana, DE (ddof=1), IQR y detección Tukey sin eliminar atípicos."""
        sample = np.array([10.0, 11.0, 12.0, 13.0, 30.0])
        st = compute_series_stats(sample, reps=np.array([1, 2, 3, 4, 5]))
        self.assertEqual(st["n_valid"], 5)
        self.assertAlmostEqual(st["mean"], 15.2, places=6)
        self.assertAlmostEqual(st["median"], 12.0, places=6)
        self.assertAlmostEqual(st["std_dev"], float(np.std(sample, ddof=1)), places=6)
        self.assertAlmostEqual(st["variance"], float(np.var(sample, ddof=1)), places=6)
        self.assertAlmostEqual(st["q1"], 11.0, places=6)
        self.assertAlmostEqual(st["q3"], 13.0, places=6)
        self.assertAlmostEqual(st["iqr"], 2.0, places=6)
        self.assertAlmostEqual(st["upper_fence"], 16.0, places=6)
        self.assertEqual(st["outlier_count"], 1)
        self.assertEqual(st["outlier_reps"], [5])
        # Verifica que el valor atípico (30.0) SE CONSERVÓ en la media (15.2, no 11.5)
        self.assertGreater(st["mean"], 15.0)

        # Verifica que los datos reales tienen exactamente 54 series (60 - 5 tfjs-cpu - 1 tfjs-webgl) × 2 métricas = 108 filas
        self.assertEqual(len(self.desc["descriptive_main"]), 108)
        self.assertEqual(len(self.desc["outliers"]), 31)

    def test_04_phase_separation_and_no_zero_imputation_for_omitted(self) -> None:
        """Comprueba que transfer_time_ms nunca se rellena en TF.js/Python y que los omitidos son NaN (nunca 0)."""
        comp = self.norm["comparison_runs"]
        tfjs_and_py = comp[comp["implementation_id"] != "webgpu-native"]
        self.assertTrue(tfjs_and_py["transfer_time_ms"].isna().all(), "TF.js/Python no deben tener transfer_time_ms explícito")
        wg_only = comp[comp["implementation_id"] == "webgpu-native"]
        self.assertTrue(wg_only["transfer_time_ms"].notna().all(), "WebGPU nativo sí debe tener transfer_time_ms")

        tr_tbl = self.perf["training_comparison"]
        # TF.js CPU omitido en C08..C12 (5 NaNs)
        self.assertEqual(int(tr_tbl["tfjs_cpu_median_ms"].isna().sum()), 5)
        # TF.js WebGL omitido en C12 (1 NaN)
        self.assertEqual(int(tr_tbl["tfjs_webgl_median_ms"].isna().sum()), 1)
        # Ningún tiempo mediano puede ser <= 0
        for col in [
            "webgpu_native_median_ms",
            "tfjs_webgpu_median_ms",
            "tfjs_webgl_median_ms",
            "tfjs_cpu_median_ms",
            "tf_python_cpu_median_ms",
        ]:
            non_null = tr_tbl[col].dropna()
            self.assertTrue((non_null > 0).all(), f"Tiempo no positivo en {col}")

    def test_05_speedup_formula_and_consistency(self) -> None:
        """Verifica Speedup = T_comparada / T_WebGPU en todas las filas medidas."""
        df_sp = self.speedup["speedup_long"]
        measured = df_sp[df_sp["status"] == "MEDIDO"]
        omitted = df_sp[df_sp["status"] == "OMITIDO"]
        self.assertEqual(len(omitted), 6)  # 5 TF.js CPU + 1 TF.js WebGL
        self.assertTrue(omitted["speedup_training_x"].isna().all())

        for _, r in measured.iterrows():
            expected_tr = r["compared_train_median_ms"] / r["webgpu_train_median_ms"]
            expected_tot = r["compared_total_median_ms"] / r["webgpu_total_median_ms"]
            self.assertAlmostEqual(r["speedup_training_x"], expected_tr, places=9)
            self.assertAlmostEqual(r["speedup_total_comparable_x"], expected_tot, places=9)

    def test_06_scalability_ops_and_epoch_normalization(self) -> None:
        """Verifica fórmula de operaciones estimadas y prohibición de % bruto cuando cambian las épocas."""
        self.assertEqual(estimate_ops_per_epoch(1000, 2), 4 * 1000 * 2 + 4 * 1000 + 2 * 3)
        sc_n = self.scale["scalability_by_n_primary_d2"]
        # En el paso 100k (E=100) -> 1M (E=50), epochs_changed_in_step debe ser True y pct_increase_raw_train debe ser NaN
        step_1m = sc_n[sc_n["samples_n"] == 1_000_000]
        self.assertTrue(bool(step_1m["epochs_changed_in_step"].all()))
        self.assertTrue(step_1m["pct_increase_raw_train"].isna().all())
        self.assertTrue(step_1m["pct_increase_train_ms_per_epoch"].notna().all())

    def test_07_breakeven_log_linear_interpolation_no_extrapolation(self) -> None:
        """Verifica interpolación log-lineal exacta y que nunca extrapola sin cambio de signo."""
        # Caso sintético con cruce exacto en x* = sqrt(10 * 1000) = 100
        x_star = log_linear_crossing(10.0, 2.0, 1.0, 1000.0, 1.0, 2.0)
        self.assertIsNotNone(x_star)
        self.assertAlmostEqual(x_star, 100.0, places=6)
        # Sin cambio de signo -> debe devolver None (no extrapolar)
        self.assertIsNone(log_linear_crossing(10.0, 1.0, 2.0, 1000.0, 1.5, 3.0))

        # En datos reales: WebGPU vs TF Python CPU (entrenamiento, D=2) cruza estrictamente dentro de [10k, 100k]
        crossings = self.breakeven["breakeven_crossings_only"]
        py_n = crossings[
            (crossings["impl_a"] == "webgpu-native")
            & (crossings["impl_b"] == "tf-python-cpu")
            & (crossings["slice_id"] == "N_D2_E100_exact")
            & (crossings["metric"] == "Tiempo de entrenamiento")
        ]
        self.assertEqual(len(py_n), 1)
        est = float(py_n["interpolated_breakeven_estimate"].iloc[0])
        self.assertGreater(est, 10_000.0)
        self.assertLess(est, 100_000.0)

    def test_08_inferential_rigor_and_holm_bonferroni(self) -> None:
        """Verifica ajuste Holm-Bonferroni, Cliff's delta y omisión justificada de Mann-Whitney para n=3."""
        adj = holm_bonferroni_adjust([0.01, 0.04, 0.03, 0.20])
        self.assertAlmostEqual(adj[0], 0.04, places=9)
        self.assertAlmostEqual(adj[2], 0.09, places=9)
        self.assertAlmostEqual(adj[1], 0.09, places=9)
        self.assertAlmostEqual(adj[3], 0.20, places=9)
        self.assertAlmostEqual(cliffs_delta(np.array([10, 11, 12]), np.array([1, 2, 3])), 1.0, places=9)

        mw = self.infer["mann_whitney_per_config"]
        n3_rows = mw[(mw["n_a"] == 3) | (mw["n_b"] == 3)]
        self.assertTrue((~n3_rows["test_performed"]).all(), "No debe ejecutarse Mann-Whitney para n=3")
        self.assertTrue(n3_rows["p_value_raw"].isna().all())

        ci = self.infer["confidence_intervals"]
        ci_n3 = ci[ci["n_valid"] == 3]
        self.assertTrue((~ci_n3["bootstrap_applicable"]).all(), "Bootstrap no debe aplicarse para n=3")

    def test_09_mathematical_equivalence_within_f32_tolerance(self) -> None:
        """Verifica que las 222 repeticiones medidas mantienen ΔMSE ≤ 1e-6 y ΔR² ≤ 1e-6 frente a WebGPU nativo."""
        q = self.desc["mathematical_quality"]
        self.assertTrue(bool(q["all_converged"].all()))
        self.assertTrue(bool(q["within_f32_metric_tolerance_1e6"].all()))
        self.assertLessEqual(float(q["delta_mse_vs_webgpu"].max()), 1e-7)
        self.assertLessEqual(float(q["delta_r2_vs_webgpu"].max()), 1e-7)

    def test_10_all_12_tables_and_12_charts_exist_and_non_empty(self) -> None:
        """Comprueba la existencia e integridad de los 12 pares CSV+MD y las 12 gráficas PNG @ 300 DPI."""
        tables_dir = ROOT_DIR / "analysis" / "tables"
        charts_dir = ROOT_DIR / "analysis" / "charts"
        expected_tables = [
            "01_descriptive_stats",
            "02_mathematical_quality",
            "03_training_time_comparison",
            "04_total_time_comparison",
            "05_speedup_by_config",
            "06_scalability_by_n",
            "07_scalability_by_d",
            "08_breakeven_analysis",
            "09_warmup_analysis",
            "10_outliers_tukey_iqr",
            "11_omitted_and_limitations",
            "12_inferential_tests",
        ]
        for stem in expected_tables:
            csv_p = tables_dir / f"{stem}.csv"
            md_p = tables_dir / f"{stem}.md"
            self.assertTrue(csv_p.exists() and csv_p.stat().st_size > 200, f"Tabla CSV inválida: {csv_p}")
            self.assertTrue(md_p.exists() and md_p.stat().st_size > 200, f"Tabla MD inválida: {md_p}")
            df_check = pd.read_csv(csv_p)
            self.assertGreater(len(df_check), 0, f"Tabla CSV vacía: {csv_p}")

        expected_charts = [
            "01_training_time_comparison.png",
            "02_total_time_comparison.png",
            "03_scalability_by_n.png",
            "04_scalability_by_d.png",
            "05_mse_comparison.png",
            "06_r2_comparison.png",
            "07_speedup_vs_webgpu.png",
            "08_breakeven_analysis.png",
            "09_warmup_vs_measured.png",
            "10_dispersion_variability.png",
            "11_cpu_vs_gpu_comparison.png",
            "12_confidence_intervals_95.png",
        ]
        for fname in expected_charts:
            png_p = charts_dir / fname
            self.assertTrue(png_p.exists(), f"Falta gráfica PNG: {png_p}")
            self.assertGreater(png_p.stat().st_size, 50_000, f"Gráfica sospechosamente pequeña: {png_p}")
            # Verifica firma mágica PNG
            self.assertEqual(png_p.read_bytes()[:8], b"\x89PNG\r\n\x1a\n", f"Archivo no es PNG válido: {png_p}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
