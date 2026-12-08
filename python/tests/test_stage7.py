"""Batería de pruebas automatizadas de la Etapa 7 (los 10 puntos de la Sección 14).

Verifica:
  1. Instalación correcta de dependencias (tensorflow, numpy, pandas, matplotlib, sklearn).
  2. Detección real de dispositivos CPU/GPU sin errores.
  3. Entrenamiento con dataset pequeño (N=1,000, D=1 sin ruido y D=2 con ruido).
  4. Entrenamiento con diferentes cantidades de características (D=1, 2, 10, 50).
  5. Equivalencia matemática frente a NumPy float64 y OLS exacto.
  6. Cálculo correcto de MSE, R² y residuales.
  7. Repetibilidad entre ejecuciones sucesivas (dispersión numérica ~0).
  8. Liberación de recursos y no crecimiento de memoria en corridas repetidas.
  9. Exportación CSV y formato correcto.
 10. Generación de gráficas PNG en directorio temporal.
"""

from __future__ import annotations

import csv
import sys
import tempfile
import tracemalloc
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import numpy as np

from python.benchmarking.benchmark_runner import BenchmarkConfigSpec, run_benchmark_campaign
from python.benchmarking.experiment_stats import compute_summary_stats
from python.benchmarking.metrics import compare_against_numpy_reference, compute_model_metrics
from python.datasets.dataset_loader import generate_synthetic_dataset
from python.exports.consolidate_results import consolidate_all_stages
from python.exports.csv_export import export_python_results_csv
from python.models.linear_regression_reference import (
    numpy_gradient_descent_reference,
    numpy_ols_reference,
)
from python.models.linear_regression_tf import (
    detect_tensorflow_devices,
    run_tf_linear_regression,
)
from python.visualizations.comparison_charts import generate_all_comparison_charts


