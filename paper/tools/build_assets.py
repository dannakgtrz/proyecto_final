"""Genera tablas (Typst) y figuras (PNG, inglés) del artículo a partir de los CSV reales.

Fuentes (solo lectura): analysis/results/*.csv, analysis/tables/*.csv y
results/automated/container_swiftshader/convergence_*.csv. Ningún valor se escribe a mano:
cada número del artículo procede de estos archivos.

Uso:  python paper/tools/build_assets.py
"""

from __future__ import annotations

import glob
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
GEN = ROOT / "paper" / "generated"
FIG = ROOT / "paper" / "figures"
GEN.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)

IMPL_EN = {
    "WebGPU Nativo": "WebGPU (WGSL, ours)",
    "TF.js WebGPU": "TF.js WebGPU",
    "TF.js WebGL": "TF.js WebGL",
    "TF.js CPU": "TF.js CPU",
    "TF Python CPU": "TF Python CPU",
}
ORDER = list(IMPL_EN)
COLORS = ["#2a6fdb", "#1b9e77", "#d9a400", "#d95f02", "#7b3fa0"]


def read(path: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / path, encoding="utf-8-sig")


def fmt(v, nd=1) -> str:
    if pd.isna(v):
        return "--"
    return f"{v:,.{nd}f}"


def label(row) -> str:
    n = int(row.samples_n)
    n_s = f"{n // 1_000_000}M" if n >= 1_000_000 else f"{n // 1000}k"
    return f"{n_s}×{int(row.features_d)}"


def typst_table(name: str, header: list[str], rows: list[list[str]], align: str) -> None:
    cells = ", ".join(f"[*{h}*]" for h in header)
    body = ",\n  ".join(", ".join(f"[{c}]" for c in r) for r in rows)
    (GEN / f"{name}.typ").write_text(
        f"// Generado por paper/tools/build_assets.py — no editar a mano.\n"
        f"#table(columns: {len(header)}, align: ({align}), stroke: none,\n"
        f"  table.hline(),\n  {cells},\n  table.hline(stroke: 0.5pt),\n  {body},\n  table.hline(),\n)\n",
        encoding="utf-8",
    )


phase = read("analysis/results/phase_breakdown.csv")
phase["cfg"] = phase.apply(label, axis=1)
configs = phase.drop_duplicates("config_code").sort_values("config_index")

# ---- Tabla: configuraciones experimentales -------------------------------------------
reps = phase[phase.implementation == "WebGPU Nativo"].set_index("config_code").n_valid
typst_table(
    "table_configs",
    ["ID", "$N$", "$D$", "Epochs", "Reps.", "$X$ size (MiB)"],
    [
        [r.config_code, f"{int(r.samples_n):,}", str(int(r.features_d)), str(int(r.epochs)),
         str(int(reps[r.config_code])), f"{r.samples_n * r.features_d * 4 / 2**20:.2f}"]
        for r in configs.itertuples()
    ],
    "left, right, right, right, right, right",
)

# ---- Tabla: tiempo de entrenamiento (mediana, ms) por implementación ------------------
train = phase.pivot(index="config_code", columns="implementation", values="training_median_ms")
typst_table(
    "table_training",
    ["Config", "$E$", "WGSL (ours)", "TF.js WebGPU", "TF.js WebGL", "TF.js CPU", "TF Py. CPU"],
    [
        [f"{r.config_code}~{r.cfg}", str(int(r.epochs)), *[fmt(train.loc[r.config_code, i]) for i in ORDER]]
        for r in configs.itertuples()
    ],
    "left, right, right, right, right, right, right",
)

# ---- Tabla: desglose por fases de WebGPU nativo ---------------------------------------
w = phase[phase.implementation == "WebGPU Nativo"].sort_values("config_index")
typst_table(
    "table_phases",
    ["Config", "Init.", "H→D", "Train", "GPU ts", "D→H", "Total", "ms/epoch"],
    [
        [r.cfg, fmt(r.init_median_ms), fmt(r.transfer_explicit_median_ms), fmt(r.training_median_ms),
         fmt(r.gpu_timestamp_median_ms), fmt(r.readback_median_ms), fmt(r.total_median_ms),
         fmt(r.training_median_ms / r.epochs, 2)]
        for r in w.itertuples()
    ],
    "left, right, right, right, right, right, right, right",
)

# ---- Tabla: speedup resumen + pruebas inferenciales ----------------------------------
sp = read("analysis/results/speedup_summary.csv")
inf = read("analysis/tables/12_inferential_tests.csv")
inf = inf[inf.analysis_level.str.startswith("Nivel B")]
rows = []
for comp in ["TF.js WebGPU", "TF.js WebGL", "TF.js CPU", "TF Python CPU"]:
    for metric, key in [("Tiempo de entrenamiento", "training_time_ms"), ("Tiempo total comparable (parcial)", "total_time_ms")]:
        s = sp[(sp.compared_implementation == comp) & (sp.metric == metric)].iloc[0]
        t = inf[(inf.pair == f"WebGPU Nativo vs. {comp}") & (inf.metric_key == key)].iloc[0]
        rows.append([
            comp, "training" if key == "training_time_ms" else "total",
            str(int(s.configs_comparable)), f"{s.median_speedup_x:.2f}×", f"{s.geometric_mean_speedup_x:.2f}×",
            f"{int(s.webgpu_faster_count)}/{int(s.configs_comparable)}", f"{t.p_value_holm:.4f}",
            f"{t.effect_size_rank_biserial:+.2f}",
        ])
