"""Datasets reales de referencia para el benchmark (requisito B.2).

Prepara dos conjuntos de datos públicos y ampliamente citados y los exporta en un formato
binario común que leen las tres plataformas (WebGPU nativo / TF.js en navegador y
TensorFlow Python):

* ``diabetes``  — Efron, Hastie, Johnstone y Tibshirani (2004), "Least Angle Regression".
  442 pacientes × 10 variables clínicas; objetivo: progresión de la enfermedad a un año.
  Se distribuye dentro de scikit-learn (``load_diabetes(scaled=False)``), sin descarga.
* ``california_housing`` — Pace y Barry (1997), censo de California de 1990.
  20,640 distritos; se usa la copia CSV pública del repositorio ``ageron/handson-ml2``.
  Se eliminan las 207 filas con ``total_bedrooms`` vacío (20,433 filas) y se usan las
  8 variables numéricas; objetivo: ``median_house_value / 100,000`` (cientos de miles USD).

Preprocesamiento común (idéntico para todas las plataformas porque se exporta ya aplicado):
  - Características estandarizadas (z-score, media 0 y desviación estándar poblacional 1).
    Sin estandarizar, el descenso de gradiente con η fijo diverge o no converge.
  - El objetivo y se conserva en sus unidades originales.
  - Coeficientes de referencia = solución OLS en float64 (``numpy.linalg.lstsq``) sobre los
    mismos datos float32: es el óptimo global del MSE, de modo que "error de coeficientes"
    mide la distancia del descenso de gradiente al óptimo.

Formato de salida (``datasets/real/<nombre>.f32`` + ``<nombre>.json``):
  - ``.f32``: float32 little-endian; primero X en orden column-major (D·N valores,
    X[j·N + i]), después y (N valores). Es exactamente el layout de los buffers WGSL.
  - ``.json``: metadatos (N, D, nombres, medias y desviaciones de estandarización,
    coeficientes OLS float64, MSE/R² óptimos, fuente, cita y SHA-256 del archivo fuente).

Uso:
    python -m python.datasets.real_datasets            # prepara ambos datasets
    python -m python.datasets.real_datasets --offline  # solo diabetes (sin red)
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[2]
REAL_DATA_DIR = ROOT_DIR / "datasets" / "real"

CALIFORNIA_CSV_URL = (
    "https://raw.githubusercontent.com/ageron/handson-ml2/master/datasets/housing/housing.csv"
)
CALIFORNIA_NUMERIC_FEATURES = [
    "longitude",
    "latitude",
    "housing_median_age",
    "total_rooms",
    "total_bedrooms",
    "population",
    "households",
    "median_income",
]


@dataclass
class RealDataset:
    name: str
    feature_names: list[str]
    x_raw: np.ndarray  # (N, D) float64, sin estandarizar
    y: np.ndarray  # (N,) float64
    source: str
    citation: str
    target_description: str
    source_sha256: Optional[str] = None
    preprocessing_notes: str = ""


def load_diabetes_dataset() -> RealDataset:
    from sklearn.datasets import load_diabetes

    bunch = load_diabetes(scaled=False)
    return RealDataset(
        name="diabetes",
        feature_names=list(bunch.feature_names),
        x_raw=np.asarray(bunch.data, dtype=np.float64),
        y=np.asarray(bunch.target, dtype=np.float64),
        source="scikit-learn sklearn.datasets.load_diabetes(scaled=False)",
        citation=(
            "B. Efron, T. Hastie, I. Johnstone, R. Tibshirani. Least Angle Regression. "
            "Annals of Statistics 32(2):407-499, 2004."
        ),
        target_description="Medida cuantitativa de progresión de la diabetes un año después de la línea base.",
        preprocessing_notes="Sin filas descartadas.",
    )


def load_california_housing_dataset(csv_path: Optional[Path] = None) -> RealDataset:
    if csv_path is not None and csv_path.exists():
        raw_bytes = csv_path.read_bytes()
        source = f"Archivo local {csv_path.name} (copia de {CALIFORNIA_CSV_URL})"
    else:
        with urllib.request.urlopen(CALIFORNIA_CSV_URL, timeout=60) as resp:  # noqa: S310
            raw_bytes = resp.read()
        source = CALIFORNIA_CSV_URL
    sha = hashlib.sha256(raw_bytes).hexdigest()

    reader = csv.DictReader(io.StringIO(raw_bytes.decode("utf-8")))
    rows_x: list[list[float]] = []
    rows_y: list[float] = []
    dropped = 0
    for row in reader:
        if any(row[c] == "" for c in CALIFORNIA_NUMERIC_FEATURES) or row["median_house_value"] == "":
            dropped += 1
            continue
        rows_x.append([float(row[c]) for c in CALIFORNIA_NUMERIC_FEATURES])
        rows_y.append(float(row["median_house_value"]) / 100_000.0)

    return RealDataset(
        name="california_housing",
        feature_names=list(CALIFORNIA_NUMERIC_FEATURES),
        x_raw=np.asarray(rows_x, dtype=np.float64),
        y=np.asarray(rows_y, dtype=np.float64),
        source=source,
        citation=(
            "R. K. Pace, R. Barry. Sparse Spatial Autoregressions. "
            "Statistics & Probability Letters 33(3):291-297, 1997."
        ),
        target_description="Valor mediano de la vivienda por distrito (en cientos de miles de USD).",
        source_sha256=sha,
        preprocessing_notes=(
            f"Se descartaron {dropped} filas con valores vacíos; se omitió la variable "
            "categórica ocean_proximity."
        ),
    )


def standardize_and_reference(ds: RealDataset) -> dict:
    """Estandariza X (float64), cuantiza a float32 y calcula la referencia OLS float64."""
    mean = ds.x_raw.mean(axis=0)
    std = ds.x_raw.std(axis=0)
    std[std == 0] = 1.0
    x_std32 = ((ds.x_raw - mean) / std).astype(np.float32)
    y32 = ds.y.astype(np.float32)

    n, d = x_std32.shape
    design = np.hstack([np.ones((n, 1)), x_std32.astype(np.float64)])
    coef, *_ = np.linalg.lstsq(design, y32.astype(np.float64), rcond=None)
    pred = design @ coef
    resid = y32.astype(np.float64) - pred
    mse = float(np.mean(resid**2))
    sst = float(np.sum((y32 - y32.astype(np.float64).mean()) ** 2))
    r2 = 1.0 - float(np.sum(resid**2)) / sst

    # Máxima tasa de aprendizaje estable para el gradiente de MSE (2/N)Xᵀe:
    # η < 2 / λ_max(H), con H = (2/N)·AᵀA (A = [1, X]).
    hessian = (2.0 / n) * (design.T @ design)
    lam_max = float(np.linalg.eigvalsh(hessian).max())
    lam_min = float(np.linalg.eigvalsh(hessian).min())

    return {
        "x_std32": x_std32,
        "y32": y32,
        "meta": {
            "name": ds.name,
            "sample_count": int(n),
            "feature_count": int(d),
            "feature_names": ds.feature_names,
            "layout": "column-major float32 little-endian: X[j*N+i] (D*N valores) seguido de y (N valores)",
            "feature_means": mean.tolist(),
            "feature_stds": std.tolist(),
            "target_mean": float(y32.astype(np.float64).mean()),
            "target_std": float(y32.astype(np.float64).std()),
            "target_description": ds.target_description,
            "ols_reference_coefficients_f64": coef.tolist(),
            "ols_reference_mse": mse,
            "ols_reference_r2": r2,
            "gd_hessian_lambda_max": lam_max,
            "gd_hessian_lambda_min": lam_min,
            "gd_max_stable_learning_rate": 2.0 / lam_max,
            "gd_condition_number": lam_max / lam_min,
            "source": ds.source,
            "source_sha256": ds.source_sha256,
            "citation": ds.citation,
            "preprocessing": (
                "Características estandarizadas (z-score poblacional) en float64 y cuantizadas a "
                "float32; objetivo en unidades originales. " + ds.preprocessing_notes
            ),
        },
    }


def export_real_dataset(ds: RealDataset, out_dir: Path = REAL_DATA_DIR) -> Path:
    prepared = standardize_and_reference(ds)
    out_dir.mkdir(parents=True, exist_ok=True)
    x_col_major = np.ascontiguousarray(prepared["x_std32"].T)  # (D, N) → X[j*N+i]
    payload = np.concatenate([x_col_major.ravel(), prepared["y32"]]).astype("<f4")
    bin_path = out_dir / f"{ds.name}.f32"
    bin_path.write_bytes(payload.tobytes())
    meta = dict(prepared["meta"])
    meta["binary_file"] = bin_path.name
    meta["binary_sha256"] = hashlib.sha256(payload.tobytes()).hexdigest()
    (out_dir / f"{ds.name}.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return bin_path


def load_exported_real_dataset(name: str, data_dir: Path = REAL_DATA_DIR):
    """Carga un dataset exportado como ``SyntheticDatasetPy`` (coeficientes = OLS float64)."""
    from python.datasets.dataset_loader import SyntheticDatasetPy

    meta = json.loads((data_dir / f"{name}.json").read_text(encoding="utf-8"))
    n, d = meta["sample_count"], meta["feature_count"]
    raw = np.frombuffer((data_dir / meta["binary_file"]).read_bytes(), dtype="<f4")
    if raw.size != (d + 1) * n:
        raise ValueError(f"Tamaño inesperado en {meta['binary_file']}: {raw.size} != {(d + 1) * n}")
    x_t = np.ascontiguousarray(raw[: d * n].reshape(d, n), dtype=np.float32)
    y = np.ascontiguousarray(raw[d * n :], dtype=np.float32)
    ds = SyntheticDatasetPy(
        dataset_id=f"real_{name}",
        sample_count=n,
        feature_count=d,
        seed=-1,
        noise_std=float("nan"),
        generation_time_ms=0.0,
        layout="column-major",
        x_t=x_t,
        y=y,
        true_coefficients=np.asarray(meta["ols_reference_coefficients_f64"], dtype=np.float32),
        y_mean=float(y.astype(np.float64).mean()),
        y_std=float(y.astype(np.float64).std()),
    )
    return ds, meta


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--offline", action="store_true", help="Solo prepara 'diabetes' (sin red).")
    parser.add_argument("--california-csv", type=Path, default=None, help="CSV local de California Housing.")
    args = parser.parse_args(argv)

    datasets = [load_diabetes_dataset()]
    if not args.offline:
        datasets.append(load_california_housing_dataset(args.california_csv))
    for ds in datasets:
        path = export_real_dataset(ds)
        meta = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        print(
            f"{ds.name}: N={meta['sample_count']}, D={meta['feature_count']}, "
            f"OLS MSE={meta['ols_reference_mse']:.6f}, R²={meta['ols_reference_r2']:.6f}, "
            f"η_max={meta['gd_max_stable_learning_rate']:.4f}, κ={meta['gd_condition_number']:.1f} → {path}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
