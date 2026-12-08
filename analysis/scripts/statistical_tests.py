"""Sección 13 — Análisis inferencial, intervalos de confianza (95%), bootstrap
y evaluación rigurosa de robustez y potencia estadística.

Principios metodológicos estrictos:
1. No aplica pruebas paramétricas (t-test/ANOVA) automáticamente por tamaño de muestra
   pequeño (n ∈ {3, 5}) y presencia de atípicos/asimetrías.
2. Evalúa dos niveles distintos de inferencia:
   - Nivel A (por configuración): las repeticiones individuales 1..k entre navegador y
     Python (o entre backends ejecutados secuencialmente) NO son pareadas; se evalúa
     Mann-Whitney U exacto bilateral ÚNICAMENTE cuando n1 = n2 >= 5 (pues para n = 3
     el valor p mínimo exacto es 2/C(6,3) = 0.10 > α=0.05, haciendo matemáticamente
     imposible rechazar H0). Se aplica corrección Holm-Bonferroni por familia de pruebas.
   - Nivel B (entre configuraciones emparejadas): cada configuración C01..C12 comparte
     exactamente el mismo dataset sintético (N, D, E, seed=42, σ=0.1, η=0.1), por lo que
     las medianas por configuración sí tienen emparejamiento experimental válido. Se aplica
     Wilcoxon signed-rank exacto bilateral sobre m ∈ {7, 11, 12} pares + Holm-Bonferroni.
3. Intervalos de confianza del 95%:
   - IC Student-t (95%) para n >= 3 (advirtiendo amplitud severa para n = 3 con t_0.975,2 = 4.303).
   - Bootstrap percentil (B = 5,000, semilla fija) únicamente cuando n >= 5 (para n = 3
     existen solo 10 multimuestras únicas, por lo que bootstrap no es metodológicamente apto).
4. Distingue explícitamente: diferencia observada, diferencia práctica, evidencia estadística
   y limitación de potencia estadística.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from analysis.scripts.normalize_results import (
    CANONICAL_CONFIGS,
    IMPLEMENTATION_META,
    IMPLEMENTATION_ORDER,
    build_normalized_datasets,
    format_config_label,
)

BOOTSTRAP_RESAMPLES = 5000
BOOTSTRAP_SEED = 20261208
ALPHA = 0.05

INFERENTIAL_PAIRS: list[tuple[str, str]] = [
    ("webgpu-native", "tfjs-webgpu"),
    ("webgpu-native", "tfjs-webgl"),
    ("webgpu-native", "tfjs-cpu"),
    ("webgpu-native", "tf-python-cpu"),
    ("tfjs-webgpu", "tf-python-cpu"),
]


def cliffs_delta(x: np.ndarray, y: np.ndarray) -> float:
    """Calcula el tamaño del efecto no paramétrico Cliff's delta ∈ [-1, 1] (P(X>Y) - P(X<Y))."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    if len(x) == 0 or len(y) == 0:
        return float("nan")
    diff = x[:, None] - y[None, :]
    greater = float(np.sum(diff > 0))
    less = float(np.sum(diff < 0))
    return (greater - less) / float(len(x) * len(y))


def holm_bonferroni_adjust(p_values: list[float]) -> list[float]:
    """Aplica ajuste secuencial de Holm-Bonferroni preservando el orden original."""
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda kv: kv[1])
    adjusted = [0.0] * m
    running_max = 0.0
    for rank, (orig_idx, p_val) in enumerate(indexed):
        factor = m - rank
        adj = min(1.0, p_val * factor)
        running_max = max(running_max, adj)
        adjusted[orig_idx] = running_max
    return adjusted


def _practical_magnitude(ratio_b_over_a: float) -> str:
    """Clasifica la magnitud práctica de la razón de tiempos (max(r, 1/r))."""
    if not np.isfinite(ratio_b_over_a) or ratio_b_over_a <= 0:
        return "No evaluable"
    factor = max(ratio_b_over_a, 1.0 / ratio_b_over_a)
    if factor >= 3.0:
        return f"Muy grande (factor {factor:.2f}×)"
    if factor >= 1.5:
        return f"Grande (factor {factor:.2f}×)"
    if factor >= 1.15:
        return f"Moderada (factor {factor:.2f}×)"
    return f"Pequeña (factor {factor:.2f}×)"