typst_table(
    "table_speedup",
    ["Compared with", "Time", "$m$", "Median $S$", "Geo. mean $S$", "WebGPU faster", "$p_"+"\"Holm\"$", "$r_(r b)$"],
    rows,
    "left, left, right, right, right, right, right, right",
)

# ---- Tabla: calidad numérica ---------------------------------------------------------
q = read("analysis/tables/02_mathematical_quality.csv")
qw = q[q.implementation == "WebGPU Nativo"].set_index("config_code")
qrows = []
for r in configs.itertuples():
    sub = q[q.config_code == r.config_code]
    qrows.append([
        r.cfg, f"{qw.loc[r.config_code, 'mse_median']:.6f}", f"{qw.loc[r.config_code, 'r2_median']:.6f}",
        f"{qw.loc[r.config_code, 'max_coef_error_vs_true']:.2e}",
        f"{sub.delta_mse_vs_webgpu.abs().max():.1e}",
        f"{sub.max_coef_diff_vs_webgpu.abs().max():.1e}" if sub.max_coef_diff_vs_webgpu.notna().any() else "--",
    ])
typst_table(
    "table_quality",
    ["Config", "MSE", "$R^2$", "max $|hat(beta)-beta|$", "max $|Delta"+"\"MSE\"|$", "max $|Delta hat(beta)|$"],
    qrows,
    "left, right, right, right, right, right",
)

# ---- Figura 1: tiempo de entrenamiento por configuración (log) -----------------------
fig, ax = plt.subplots(figsize=(7.2, 3.0))
xs = range(len(configs))
width = 0.16
for k, impl in enumerate(ORDER):
    vals = [train.loc[c, impl] for c in configs.config_code]
    ax.bar([x + (k - 2) * width for x in xs], vals, width, label=IMPL_EN[impl], color=COLORS[k])
ax.set_yscale("log")
ax.set_xticks(list(xs))
ax.set_xticklabels([f"{r.cfg}\n{int(r.epochs)}e" for r in configs.itertuples()], fontsize=6.5)
ax.set_ylabel("Training time, median (ms)", fontsize=8)
ax.set_ylim(top=8e4)  # espacio para la leyenda
ax.tick_params(axis="y", labelsize=7)
ax.grid(axis="y", alpha=0.3)
ax.legend(fontsize=6.5, ncol=5, loc="upper left", frameon=False)
fig.tight_layout()
fig.savefig(FIG / "fig_training_time.png", dpi=300)
plt.close(fig)

# ---- Figura 2: escalabilidad en N (D = 2), ms por época --------------------------------
fig, ax = plt.subplots(figsize=(3.5, 2.6))
d2 = phase[phase.features_d == 2]
for k, impl in enumerate(ORDER):
    s = d2[d2.implementation == impl].sort_values("samples_n")
    ax.plot(s.samples_n, s.training_median_ms / s.epochs, marker="o", ms=3, label=IMPL_EN[impl], color=COLORS[k])
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlabel("$N$ (samples), $D=2$", fontsize=8)
ax.set_ylabel("ms / epoch (median)", fontsize=8)
ax.tick_params(labelsize=7)
ax.grid(alpha=0.3)
ax.legend(fontsize=5.5, frameon=False)
fig.tight_layout()
fig.savefig(FIG / "fig_scaling_n.png", dpi=300)
plt.close(fig)

# ---- Figura 3: escalabilidad en D (N = 10,000, E = 100) -------------------------------
fig, ax = plt.subplots(figsize=(3.5, 2.6))
n10 = phase[(phase.samples_n == 10_000)]
for k, impl in enumerate(ORDER):
    s = n10[n10.implementation == impl].sort_values("features_d")
    ax.plot(s.features_d, s.training_median_ms / s.epochs, marker="o", ms=3, label=IMPL_EN[impl], color=COLORS[k])
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlabel("$D$ (features), $N=10{,}000$", fontsize=8)
ax.set_ylabel("ms / epoch (median)", fontsize=8)
ax.tick_params(labelsize=7)
ax.grid(alpha=0.3)
ax.legend(fontsize=5.5, frameon=False)
fig.tight_layout()
fig.savefig(FIG / "fig_scaling_d.png", dpi=300)
plt.close(fig)

# ---- Figura 4: convergencia del MSE (WGSL float32 vs referencia float64) ---------------
conv_files = sorted(glob.glob(str(ROOT / "results/automated/container_swiftshader/convergence_*.csv")))
if conv_files:
    cv = pd.read_csv(conv_files[-1])
    fig, ax = plt.subplots(figsize=(3.5, 2.6))
    for k, (d, s) in enumerate(cv.groupby("features_d")):
        ax.plot(s.epoch, s.webgpu_mse, color=COLORS[k * 2], label=f"WGSL f32, D={d}")
        ax.plot(s.epoch, s.ref_f64_mse, color="black", ls=":", lw=1, label=f"CPU f64, D={d}")
    ax.set_yscale("log")
    ax.set_xlabel("Epoch", fontsize=8)
    ax.set_ylabel("Training MSE", fontsize=8)
    ax.tick_params(labelsize=7)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=6, frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "fig_convergence.png", dpi=300)
    plt.close(fig)

print(f"Tablas en {GEN.relative_to(ROOT)}, figuras en {FIG.relative_to(ROOT)}")
