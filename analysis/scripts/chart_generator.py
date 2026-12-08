"""Sección 14 — Generador de 12 gráficas científicas finales en PNG a 300 DPI.

Todas las figuras se generan exclusivamente a partir de los resultados reales
auditados y normalizados de las Etapas 5, 6 y 7, con:
- Resolución fija de 300 DPI.
- Títulos académicos, ejes con unidades claras y leyendas legibles sin solapamiento.
- Paleta consistente y amigable con daltonismo (Okabe-Ito adaptada) para las 5 implementaciones.
- Escalas logarítmicas justificadas donde los tiempos abarcan varios órdenes de magnitud.
- Identificación explícita de configuraciones omitidas (nunca graficadas como 0).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd

from analysis.scripts.normalize_results import (
    CANONICAL_CONFIGS,
    IMPLEMENTATION_META,
    IMPLEMENTATION_ORDER,
    format_config_label,
)

DPI = 300

PALETTE: dict[str, str] = {
    "webgpu-native": "#0072B2",
    "tfjs-webgpu": "#009E73",
    "tfjs-webgl": "#E69F00",
    "tfjs-cpu": "#D55E00",
    "tf-python-cpu": "#7A3E9D",
}

MARKERS: dict[str, str] = {
    "webgpu-native": "o",
    "tfjs-webgpu": "s",
    "tfjs-webgl": "^",
    "tfjs-cpu": "D",
    "tf-python-cpu": "P",
}

LINESTYLES: dict[str, str] = {
    "webgpu-native": "-",
    "tfjs-webgpu": "--",
    "tfjs-webgl": "-.",
    "tfjs-cpu": ":",
    "tf-python-cpu": "-",
}


def _configure_matplotlib_style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "#FAFAFA",
            "axes.edgecolor": "#333333",
            "axes.linewidth": 0.9,
            "axes.grid": True,
            "grid.color": "#D8D8D8",
            "grid.linestyle": "--",
            "grid.linewidth": 0.6,
            "grid.alpha": 0.85,
            "font.family": "DejaVu Sans",
            "font.size": 9.5,
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.labelsize": 9.8,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.8,
            "legend.fontsize": 8.6,
            "legend.framealpha": 0.94,
            "legend.edgecolor": "#CCCCCC",
            "savefig.dpi": DPI,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.18,
        }
    )


def _config_xlabels() -> list[str]:
    return [f"{c['config_code']}\n{format_config_label(c['samples_n'], c['features_d'], c['epochs']).replace(' (', '\n(')}" for c in CANONICAL_CONFIGS]


def _save_fig(fig: plt.Figure, out_path: Path) -> str:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)
    return str(out_path)


def _plot_01_training_time(df_desc_main: pd.DataFrame, out_dir: Path) -> str:
    fig, ax = plt.subplots(figsize=(14.5, 6.4))
    sub = df_desc_main[df_desc_main["metric_key"] == "training_time_ms"]
    x = np.arange(len(CANONICAL_CONFIGS))
    n_impl = len(IMPLEMENTATION_ORDER)
    width = 0.155

    for idx, impl_id in enumerate(IMPLEMENTATION_ORDER):
        offset = (idx - (n_impl - 1) / 2.0) * width
        medians = []
        yerr_low = []
        yerr_high = []
        omitted_xs = []

        for ci_pos, cfg in enumerate(CANONICAL_CONFIGS):
            row = sub[(sub["config_index"] == cfg["config_index"]) & (sub["implementation_id"] == impl_id)]
            if row.empty:
                medians.append(np.nan)
                yerr_low.append(0.0)
                yerr_high.append(0.0)
                omitted_xs.append(ci_pos + offset)
            else:
                r = row.iloc[0]
                med = float(r["median_ms"])
                q1 = float(r["q1_ms"])
                q3 = float(r["q3_ms"])
                medians.append(med)
                yerr_low.append(max(0.0, med - q1))
                yerr_high.append(max(0.0, q3 - med))

        vals = np.array(medians, dtype=float)
        valid = np.isfinite(vals)
        ax.bar(
            x[valid] + offset,
            vals[valid],
            width=width * 0.92,
            color=PALETTE[impl_id],
            edgecolor="#222222",
            linewidth=0.5,
            label=IMPLEMENTATION_META[impl_id]["short_name"],
            zorder=3,
        )
        ax.errorbar(
            x[valid] + offset,
            vals[valid],
            yerr=[np.array(yerr_low)[valid], np.array(yerr_high)[valid]],
            fmt="none",
            ecolor="#111111",
            elinewidth=0.9,
            capsize=2.0,
            zorder=4,
        )
        for ox in omitted_xs:
            ax.plot(ox, 4.2, marker="x", markersize=6.2, color=PALETTE[impl_id], markeredgewidth=1.6, zorder=5)

    ax.set_yscale("log")
    ax.set_ylim(3.0, 55000.0)
    ax.set_xticks(x)
    ax.set_xticklabels(_config_xlabels(), fontsize=7.8)
    ax.set_ylabel("Tiempo de entrenamiento — Mediana e IQR [Q1, Q3] (ms, escala log₁₀)")
    ax.set_xlabel("Configuración experimental (N × D y épocas)")
    ax.set_title(
        "Comparación del Tiempo de Entrenamiento entre las Cinco Implementaciones (C01–C12)\n"
        "Intel Core i5-1334U / Intel Iris Xe / Chrome 158 vs. TensorFlow Python 2.21.0 (CPU oneDNN)",
        pad=12,
    )
    ax.plot([], [], marker="x", linestyle="none", color="#555555", markersize=6.5, markeredgewidth=1.6, label="Configuración omitida preventivamente (no = 0)")
    ax.legend(loc="upper left", ncol=3, frameon=True)
    fig.text(
        0.01,
        -0.02,
        "Nota: Repeticiones medidas (excluyendo warm-ups): n=5 en C01–C03 y C05–C07; n=3 en C04 y C08–C12. "
        "Marcas '×' indican omisiones preventivas: TF.js CPU en C08–C12 (>120M ops) y TF.js WebGL en C12 (>256 MiB).",
        fontsize=8.2,
        color="#444444",
    )
    return _save_fig(fig, out_dir / "01_training_time_comparison.png")


def _plot_02_total_time_and_phases(df_desc_main: pd.DataFrame, df_phases: pd.DataFrame, out_dir: Path) -> str:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14.5, 10.2), gridspec_kw={"height_ratios": [1.25, 1.0]})

    # Panel A: Tiempo total comparado
    sub = df_desc_main[df_desc_main["metric_key"] == "total_time_ms"]
    x = np.arange(len(CANONICAL_CONFIGS))
    n_impl = len(IMPLEMENTATION_ORDER)
    width = 0.155

    for idx, impl_id in enumerate(IMPLEMENTATION_ORDER):
        offset = (idx - (n_impl - 1) / 2.0) * width
        medians, yerr_l, yerr_h, omitted_xs = [], [], [], []
        for ci_pos, cfg in enumerate(CANONICAL_CONFIGS):
            row = sub[(sub["config_index"] == cfg["config_index"]) & (sub["implementation_id"] == impl_id)]
            if row.empty:
                medians.append(np.nan)
                yerr_l.append(0.0)
                yerr_h.append(0.0)
                omitted_xs.append(ci_pos + offset)
            else:
                r = row.iloc[0]
                med = float(r["median_ms"])
                medians.append(med)
                yerr_l.append(max(0.0, med - float(r["q1_ms"])))
                yerr_h.append(max(0.0, float(r["q3_ms"]) - med))
        vals = np.array(medians, dtype=float)
        valid = np.isfinite(vals)
        ax1.bar(
            x[valid] + offset,
            vals[valid],
            width=width * 0.92,
            color=PALETTE[impl_id],
            edgecolor="#222222",
            linewidth=0.5,
            label=IMPLEMENTATION_META[impl_id]["short_name"],
            zorder=3,
        )
        ax1.errorbar(
            x[valid] + offset,
            vals[valid],
            yerr=[np.array(yerr_l)[valid], np.array(yerr_h)[valid]],
            fmt="none",
            ecolor="#111111",
            elinewidth=0.9,
            capsize=2.0,
            zorder=4,
        )
        for ox in omitted_xs:
            ax1.plot(ox, 4.8, marker="x", markersize=6.2, color=PALETTE[impl_id], markeredgewidth=1.6, zorder=5)

    ax1.set_yscale("log")
    ax1.set_ylim(3.5, 58000.0)
    ax1.set_xticks(x)
    ax1.set_xticklabels(_config_xlabels(), fontsize=7.8)
    ax1.set_ylabel("Tiempo total — Mediana e IQR (ms, escala log₁₀)")
    ax1.set_title(
        "A. Comparación del Tiempo Total por Configuración (Comparabilidad Parcial entre Fases)\n"
        "WebGPU Nativo separa transferencia CPU→GPU; TF.js GPU la acopla al entrenamiento; CPU opera en RAM",
        pad=8,
    )
    ax1.plot([], [], marker="x", linestyle="none", color="#555555", markersize=6.5, markeredgewidth=1.6, label="Omitido preventivamente")
    ax1.legend(loc="upper left", ncol=3)

    # Panel B: Descomposición porcentual de fases en 4 configuraciones representativas
    rep_configs = [1, 6, 9, 11, 12]
    bar_labels = []
    init_prep_pcts, xfer_pcts, train_pcts, readback_pcts = [], [], [], []
    for ci in rep_configs:
        for impl_id in ["webgpu-native", "tfjs-webgpu", "tf-python-cpu"]:
            row = df_phases[(df_phases["config_index"] == ci) & (df_phases["implementation_id"] == impl_id)]
            if row.empty:
                continue
            r = row.iloc[0]
            tot = float(r["total_median_ms"])
            init_v = float(r["init_median_ms"]) if pd.notna(r["init_median_ms"]) else 0.0
            prep_v = float(r["data_prep_median_ms"]) if pd.notna(r["data_prep_median_ms"]) else 0.0
            xfer_v = float(r["transfer_explicit_median_ms"]) if pd.notna(r["transfer_explicit_median_ms"]) else 0.0
            tr_v = float(r["training_median_ms"]) if pd.notna(r["training_median_ms"]) else 0.0
            rb_v = float(r["readback_median_ms"]) if pd.notna(r["readback_median_ms"]) else 0.0
            denom = max(init_v + prep_v + xfer_v + tr_v + rb_v, 1e-9)
            init_prep_pcts.append((init_v + prep_v) / denom * 100.0)
            xfer_pcts.append(xfer_v / denom * 100.0)
            train_pcts.append(tr_v / denom * 100.0)
            readback_pcts.append(rb_v / denom * 100.0)
            short_tag = {"webgpu-native": "WGPU", "tfjs-webgpu": "TFjs-WG", "tf-python-cpu": "Py-CPU"}[impl_id]
            bar_labels.append(f"{r['config_code']}\n{short_tag}")

    xb = np.arange(len(bar_labels))
    p_init = np.array(init_prep_pcts)
    p_xfer = np.array(xfer_pcts)
    p_tr = np.array(train_pcts)
    p_rb = np.array(readback_pcts)

    ax2.bar(xb, p_tr, width=0.68, color="#2B6CB0", label="Entrenamiento (incluye subida diferida en TF.js WebGPU)")
    ax2.bar(xb, p_xfer, bottom=p_tr, width=0.68, color="#DD6B20", label="Transferencia explícita CPU→GPU (solo expuesta en WebGPU Nativo)")
    ax2.bar(xb, p_init, bottom=p_tr + p_xfer, width=0.68, color="#718096", label="Inicialización + Preparación de datos")
    ax2.bar(xb, p_rb, bottom=p_tr + p_xfer + p_init, width=0.68, color="#38A169", label="Readback / Recuperación de resultados")

    # Separadores verticales entre configuraciones
    for sep in [2.5, 5.5, 8.5, 11.5]:
        ax2.axvline(sep, color="#444444", linestyle=":", linewidth=0.9)

    ax2.set_ylim(0, 108)
    ax2.set_xticks(xb)
    ax2.set_xticklabels(bar_labels, fontsize=7.8)
    ax2.set_ylabel("Composición del tiempo total (%)")
    ax2.set_title(
        "B. Composición Porcentual de Fases en Escalas Clave (C01: 1k×2, C06: 10k×50, C09: 100k×100, C11: 1M×50, C12: 1M×100)",
        pad=8,
    )
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2)
    fig.tight_layout()
    return _save_fig(fig, out_dir / "02_total_time_comparison.png")


def _plot_03_scalability_by_n(df_scale_n_d2: pd.DataFrame, out_dir: Path) -> str:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.6))

    for impl_id in IMPLEMENTATION_ORDER:
        sub = df_scale_n_d2[df_scale_n_d2["implementation_id"] == impl_id].sort_values("samples_n")
        if sub.empty:
            continue
        ax1.plot(
            sub["samples_n"],
            sub["train_ms_per_epoch"],
            marker=MARKERS[impl_id],
            linestyle=LINESTYLES[impl_id],
            color=PALETTE[impl_id],
            linewidth=2.0,
            markersize=7.0,
            label=IMPLEMENTATION_META[impl_id]["short_name"],
        )
        ax2.plot(
            sub["samples_n"],
            sub["train_ns_per_sample_epoch"],
            marker=MARKERS[impl_id],
            linestyle=LINESTYLES[impl_id],
            color=PALETTE[impl_id],
            linewidth=2.0,
            markersize=7.0,
            label=IMPLEMENTATION_META[impl_id]["short_name"],
        )

    # Línea guía pendiente lineal O(N) en Panel A
    ns_ref = np.array([1e4, 1e6])
    ax1.plot(ns_ref, 0.025 * (ns_ref / 1e4), linestyle=":", color="#666666", linewidth=1.2, label="Referencia lineal O(N)")

    for ax in (ax1, ax2):
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks([1_000, 10_000, 100_000, 1_000_000])
        ax.set_xticklabels(["1k\n(100e, n=5)", "10k\n(100e, n=5)", "100k\n(100e, n=5)", "1M\n(50e, n=3)"])
        ax.xaxis.set_minor_formatter(ticker.NullFormatter())
        ax.axvline(316_228, color="#888888", linestyle="--", linewidth=0.9, alpha=0.8)
        ax.set_xlabel("Número de muestras N (D = 2 constante)")

    ax1.set_ylabel("Tiempo de entrenamiento normalizado (ms / época, log₁₀)")
    ax1.set_title("A. Escalabilidad por N (D = 2): Tiempo por Época")
    ax1.annotate("Cambio E: 100→50\n(normalizado por época)", xy=(316_228, 0.06), xytext=(110_000, 0.03), fontsize=7.8, color="#444444")
    ax1.legend(loc="upper left", fontsize=8.2)

    ax2.set_ylabel("Costo amortizado por muestra y época (ns / muestra·época, log₁₀)")
    ax2.set_title("B. Amortización de Sobrecarga Fija al Crecer N (D = 2)")
    ax2.legend(loc="upper right", fontsize=8.2)

    fig.suptitle(
        "Análisis de Escalabilidad según el Número de Muestras N (D = 2 constante)",
        fontsize=12.5,
        fontweight="bold",
        y=1.02,
    )
    fig.tight_layout()
    return _save_fig(fig, out_dir / "03_scalability_by_n.png")


def _plot_04_scalability_by_d(df_scale_d_all: pd.DataFrame, out_dir: Path) -> str:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.6))

    sub_10k = df_scale_d_all[df_scale_d_all["samples_n"] == 10_000]
    sub_1m = df_scale_d_all[df_scale_d_all["samples_n"] == 1_000_000]

    for impl_id in IMPLEMENTATION_ORDER:
        s1 = sub_10k[sub_10k["implementation_id"] == impl_id].sort_values("features_d")
        if not s1.empty:
            ax1.plot(
                s1["features_d"],
                s1["train_median_ms"],
                marker=MARKERS[impl_id],
                linestyle=LINESTYLES[impl_id],
                color=PALETTE[impl_id],
                linewidth=2.0,
                markersize=7.0,
                label=IMPLEMENTATION_META[impl_id]["short_name"],
            )
        s2 = sub_1m[sub_1m["implementation_id"] == impl_id].sort_values("features_d")
        if not s2.empty:
            ax2.plot(
                s2["features_d"],
                s2["train_ms_per_epoch"],
                marker=MARKERS[impl_id],
                linestyle=LINESTYLES[impl_id],
                color=PALETTE[impl_id],
                linewidth=2.0,
                markersize=7.0,
                label=IMPLEMENTATION_META[impl_id]["short_name"],
            )

    ax1.set_yscale("log")
    ax1.set_xticks([2, 10, 50, 100])
    ax1.set_xlabel("Número de características D (N = 10,000, E = 100 constantes)")
    ax1.set_ylabel("Tiempo de entrenamiento bruto — Mediana (ms, escala log₁₀)")
    ax1.set_title("A. Escalabilidad por D con Épocas Estrictamente Constantes\n(N = 10,000, E = 100, n = 5 repeticiones)")
    ax1.legend(loc="upper left", fontsize=8.3)

    ax2.set_yscale("log")
    ax2.set_ylim(1.8, 520.0)
    ax2.set_xticks([2, 10, 50, 100])
    ax2.set_xticklabels(["2\n(50e)", "10\n(50e)", "50\n(30e)", "100\n(30e)"])
    ax2.set_xlabel("Número de características D (N = 1,000,000, n = 3)")
    ax2.set_ylabel("Tiempo de entrenamiento normalizado (ms / época, escala log₁₀)")
    ax2.set_title("B. Escalabilidad por D en Gran Escala (Normalizado ms/época)\n(TF.js CPU omitido en D≥10; TF.js WebGL omitido en D=100)")
    ax2.annotate("TF.js CPU:\nsolo D=2\n(D≥10 omitido)", xy=(2, 201.9), xytext=(15, 78), arrowprops={"arrowstyle": "->", "color": PALETTE["tfjs-cpu"], "lw": 1.2}, fontsize=8.0, color=PALETTE["tfjs-cpu"], bbox={"boxstyle": "round,pad=0.25", "facecolor": "#FFF5F0", "edgecolor": PALETTE["tfjs-cpu"]})
    ax2.annotate("TF.js WebGL omitido\nen D=100 (>256 MiB)", xy=(50, 159.9), xytext=(58, 280), arrowprops={"arrowstyle": "->", "color": PALETTE["tfjs-webgl"], "lw": 1.2}, fontsize=8.0, color="#9C6500", bbox={"boxstyle": "round,pad=0.25", "facecolor": "#FFFDF0", "edgecolor": PALETTE["tfjs-webgl"]})
    ax2.legend(loc="lower right", fontsize=8.3)

    fig.suptitle(
        "Análisis de Escalabilidad según el Número de Características D",
        fontsize=12.5,
        fontweight="bold",
        y=1.02,
    )
    fig.tight_layout()
    return _save_fig(fig, out_dir / "04_scalability_by_d.png")


def _plot_05_mse_comparison(df_quality: pd.DataFrame, out_dir: Path) -> str:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14.0, 8.2), gridspec_kw={"height_ratios": [1.0, 1.0]})
    x = np.arange(len(CANONICAL_CONFIGS))

    # Panel A: MSE mediano en las 12 configs
    for impl_id in IMPLEMENTATION_ORDER:
        ys = []
        for cfg in CANONICAL_CONFIGS:
            row = df_quality[(df_quality["config_index"] == cfg["config_index"]) & (df_quality["implementation_id"] == impl_id)]
            ys.append(float(row["mse_median"].iloc[0]) if not row.empty else np.nan)
        ax1.plot(
            x,
            ys,
            marker=MARKERS[impl_id],
            linestyle=LINESTYLES[impl_id],
            color=PALETTE[impl_id],
            linewidth=1.8,
            markersize=6.5,
            alpha=0.9,
            label=IMPLEMENTATION_META[impl_id]["short_name"],
        )
    ax1.axhline(0.01, color="#333333", linestyle=":", linewidth=1.2, label="Varianza teórica del ruido (σ² = 0.01)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(_config_xlabels(), fontsize=7.8)
    ax1.set_ylabel("MSE mediano (unidades de y²)")
    ax1.set_title("A. Error Cuadrático Medio (MSE) Mediano entre Implementaciones (Las 5 curvas se superponen completamente)")
    ax1.legend(loc="lower right", ncol=3, fontsize=8.2)

    # Panel B: ΔMSE = |MSE_A - MSE_WebGPU| (escala log con piso visual 1e-10 para ceros exactos)
    floor_val = 1e-10
    compared = ["tfjs-webgpu", "tfjs-webgl", "tfjs-cpu", "tf-python-cpu"]
    width = 0.19
    for idx, impl_id in enumerate(compared):
        offset = (idx - 1.5) * width
        vals = []
        exact_zero_xs = []
        for ci_pos, cfg in enumerate(CANONICAL_CONFIGS):
            row = df_quality[(df_quality["config_index"] == cfg["config_index"]) & (df_quality["implementation_id"] == impl_id)]
            if row.empty:
                vals.append(np.nan)
            else:
                dm = float(row["delta_mse_vs_webgpu"].iloc[0])
                if dm < floor_val:
                    vals.append(floor_val)
                    exact_zero_xs.append(ci_pos + offset)
                else:
                    vals.append(dm)
        arr = np.array(vals, dtype=float)
        valid = np.isfinite(arr)
        ax2.bar(
            x[valid] + offset,
            arr[valid],
            width=width * 0.9,
            color=PALETTE[impl_id],
            edgecolor="#222222",
            linewidth=0.45,
            label=IMPLEMENTATION_META[impl_id]["short_name"],
            zorder=3,
        )
        for zx in exact_zero_xs:
            ax2.plot(zx, floor_val * 1.15, marker="v", markersize=4.5, color="#222222", zorder=4)

    ax2.axhline(1e-6, color="#C53030", linestyle="--", linewidth=1.3, label="Umbral de tolerancia f32 (1×10⁻⁶)")
    ax2.set_yscale("log")
    ax2.set_ylim(5e-11, 5e-6)
    ax2.set_xticks(x)
    ax2.set_xticklabels(_config_xlabels(), fontsize=8.0)
    ax2.set_ylabel("ΔMSE = |MSE_A − MSE_WebGPU| (escala log₁₀)")
    ax2.set_title("B. Desviación Absoluta de MSE frente a WebGPU Nativo (Todas ≤ 1.0×10⁻⁸; triángulos ▼ = ΔMSE exacto 0.0)")
    ax2.legend(loc="upper left", ncol=3, fontsize=8.2)
    fig.tight_layout()
    return _save_fig(fig, out_dir / "05_mse_comparison.png")


def _plot_06_r2_comparison(df_quality: pd.DataFrame, out_dir: Path) -> str:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14.0, 8.2))
    x = np.arange(len(CANONICAL_CONFIGS))

    for impl_id in IMPLEMENTATION_ORDER:
        ys = []
        for cfg in CANONICAL_CONFIGS:
            row = df_quality[(df_quality["config_index"] == cfg["config_index"]) & (df_quality["implementation_id"] == impl_id)]
            ys.append(float(row["r2_median"].iloc[0]) if not row.empty else np.nan)
        ax1.plot(
            x,
            ys,
            marker=MARKERS[impl_id],
            linestyle=LINESTYLES[impl_id],
            color=PALETTE[impl_id],
            linewidth=1.8,
            markersize=6.5,
            label=IMPLEMENTATION_META[impl_id]["short_name"],
        )

    ax1.set_ylim(0.9965, 1.0004)
    ax1.set_xticks(x)
    ax1.set_xticklabels(_config_xlabels(), fontsize=8.0)
    ax1.set_ylabel("Coeficiente de determinación R² (mediana)")
    ax1.set_title("A. Coeficiente de Determinación R² en Repeticiones Medidas (100% convergidas; ΔR² máx = 3.0×10⁻⁸)")
    ax1.legend(loc="lower right", ncol=3, fontsize=8.2)

    # Panel B: Error máximo de coeficientes frente a coeficientes verdaderos β_real (verifica calidad de parámetros, no solo R²)
    width = 0.155
    for idx, impl_id in enumerate(IMPLEMENTATION_ORDER):
        offset = (idx - 2.0) * width
        errs = []
        for cfg in CANONICAL_CONFIGS:
            row = df_quality[(df_quality["config_index"] == cfg["config_index"]) & (df_quality["implementation_id"] == impl_id)]
            errs.append(float(row["max_coef_error_vs_true"].iloc[0]) if not row.empty else np.nan)
        arr = np.array(errs, dtype=float)
        valid = np.isfinite(arr)
        ax2.bar(
            x[valid] + offset,
            arr[valid],
            width=width * 0.9,
            color=PALETTE[impl_id],
            edgecolor="#222222",
            linewidth=0.4,
            label=IMPLEMENTATION_META[impl_id]["short_name"],
        )

    ax2.set_yscale("log")
    ax2.set_xticks(x)
    ax2.set_xticklabels(_config_xlabels(), fontsize=8.0)
    ax2.set_ylabel("Error máximo en coeficientes max|β̂ − β_real| (log₁₀)")
    ax2.set_title(
        "B. Error Máximo de Coeficientes Estimados frente a β_real (Barras idénticas entre implementaciones;\n"
        "diferencias entre backends ≤ 1.19×10⁻⁷ en TF.js vs WebGPU y ≤ 1.91×10⁻⁶ en TF Python vs NumPy f64)"
    )
    ax2.legend(loc="upper right", ncol=3, fontsize=8.2)
    fig.tight_layout()
    return _save_fig(fig, out_dir / "06_r2_comparison.png")


def _plot_07_speedup(df_speedup_train: pd.DataFrame, df_speedup_total: pd.DataFrame, out_dir: Path) -> str:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14.5, 9.5))
    x = np.arange(len(CANONICAL_CONFIGS))
    compared = ["tfjs-webgpu", "tfjs-webgl", "tfjs-cpu", "tf-python-cpu"]
    width = 0.19

    for ax, df_sp, title in [
        (ax1, df_speedup_train, "A. Speedup en Tiempo de Entrenamiento (Speedup = T_comparada / T_WebGPU)"),
        (ax2, df_speedup_total, "B. Speedup en Tiempo Total Comparable — Parcial (Speedup = T_comparada / T_WebGPU)"),
    ]:
        ax.axhspan(1.0, 500.0, color="#E6F4EA", alpha=0.45, zorder=0)
        ax.axhspan(0.11, 1.0, color="#FCE8E6", alpha=0.45, zorder=0)
        ax.axhline(1.0, color="#111111", linestyle="--", linewidth=1.3, zorder=2, label="Equivalencia (1.0×)")

        for idx, impl_id in enumerate(compared):
            col = f"speedup_{impl_id.replace('-', '_')}_x"
            offset = (idx - 1.5) * width
            vals = df_sp[col].to_numpy(dtype=float)
            valid = np.isfinite(vals)
            bars = ax.bar(
                x[valid] + offset,
                vals[valid],
                width=width * 0.9,
                color=PALETTE[impl_id],
                edgecolor="#222222",
                linewidth=0.5,
                label=f"{IMPLEMENTATION_META[impl_id]['short_name']} / WebGPU",
                zorder=3,
            )
            for bar, v in zip(bars, vals[valid]):
                va = "bottom" if v >= 1.0 else "top"
                y_txt = v * 1.12 if v >= 1.0 else v * 0.88
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    y_txt,
                    f"{v:.2f}×" if v < 10 else f"{v:.1f}×",
                    ha="center",
                    va=va,
                    fontsize=6.6,
                    rotation=90,
                    color="#111111",
                )
            for ci_pos in np.where(~valid)[0]:
                ax.plot(ci_pos + offset, 0.25, marker="x", markersize=6.0, color=PALETTE[impl_id], markeredgewidth=1.6, zorder=4)

        ax.set_yscale("log")
        ax.set_ylim(0.11, 450.0)
        ax.set_xticks(x)
        ax.set_xticklabels(_config_xlabels(), fontsize=7.8)
        ax.set_ylabel("Speedup = T_comp / T_WebGPU (×, log₁₀)")
        ax.set_title(title, pad=8)
        ax.text(
            11.45,
            235.0,
            "WebGPU Nativo más rápido (>1×)",
            ha="right",
            fontsize=8.3,
            fontweight="bold",
            color="#1E6B3A",
            bbox={"boxstyle": "round,pad=0.22", "facecolor": "#F0FFF4", "edgecolor": "#2F855A", "alpha": 0.94},
            zorder=6,
        )
        ax.text(
            11.45,
            0.135,
            "Implementación comparada más rápida (<1×)",
            ha="right",
            fontsize=8.3,
            fontweight="bold",
            color="#9B2C2C",
            bbox={"boxstyle": "round,pad=0.22", "facecolor": "#FFF5F5", "edgecolor": "#C53030", "alpha": 0.95},
            zorder=6,
        )

    ax1.plot([], [], marker="x", linestyle="none", color="#555555", markersize=6.0, markeredgewidth=1.6, label="Configuración omitida")
    ax1.legend(loc="upper left", ncol=3, fontsize=8.3)
    fig.tight_layout()
    return _save_fig(fig, out_dir / "07_speedup_vs_webgpu.png")


def _plot_08_breakeven(df_measured: pd.DataFrame, df_crossings: pd.DataFrame, out_dir: Path) -> str:
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 10.0))
    ax1, ax2, ax3, ax4 = axes.ravel()

    def get_curve(impl_id: str, cfg_ids: list[int], metric: str, per_epoch: bool) -> tuple[np.ndarray, np.ndarray]:
        xs, ys = [], []
        for ci in cfg_ids:
            sub = df_measured[(df_measured["config_index"] == ci) & (df_measured["implementation_id"] == impl_id)]
            if sub.empty:
                continue
            ep = int(sub["epochs"].iloc[0])
            val = float(sub[metric].median())
            if per_epoch:
                val /= ep
            xs.append(float(sub["samples_n"].iloc[0] if len(set(cfg_ids) & {1, 2, 3, 4}) >= 3 and ci in {1, 2, 3, 4} else sub["features_d"].iloc[0]))
            ys.append(val)
        return np.array(xs), np.array(ys)

    # Panel A: WebGPU Nativo vs TF Python CPU por N (D = 2, ms/época) — Cruce en [10k, 100k], N*≈58,054
    for impl_id in ["webgpu-native", "tf-python-cpu", "tfjs-webgpu"]:
        xs, ys = [], []
        for ci in [1, 2, 3, 4]:
            sub = df_measured[(df_measured["config_index"] == ci) & (df_measured["implementation_id"] == impl_id)]
            xs.append(float(sub["samples_n"].iloc[0]))
            ys.append(float(sub["training_time_ms"].median()) / int(sub["epochs"].iloc[0]))
        ax1.plot(xs, ys, marker=MARKERS[impl_id], color=PALETTE[impl_id], linewidth=2.1, markersize=7, label=IMPLEMENTATION_META[impl_id]["short_name"])
    ax1.axvspan(10_000, 100_000, color="#FFF3CD", alpha=0.55, label="Intervalo medido de cruce [10k, 100k]")
    ax1.axvline(58053.6, color="#B83280", linestyle="--", linewidth=1.4, label="Est. interpolada log-lineal N*≈58,054")
    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_xticks([1_000, 10_000, 100_000, 1_000_000])
    ax1.set_xticklabels(["1k", "10k", "100k", "1M"])
    ax1.xaxis.set_minor_formatter(ticker.NullFormatter())
    ax1.set_xlabel("Muestras N (D = 2)")
    ax1.set_ylabel("Entrenamiento (ms / época, log₁₀)")
    ax1.set_title("A. WebGPU Nativo vs. TF Python CPU y TF.js WebGPU por N\n(Cruce en [10k, 100k]; TF.js WebGPU sin cruce vs Python)")
    ax1.legend(loc="upper left", fontsize=7.6)

    # Panel B: WebGPU Nativo vs TF Python CPU por D en N=1M (ms/época, entrenamiento y total)
    for impl_id in ["webgpu-native", "tf-python-cpu"]:
        xs_d, ys_tr, ys_tot = [], [], []
        for ci in [4, 10, 11, 12]:
            sub = df_measured[(df_measured["config_index"] == ci) & (df_measured["implementation_id"] == impl_id)]
            ep = int(sub["epochs"].iloc[0])
            xs_d.append(float(sub["features_d"].iloc[0]))
            ys_tr.append(float(sub["training_time_ms"].median()) / ep)
            ys_tot.append(float(sub["total_time_ms"].median()) / ep)
        ax2.plot(xs_d, ys_tr, marker=MARKERS[impl_id], color=PALETTE[impl_id], linewidth=2.1, linestyle="-", label=f"{IMPLEMENTATION_META[impl_id]['short_name']} (Entren.)")
        ax2.plot(xs_d, ys_tot, marker=MARKERS[impl_id], color=PALETTE[impl_id], linewidth=1.4, linestyle=":", alpha=0.8, label=f"{IMPLEMENTATION_META[impl_id]['short_name']} (Total)")
    ax2.axvspan(50, 100, color="#FDE8E8", alpha=0.5, label="Reversión en [50, 100] (saturación 381 MiB)")
    ax2.axvline(67.9, color="#C53030", linestyle="--", linewidth=1.3, label="Est. interpolada entren. D*≈67.9")
    ax2.set_yscale("log")
    ax2.set_xticks([2, 10, 50, 100])
    ax2.set_xlabel("Características D (N = 1,000,000)")
    ax2.set_ylabel("Tiempo normalizado (ms / época, log₁₀)")
    ax2.set_title("B. Reversión de Ventaja a Gran Escala (N = 1M): WebGPU vs. Python\n(WebGPU gana entren. en D=2..50; Python recupera ventaja en D=100)")
    ax2.legend(loc="upper left", fontsize=7.4)

    # Panel C: WebGPU Nativo vs TF.js WebGPU en N=10k (E=100) y N=100k (E=50)
    for impl_id in ["webgpu-native", "tfjs-webgpu"]:
        xs10, ys10 = [], []
        for ci in [2, 5, 6, 7]:
            sub = df_measured[(df_measured["config_index"] == ci) & (df_measured["implementation_id"] == impl_id)]
            xs10.append(float(sub["features_d"].iloc[0]))
            ys10.append(float(sub["training_time_ms"].median()))
        ax3.plot(xs10, ys10, marker=MARKERS[impl_id], color=PALETTE[impl_id], linewidth=2.0, linestyle="-", label=f"{IMPLEMENTATION_META[impl_id]['short_name']} (N=10k, 100e)")

        xs100, ys100 = [], []
        for ci in [8, 9]:
            sub = df_measured[(df_measured["config_index"] == ci) & (df_measured["implementation_id"] == impl_id)]
            xs100.append(float(sub["features_d"].iloc[0]))
            ys100.append(float(sub["training_time_ms"].median()))
        ax3.plot(xs100, ys100, marker=MARKERS[impl_id], color=PALETTE[impl_id], linewidth=2.0, linestyle="--", label=f"{IMPLEMENTATION_META[impl_id]['short_name']} (N=100k, 50e)")

    ax3.axvspan(50, 100, color="#E6FFFA", alpha=0.55, label="Región de transición D∈[50,100]")
    ax3.set_yscale("log")
    ax3.set_xticks([2, 10, 50, 100])
    ax3.set_xlabel("Características D")
    ax3.set_ylabel("Tiempo de entrenamiento bruto (ms, log₁₀)")
    ax3.set_title("C. WebGPU Nativo vs. TF.js WebGPU: Cruces No Monotónicos\n(N=10k cruza en D*≈95.1; N=100k revierte a WebGPU en D*≈63.6)")
    ax3.legend(loc="lower right", fontsize=7.5)

    # Panel D: WebGPU Nativo vs TF.js WebGL y TF.js CPU (SIN CRUCE OBSERVADO)
    for impl_id in ["webgpu-native", "tfjs-webgl", "tfjs-cpu"]:
        xs, ys = [], []
        for ci in [1, 2, 3, 4]:
            sub = df_measured[(df_measured["config_index"] == ci) & (df_measured["implementation_id"] == impl_id)]
            xs.append(float(sub["samples_n"].iloc[0]))
            ys.append(float(sub["training_time_ms"].median()) / int(sub["epochs"].iloc[0]))
        ax4.plot(xs, ys, marker=MARKERS[impl_id], color=PALETTE[impl_id], linewidth=2.1, markersize=7, label=IMPLEMENTATION_META[impl_id]["short_name"])
    ax4.set_xscale("log")
    ax4.set_yscale("log")
    ax4.set_xticks([1_000, 10_000, 100_000, 1_000_000])
    ax4.set_xticklabels(["1k", "10k", "100k", "1M"])
    ax4.xaxis.set_minor_formatter(ticker.NullFormatter())
    ax4.set_xlabel("Muestras N (D = 2)")
    ax4.set_ylabel("Entrenamiento (ms / época, log₁₀)")
    ax4.set_title("D. WebGPU Nativo vs. TF.js WebGL y TF.js CPU\n(Sin break-even en el rango evaluado: WebGPU Nativo domina 100%)")
    ax4.text(12_000, 0.38, "Sin cruce observado en [1k, 1M]\n(no se extrapola fuera del rango)", fontsize=8.3, bbox={"boxstyle": "round", "facecolor": "#EDF2F7", "edgecolor": "#4A5568"})
    ax4.legend(loc="upper left", fontsize=8.0)

    fig.suptitle(
        "Análisis de Puntos de Equilibrio (Break-Even Point) entre Implementaciones\n"
        "Nota: Las líneas verticales punteadas son estimaciones interpoladas log-lineales dentro de intervalos medidos, no mediciones directas.",
        fontsize=12.0,
        fontweight="bold",
        y=1.02,
    )
    fig.tight_layout()
    return _save_fig(fig, out_dir / "08_breakeven_analysis.png")


def _plot_09_warmup(df_warmup: pd.DataFrame, out_dir: Path) -> str:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14.5, 9.2), gridspec_kw={"height_ratios": [1.25, 1.0]})
    x = np.arange(len(CANONICAL_CONFIGS))

    # Panel A: Razón Warm-up / Mediana medida en Tiempo Total por configuración
    for impl_id in IMPLEMENTATION_ORDER:
        ys = []
        for cfg in CANONICAL_CONFIGS:
            row = df_warmup[(df_warmup["config_index"] == cfg["config_index"]) & (df_warmup["implementation_id"] == impl_id)]
            ys.append(float(row["total_warmup_ratio"].iloc[0]) if not row.empty else np.nan)
        ax1.plot(
            x,
            ys,
            marker=MARKERS[impl_id],
            linestyle=LINESTYLES[impl_id],
            color=PALETTE[impl_id],
            linewidth=2.0,
            markersize=6.8,
            label=IMPLEMENTATION_META[impl_id]["short_name"],
        )

    ax1.axhline(1.0, color="#222222", linestyle="--", linewidth=1.1, label="Sin penalización (1.0×)")
    ax1.annotate(
        "TF Python CPU C01:\n118.7× (869 ms vs 7.3 ms)\nTrazado frío @tf.function",
        xy=(0, 118.72),
        xytext=(1.1, 68.0),
        arrowprops={"arrowstyle": "->", "color": PALETTE["tf-python-cpu"], "lw": 1.3},
        fontsize=8.2,
        fontweight="bold",
        color=PALETTE["tf-python-cpu"],
        bbox={"boxstyle": "round,pad=0.3", "facecolor": "#FAF5FF", "edgecolor": PALETTE["tf-python-cpu"]},
    )
    # Anotar anomalía C09 WebGL
    c09_webgl = df_warmup[(df_warmup["config_index"] == 9) & (df_warmup["implementation_id"] == "tfjs-webgl")]
    if not c09_webgl.empty:
        r_val = float(c09_webgl["total_warmup_ratio"].iloc[0])
        ax1.annotate(
            "Anomalía C09 TF.js WebGL:\nwarm-up no convergió (R²=-3.01)\n(reps 1–3 sí convergieron)",
            xy=(8, r_val),
            xytext=(5.2, 22.0),
            arrowprops={"arrowstyle": "->", "color": "#C53030", "lw": 1.2},
            fontsize=7.9,
            color="#9B2C2C",
            bbox={"boxstyle": "round,pad=0.3", "facecolor": "#FFF5F5", "edgecolor": "#C53030"},
        )

    ax1.set_yscale("log")
    ax1.set_ylim(0.7, 220.0)
    ax1.set_xticks(x)
    ax1.set_xticklabels(_config_xlabels(), fontsize=8.0)
    ax1.set_ylabel("Razón Warm-up / Mediana medida (×, log₁₀)")
    ax1.set_title("A. Impacto del Warm-up sobre el Tiempo Total a lo Largo de C01–C12 (Navegador vs. Python Nativo)")
    ax1.legend(loc="upper right", ncol=3, fontsize=8.2)

    # Panel B: Comparación C01 (primer arranque absoluto) vs Mediana de C02–C12 (estado caliente)
    impl_names = [IMPLEMENTATION_META[i]["short_name"] for i in IMPLEMENTATION_ORDER]
    c01_ratios = []
    rest_medians = []
    for impl_id in IMPLEMENTATION_ORDER:
        sub = df_warmup[df_warmup["implementation_id"] == impl_id]
        c01_ratios.append(float(sub[sub["config_index"] == 1]["total_warmup_ratio"].iloc[0]))
        rest_medians.append(float(sub[sub["config_index"] > 1]["total_warmup_ratio"].median()))

    xi = np.arange(len(IMPLEMENTATION_ORDER))
    w = 0.34
    b1 = ax2.bar(xi - w / 2, c01_ratios, width=w, color="#C53030", edgecolor="#222222", label="Primera ejecución absoluta de sesión (C01)")
    b2 = ax2.bar(xi + w / 2, rest_medians, width=w, color="#3182CE", edgecolor="#222222", label="Mediana del factor warm-up en configuraciones posteriores (C02–C12)")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2.0, h * 1.12, f"{h:.2f}×", ha="center", va="bottom", fontsize=8.2, fontweight="bold")
    ax2.axhline(1.0, color="#222222", linestyle="--", linewidth=1.0)
    ax2.set_yscale("log")
    ax2.set_ylim(0.7, 250.0)
    ax2.set_xticks(xi)
    ax2.set_xticklabels(impl_names, fontsize=9.0)
    ax2.set_ylabel("Factor Warm-up / Mediana (×, log₁₀)")
    ax2.set_title("B. Arranque Frío de Sesión (C01) frente a Reutilización de Caché/Grafo en C02–C12")
    ax2.legend(loc="upper left", fontsize=8.5)
    fig.tight_layout()
    return _save_fig(fig, out_dir / "09_warmup_vs_measured.png")


def _plot_10_dispersion_variability(
    df_measured: pd.DataFrame,
    df_desc_main: pd.DataFrame,
    df_outliers: pd.DataFrame,
    out_dir: Path,
) -> str:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14.5, 9.6), gridspec_kw={"height_ratios": [1.15, 1.0]})

    # Panel A: Dispersión real de repeticiones individuales + medianas + atípicos Tukey IQR en 6 configs representativas
    rep_cfgs = [1, 2, 3, 6, 9, 11]
    sub_m = df_measured[df_measured["config_index"].isin(rep_cfgs)]
    out_tr = df_outliers[df_outliers["metric_key"] == "training_time_ms"] if not df_outliers.empty else pd.DataFrame()
    out_keys = set(zip(out_tr["config_index"], out_tr["implementation_id"], out_tr["repetition_number"])) if not out_tr.empty else set()

    x_pos = np.arange(len(rep_cfgs))
    n_impl = len(IMPLEMENTATION_ORDER)
    span = 0.72
    offsets = np.linspace(-span / 2, span / 2, n_impl)

    for idx, impl_id in enumerate(IMPLEMENTATION_ORDER):
        first_normal = True
        for c_i, ci in enumerate(rep_cfgs):
            grp = sub_m[(sub_m["config_index"] == ci) & (sub_m["implementation_id"] == impl_id)]
            if grp.empty:
                continue
            cx = c_i + offsets[idx]
            vals = grp["training_time_ms"].to_numpy(dtype=float)
            reps = grp["repetition_number"].to_numpy(dtype=int)
            med = float(np.median(vals))
            ax1.plot([cx - 0.04, cx + 0.04], [med, med], color="#111111", linewidth=2.2, zorder=4)
            ax1.plot([cx, cx], [float(np.min(vals)), float(np.max(vals))], color=PALETTE[impl_id], linewidth=1.2, alpha=0.65, zorder=2)

            for v, r_num in zip(vals, reps):
                if (ci, impl_id, r_num) in out_keys:
                    ax1.scatter(cx, v, marker="*", s=95, color="#E53E3E", edgecolor="#111111", linewidth=0.5, zorder=6)
                else:
                    ax1.scatter(
                        cx,
                        v,
                        marker=MARKERS[impl_id],
                        s=32,
                        color=PALETTE[impl_id],
                        edgecolor="#222222",
                        linewidth=0.4,
                        alpha=0.88,
                        zorder=5,
                        label=IMPLEMENTATION_META[impl_id]["short_name"] if first_normal else None,
                    )
                    first_normal = False

    ax1.scatter([], [], marker="*", s=95, color="#E53E3E", edgecolor="#111111", label="Valor atípico Tukey IQR (conservado)")
    ax1.plot([], [], color="#111111", linewidth=2.2, label="Mediana de repeticiones")
    ax1.set_yscale("log")
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels([f"{CANONICAL_CONFIGS[ci-1]['config_code']}\n{format_config_label(CANONICAL_CONFIGS[ci-1]['samples_n'], CANONICAL_CONFIGS[ci-1]['features_d'], CANONICAL_CONFIGS[ci-1]['epochs'])}\n(n={CANONICAL_CONFIGS[ci-1]['expected_reps']})" for ci in rep_cfgs], fontsize=8.5)
    ax1.set_ylabel("Tiempo de entrenamiento individual (ms, log₁₀)")
    ax1.set_title("A. Dispersión de Repeticiones Medidas y Valores Atípicos Tukey IQR en Escalas Representativas")
    ax1.legend(loc="upper left", ncol=4, fontsize=8.0)

    # Panel B: Mapa de calor de Coeficiente de Variación (CV %) en entrenamiento para las 12 configs × 5 impls
    sub_tr = df_desc_main[df_desc_main["metric_key"] == "training_time_ms"]
    mat = np.full((len(IMPLEMENTATION_ORDER), len(CANONICAL_CONFIGS)), np.nan)
    for r_i, impl_id in enumerate(IMPLEMENTATION_ORDER):
        for c_i, cfg in enumerate(CANONICAL_CONFIGS):
            row = sub_tr[(sub_tr["config_index"] == cfg["config_index"]) & (sub_tr["implementation_id"] == impl_id)]
            if not row.empty:
                mat[r_i, c_i] = float(row["cv_pct"].iloc[0])

    cmap = plt.cm.YlOrRd.copy()
    cmap.set_bad(color="#E2E8F0")
    im = ax2.imshow(mat, aspect="auto", cmap=cmap, vmin=0, vmax=60)
    for r_i in range(mat.shape[0]):
        for c_i in range(mat.shape[1]):
            val = mat[r_i, c_i]
            if np.isnan(val):
                ax2.text(c_i, r_i, "OMIT.", ha="center", va="center", fontsize=7.6, fontweight="bold", color="#4A5568")
            else:
                txt_color = "white" if val >= 35 else "#111111"
                ax2.text(c_i, r_i, f"{val:.1f}%", ha="center", va="center", fontsize=7.8, fontweight="bold", color=txt_color)

    ax2.set_yticks(np.arange(len(IMPLEMENTATION_ORDER)))
    ax2.set_yticklabels([IMPLEMENTATION_META[i]["short_name"] for i in IMPLEMENTATION_ORDER], fontsize=8.8)
    ax2.set_xticks(np.arange(len(CANONICAL_CONFIGS)))
    ax2.set_xticklabels([f"{c['config_code']} (n={c['expected_reps']})" for c in CANONICAL_CONFIGS], fontsize=8.0, rotation=20)
    ax2.set_title("B. Coeficiente de Variación (CV %) del Tiempo de Entrenamiento (Gris = Omitido; advertencia de dispersión en n=3)")
    cbar = fig.colorbar(im, ax=ax2, fraction=0.025, pad=0.015)
    cbar.set_label("CV (%) = (DE / Media) × 100")
    fig.tight_layout()
    return _save_fig(fig, out_dir / "10_dispersion_variability.png")


def _plot_11_cpu_vs_gpu(df_cpu_gpu: pd.DataFrame, df_desc_main: pd.DataFrame, out_dir: Path) -> str:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14.5, 9.2))
    x = np.arange(len(CANONICAL_CONFIGS))

    for ax, metric_key, title in [
        (ax1, "training_time_ms", "A. CPU frente a GPU Integrada Intel Iris Xe — Tiempo de Entrenamiento (Mediana, ms)"),
        (ax2, "total_time_ms", "B. CPU frente a GPU Integrada Intel Iris Xe — Tiempo Total Comparable Parcial (Mediana, ms)"),
    ]:
        sub = df_desc_main[df_desc_main["metric_key"] == metric_key]
        # Graficar las 2 CPUs con línea continua gruesa/punteada y las 3 GPUs con sus estilos
        for impl_id in IMPLEMENTATION_ORDER:
            ys = []
            for cfg in CANONICAL_CONFIGS:
                row = sub[(sub["config_index"] == cfg["config_index"]) & (sub["implementation_id"] == impl_id)]
                ys.append(float(row["median_ms"].iloc[0]) if not row.empty else np.nan)
            cat_tag = "GPU" if IMPLEMENTATION_META[impl_id]["device_category"] == "GPU" else "CPU"
            ax.plot(
                x,
                ys,
                marker=MARKERS[impl_id],
                linestyle="-" if impl_id in ("webgpu-native", "tf-python-cpu") else "--",
                color=PALETTE[impl_id],
                linewidth=2.3 if impl_id in ("webgpu-native", "tf-python-cpu") else 1.5,
                markersize=7.0 if impl_id in ("webgpu-native", "tf-python-cpu") else 5.5,
                label=f"[{cat_tag}] {IMPLEMENTATION_META[impl_id]['short_name']}",
            )

        # Sombrear en fondo verde claro donde mejor GPU < mejor CPU y morado claro donde mejor CPU < mejor GPU
        win_col = "train_winner_category" if metric_key == "training_time_ms" else "total_winner_category"
        for ci_pos, win_cat in enumerate(df_cpu_gpu[win_col]):
            bg = "#EBF8FF" if win_cat == "GPU" else "#FAF5FF"
            ax.axvspan(ci_pos - 0.45, ci_pos + 0.45, color=bg, alpha=0.65, zorder=0)

        ax.set_yscale("log")
        ax.set_ylim(4.5, 48000.0)
        ax.set_xticks(x)
        ax.set_xticklabels(_config_xlabels(), fontsize=7.8)
        ax.set_ylabel("Tiempo mediano (ms, escala log₁₀)")
        ax.set_title(title, pad=8)

    ax1.legend(loc="upper left", ncol=3, fontsize=8.3)
    fig.text(
        0.01,
        -0.015,
        "Fondo azul claro = GPU integrada (WebGPU Nativo) logró menor mediana; fondo violeta claro = CPU nativa (TF Python oneDNN) logró menor mediana. "
        "TF.js CPU (hilo único JS) quedó consistentemente 1–2 órdenes de magnitud por detrás de TF Python CPU (oneDNN multi-hilo) y de WebGPU Nativo.",
        fontsize=8.2,
        color="#444444",
    )
    fig.tight_layout()
    return _save_fig(fig, out_dir / "11_cpu_vs_gpu_comparison.png")


def _plot_12_confidence_intervals(df_ci: pd.DataFrame, df_desc_main: pd.DataFrame, out_dir: Path) -> str:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14.5, 9.6))

    # Panel A: Configuraciones con n = 5 (C01, C02, C03, C05, C06, C07) — Bootstrap percentil 95% sobre mediana (justificado)
    n5_cfgs = [1, 2, 3, 5, 6, 7]
    sub_ci_tr = df_ci[df_ci["metric_key"] == "training_time_ms"]
    x1 = np.arange(len(n5_cfgs))
    offsets = np.linspace(-0.30, 0.30, len(IMPLEMENTATION_ORDER))

    for idx, impl_id in enumerate(IMPLEMENTATION_ORDER):
        xs_p, meds, err_l, err_h = [], [], [], []
        for pos, ci in enumerate(n5_cfgs):
            row = sub_ci_tr[(sub_ci_tr["config_index"] == ci) & (sub_ci_tr["implementation_id"] == impl_id)]
            if row.empty:
                continue
            r = row.iloc[0]
            m = float(r["median_ms"])
            lo = float(r["boot_median_ci95_low_ms"])
            hi = float(r["boot_median_ci95_high_ms"])
            xs_p.append(pos + offsets[idx])
            meds.append(m)
            err_l.append(max(0.0, m - lo))
            err_h.append(max(0.0, hi - m))
        ax1.errorbar(
            xs_p,
            meds,
            yerr=[err_l, err_h],
            fmt=MARKERS[impl_id],
            color=PALETTE[impl_id],
            ecolor=PALETTE[impl_id],
            elinewidth=1.8,
            capsize=3.5,
            markersize=6.2,
            label=IMPLEMENTATION_META[impl_id]["short_name"],
        )

    ax1.set_yscale("log")
    ax1.set_ylim(3.5, 5200.0)
    ax1.set_xticks(x1)
    ax1.set_xticklabels([f"{CANONICAL_CONFIGS[ci-1]['config_code']}\n{format_config_label(CANONICAL_CONFIGS[ci-1]['samples_n'], CANONICAL_CONFIGS[ci-1]['features_d'], CANONICAL_CONFIGS[ci-1]['epochs'])}" for ci in n5_cfgs], fontsize=8.6)
    ax1.set_ylabel("Tiempo de entrenamiento (ms, escala log₁₀)")
    ax1.set_title("A. Intervalos de Confianza Bootstrap Percentil 95% (B = 5,000) sobre la Mediana — Configuraciones con n = 5")
    ax1.legend(loc="upper left", ncol=5, fontsize=8.3)

    # Panel B: Configuraciones con n = 3 (C04, C08–C12) — Mediana y rango observado [mín, máx] (Bootstrap OMITIDO justificadamente)
    n3_cfgs = [4, 8, 9, 10, 11, 12]
    sub_desc_tr = df_desc_main[df_desc_main["metric_key"] == "training_time_ms"]
    x2 = np.arange(len(n3_cfgs))

    for idx, impl_id in enumerate(IMPLEMENTATION_ORDER):
        xs_p, meds, err_l, err_h = [], [], [], []
        for pos, ci in enumerate(n3_cfgs):
            row = sub_desc_tr[(sub_desc_tr["config_index"] == ci) & (sub_desc_tr["implementation_id"] == impl_id)]
            if row.empty:
                continue
            r = row.iloc[0]
            m = float(r["median_ms"])
            lo = float(r["min_ms"])
            hi = float(r["max_ms"])
            xs_p.append(pos + offsets[idx])
            meds.append(m)
            err_l.append(max(0.0, m - lo))
            err_h.append(max(0.0, hi - m))
        if xs_p:
            ax2.errorbar(
                xs_p,
                meds,
                yerr=[err_l, err_h],
                fmt=MARKERS[impl_id],
                color=PALETTE[impl_id],
                ecolor=PALETTE[impl_id],
                elinewidth=1.8,
                capsize=3.5,
                markersize=6.2,
                label=IMPLEMENTATION_META[impl_id]["short_name"],
            )

    ax2.set_yscale("log")
    ax2.set_ylim(70.0, 32000.0)
    ax2.set_xticks(x2)
    ax2.set_xticklabels([f"{CANONICAL_CONFIGS[ci-1]['config_code']}\n{format_config_label(CANONICAL_CONFIGS[ci-1]['samples_n'], CANONICAL_CONFIGS[ci-1]['features_d'], CANONICAL_CONFIGS[ci-1]['epochs'])}" for ci in n3_cfgs], fontsize=8.6)
    ax2.set_ylabel("Tiempo de entrenamiento (ms, escala log₁₀)")
    ax2.set_title("B. Mediana y Rango Empírico [mín, máx] en Configuraciones Grandes con n = 3 (Sin Bootstrap por n insuficiente)")
    ax2.text(
        0.52,
        0.05,
        "Advertencia metodológica: En n = 3 solo existen 10 multimuestras bootstrap únicas y t_(0.975,2) = 4.303 produce\n"
        "intervalos paramétricos muy amplios. Se muestra el rango observado [mín, máx] en lugar de IC bootstrap engañosos.",
        transform=ax2.transAxes,
        fontsize=8.0,
        bbox={"boxstyle": "round,pad=0.35", "facecolor": "#FFFBEB", "edgecolor": "#D69E2E"},
    )
    ax2.legend(loc="upper left", ncol=5, fontsize=8.3)
    fig.tight_layout()
    return _save_fig(fig, out_dir / "12_confidence_intervals_95.png")


def generate_all_charts(
    norm: dict[str, pd.DataFrame],
    desc: dict[str, Any],
    perf: dict[str, Any],
    speedup: dict[str, Any],
    scale: dict[str, Any],
    breakeven: dict[str, Any],
    infer: dict[str, Any],
    out_dir: Path,
) -> list[str]:
    """Genera las 12 gráficas científicas finales a 300 DPI en analysis/charts/."""
    _configure_matplotlib_style()
    out_dir.mkdir(parents=True, exist_ok=True)

    paths = [
        _plot_01_training_time(desc["descriptive_main"], out_dir),
        _plot_02_total_time_and_phases(desc["descriptive_main"], perf["phase_breakdown"], out_dir),
        _plot_03_scalability_by_n(scale["scalability_by_n_primary_d2"], out_dir),
        _plot_04_scalability_by_d(scale["scalability_by_d_all"], out_dir),
        _plot_05_mse_comparison(desc["mathematical_quality"], out_dir),
        _plot_06_r2_comparison(desc["mathematical_quality"], out_dir),
        _plot_07_speedup(speedup["speedup_wide_training"], speedup["speedup_wide_total"], out_dir),
        _plot_08_breakeven(norm["measured_runs"], breakeven["breakeven_crossings_only"], out_dir),
        _plot_09_warmup(perf["warmup_analysis"], out_dir),
        _plot_10_dispersion_variability(norm["measured_runs"], desc["descriptive_main"], desc["outliers"], out_dir),
        _plot_11_cpu_vs_gpu(perf["cpu_vs_gpu"], desc["descriptive_main"], out_dir),
        _plot_12_confidence_intervals(infer["confidence_intervals"], desc["descriptive_main"], out_dir),
    ]
    return paths