def compute_confidence_intervals(df_measured: pd.DataFrame) -> pd.DataFrame:
    """Calcula IC 95% (Student-t para n>=3 y bootstrap percentil únicamente para n>=5)."""
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    rows: list[dict[str, Any]] = []

    for cfg in CANONICAL_CONFIGS:
        ci = cfg["config_index"]
        code = cfg["config_code"]
        n_samp = cfg["samples_n"]
        d_feat = cfg["features_d"]
        epochs = cfg["epochs"]
        label = format_config_label(n_samp, d_feat, epochs)

        for impl_id in IMPLEMENTATION_ORDER:
            sub = df_measured[
                (df_measured["config_index"] == ci)
                & (df_measured["implementation_id"] == impl_id)
            ]
            if sub.empty:
                continue

            meta = IMPLEMENTATION_META[impl_id]
            for metric_col, metric_label in [
                ("training_time_ms", "Tiempo de entrenamiento"),
                ("total_time_ms", "Tiempo total"),
            ]:
                vals = sub[metric_col].dropna().to_numpy(dtype=np.float64)
                n_val = int(len(vals))
                if n_val < 2:
                    continue

                mean_v = float(np.mean(vals))
                median_v = float(np.median(vals))
                std_v = float(np.std(vals, ddof=1))
                se_v = std_v / np.sqrt(n_val)
                t_crit = float(stats.t.ppf(1.0 - ALPHA / 2.0, df=n_val - 1))
                t_half = t_crit * se_v
                t_low = max(0.0, mean_v - t_half)
                t_high = mean_v + t_half

                # Bootstrap percentil ÚNICAMENTE para n >= 5
                if n_val >= 5:
                    boot_idx = rng.integers(0, n_val, size=(BOOTSTRAP_RESAMPLES, n_val))
                    boot_samples = vals[boot_idx]
                    boot_medians = np.median(boot_samples, axis=1)
                    boot_means = np.mean(boot_samples, axis=1)
                    b_med_low = float(np.percentile(boot_medians, 2.5))
                    b_med_high = float(np.percentile(boot_medians, 97.5))
                    b_mean_low = float(np.percentile(boot_means, 2.5))
                    b_mean_high = float(np.percentile(boot_means, 97.5))
                    boot_ok = True
                    ci_note = (
                        "n=5: IC t-Student (t=2.776) y bootstrap percentil (5,000 remuestras) "
                        "calculados; interpretar con cautela por tamaño de muestra pequeño."
                    )
                else:
                    b_med_low = np.nan
                    b_med_high = np.nan
                    b_mean_low = np.nan
                    b_mean_high = np.nan
                    boot_ok = False
                    ci_note = (
                        "n=3: bootstrap omitido (solo 10 multimuestras únicas). IC t-Student "
                        "(t=4.303) muy amplio y sensible a normalidad; solo referencia orientativa."
                    )

                rows.append(
                    {
                        "config_index": ci,
                        "config_code": code,
                        "config_label": label,
                        "samples_n": n_samp,
                        "features_d": d_feat,
                        "epochs": epochs,
                        "implementation_id": impl_id,
                        "implementation": meta["short_name"],
                        "metric_key": metric_col,
                        "metric_label": metric_label,
                        "unit": "ms",
                        "n_valid": n_val,
                        "mean_ms": mean_v,
                        "median_ms": median_v,
                        "std_dev_ms": std_v,
                        "t_ci95_low_ms": t_low,
                        "t_ci95_high_ms": t_high,
                        "t_ci95_halfwidth_ms": t_half,
                        "bootstrap_applicable": boot_ok,
                        "boot_median_ci95_low_ms": b_med_low,
                        "boot_median_ci95_high_ms": b_med_high,
                        "boot_mean_ci95_low_ms": b_mean_low,
                        "boot_mean_ci95_high_ms": b_mean_high,
                        "robustness_note": ci_note,
                    }
                )

    return pd.DataFrame(rows)


