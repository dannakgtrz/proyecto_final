"""Generador determinista de datasets sintéticos 100% equivalente a src/utils/syntheticDataset.ts.

Replica exactamente:
  - PRNG Mulberry32 (32 bits sin signo) con las mismas semillas derivadas:
      * Coeficientes: seed ^ 0x9E3779B9
      * Características X: seed
      * Ruido gaussiano ε: seed ^ 0x85EBCA6B
  - Características x_{i,j} ~ U(-sqrt(3), +sqrt(3)) cuantizadas a IEEE-754 float32.
  - Layout en memoria column-major: x_t[j, i] == X_ts[j * N + i] (forma [D, N]).
  - Acumulación de y en float64 antes de cuantizar a float32, con ruido Box-Muller N(0, σ²).
  - Soporte opcional para guardar/cargar datasets compartidos en formato .npz.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence

import numpy as np

SQRT_3: float = math.sqrt(3.0)
SAMPLE_PREDICTIONS_READBACK: int = 32
SAFE_HOST_MEMORY_LIMIT_BYTES: int = 1_073_741_824  # 1 GiB preventivo


@dataclass
class SyntheticDatasetPy:
    """Contenedor del dataset sintético equivalente a SyntheticDataset (Etapa 5)."""

    dataset_id: str
    sample_count: int
    feature_count: int
    seed: int
    noise_std: float
    generation_time_ms: float
    layout: str
    # Matriz X^T de forma (D, N) en float32 C-contiguo (idéntica a X column-major de Etapa 5/6)
    x_t: np.ndarray
    # Vector Y de forma (N,) en float32
    y: np.ndarray
    # Vector [β₀, β₁, ..., β_D] de forma (D + 1,) en float32
    true_coefficients: np.ndarray
    y_mean: float
    y_std: float

    @property
    def x_row_major(self) -> np.ndarray:
        """Vista/copia contigua en formato (N, D) cuando se requiera filas × columnas."""
        return np.ascontiguousarray(self.x_t.T, dtype=np.float32)

    @property
    def byte_length_x(self) -> int:
        return int(self.x_t.nbytes)

    @property
    def byte_length_y(self) -> int:
        return int(self.y.nbytes)


def _js_round(value: float) -> float:
    """Equivalente exacto a Math.round() de JavaScript (redondeo de mitad hacia +∞)."""
    return float(math.floor(value + 0.5))


def _mulberry32_step(state: int) -> tuple[int, float]:
    """Ejecuta un paso exacto del PRNG Mulberry32 de src/utils/syntheticDataset.ts."""
    state = (state + 0x6D2B79F5) & 0xFFFFFFFF
    t = ((state ^ (state >> 15)) * (1 | state)) & 0xFFFFFFFF
    prod = ((t ^ (t >> 7)) * (61 | t)) & 0xFFFFFFFF
    t = ((t + prod) & 0xFFFFFFFF) ^ t
    val = ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4_294_967_296.0
    return state, val


def mulberry32_vectorized(seed: int, count: int, start_step: int = 1) -> np.ndarray:
    """Genera `count` valores float64 en [0, 1) bit a bit idénticos a Mulberry32 en JS.

    Aprovecha que `state_k = (seed + k * 0x6D2B79F5) mod 2^32`, permitiendo vectorizar
    en NumPy uint32 sin bucles lentos de Python incluso para N=1,000,000 × D=100.
    """
    if count <= 0:
        return np.empty(0, dtype=np.float64)

    # Procesamiento por bloques para mantener baja la memoria temporal en 100M elementos
    chunk_size = 2_000_000
    result = np.empty(count, dtype=np.float64)
    seed_u64 = np.uint64(seed & 0xFFFFFFFF)
    inc_u64 = np.uint64(0x6D2B79F5)
    mask_u64 = np.uint64(0xFFFFFFFF)

    u15 = np.uint32(15)
    u7 = np.uint32(7)
    u14 = np.uint32(14)
    u1 = np.uint32(1)
    u61 = np.uint32(61)

    with np.errstate(over="ignore"):
        for offset in range(0, count, chunk_size):
            end = min(offset + chunk_size, count)
            k = np.arange(start_step + offset, start_step + end, dtype=np.uint64)
            state = ((seed_u64 + k * inc_u64) & mask_u64).astype(np.uint32)
            t = (state ^ (state >> u15)) * (state | u1)
            t = (t + ((t ^ (t >> u7)) * (t | u61))) ^ t
            out = t ^ (t >> u14)
            result[offset:end] = out.astype(np.float64) / 4_294_967_296.0

    return result


def create_true_coefficients(
    feature_count: int,
    seed: int,
    custom: Optional[Sequence[float]] = None,
) -> np.ndarray:
    """Genera [β₀, β₁, ..., β_D] en float32 idéntico a createTrueCoefficients() en TS."""
    coeffs = np.empty(feature_count + 1, dtype=np.float32)
    if custom is not None:
        if len(custom) != feature_count + 1:
            raise ValueError(
                f"Se esperaban {feature_count + 1} coeficientes reales, se recibieron {len(custom)}."
            )
        coeffs[:] = np.asarray(custom, dtype=np.float32)
        return coeffs

    state = (seed ^ 0x9E3779B9) & 0xFFFFFFFF

    # Intercepto β₀
    state, r_sign = _mulberry32_step(state)
    state, r_mag = _mulberry32_step(state)
    intercept_sign = -1.0 if r_sign < 0.5 else 1.0
    coeffs[0] = np.float32(_js_round(intercept_sign * (0.5 + r_mag * 2.0) * 100.0) / 100.0)

    # Pendientes β₁..β_D
    max_mag = 2.5 if feature_count <= 10 else 1.5
    min_mag = 0.4 if feature_count <= 10 else 0.2

    for j in range(1, feature_count + 1):
        state, r_sign = _mulberry32_step(state)
        state, r_mag = _mulberry32_step(state)
        sign = -1.0 if r_sign < 0.5 else 1.0
        raw = sign * (min_mag + r_mag * (max_mag - min_mag))
        coeffs[j] = np.float32(_js_round(raw * 100.0) / 100.0)

    return coeffs


def _generate_gaussian_noise_exact(seed: int, sample_count: int, noise_std: float) -> np.ndarray:
    """Replica exactamente nextGaussian(noiseRng) * noiseStd de syntheticDataset.ts."""
    if noise_std <= 0.0:
        return np.zeros(sample_count, dtype=np.float64)

    noise_seed = (seed ^ 0x85EBCA6B) & 0xFFFFFFFF
    # En el caso normal (99.9999999%), cada muestra consume exactamente 2 valores (u1, u2).
    pairs = mulberry32_vectorized(noise_seed, 2 * sample_count, start_step=1)
    u1 = pairs[0::2]
    u2 = pairs[1::2]

    if np.all(u1 > 1e-12):
        return np.sqrt(-2.0 * np.log(u1)) * np.cos(2.0 * np.pi * u2) * noise_std

    # Respaldo secuencial exacto si aparece algún u1 <= 1e-12 (probabilidad ~2.3e-10 por muestra)
    out = np.empty(sample_count, dtype=np.float64)
    state = noise_seed
    for i in range(sample_count):
        state, val1 = _mulberry32_step(state)
        while val1 <= 1e-12:
            state, val1 = _mulberry32_step(state)
        state, val2 = _mulberry32_step(state)
        out[i] = math.sqrt(-2.0 * math.log(val1)) * math.cos(2.0 * math.pi * val2) * noise_std
    return out


def generate_synthetic_dataset(
    sample_count: int,
    feature_count: int,
    seed: int = 42,
    noise_std: float = 0.1,
    custom_true_coefficients: Optional[Sequence[float]] = None,
) -> SyntheticDatasetPy:
    """Genera el dataset sintético reproducible idéntico al de las Etapas 5 y 6."""
    if sample_count < 10:
        raise ValueError("sample_count (N) debe ser >= 10.")
    if feature_count < 1 or feature_count > 512:
        raise ValueError("feature_count (D) debe estar entre 1 y 512.")

    estimated_bytes = (sample_count * feature_count + sample_count) * 4
    if estimated_bytes > SAFE_HOST_MEMORY_LIMIT_BYTES:
        raise MemoryError(
            f"El dataset requiere {estimated_bytes / (1024**2):.2f} MiB, superando el límite preventivo de 1024 MiB."
        )

    t0 = time.perf_counter()

    true_coefficients = create_true_coefficients(
        feature_count, seed, custom_true_coefficients
    )

    x_t = np.empty((feature_count, sample_count), dtype=np.float32)
    y_accum = np.full(sample_count, float(true_coefficients[0]), dtype=np.float64)
    scale = 2.0 * SQRT_3

    # Llenado por columnas (j = 0..D-1) en el mismo orden de llamadas a featureRng() que en TS
    for j in range(feature_count):
        start_step = j * sample_count + 1
        raw_u = mulberry32_vectorized(seed, sample_count, start_step=start_step)
        x_col = ((raw_u - 0.5) * scale).astype(np.float32)
        x_t[j, :] = x_col
        y_accum += float(true_coefficients[j + 1]) * x_col.astype(np.float64)

    noise = _generate_gaussian_noise_exact(seed, sample_count, noise_std)
    y = (y_accum + noise).astype(np.float32)

    y_f64 = y.astype(np.float64)
    y_mean = float(np.mean(y_f64))
    y_std = float(np.std(y_f64))

    gen_ms = (time.perf_counter() - t0) * 1000.0

    return SyntheticDatasetPy(
        dataset_id=f"ds_N{sample_count}_D{feature_count}_s{seed}_n{noise_std}",
        sample_count=sample_count,
        feature_count=feature_count,
        seed=seed,
        noise_std=noise_std,
        generation_time_ms=gen_ms,
        layout="column-major",
        x_t=x_t,
        y=y,
        true_coefficients=true_coefficients,
        y_mean=y_mean,
        y_std=y_std,
    )


def save_shared_dataset(dataset: SyntheticDatasetPy, path: Path) -> None:
    """Guarda un dataset en disco (.npz) como fuente común verificable."""
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(
        path,
        x_t=dataset.x_t,
        y=dataset.y,
        true_coefficients=dataset.true_coefficients,
        meta=np.array(
            [dataset.sample_count, dataset.feature_count, dataset.seed, dataset.noise_std],
            dtype=np.float64,
        ),
    )


def load_shared_dataset(path: Path) -> SyntheticDatasetPy:
    """Carga un dataset compartido desde archivo .npz."""
    t0 = time.perf_counter()
    data = np.load(path)
    x_t = np.ascontiguousarray(data["x_t"], dtype=np.float32)
    y = np.ascontiguousarray(data["y"], dtype=np.float32)
    true_coefficients = np.ascontiguousarray(data["true_coefficients"], dtype=np.float32)
    meta = data["meta"]
    n, d, seed, noise_std = int(meta[0]), int(meta[1]), int(meta[2]), float(meta[3])
    y_f64 = y.astype(np.float64)
    return SyntheticDatasetPy(
        dataset_id=f"ds_N{n}_D{d}_s{seed}_n{noise_std}",
        sample_count=n,
        feature_count=d,
        seed=seed,
        noise_std=noise_std,
        generation_time_ms=(time.perf_counter() - t0) * 1000.0,
        layout="column-major",
        x_t=x_t,
        y=y,
        true_coefficients=true_coefficients,
        y_mean=float(np.mean(y_f64)),
        y_std=float(np.std(y_f64)),
    )
