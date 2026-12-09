"""Benchmark de TensorFlow Python sobre los datasets reales (requisito B.2).

Ejecuta el mismo descenso de gradiente por lotes (gradiente de MSE, η y épocas idénticos a los
del arnés WebGPU/TF.js) sobre ``datasets/real/*.f32`` y exporta un CSV con tiempos por fase,
MSE, R², distancia al óptimo OLS float64 y diferencia frente a la referencia NumPy float64.

Uso:
    python -m python.datasets.real_datasets          # (una vez) prepara los datasets
    python -m python.run_real_datasets --repetitions 10
"""

from __future__ import annotations

import argparse
import csv
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import numpy as np  # noqa: E402

from python.datasets.real_datasets import REAL_DATA_DIR, load_exported_real_dataset  # noqa: E402
from python.models.linear_regression_reference import numpy_gradient_descent_reference  # noqa: E402
from python.models.linear_regression_tf import (  # noqa: E402
    detect_tensorflow_devices,
    run_tf_linear_regression,
)

# Hiperparámetros compartidos con scripts/webgpu-harness.mjs (suite "real").
REAL_DATASET_PROTOCOL = {
    "diabetes": {"epochs": 1000, "learning_rate": 0.2},
    "california_housing": {"epochs": 1000, "learning_rate": 0.2},
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repetitions", type=int, default=10)
    parser.add_argument("--warmups", type=int, default=1)
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT_DIR / "results" / "automated" / "real_datasets_tf_python.csv",
    )
    args = parser.parse_args(argv)

    report = detect_tensorflow_devices()
    rows: list[dict] = []
    for name, proto in REAL_DATASET_PROTOCOL.items():
        if not (REAL_DATA_DIR / f"{name}.json").exists():
            print(f"[omitido] {name}: ejecute primero python -m python.datasets.real_datasets")
            continue
        ds, meta = load_exported_real_dataset(name)
        ref = numpy_gradient_descent_reference(ds, proto["epochs"], proto["learning_rate"])
        ols = np.asarray(meta["ols_reference_coefficients_f64"], dtype=np.float64)
        total_runs = args.warmups + args.repetitions
        for k in range(total_runs):
            run = run_tf_linear_regression(ds, proto["epochs"], proto["learning_rate"], device_report=report)
            coef = run.estimated_coefficients.astype(np.float64)
            t = run.timings
            rows.append(
                {
                    "timestamp_iso": datetime.now(timezone.utc).isoformat(),
                    "dataset": name,
                    "samples_n": ds.sample_count,
                    "features_d": ds.feature_count,
                    "epochs": proto["epochs"],
                    "learning_rate": proto["learning_rate"],
                    "run_type": "warmup" if k < args.warmups else "repetition",
                    "repetition_number": 0 if k < args.warmups else k - args.warmups + 1,
                    "implementation": "TensorFlow Python",
                    "device_used": run.device_used,
                    "mse": run.final_mse,
                    "r2": run.final_r2,
                    "ols_mse": meta["ols_reference_mse"],
                    "ols_r2": meta["ols_reference_r2"],
                    "max_coef_diff_vs_ols_f64": float(np.max(np.abs(coef - ols))),
                    "max_coef_diff_vs_numpy_gd_f64": float(np.max(np.abs(coef - ref.coefficients))),
                    "mse_diff_vs_numpy_gd_f64": abs(run.final_mse - ref.mse),
                    "init_time_ms": t.init_time_ms,
                    "data_prep_time_ms": t.data_prep_time_ms,
                    "transfer_time_ms": "" if t.transfer_time_ms is None else t.transfer_time_ms,
                    "training_time_ms": t.training_time_ms,
                    "ms_per_epoch": t.training_time_ms / proto["epochs"],
                    "readback_time_ms": t.readback_time_ms,
                    "total_time_ms": t.total_time_ms,
                    "python_version": platform.python_version(),
                    "tensorflow_version": report.tensorflow_version,
                    "platform": platform.platform(),
                }
            )
        measured = [r for r in rows if r["dataset"] == name and r["run_type"] == "repetition"]
        med = float(np.median([r["training_time_ms"] for r in measured])) if measured else float("nan")
        print(
            f"{name}: MSE={measured[-1]['mse']:.6f} (OLS {meta['ols_reference_mse']:.6f}), "
            f"R²={measured[-1]['r2']:.6f}, |Δβ| vs NumPy f64={measured[-1]['max_coef_diff_vs_numpy_gd_f64']:.2e}, "
            f"entrenamiento mediana={med:.2f} ms ({len(measured)} rep.)"
        )

    if rows:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"CSV: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