def run_inferential_tests(df_measured: pd.DataFrame) -> dict[str, Any]:
    """Ejecuta Nivel A (Mann-Whitney U por configuración con n>=5) y Nivel B (Wilcoxon pareado entre configs)."""
    df_ci = compute_confidence_intervals(df_measured)

    # =========================================================================
    # NIVEL B: WILCOXON SIGNED-RANK PAREADO ENTRE CONFIGURACIONES EMPAREJADAS
    # =========================================================================
    paired_rows: list[dict[str, Any]] = []
    for metric_col, metric_label in [
        ("training_time_ms", "Tiempo de entrenamiento"),
        ("total_time_ms", "Tiempo total comparable (parcial)"),
    ]:
        metric_group_rows: list[dict[str, Any]] = []
        raw_ps: list[float] = []
        valid_indices: list[int] = []

        for impl_a, impl_b in INFERENTIAL_PAIRS:
            name_a = IMPLEMENTATION_META[impl_a]["short_name"]
            name_b = IMPLEMENTATION_META[impl_b]["short_name"]
            pair_label = f"{name_a} vs. {name_b}"

            meds_a: list[float] = []
            meds_b: list[float] = []
            for cfg in CANONICAL_CONFIGS:
                ci = cfg["config_index"]
                sa = df_measured[(df_measured["config_index"] == ci) & (df_measured["implementation_id"] == impl_a)]
                sb = df_measured[(df_measured["config_index"] == ci) & (df_measured["implementation_id"] == impl_b)]
                if not sa.empty and not sb.empty:
                    meds_a.append(float(sa[metric_col].median()))
                    meds_b.append(float(sb[metric_col].median()))

            m_pairs = len(meds_a)
            arr_a = np.asarray(meds_a, dtype=np.float64)
            arr_b = np.asarray(meds_b, dtype=np.float64)
            diffs = arr_b - arr_a  # >0 significa A más rápido que B
            ratios = arr_b / arr_a
            median_ratio = float(np.median(ratios))
            gmean_ratio = float(np.exp(np.mean(np.log(ratios))))
            a_wins = int(np.sum(arr_a < arr_b))
            b_wins = int(np.sum(arr_b < arr_a))
            p_min_possible = float(2.0 * (0.5 ** m_pairs))

            if m_pairs >= 6:
                log_ratios = np.log(ratios)  # Escala-invariante: log(T_B / T_A); >0 significa A más rápido
                res_log = stats.wilcoxon(log_ratios, alternative="two-sided", method="exact")
                res_raw = stats.wilcoxon(diffs, alternative="two-sided", method="exact")
                w_stat = float(res_log.statistic)
                p_raw = float(res_log.pvalue)
                p_raw_ms = float(res_raw.pvalue)
                # Correlación rango-biserial emparejada sobre log-razones r_rb = (W+ - W-) / (m*(m+1)/2)
                abs_ranks = stats.rankdata(np.abs(log_ratios))
                w_plus = float(np.sum(abs_ranks[log_ratios > 0]))
                w_minus = float(np.sum(abs_ranks[log_ratios < 0]))
                total_rank_sum = m_pairs * (m_pairs + 1) / 2.0
                r_rb = (w_plus - w_minus) / total_rank_sum if total_rank_sum > 0 else 0.0
                test_ok = True
                raw_ps.append(p_raw)
                valid_indices.append(len(metric_group_rows))
            else:
                w_stat = np.nan
                p_raw = np.nan
                p_raw_ms = np.nan
                r_rb = np.nan
                test_ok = False

            metric_group_rows.append(
                {
                    "analysis_level": "Nivel B: Pareado entre configuraciones (log-razón de medianas)",
                    "pair": pair_label,
                    "impl_a": impl_a,
                    "impl_b": impl_b,
                    "metric_key": metric_col,
                    "metric_label": metric_label,
                    "unit": "adimensional (log(T_B/T_A))",
                    "test_name": "Wilcoxon signed-rank exacto bilateral sobre log(T_B/T_A)",
                    "n_paired_configs": m_pairs,
                    "a_faster_configs": a_wins,
                    "b_faster_configs": b_wins,
                    "observed_median_ratio_b_over_a": median_ratio,
                    "observed_gmean_ratio_b_over_a": gmean_ratio,
                    "practical_difference": _practical_magnitude(median_ratio),
                    "statistic_value": w_stat,
                    "p_min_theoretical": p_min_possible,
                    "p_value_raw": p_raw,
                    "p_value_holm": np.nan,
                    "p_value_sensitivity_raw_ms": p_raw_ms,
                    "effect_size_rank_biserial": r_rb,
                    "test_performed": test_ok,
                    "statistical_evidence": "",
                    "power_limitation_note": (
                        f"m={m_pairs} configuraciones emparejadas (p_min teórico={p_min_possible:.4f}); "
                        "uso de log(T_B/T_A) evita que configuraciones de 1M dominen los rangos por escala absoluta."
                    ),
                }
            )

        # Ajuste Holm-Bonferroni dentro de la familia de 5 pares por métrica
        adj_ps = holm_bonferroni_adjust(raw_ps)
        for row_idx, p_adj in zip(valid_indices, adj_ps):
            row = metric_group_rows[row_idx]
            row["p_value_holm"] = p_adj
            if p_adj < ALPHA:
                winner = (
                    IMPLEMENTATION_META[row["impl_a"]]["short_name"]
                    if row["observed_median_ratio_b_over_a"] > 1.0
                    else IMPLEMENTATION_META[row["impl_b"]]["short_name"]
                )
                row["statistical_evidence"] = (
                    f"Evidencia estadística consistente tras Holm-Bonferroni (p_Holm={p_adj:.4f} < 0.05) "
                    f"a favor de {winner} entre las {row['n_paired_configs']} configuraciones emparejadas."
                )
            elif row["p_value_raw"] < ALPHA:
                row["statistical_evidence"] = (
                    f"p sin ajustar < 0.05 (p_raw={row['p_value_raw']:.4f}), pero NO alcanza significancia "
                    f"tras corrección Holm-Bonferroni (p_Holm={p_adj:.4f}); evidencia insuficiente."
                )
            else:
                row["statistical_evidence"] = (
                    f"Sin evidencia estadística de dominancia global consistente (p_raw={row['p_value_raw']:.4f}, "
                    f"p_Holm={p_adj:.4f} ≥ 0.05); el desempeño depende del tamaño/régimen del dataset."
                )

        paired_rows.extend(metric_group_rows)

    df_paired = pd.DataFrame(paired_rows)

    # =========================================================================
    # NIVEL A: MANN-WHITNEY U INDEPENDIENTE POR CONFIGURACIÓN (solo n1=n2>=5)
    # =========================================================================
    per_cfg_rows: list[dict[str, Any]] = []
    for metric_col, metric_label in [
        ("training_time_ms", "Tiempo de entrenamiento"),
        ("total_time_ms", "Tiempo total comparable (parcial)"),
    ]:
        for impl_a, impl_b in INFERENTIAL_PAIRS:
            name_a = IMPLEMENTATION_META[impl_a]["short_name"]
            name_b = IMPLEMENTATION_META[impl_b]["short_name"]
            pair_label = f"{name_a} vs. {name_b}"

            family_rows: list[dict[str, Any]] = []
            raw_ps_cfg: list[float] = []
            valid_idx_cfg: list[int] = []

            for cfg in CANONICAL_CONFIGS:
                ci = cfg["config_index"]
                code = cfg["config_code"]
                label = format_config_label(cfg["samples_n"], cfg["features_d"], cfg["epochs"])
                sa = df_measured[(df_measured["config_index"] == ci) & (df_measured["implementation_id"] == impl_a)]
                sb = df_measured[(df_measured["config_index"] == ci) & (df_measured["implementation_id"] == impl_b)]
                if sa.empty or sb.empty:
                    continue

                xa = sa[metric_col].dropna().to_numpy(dtype=np.float64)
                xb = sb[metric_col].dropna().to_numpy(dtype=np.float64)
                n_a, n_b = int(len(xa)), int(len(xb))
                med_a, med_b = float(np.median(xa)), float(np.median(xb))
                ratio = med_b / med_a if med_a > 0 else np.nan
                cdelta = cliffs_delta(xb, xa)  # >0 implica B > A (A más rápido)

                if n_a >= 5 and n_b >= 5:
                    mw = stats.mannwhitneyu(xb, xa, alternative="two-sided", method="exact")
                    u_stat = float(mw.statistic)
                    p_raw = float(mw.pvalue)
                    test_ok = True
                    p_min = 2.0 / 252.0  # para n1=n2=5
                    raw_ps_cfg.append(p_raw)
                    valid_idx_cfg.append(len(family_rows))
                    pwr_note = (
                        f"n1={n_a}, n2={n_b}: p_min exacto={p_min:.4f}. Potencia baja; "
                        "solo distribuciones completamente disjuntas sobreviven a Holm-Bonferroni."
                    )
                else:
                    u_stat = np.nan
                    p_raw = np.nan
                    test_ok = False
                    p_min = 0.10 if (n_a == 3 and n_b == 3) else np.nan
                    pwr_note = (
                        f"Prueba omitida justificadamente (n1={n_a}, n2={n_b}): el p_min exacto bilateral "
                        "de Mann-Whitney para n=3 es 0.10 (> α=0.05); no es estadísticamente válido declarar significancia."
                    )

                family_rows.append(
                    {
                        "analysis_level": "Nivel A: Por configuración (muestras independientes)",
                        "config_index": ci,
                        "config_code": code,
                        "config_label": label,
                        "pair": pair_label,
                        "impl_a": impl_a,
                        "impl_b": impl_b,
                        "metric_key": metric_col,
                        "metric_label": metric_label,
                        "unit": "ms",
                        "test_name": "Mann-Whitney U exacto bilateral" if test_ok else "Omitida (n=3, potencia insuficiente)",
                        "n_a": n_a,
                        "n_b": n_b,
                        "median_a_ms": med_a,
                        "median_b_ms": med_b,
                        "observed_diff_b_minus_a_ms": med_b - med_a,
                        "observed_ratio_b_over_a": ratio,
                        "practical_difference": _practical_magnitude(ratio),
                        "cliffs_delta_b_vs_a": cdelta,
                        "statistic_u": u_stat,
                        "p_value_raw": p_raw,
                        "p_value_holm_family": np.nan,
                        "test_performed": test_ok,
                        "statistical_evidence": (
                            "No evaluable inferencialmente por n=3; solo diferencia descriptiva observada."
                            if not test_ok
                            else ""
                        ),
                        "power_limitation_note": pwr_note,
                    }
                )

            # Holm-Bonferroni dentro de las configuraciones con n>=5 para ese par y métrica
            adj_cfg = holm_bonferroni_adjust(raw_ps_cfg)
            for row_idx, p_adj in zip(valid_idx_cfg, adj_cfg):
                r = family_rows[row_idx]
                r["p_value_holm_family"] = p_adj
                if p_adj < ALPHA:
                    r["statistical_evidence"] = f"p_raw={r['p_value_raw']:.4f}, p_Holm={p_adj:.4f} < 0.05 (distribuciones disjuntas, |δ|={abs(r['cliffs_delta_b_vs_a']):.2f})."
                elif r["p_value_raw"] < ALPHA:
                    r["statistical_evidence"] = f"p_raw={r['p_value_raw']:.4f} < 0.05 pero p_Holm={p_adj:.4f} ≥ 0.05 tras ajuste por múltiples pruebas."
                else:
                    r["statistical_evidence"] = f"Sin evidencia estadística (p_raw={r['p_value_raw']:.4f}, p_Holm={p_adj:.4f} ≥ 0.05)."

            per_cfg_rows.extend(family_rows)

    df_per_cfg = pd.DataFrame(per_cfg_rows)

    return {
        "confidence_intervals": df_ci,
        "paired_wilcoxon_across_configs": df_paired,
        "mann_whitney_per_config": df_per_cfg,
        "methodology_summary": {
            "alpha": ALPHA,
            "bootstrap_resamples": BOOTSTRAP_RESAMPLES,
            "bootstrap_seed": BOOTSTRAP_SEED,
            "parametric_tests_avoided_reason": (
                "Con n=3 y n=5 repeticiones por configuración y presencia de atípicos IQR, "
                "no puede verificarse normalidad ni homocedasticidad; se opta por métodos no paramétricos."
            ),
            "per_config_n3_omission_reason": (
                "Para n1=n2=3, el menor p-valor exacto bilateral en Mann-Whitney U es 2/C(6,3)=0.10 "
                "(y en Wilcoxon pareado es 2×0.5³=0.25), por lo que ninguna prueba puede alcanzar α=0.05."
            ),
            "cross_config_pairing_justification": (
                "Cada una de las 12 configuraciones evalúa exactamente el mismo dataset sintético "
                "(semilla 42, misma matriz X y vector y), legitimando pruebas pareadas de Wilcoxon "
                "sobre las medianas por configuración entre pares de implementaciones."
            ),
        },
    }


if __name__ == "__main__":
    norm = build_normalized_datasets()
    inf = run_inferential_tests(norm["measured_runs"])
    print("=== NIVEL B: WILCOXON PAREADO ENTRE CONFIGURACIONES ===")
    cols = ["pair", "metric_key", "n_paired_configs", "a_faster_configs", "b_faster_configs", "observed_median_ratio_b_over_a", "p_value_raw", "p_value_holm", "effect_size_rank_biserial"]
    print(inf["paired_wilcoxon_across_configs"][cols].to_string(index=False))
    print("\n=== NIVEL A: MANN-WHITNEY POR CONFIGURACIÓN (RESUMEN) ===")
    mw = inf["mann_whitney_per_config"]
    print("Total filas Nivel A:", len(mw), "| Evaluadas (n>=5):", int(mw["test_performed"].sum()), "| Omitidas por n=3:", int((~mw["test_performed"]).sum()))
    print("Con p_Holm < 0.05 (n>=5):", int((mw["p_value_holm_family"] < 0.05).sum()))
    print("IC 95% filas:", len(inf["confidence_intervals"]), "| Con bootstrap (n>=5):", int(inf["confidence_intervals"]["bootstrap_applicable"].sum()))
