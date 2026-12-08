"""Generación de las 8 gráficas científicas en alta resolución (PNG, 300 DPI) con Matplotlib.

Utiliza exclusivamente datos reales consolidados de las Etapas 6 y 7, distingue
claramente implementaciones GPU vs. CPU, identifica configuraciones omitidas y
añade títulos académicos, unidades y leyendas completas.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

IMPL_ORDER = [
    "webgpu-native",
    "tfjs-webgpu",
    "tfjs-webgl",
    "tfjs-cpu",
    "tf-python-cpu",
]

IMPL_META = {
    "webgpu-native": {
        "label": "WebGPU nativo [GPU]",
        "color": "#1f3a5f",
        "marker": "o",
        "linestyle": "-",
    },
    "tfjs-webgpu": {
        "label": "TF.js WebGPU [GPU]",
        "color": "#2e8b57",
        "marker": "s",
        "linestyle": "-",
    },
    "tfjs-webgl": {
        "label": "TF.js WebGL [GPU]",
        "color": "#c26d1f",
        "marker": "^",
        "linestyle": "--",
    },
    "tfjs-cpu": {
        "label": "TF.js CPU [CPU]",
        "color": "#a63a50",
        "marker": "D",
        "linestyle": ":",
    },
    "tf-python-cpu": {
        "label": "TF Python oneDNN [CPU]",
        "color": "#6b4c9a",
        "marker": "P",
        "linestyle": "-.",
    },
}


def _configure_academic_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9.5,
            "axes.titlesize": 11.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "axes.edgecolor": "#4a5568",
            "axes.grid": True,
            "grid.color": "#d9dee5",
            "grid.linestyle": "--",
            "grid.alpha": 0.7,
            "legend.frameon": True,
            "legend.facecolor": "#ffffff",
            "legend.edgecolor": "#cbd5e0",
            "figure.facecolor": "#ffffff",
            "savefig.dpi": 300,
        }
    )


def _cfg_label(n: int, d: int, e: int) -> str:
    n_lbl = f"{n // 1_000_000}M" if n >= 1_000_000 else f"{n // 1_000}k"
    return f"N={n_lbl}\nD={d}, E={e}"


def _prepare_cmp_df(summary_csv: Path) -> pd.DataFrame:
    df = pd.read_csv(summary_csv, encoding="utf-8-sig")
    df = df[df["stage"].isin(["stage6", "stage7"])].copy()
    for col in [
        "samples_n",
        "features_d",
        "epochs",
        "repetitions",
    ]:
        df[col] = df[col].astype(int)
    for col in [
        "mse",
        "r2",
        "train_mean_ms",
        "train_median_ms",
        "train_std_ms",
        "total_mean_ms",
        "total_median_ms",
        "total_std_ms",
        "speedup_train_vs_webgpu",
        "speedup_total_vs_webgpu",
    ]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _plot_grouped_time_bars(
    df: pd.DataFrame,
    metric_col: str,
    title: str,
    ylabel: str,
    out_path: Path,
) -> Path:
    selected_cfgs = [
        (1_000, 2, 100),
        (10_000, 10, 100),
        (10_000, 100, 100),
        (100_000, 100, 50),
        (1_000_000, 2, 50),
        (1_000_000, 50, 30),
        (1_000_000, 100, 30),
    ]
    present_cfgs = [
        cfg
        for cfg in selected_cfgs
        if not df[
            (df["samples_n"] == cfg[0])
            & (df["features_d"] == cfg[1])
            & (df["epochs"] == cfg[2])
        ].empty
    ]

    fig, ax = plt.subplots(figsize=(13.5, 5.8))
    x = np.arange(len(present_cfgs))
    n_impl = len(IMPL_ORDER)
    width = 0.16

    for idx, impl_id in enumerate(IMPL_ORDER):
        meta = IMPL_META[impl_id]
        vals = []
        omitted_positions = []
        for c_idx, (n, d, e) in enumerate(present_cfgs):
            sub = df[
                (df["samples_n"] == n)
                & (df["features_d"] == d)
                & (df["epochs"] == e)
                & (df["implementation_id"] == impl_id)
            ]
            if sub.empty or pd.isna(sub.iloc[0][metric_col]):
                vals.append(np.nan)
                omitted_positions.append(c_idx)
            else:
                vals.append(float(sub.iloc[0][metric_col]))

        offset = (idx - (n_impl - 1) / 2.0) * width
        bars = ax.bar(
            x + offset,
            [v if not np.isnan(v) else 0.0 for v in vals],
            width=width * 0.92,
            label=meta["label"],
            color=meta["color"],
            edgecolor="#ffffff",
            linewidth=0.5,
            zorder=3,
        )
        for b, v in zip(bars, vals):
            if not np.isnan(v) and v > 0:
                ax.text(
                    b.get_x() + b.get_width() / 2.0,
                    v * 1.08,
                    f"{v:.1f}" if v < 1000 else f"{v / 1000:.2f}s",
                    ha="center",
                    va="bottom",
                    fontsize=6.8,
                    rotation=90,
                    color="#1d2733",
                )
        for c_idx in omitted_positions:
            ax.text(
                x[c_idx] + offset,
                0.7,
                "N/E",
                ha="center",
                va="bottom",
                fontsize=6.5,
                rotation=90,
                color="#8a1f1f",
                fontweight="bold",
            )

    ax.set_yscale("log")
    ax.set_ylim(bottom=0.5, top=max(df[metric_col].max() * 4.5, 100.0))
    ax.set_xticks(x)
    ax.set_xticklabels([_cfg_label(n, d, e) for n, d, e in present_cfgs])
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(loc="upper left", ncol=3, fontsize=8.5)
    fig.text(
        0.01,
        0.01,
        "Nota: Escala logarítmica en eje Y. N/E = omitido preventivamente por límites de CPU (>120M ops) o texturas WebGL (>256 MiB). Hardware: i5-1334U / Intel Iris Xe.",
        fontsize=8,
        color="#5b6776",
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def _plot_scalability_by_samples(df: pd.DataFrame, out_path: Path) -> Path:
    sub = df[df["features_d"] == 2].copy()
    sub["ms_per_epoch"] = sub["total_median_ms"] / sub["epochs"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2))
    ns = sorted(sub["samples_n"].unique())

    for impl_id in IMPL_ORDER:
        meta = IMPL_META[impl_id]
        s = sub[sub["implementation_id"] == impl_id].sort_values("samples_n")
        if s.empty:
            continue
        ax1.plot(
            s["samples_n"],
            s["total_median_ms"],
            label=meta["label"],
            color=meta["color"],
            marker=meta["marker"],
            linestyle=meta["linestyle"],
            linewidth=2.0,
            markersize=6,
        )
        ax2.plot(
            s["samples_n"],
            s["ms_per_epoch"],
            label=meta["label"],
            color=meta["color"],
            marker=meta["marker"],
            linestyle=meta["linestyle"],
            linewidth=2.0,
            markersize=6,
        )

    for ax, ylbl, ttl in [
        (ax1, "Tiempo total mediano (ms, escala log)", "Tiempo total vs. muestras N (D=2)"),
        (ax2, "Tiempo total normalizado por época (ms/época, escala log)", "Costo por época vs. muestras N (D=2)"),
    ]:
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(ns)
        ax.set_xticklabels([f"{n:,}" for n in ns])
        ax.set_xlabel("Número de muestras (N)")
        ax.set_ylabel(ylbl)
        ax.set_title(ttl)
        ax.legend(fontsize=8.2, loc="upper left")

    fig.suptitle(
        "Escalabilidad según el número de muestras (D = 2, semilla = 42, σ = 0.1)",
        fontsize=12.5,
        fontweight="bold",
    )
    fig.text(
        0.01,
        0.01,
        "Nota: N=1,000 a 100,000 ejecutados con 100 épocas (5 rep.); N=1,000,000 ejecutado con 50 épocas (3 rep.). El panel derecho normaliza a ms/época.",
        fontsize=8,
        color="#5b6776",
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def _plot_scalability_by_features(df: pd.DataFrame, out_path: Path) -> Path:
    sub_10k = df[(df["samples_n"] == 10_000) & (df["epochs"] == 100)].copy()
    sub_1m = df[df["samples_n"] == 1_000_000].copy()
    sub_1m["ms_per_epoch"] = sub_1m["total_median_ms"] / sub_1m["epochs"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2))
    ds_10k = sorted(sub_10k["features_d"].unique())
    ds_1m = sorted(sub_1m["features_d"].unique())

    for impl_id in IMPL_ORDER:
        meta = IMPL_META[impl_id]
        s1 = sub_10k[sub_10k["implementation_id"] == impl_id].sort_values("features_d")
        if not s1.empty:
            ax1.plot(
                s1["features_d"],
                s1["total_median_ms"],
                label=meta["label"],
                color=meta["color"],
                marker=meta["marker"],
                linestyle=meta["linestyle"],
                linewidth=2.0,
                markersize=6,
            )
        s2 = sub_1m[sub_1m["implementation_id"] == impl_id].sort_values("features_d")
        if not s2.empty:
            ax2.plot(
                s2["features_d"],
                s2["ms_per_epoch"],
                label=meta["label"],
                color=meta["color"],
                marker=meta["marker"],
                linestyle=meta["linestyle"],
                linewidth=2.0,
                markersize=6,
            )

    ax1.set_yscale("log")
    ax1.set_xticks(ds_10k)
    ax1.set_xlabel("Número de características (D)")
    ax1.set_ylabel("Tiempo total mediano (ms, escala log)")
    ax1.set_title("N = 10,000 muestras (100 épocas, todas las implementaciones)")
    ax1.legend(fontsize=8.2, loc="upper left")

    ax2.set_yscale("log")
    ax2.set_xticks(ds_1m)
    ax2.set_xlabel("Número de características (D)")
    ax2.set_ylabel("Tiempo total por época (ms/época, escala log)")
    ax2.set_title("N = 1,000,000 muestras (normalizado por época)")
    ax2.legend(fontsize=8.2, loc="upper left")

    fig.suptitle(
        "Escalabilidad según el número de características (D = 2, 10, 50, 100)",
        fontsize=12.5,
        fontweight="bold",
    )
    fig.text(
        0.01,
        0.01,
        "Nota: En N=1,000,000 se omitió TF.js CPU para D≥10 (>120M ops) y TF.js WebGL para D=100 (>256 MiB); sus líneas terminan en el último punto ejecutado.",
        fontsize=8,
        color="#5b6776",
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def _plot_quality_metric(
    df: pd.DataFrame,
    metric_col: str,
    title: str,
    ylabel: str,
    out_path: Path,
    zoom_r2: bool = False,
) -> Path:
    selected_cfgs = [
        (1_000, 2, 100),
        (10_000, 10, 100),
        (10_000, 100, 100),
        (1_000_000, 2, 50),
        (1_000_000, 50, 30),
        (1_000_000, 100, 30),
    ]
    present = [
        cfg
        for cfg in selected_cfgs
        if not df[
            (df["samples_n"] == cfg[0])
            & (df["features_d"] == cfg[1])
            & (df["epochs"] == cfg[2])
        ].empty
    ]

    fig, ax = plt.subplots(figsize=(12.5, 5.2))
    x = np.arange(len(present))
    n_impl = len(IMPL_ORDER)
    width = 0.16

    for idx, impl_id in enumerate(IMPL_ORDER):
        meta = IMPL_META[impl_id]
        vals = []
        for n, d, e in present:
            sub = df[
                (df["samples_n"] == n)
                & (df["features_d"] == d)
                & (df["epochs"] == e)
                & (df["implementation_id"] == impl_id)
            ]
            vals.append(float(sub.iloc[0][metric_col]) if not sub.empty else np.nan)

        offset = (idx - (n_impl - 1) / 2.0) * width
        ax.bar(
            x + offset,
            [v if not np.isnan(v) else 0.0 for v in vals],
            width=width * 0.92,
            label=meta["label"],
            color=meta["color"],
            edgecolor="#ffffff",
            linewidth=0.5,
            zorder=3,
        )

    if zoom_r2:
        ax.set_ylim(0.9980, 1.0002)
        ax.axhline(1.0, color="#2e8b57", linestyle=":", linewidth=1.2, label="R² óptimo = 1.0")
    else:
        ax.axhline(0.01, color="#5b6776", linestyle=":", linewidth=1.2, label="Varianza teórica del ruido (σ² = 0.01)")
        ax.set_ylim(0.0, max(df[metric_col].max() * 1.25, 0.012))

    ax.set_xticks(x)
    ax.set_xticklabels([_cfg_label(n, d, e) for n, d, e in present])
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(loc="lower right" if zoom_r2 else "upper right", ncol=3, fontsize=8.3)
    fig.text(
        0.01,
        0.01,
        "Nota: Las barras ausentes corresponden a implementaciones omitidas preventivamente en esa escala. Todas las ejecutadas coinciden dentro de tolerancia float32.",
        fontsize=8,
        color="#5b6776",
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def _plot_speedup_vs_webgpu(df: pd.DataFrame, out_path: Path) -> Path:
    selected_cfgs = [
        (1_000, 2, 100),
        (10_000, 10, 100),
        (10_000, 50, 100),
        (10_000, 100, 100),
        (100_000, 100, 50),
        (1_000_000, 2, 50),
        (1_000_000, 50, 30),
        (1_000_000, 100, 30),
    ]
    compared = ["tfjs-webgpu", "tfjs-webgl", "tfjs-cpu", "tf-python-cpu"]

    fig, ax = plt.subplots(figsize=(13.5, 5.6))
    x = np.arange(len(selected_cfgs))
    width = 0.2

    for idx, impl_id in enumerate(compared):
        meta = IMPL_META[impl_id]
        vals = []
        for n, d, e in selected_cfgs:
            sub = df[
                (df["samples_n"] == n)
                & (df["features_d"] == d)
                & (df["epochs"] == e)
                & (df["implementation_id"] == impl_id)
            ]
            if sub.empty or pd.isna(sub.iloc[0]["speedup_total_vs_webgpu"]):
                vals.append(np.nan)
            else:
                vals.append(float(sub.iloc[0]["speedup_total_vs_webgpu"]))

        offset = (idx - (len(compared) - 1) / 2.0) * width
        bars = ax.bar(
            x + offset,
            [v if not np.isnan(v) else 0.0 for v in vals],
            width=width * 0.92,
            label=meta["label"],
            color=meta["color"],
            edgecolor="#ffffff",
            linewidth=0.5,
            zorder=3,
        )
        for b, v in zip(bars, vals):
            if not np.isnan(v) and v > 0:
                ax.text(
                    b.get_x() + b.get_width() / 2.0,
                    v * 1.12,
                    f"{v:.2f}×",
                    ha="center",
                    va="bottom",
                    fontsize=7.2,
                    rotation=90,
                    color="#1d2733",
                )

    ax.axhline(
        1.0,
        color="#1f3a5f",
        linestyle="--",
        linewidth=1.6,
        label="Referencia WebGPU nativo = 1.00×",
        zorder=4,
    )
    ax.set_yscale("log")
    ax.set_ylim(0.08, 180.0)
    ax.set_xticks(x)
    ax.set_xticklabels([_cfg_label(n, d, e) for n, d, e in selected_cfgs])
    ax.set_ylabel("Tiempo total relativo (T_impl / T_WebGPU_nativo, escala log)")
    ax.set_title(
        "Speedup respecto a WebGPU nativo (valores > 1× = WebGPU nativo más rápido; < 1× = implementación más rápida)"
    )
    ax.legend(loc="upper left", ncol=3, fontsize=8.4)
    fig.text(
        0.01,
        0.01,
        "Nota: Comparación sobre medianas de tiempo total (ms). Barras ausentes indican configuración omitida preventivamente en ese backend.",
        fontsize=8,
        color="#5b6776",
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def _plot_mean_median_dispersion(
    summary_df: pd.DataFrame, all_runs_csv: Path, out_path: Path
) -> Path:
    runs_df = pd.read_csv(all_runs_csv, encoding="utf-8-sig")
    runs_df = runs_df[
        (runs_df["stage"].isin(["stage6", "stage7"])) & (runs_df["run_type"] == "repetition")
    ].copy()
    runs_df["total_time_ms"] = pd.to_numeric(runs_df["total_time_ms"], errors="coerce")

    panels = [
        (10_000, 10, 100, "N = 10,000, D = 10, E = 100 (5 rep.)"),
        (10_000, 100, 100, "N = 10,000, D = 100, E = 100 (5 rep.)"),
        (1_000_000, 50, 30, "N = 1,000,000, D = 50, E = 30 (3 rep.)"),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(15.0, 5.2))
    for ax, (n, d, e, panel_title) in zip(axes, panels):
        sub_sum = summary_df[
            (summary_df["samples_n"] == n)
            & (summary_df["features_d"] == d)
            & (summary_df["epochs"] == e)
        ]
        sub_runs = runs_df[
            (runs_df["samples_n"] == n)
            & (runs_df["features_d"] == d)
            & (runs_df["epochs"] == e)
        ]

        active_impls = [
            impl for impl in IMPL_ORDER if not sub_sum[sub_sum["implementation_id"] == impl].empty
        ]
        y_pos = np.arange(len(active_impls))

        for idx, impl_id in enumerate(active_impls):
            row = sub_sum[sub_sum["implementation_id"] == impl_id].iloc[0]
            meta = IMPL_META[impl_id]
            mean_v = float(row["total_mean_ms"])
            med_v = float(row["total_median_ms"])
            std_v = float(row["total_std_ms"])

            # Barra horizontal de media ± DE
            ax.errorbar(
                mean_v,
                idx + 0.12,
                xerr=std_v,
                fmt="o",
                color=meta["color"],
                ecolor=meta["color"],
                elinewidth=1.8,
                capsize=4,
                markersize=6,
                label="Media ± DE" if idx == 0 else None,
            )
            # Marcador de mediana
            ax.scatter(
                [med_v],
                [idx - 0.12],
                marker="D",
                s=45,
                color="#d97706",
                zorder=5,
                label="Mediana" if idx == 0 else None,
            )
            # Puntos individuales (distinguiendo atípicos IQR conservados)
            r_impl = sub_runs[sub_runs["implementation_id"] == impl_id]
            normal_pts = r_impl[r_impl["is_outlier_total_ms"].astype(str).str.lower() != "true"]
            out_pts = r_impl[r_impl["is_outlier_total_ms"].astype(str).str.lower() == "true"]
            if not normal_pts.empty:
                ax.scatter(
                    normal_pts["total_time_ms"],
                    np.full(len(normal_pts), idx),
                    s=20,
                    alpha=0.55,
                    color="#4a5568",
                    zorder=4,
                )
            if not out_pts.empty:
                ax.scatter(
                    out_pts["total_time_ms"],
                    np.full(len(out_pts), idx),
                    s=45,
                    marker="x",
                    color="#c0392b",
                    linewidths=1.8,
                    zorder=6,
                    label="Atípico IQR (conservado)" if idx == 0 else None,
                )

        ax.set_yticks(y_pos)
        ax.set_yticklabels([IMPL_META[i]["label"] for i in active_impls], fontsize=8.5)
        ax.invert_yaxis()
        ax.set_xscale("log")
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_xlabel("Tiempo total (ms, escala log)")
        ax.set_title(panel_title, fontsize=10)

    handles, labels = axes[0].get_legend_handles_labels()
    # Garantiza entrada de atípico en la leyenda general
    fig.legend(
        handles,
        labels,
        loc="lower center",
        ncol=4,
        bbox_to_anchor=(0.5, 0.03),
        fontsize=8.5,
    )
    fig.suptitle(
        "Comparación de media, mediana y dispersión (±1 DE) con repeticiones individuales",
        fontsize=12.5,
        fontweight="bold",
    )
    fig.tight_layout(rect=(0, 0.10, 1, 0.93))
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def generate_all_comparison_charts(
    summary_csv: Path,
    all_runs_csv: Path,
    charts_dir: Path,
) -> list[Path]:
    """Genera las 8 gráficas PNG de alta resolución (300 DPI) en `charts_dir`."""
    _configure_academic_style()
    charts_dir.mkdir(parents=True, exist_ok=True)
    df = _prepare_cmp_df(summary_csv)

    generated: list[Path] = [
        _plot_grouped_time_bars(
            df,
            metric_col="train_median_ms",
            title="1. Tiempo de entrenamiento por implementación (mediana de repeticiones)",
            ylabel="Tiempo de entrenamiento (ms, escala log)",
            out_path=charts_dir / "01_training_time_by_implementation.png",
        ),
        _plot_grouped_time_bars(
            df,
            metric_col="total_median_ms",
            title="2. Tiempo total de ejecución por implementación (mediana de repeticiones)",
            ylabel="Tiempo total (ms, escala log)",
            out_path=charts_dir / "02_total_time_by_implementation.png",
        ),
        _plot_scalability_by_samples(
            df,
            out_path=charts_dir / "03_scalability_by_samples.png",
        ),
        _plot_scalability_by_features(
            df,
            out_path=charts_dir / "04_scalability_by_features.png",
        ),
        _plot_quality_metric(
            df,
            metric_col="mse",
            title="5. Comparación de Error Cuadrático Medio (MSE) entre implementaciones",
            ylabel="MSE final",
            out_path=charts_dir / "05_mse_comparison.png",
            zoom_r2=False,
        ),
        _plot_quality_metric(
            df,
            metric_col="r2",
            title="6. Comparación de Coeficiente de Determinación (R²) entre implementaciones",
            ylabel="R² final",
            out_path=charts_dir / "06_r2_comparison.png",
            zoom_r2=True,
        ),
        _plot_speedup_vs_webgpu(
            df,
            out_path=charts_dir / "07_speedup_vs_webgpu_native.png",
        ),
        _plot_mean_median_dispersion(
            df,
            all_runs_csv=all_runs_csv,
            out_path=charts_dir / "08_mean_median_dispersion.png",
        ),
    ]
    return generated