class TestStage7TensorFlowPython(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.device_report = detect_tensorflow_devices()

    def test_01_dependencies_installed(self) -> None:
        import matplotlib
        import pandas
        import sklearn
        import tensorflow

        self.assertTrue(bool(tensorflow.__version__))
        self.assertTrue(bool(np.__version__))
        self.assertTrue(bool(pandas.__version__))
        self.assertTrue(bool(matplotlib.__version__))
        self.assertTrue(bool(sklearn.__version__))

    def test_02_device_detection(self) -> None:
        rep = self.device_report
        self.assertGreaterEqual(len(rep.physical_cpus), 1)
        self.assertIn(rep.device_type, ("CPU", "GPU"))
        self.assertIn(rep.selected_device, ("/CPU:0", "/GPU:0"))

    def test_03_small_dataset_noiseless_and_noisy(self) -> None:
        # Sin ruido: y = 1.5 + 2.5x
        ds_clean = generate_synthetic_dataset(
            1000, 1, seed=101, noise_std=0.0, custom_true_coefficients=[1.5, 2.5]
        )
        run_clean = run_tf_linear_regression(
            ds_clean, epochs=150, learning_rate=0.1, device_report=self.device_report
        )
        m_clean = compute_model_metrics(ds_clean, run_clean)
        self.assertTrue(m_clean.converged)
        self.assertLess(m_clean.max_coef_error_vs_true, 1e-4)
        self.assertLess(m_clean.mse, 1e-7)
        self.assertGreater(m_clean.r2, 0.999999)

        # Con ruido controlado σ=0.25
        ds_noisy = generate_synthetic_dataset(
            2000, 1, seed=202, noise_std=0.25, custom_true_coefficients=[1.5, 2.5]
        )
        run_noisy = run_tf_linear_regression(
            ds_noisy, epochs=150, learning_rate=0.1, device_report=self.device_report
        )
        m_noisy = compute_model_metrics(ds_noisy, run_noisy)
        self.assertTrue(m_noisy.converged)
        self.assertLess(m_noisy.max_coef_error_vs_true, 0.03)
        self.assertGreater(m_noisy.r2, 0.985)

    def test_04_multiple_feature_counts(self) -> None:
        for d in (1, 2, 10, 50):
            ds = generate_synthetic_dataset(1000, d, seed=42, noise_std=0.05)
            run = run_tf_linear_regression(
                ds, epochs=100, learning_rate=0.1, device_report=self.device_report
            )
            m = compute_model_metrics(ds, run)
            self.assertEqual(len(run.estimated_coefficients), d + 1)
            self.assertTrue(m.converged)
            self.assertGreater(m.r2, 0.99)

    def test_05_mathematical_equivalence_vs_numpy_and_ols(self) -> None:
        ds = generate_synthetic_dataset(5000, 10, seed=42, noise_std=0.1)
        tf_run = run_tf_linear_regression(
            ds, epochs=100, learning_rate=0.1, device_report=self.device_report
        )
        np_ref = numpy_gradient_descent_reference(ds, epochs=100, learning_rate=0.1)
        eq = compare_against_numpy_reference(ds, tf_run, np_ref, tolerance=1e-4)
        self.assertTrue(eq.within_tolerance)
        self.assertLess(eq.max_coef_diff, 1e-5)
        self.assertLess(eq.mse_diff, 1e-6)

        ols_coeffs, ols_mse, _ = numpy_ols_reference(ds)
        self.assertLess(float(np.max(np.abs(tf_run.estimated_coefficients - ols_coeffs))), 1e-4)
        self.assertAlmostEqual(tf_run.final_mse, ols_mse, places=5)

    def test_06_metrics_and_iqr_stats(self) -> None:
        stats = compute_summary_stats([10.0, 11.0, 10.5, 10.2, 45.0])
        self.assertAlmostEqual(stats.mean, 17.34, places=6)
        self.assertAlmostEqual(stats.median, 10.5, places=6)
        self.assertEqual(stats.outlier_repetitions, [5])

    def test_07_repeatability(self) -> None:
        ds = generate_synthetic_dataset(2000, 10, seed=42, noise_std=0.1)
        r1 = run_tf_linear_regression(
            ds, epochs=80, learning_rate=0.1, device_report=self.device_report
        )
        r2 = run_tf_linear_regression(
            ds, epochs=80, learning_rate=0.1, device_report=self.device_report
        )
        self.assertLess(float(np.max(np.abs(r1.estimated_coefficients - r2.estimated_coefficients))), 1e-6)
        self.assertAlmostEqual(r1.final_mse, r2.final_mse, places=7)

    def test_08_resource_cleanup_no_unbounded_growth(self) -> None:
        ds = generate_synthetic_dataset(2000, 10, seed=42, noise_std=0.1)
        # Warm-up
        run_tf_linear_regression(ds, epochs=20, learning_rate=0.1, device_report=self.device_report)
        tracemalloc.start()
        snap1 = tracemalloc.take_snapshot()
        for _ in range(5):
            run_tf_linear_regression(
                ds, epochs=20, learning_rate=0.1, device_report=self.device_report
            )
        snap2 = tracemalloc.take_snapshot()
        tracemalloc.stop()
        growth_bytes = sum(stat.size_diff for stat in snap2.compare_to(snap1, "lineno") if stat.size_diff > 0)
        # Crecimiento moderado esperado < 5 MiB para 5 corridas repetidas
        self.assertLess(growth_bytes, 5 * 1024 * 1024)

    def test_09_and_10_csv_export_and_chart_generation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cfg = BenchmarkConfigSpec(
                config_index=1,
                stage6_experiment_id="test_cfg",
                sample_count=1000,
                feature_count=2,
                epochs=50,
                learning_rate=0.1,
                noise_std=0.1,
                seed=42,
                repetitions=2,
            )
            rep, summaries = run_benchmark_campaign([cfg], device_report=self.device_report)
            py_csv = tmp_path / "py_test.csv"
            n_rows = export_python_results_csv(summaries, rep, py_csv)
            self.assertEqual(n_rows, 3)  # 1 warm-up + 2 reps
            with py_csv.open("r", encoding="utf-8-sig") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 3)

            all_csv = tmp_path / "all.csv"
            sum_csv = tmp_path / "sum.csv"
            stage6_csv = ROOT_DIR / "results" / "comparison_webgpu_vs_tfjs_2026-12-08T01-32-18.csv"
            stage5_csv = ROOT_DIR / "results" / "webgpu_linear_regression_results_2026-12-07T22-18-56.csv"
            consolidate_all_stages(stage5_csv, stage6_csv, py_csv, all_csv, sum_csv)

            charts = generate_all_comparison_charts(sum_csv, all_csv, tmp_path / "charts")
            self.assertEqual(len(charts), 8)
            for p in charts:
                self.assertTrue(p.exists())
                self.assertGreater(p.stat().st_size, 5_000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
