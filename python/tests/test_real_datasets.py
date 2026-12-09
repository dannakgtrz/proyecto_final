"""Pruebas de los datasets reales exportados (requisito B.2)."""

from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import numpy as np  # noqa: E402

from python.datasets.real_datasets import REAL_DATA_DIR, load_exported_real_dataset  # noqa: E402
from python.models.linear_regression_reference import (  # noqa: E402
    numpy_gradient_descent_reference,
    numpy_ols_reference,
)

NAMES = [n for n in ("diabetes", "california_housing") if (REAL_DATA_DIR / f"{n}.json").exists()]


class TestRealDatasets(unittest.TestCase):
    def test_00_datasets_present(self) -> None:
        self.assertIn("diabetes", NAMES, "Ejecute: python -m python.datasets.real_datasets")

    def test_01_binary_integrity_and_layout(self) -> None:
        for name in NAMES:
            meta = json.loads((REAL_DATA_DIR / f"{name}.json").read_text(encoding="utf-8"))
            raw = (REAL_DATA_DIR / meta["binary_file"]).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), meta["binary_sha256"])
            ds, _ = load_exported_real_dataset(name)
            self.assertEqual(ds.x_t.shape, (meta["feature_count"], meta["sample_count"]))
            # Características estandarizadas: media ≈ 0 y desviación ≈ 1.
            np.testing.assert_allclose(ds.x_t.astype(np.float64).mean(axis=1), 0.0, atol=1e-5)
            np.testing.assert_allclose(ds.x_t.astype(np.float64).std(axis=1), 1.0, atol=1e-5)

    def test_02_ols_reference_matches_metadata(self) -> None:
        for name in NAMES:
            ds, meta = load_exported_real_dataset(name)
            coef, mse, r2 = numpy_ols_reference(ds)
            np.testing.assert_allclose(coef, meta["ols_reference_coefficients_f64"], rtol=1e-9, atol=1e-9)
            self.assertAlmostEqual(mse, meta["ols_reference_mse"], places=9)

    def test_03_gradient_descent_reaches_ols_optimum(self) -> None:
        # Protocolo compartido con el arnés WebGPU: η = 0.2 (< η_max) y 1000 épocas.
        for name in NAMES:
            ds, meta = load_exported_real_dataset(name)
            self.assertLess(0.2, meta["gd_max_stable_learning_rate"])
            ref = numpy_gradient_descent_reference(ds, epochs=1000, learning_rate=0.2)
            self.assertLess((ref.mse - meta["ols_reference_mse"]) / meta["ols_reference_mse"], 1e-4)


if __name__ == "__main__":
    unittest.main()
