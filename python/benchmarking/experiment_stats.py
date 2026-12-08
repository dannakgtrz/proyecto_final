"""Estadísticas descriptivas reproducibles equivalentes a src/utils/experimentStats.ts.

Calcula media, mediana (interpolación lineal R-7), desviación estándar muestral (ddof=1),
mínimo, máximo, cuartiles Q1/Q3, IQR y detección de valores atípicos mediante criterio de
Tukey ([Q1 - 1.5·IQR, Q3 + 1.5·IQR] para n >= 4) SIN eliminarlos automáticamente.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np


@dataclass
class SummaryStats:
    """Resumen estadístico de una serie de repeticiones medidas."""

    count: int
    mean: float
    median: float
    std_dev: float
    min_val: float
    max_val: float
    q1: float
    q3: float
    iqr: float
    lower_fence: float
    upper_fence: float
    # Índices base 1 de repeticiones atípicas (conservadas en todos los cálculos)
    outlier_repetitions: list[int]


def compute_summary_stats(values: Sequence[float]) -> SummaryStats:
    """Calcula estadísticos equivalentes al módulo experimentStats.ts."""
    count = len(values)
    if count == 0:
        return SummaryStats(0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, [])

    arr = np.asarray(values, dtype=np.float64)
    mean = float(np.mean(arr))
    std_dev = float(np.std(arr, ddof=1)) if count > 1 else 0.0
    min_val = float(np.min(arr))
    max_val = float(np.max(arr))
    median = float(np.percentile(arr, 50.0, method="linear"))
    q1 = float(np.percentile(arr, 25.0, method="linear"))
    q3 = float(np.percentile(arr, 75.0, method="linear"))
    iqr = q3 - q1
    lower_fence = q1 - 1.5 * iqr
    upper_fence = q3 + 1.5 * iqr

    outliers: list[int] = []
    if count >= 4:
        for idx, val in enumerate(arr):
            if val < lower_fence or val > upper_fence:
                outliers.append(idx + 1)

    return SummaryStats(
        count=count,
        mean=mean,
        median=median,
        std_dev=std_dev,
        min_val=min_val,
        max_val=max_val,
        q1=q1,
        q3=q3,
        iqr=iqr,
        lower_fence=lower_fence,
        upper_fence=upper_fence,
        outlier_repetitions=outliers,
    )
