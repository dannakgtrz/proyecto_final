"""Secciones 7, 11 y 12 — Comparación de rendimiento (entrenamiento y tiempo total por fases),
análisis de warm-up e inicialización, comparación CPU vs. GPU y registro de limitaciones/casos omitidos.

Reglas metodológicas:
- Separa estrictamente Tiempo de Entrenamiento (Sección 7A) y Tiempo Total con desglose de fases (Sección 7B).
- Nunca mezcla transferencias explícitas (WebGPU nativo) con transferencias diferidas (TF.js WebGL/WebGPU)
  ni con ejecución en RAM (TF.js CPU, TF Python CPU).
- Nunca imputa ejecuciones omitidas como 0.
- Clasifica toda limitación en: Hardware / Framework / Entorno / Decisión preventiva / Dato no disponible.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from analysis.scripts.normalize_results import (
    CANONICAL_CONFIGS,
    IMPLEMENTATION_META,
    IMPLEMENTATION_ORDER,
    build_normalized_datasets,
    format_config_label,
)


def _omission_reason(impl_id: str, n: int, d: int, epochs: int) -> dict[str, str] | None:
    """Devuelve la causa exacta documentada si la celda fue omitida preventivamente."""
    ops = n * d * epochs
    x_mib = (n * d * 4) / (1024.0 * 1024.0)
    if impl_id == "tfjs-cpu" and ops > 120_000_000:
        return {
            "category": "Decisión preventiva de experimentación",
            "secondary_category": "Limitación del entorno (hilo principal JS)",
            "reason": (
                f"Guardia preventiva de 120,000,000 operaciones N×D×E en TF.js CPU "
                f"(configuración alcanza {ops:,} ops; riesgo de congelamiento de la pestaña en Chrome)."
            ),
            "metric_threshold": "N×D×E > 120,000,000 ops",
        }
    if impl_id == "tfjs-webgl" and x_mib > 256.0:
        return {
            "category": "Decisión preventiva de experimentación",
            "secondary_category": "Limitación del framework (texturas WebGL2)",
            "reason": (
                f"Guardia preventiva de 256 MiB para texturas WebGL2 en TF.js WebGL "
                f"(matriz X ocupa {x_mib:.2f} MiB; riesgo de pérdida de contexto WebGL / TDR)."
            ),
            "metric_threshold": "Tamaño de X > 256 MiB",
        }
    return None


def run_performance_analysis(
    df_measured: pd.DataFrame,
    df_warmups: pd.DataFrame,
    df_desc_all: pd.DataFrame,
) -> dict[str, Any]:
    """Ejecuta los análisis de las Secciones 7, 11 y 12."""
    # =========================================================================
    # SECCIÓN 7A: COMPARACIÓN DE TIEMPO DE ENTRENAMIENTO (por configuración)
    # =========================================================================
    train_rows: list[dict[str, Any]] = []
    total_rows: list[dict[str, Any]] = []
    phase_breakdown_rows: list[dict[str, Any]] = []
    cpu_gpu_rows: list[dict[str, Any]] = []

    for cfg in CANONICAL_CONFIGS:
        ci = cfg["config_index"]
        n = cfg["samples_n"]
        d = cfg["features_d"]
        e = cfg["epochs"]
        code = cfg["config_code"]
        label = format_config_label(n, d, e)
        exp_reps = cfg["expected_reps"]

        tr_row: dict[str, Any] = {
            "config_index": ci,
            "config_code": code,
            "config_label": label,
            "samples_n": n,
            "features_d": d,
            "epochs": e,
            "n_reps": exp_reps,
            "unit": "ms",
        }
        tot_row: dict[str, Any] = {
            "config_index": ci,
            "config_code": code,
            "config_label": label,
            "samples_n": n,
            "features_d": d,
            "epochs": e,
            "n_reps": exp_reps,
            "unit": "ms",
        }

        tr_medians: dict[str, float] = {}
        tot_medians: dict[str, float] = {}

        for impl_id in IMPLEMENTATION_ORDER:
            sub = df_measured[
                (df_measured["config_index"] == ci)
                & (df_measured["implementation_id"] == impl_id)
            ]
            col_prefix = impl_id.replace("-", "_")

            if sub.empty:
                tr_row[f"{col_prefix}_median_ms"] = np.nan
                tr_row[f"{col_prefix}_iqr_ms"] = np.nan
                tot_row[f"{col_prefix}_median_ms"] = np.nan
                tot_row[f"{col_prefix}_iqr_ms"] = np.nan
                continue

            tr_med = float(sub["training_time_ms"].median())
            tr_iqr = float(np.percentile(sub["training_time_ms"], 75) - np.percentile(sub["training_time_ms"], 25))
            tot_med = float(sub["total_time_ms"].median())
            tot_iqr = float(np.percentile(sub["total_time_ms"], 75) - np.percentile(sub["total_time_ms"], 25))

            tr_row[f"{col_prefix}_median_ms"] = tr_med
            tr_row[f"{col_prefix}_iqr_ms"] = tr_iqr
            tot_row[f"{col_prefix}_median_ms"] = tot_med
            tot_row[f"{col_prefix}_iqr_ms"] = tot_iqr

            tr_medians[impl_id] = tr_med
            tot_medians[impl_id] = tot_med

            # Desglose de fases (Sección 7B — conservando fases no comparables separadas)
            init_med = float(sub["init_time_ms"].median()) if sub["init_time_ms"].notna().any() else np.nan
            prep_med = float(sub["data_prep_time_ms"].median()) if sub["data_prep_time_ms"].notna().any() else np.nan
            xfer_med = float(sub["transfer_time_ms"].median()) if sub["transfer_time_ms"].notna().any() else np.nan
            ts_med = float(sub["gpu_timestamp_ms"].median()) if sub["gpu_timestamp_ms"].notna().any() else np.nan
            rb_med = float(sub["readback_time_ms"].median()) if sub["readback_time_ms"].notna().any() else np.nan
            train_share = (tr_med / tot_med * 100.0) if tot_med > 0 else np.nan
            overhead_ms = tot_med - tr_med
            overhead_share = (overhead_ms / tot_med * 100.0) if tot_med > 0 else np.nan

            meta = IMPLEMENTATION_META[impl_id]
            phase_breakdown_rows.append(
                {
                    "config_index": ci,
                    "config_code": code,
                    "config_label": label,
                    "samples_n": n,
                    "features_d": d,
                    "epochs": e,
                    "implementation_id": impl_id,
                    "implementation": meta["short_name"],
                    "device_category": meta["device_category"],
                    "n_valid": int(len(sub)),
                    "init_median_ms": init_med,
                    "data_prep_median_ms": prep_med,
                    "transfer_explicit_median_ms": xfer_med,
                    "training_median_ms": tr_med,
                    "gpu_timestamp_median_ms": ts_med,
                    "readback_median_ms": rb_med,
                    "total_median_ms": tot_med,
                    "non_training_overhead_ms": overhead_ms,
                    "training_share_pct": train_share,
                    "overhead_share_pct": overhead_share,
                    "comparability_status": (
                        "Transferencia explícita + GPUQuerySet separados"
                        if impl_id == "webgpu-native"
                        else "Transferencia diferida acoplada al entrenamiento (comparación de fases parcial)"
                        if impl_id in ("tfjs-webgpu", "tfjs-webgl")
                        else "Ejecución en RAM de CPU (sin bus CPU→GPU)"
                    ),
                }
            )

        # Ganador por configuración (entrenamiento y total)
        tr_sorted = sorted(tr_medians.items(), key=lambda kv: kv[1])
        tot_sorted = sorted(tot_medians.items(), key=lambda kv: kv[1])

        tr_row["fastest_implementation"] = IMPLEMENTATION_META[tr_sorted[0][0]]["short_name"]
        tr_row["fastest_impl_id"] = tr_sorted[0][0]
        tr_row["fastest_median_ms"] = tr_sorted[0][1]
        tr_row["second_fastest"] = IMPLEMENTATION_META[tr_sorted[1][0]]["short_name"]
        tr_row["ratio_second_over_first"] = tr_sorted[1][1] / tr_sorted[0][1]

        tot_row["fastest_implementation"] = IMPLEMENTATION_META[tot_sorted[0][0]]["short_name"]
        tot_row["fastest_impl_id"] = tot_sorted[0][0]
        tot_row["fastest_median_ms"] = tot_sorted[0][1]
        tot_row["second_fastest"] = IMPLEMENTATION_META[tot_sorted[1][0]]["short_name"]
        tot_row["ratio_second_over_first"] = tot_sorted[1][1] / tot_sorted[0][1]
        tot_row["comparability_note"] = "Comparación parcial: WebGPU nativo separa transferencia explícita; TF.js GPU la acopla al entrenamiento; CPU opera en RAM."

        train_rows.append(tr_row)
        total_rows.append(tot_row)

        # Resumen CPU vs GPU (Pregunta 5 y Gráfica 11)
        gpu_tr = {k: v for k, v in tr_medians.items() if IMPLEMENTATION_META[k]["device_category"] == "GPU"}
        cpu_tr = {k: v for k, v in tr_medians.items() if IMPLEMENTATION_META[k]["device_category"] == "CPU"}
        gpu_tot = {k: v for k, v in tot_medians.items() if IMPLEMENTATION_META[k]["device_category"] == "GPU"}
        cpu_tot = {k: v for k, v in tot_medians.items() if IMPLEMENTATION_META[k]["device_category"] == "CPU"}

        best_gpu_tr_id, best_gpu_tr_ms = min(gpu_tr.items(), key=lambda kv: kv[1])
        best_cpu_tr_id, best_cpu_tr_ms = min(cpu_tr.items(), key=lambda kv: kv[1])
        best_gpu_tot_id, best_gpu_tot_ms = min(gpu_tot.items(), key=lambda kv: kv[1])
        best_cpu_tot_id, best_cpu_tot_ms = min(cpu_tot.items(), key=lambda kv: kv[1])

        cpu_gpu_rows.append(
            {
                "config_index": ci,
                "config_code": code,
                "config_label": label,
                "samples_n": n,
                "features_d": d,
                "epochs": e,
                "n_reps": exp_reps,
                "best_gpu_train_impl": IMPLEMENTATION_META[best_gpu_tr_id]["short_name"],
                "best_gpu_train_ms": best_gpu_tr_ms,
                "best_cpu_train_impl": IMPLEMENTATION_META[best_cpu_tr_id]["short_name"],
                "best_cpu_train_ms": best_cpu_tr_ms,
                "train_cpu_over_gpu_ratio": best_cpu_tr_ms / best_gpu_tr_ms,
                "train_winner_category": "GPU" if best_gpu_tr_ms < best_cpu_tr_ms else "CPU",
                "best_gpu_total_impl": IMPLEMENTATION_META[best_gpu_tot_id]["short_name"],
                "best_gpu_total_ms": best_gpu_tot_ms,
                "best_cpu_total_impl": IMPLEMENTATION_META[best_cpu_tot_id]["short_name"],
                "best_cpu_total_ms": best_cpu_tot_ms,
                "total_cpu_over_gpu_ratio": best_cpu_tot_ms / best_gpu_tot_ms,
                "total_winner_category": "GPU" if best_gpu_tot_ms < best_cpu_tot_ms else "CPU",
            }
        )

    df_train_comp = pd.DataFrame(train_rows)
    df_total_comp = pd.DataFrame(total_rows)
    df_phase_breakdown = pd.DataFrame(phase_breakdown_rows)
    df_cpu_gpu = pd.DataFrame(cpu_gpu_rows)

    # =========================================================================
    # SECCIÓN 11: ANÁLISIS DE WARM-UP E INICIALIZACIÓN
    # =========================================================================
    warmup_rows: list[dict[str, Any]] = []
    for cfg in CANONICAL_CONFIGS:
        ci = cfg["config_index"]
        n = cfg["samples_n"]
        d = cfg["features_d"]
        e = cfg["epochs"]
        code = cfg["config_code"]
        label = format_config_label(n, d, e)

        for impl_id in IMPLEMENTATION_ORDER:
            w_sub = df_warmups[
                (df_warmups["config_index"] == ci)
                & (df_warmups["implementation_id"] == impl_id)
            ]
            m_sub = df_measured[
                (df_measured["config_index"] == ci)
                & (df_measured["implementation_id"] == impl_id)
            ]
            if w_sub.empty or m_sub.empty:
                continue

            w = w_sub.iloc[0]
            meta = IMPLEMENTATION_META[impl_id]
            w_tr = float(w["training_time_ms"])
            m_tr = float(m_sub["training_time_ms"].median())
            w_tot = float(w["total_time_ms"])
            m_tot = float(m_sub["total_time_ms"].median())
            w_init = float(w["init_time_ms"]) if pd.notna(w["init_time_ms"]) else np.nan
            m_init = float(m_sub["init_time_ms"].median()) if m_sub["init_time_ms"].notna().any() else np.nan
            cold_ms = float(w["cold_compile_or_trace_ms"]) if pd.notna(w["cold_compile_or_trace_ms"]) else np.nan
            w_conv = bool(w["converged"])

            if impl_id == "tf-python-cpu":
                env_mech = (
                    "Trazado inicial en frío de @tf.function en C01 (compilación de grafo CPU oneDNN)"
                    if ci == 1
                    else "Grafo @tf.function ya trazado/reutilizado en caché; sobrecarga reducida a reserva de memoria y caché de CPU"
                )
            elif impl_id == "webgpu-native":
                env_mech = (
                    "Compilación inicial de pipelines WGSL (D3D12/Dawn) y reserva inicial de buffers GPU en Chrome"
                    if ci == 1
                    else "Pipelines WGSL en caché de sesión; sobrecarga asociada a creación de buffers y estado de cola GPU"
                )
            elif impl_id == "tfjs-webgpu":
                env_mech = "Compilación diferida de shaders WGSL específicos de forma (N, D) y caché de programas en TF.js WebGPU"
            elif impl_id == "tfjs-webgl":
                env_mech = (
                    "ANOMALÍA EN WARM-UP: primera pasada fría no convergió (MSE=330.19, R²=-3.01) en textura 40 MiB; las 3 repeticiones medidas sí convergieron."
                    if not w_conv
                    else "Compilación diferida de shaders GLSL/ANGLE y reserva inicial de texturas WebGL2 para forma (N, D)"
                )
            else:
                env_mech = "Compilación JIT (V8 TurboFan) y reserva inicial de TypedArrays en el hilo principal de JS"

            warmup_rows.append(
                {
                    "config_index": ci,
                    "config_code": code,
                    "config_label": label,
                    "samples_n": n,
                    "features_d": d,
                    "epochs": e,
                    "implementation_id": impl_id,
                    "implementation": meta["short_name"],
                    "runtime_family": meta["runtime_family"],
                    "n_measured_reps": int(len(m_sub)),
                    "warmup_converged": w_conv,
                    "warmup_init_ms": w_init,
                    "measured_init_median_ms": m_init,
                    "cold_compile_or_trace_ms": cold_ms,
                    "warmup_train_ms": w_tr,
                    "measured_train_median_ms": m_tr,
                    "train_warmup_overhead_ms": w_tr - m_tr,
                    "train_warmup_ratio": w_tr / m_tr if m_tr > 0 else np.nan,
                    "warmup_total_ms": w_tot,
                    "measured_total_median_ms": m_tot,
                    "total_warmup_overhead_ms": w_tot - m_tot,
                    "total_warmup_ratio": w_tot / m_tot if m_tot > 0 else np.nan,
                    "mechanism_note": env_mech,
                }
            )
    df_warmup_analysis = pd.DataFrame(warmup_rows)

    # Resumen agregado de warm-up por implementación
    warmup_summary_by_impl: dict[str, Any] = {}
    for impl_id in IMPLEMENTATION_ORDER:
        sub_w = df_warmup_analysis[df_warmup_analysis["implementation_id"] == impl_id]
        warmup_summary_by_impl[impl_id] = {
            "configs_count": int(len(sub_w)),
            "c01_first_ever_total_ratio": float(sub_w[sub_w["config_index"] == 1]["total_warmup_ratio"].iloc[0]),
            "c01_first_ever_train_ratio": float(sub_w[sub_w["config_index"] == 1]["train_warmup_ratio"].iloc[0]),
            "median_train_warmup_ratio": float(sub_w["train_warmup_ratio"].median()),
            "max_train_warmup_ratio": float(sub_w["train_warmup_ratio"].max()),
            "max_train_warmup_config": str(sub_w.loc[sub_w["train_warmup_ratio"].idxmax(), "config_code"]),
            "median_total_warmup_ratio": float(sub_w["total_warmup_ratio"].median()),
            "max_total_warmup_ratio": float(sub_w["total_warmup_ratio"].max()),
            "max_total_warmup_config": str(sub_w.loc[sub_w["total_warmup_ratio"].idxmax(), "config_code"]),
            "max_total_overhead_ms": float(sub_w["total_warmup_overhead_ms"].max()),
            "non_converged_warmups": int((~sub_w["warmup_converged"]).sum()),
        }

    # =========================================================================
    # SECCIÓN 12: LIMITACIONES Y REGISTRO DE CONFIGURACIONES OMITIDAS
    # =========================================================================
    omitted_rows: list[dict[str, Any]] = []
    # 1) Celdas omitidas en las 5 implementaciones evaluadas (TF.js CPU y TF.js WebGL)
    for cfg in CANONICAL_CONFIGS:
        ci = cfg["config_index"]
        n = cfg["samples_n"]
        d = cfg["features_d"]
        e = cfg["epochs"]
        code = cfg["config_code"]
        label = format_config_label(n, d, e)
        ops = n * d * e
        x_mib = (n * d * 4) / (1024.0 * 1024.0)

        for impl_id in IMPLEMENTATION_ORDER:
            sub = df_measured[
                (df_measured["config_index"] == ci)
                & (df_measured["implementation_id"] == impl_id)
            ]
            if sub.empty:
                info = _omission_reason(impl_id, n, d, e)
                assert info is not None, f"Omisión inesperada en {impl_id} {code}"
                omitted_rows.append(
                    {
                        "entry_type": "Configuración omitida",
                        "config_index": ci,
                        "config_code": code,
                        "config_label": label,
                        "samples_n": n,
                        "features_d": d,
                        "epochs": e,
                        "matrix_x_mib": round(x_mib, 2),
                        "workload_n_d_e": ops,
                        "implementation_id": impl_id,
                        "implementation": IMPLEMENTATION_META[impl_id]["short_name"],
                        "limitation_category": info["category"],
                        "secondary_category": info["secondary_category"],
                        "threshold_or_condition": info["metric_threshold"],
                        "detailed_explanation": info["reason"],
                        "statistical_handling": "Excluido explícitamente (NaN / OMITIDO; nunca imputado como 0 ni rellenado con estimaciones)",
                    }
                )

    # 2) Plataforma no disponible: TensorFlow Python GPU (12 configuraciones)
    omitted_rows.append(
        {
            "entry_type": "Backend no disponible (12/12 configs)",
            "config_index": 0,
            "config_code": "C01–C12",
            "config_label": "Todas las configuraciones (12/12)",
            "samples_n": np.nan,
            "features_d": np.nan,
            "epochs": np.nan,
            "matrix_x_mib": np.nan,
            "workload_n_d_e": np.nan,
            "implementation_id": "tf-python-gpu",
            "implementation": "TensorFlow Python GPU (CUDA)",
            "limitation_category": "Limitación del hardware",
            "secondary_category": "Limitación del framework (TF >= 2.11 sin soporte GPU nativo en Windows)",
            "threshold_or_condition": "physical_gpus = [] (Intel Iris Xe sin CUDA + TF 2.21.0 CPU-only en Windows)",
            "detailed_explanation": (
                "El equipo cuenta únicamente con GPU integrada Intel Iris Xe (sin arquitectura CUDA) y "
                "TensorFlow >= 2.11 discontinuó el soporte GPU nativo en Windows. Solo se detectó /CPU:0 con oneDNN."
            ),
            "statistical_handling": "No ejecutado; impide comparar directamente WebGPU GPU frente a TensorFlow Python GPU.",
        }
    )

    # 3) Limitaciones metodológicas / de medición estructurales (Sección 12)
    structural_limitations = [
        {
            "entry_type": "Restricción de medición",
            "config_index": 0,
            "config_code": "C01–C12",
            "config_label": "WebGPU nativo vs. TF.js GPU vs. CPU",
            "samples_n": np.nan,
            "features_d": np.nan,
            "epochs": np.nan,
            "matrix_x_mib": np.nan,
            "workload_n_d_e": np.nan,
            "implementation_id": "tfjs-webgpu / tfjs-webgl",
            "implementation": "TF.js WebGPU / TF.js WebGL",
            "limitation_category": "Dato no disponible",
            "secondary_category": "Limitación del framework",
            "threshold_or_condition": "transfer_time_ms = NaN en TF.js; gpu_timestamp_ms = NaN en TF.js y Python",
            "detailed_explanation": (
                "TensorFlow.js realiza subida diferida de buffers/texturas en el primer kernel y no expone "
                "un cronómetro separado de transferencia CPU→GPU ni GPUQuerySet. Por ello, transfer_time_ms "
                "queda acoplado a training_time_ms en TF.js, mientras WebGPU nativo sí lo separa explícitamente."
            ),
            "statistical_handling": "Las fases no comparables se mantienen separadas; las comparaciones de tiempo total se marcan como parciales.",
        },
        {
            "entry_type": "Restricción de hardware",
            "config_index": 0,
            "config_code": "C01–C12",
            "config_label": "Intel Iris Xe (iGPU memoria unificada)",
            "samples_n": np.nan,
            "features_d": np.nan,
            "epochs": np.nan,
            "matrix_x_mib": np.nan,
            "workload_n_d_e": np.nan,
            "implementation_id": "webgpu-native / tfjs-webgpu / tfjs-webgl",
            "implementation": "Backends GPU (navegador)",
            "limitation_category": "Limitación del hardware",
            "secondary_category": "Limitación del entorno",
            "threshold_or_condition": "GPU integrada compartiendo bus de memoria RAM (16 GB) y presupuesto térmico con CPU i5-1334U",
            "detailed_explanation": (
                "Intel Iris Xe carece de VRAM dedicada de alto ancho de banda y comparte memoria y TDP con "
                "el procesador Core i5-1334U. Esto limita el speedup alcanzable frente a una GPU discreta "
                "y genera mayor sensibilidad a la contención de memoria en matrices grandes (381.47 MiB en 1M×100)."
            ),
            "statistical_handling": "Todas las conclusiones se acotan estrictamente a hardware móvil/integrado (i5-1334U + Iris Xe).",
        },
        {
            "entry_type": "Restricción de entorno",
            "config_index": 0,
            "config_code": "C01–C12",
            "config_label": "Chrome 158 (sandbox) vs. Python 3.12 nativo",
            "samples_n": np.nan,
            "features_d": np.nan,
            "epochs": np.nan,
            "matrix_x_mib": np.nan,
            "workload_n_d_e": np.nan,
            "implementation_id": "all",
            "implementation": "Navegador vs. Nativo",
            "limitation_category": "Limitación del entorno",
            "secondary_category": "Limitación del framework",
            "threshold_or_condition": "WebGPU/WebGL sobre ANGLE/Dawn/D3D12 + sandbox de Chrome vs. runtime nativo C++/oneDNN",
            "detailed_explanation": (
                "Los backends de navegador atraviesan la capa de seguridad del navegador, traducción WGSL→HLSL/D3D12 "
                "(Dawn) o GLSL→D3D11 (ANGLE), y despacho IPC de proceso GPU; TensorFlow Python opera directamente "
                "en proceso nativo multi-hilo con primitivas AVX2/oneDNN."
            ),
            "statistical_handling": "Las comparaciones entre plataformas se interpretan como rendimiento de pila completa (hardware + runtime + API).",
        },
        {
            "entry_type": "Restricción estadística",
            "config_index": 0,
            "config_code": "C01–C12",
            "config_label": "n=5 en C01–C03, C05–C07; n=3 en C04, C08–C12",
            "samples_n": np.nan,
            "features_d": np.nan,
            "epochs": np.nan,
            "matrix_x_mib": np.nan,
            "workload_n_d_e": np.nan,
            "implementation_id": "all",
            "implementation": "Todas las implementaciones",
            "limitation_category": "Decisión preventiva de experimentación",
            "secondary_category": "Dato no disponible (tamaño de muestra reducido)",
            "threshold_or_condition": "n=5 (6 configs) y n=3 (6 configs grandes)",
            "detailed_explanation": (
                "Para evitar tiempos de ejecución prohibitivos y throttling térmico en 100k–1M muestras, las "
                "configuraciones grandes usaron n=3 repeticiones medidas y las pequeñas/medianas n=5. Esto "
                "reduce la potencia de las pruebas inferenciales por configuración y ensancha los IC 95%."
            ),
            "statistical_handling": "Se reportan explícitamente las limitaciones de potencia; no se declaran significancias cuando n=3.",
        },
        {
            "entry_type": "Dato no disponible (referencia f64)",
            "config_index": 0,
            "config_code": "C08, C09, C10, C11, C12",
            "config_label": "N·D > 2,000,000 en Etapa 7",
            "samples_n": np.nan,
            "features_d": np.nan,
            "epochs": np.nan,
            "matrix_x_mib": np.nan,
            "workload_n_d_e": np.nan,
            "implementation_id": "tf-python-cpu",
            "implementation": "TF Python CPU",
            "limitation_category": "Decisión preventiva de experimentación",
            "secondary_category": "Dato no disponible",
            "threshold_or_condition": "N×D > 2,000,000 (5 configs: 100k×50, 100k×100, 1M×10, 1M×50, 1M×100)",
            "detailed_explanation": (
                "En la Etapa 7 la referencia independiente en NumPy float64 se ejecutó hasta N×D ≤ 2,000,000 "
                "(7/12 configuraciones) para evitar duplicar copias float64 de hasta 763 MiB en RAM. "
                "Para las 5 configs restantes se validó convergencia, MSE, R², intercepto y max|β̂-β_real|."
            ),
            "statistical_handling": "Conservado como NaN en max_coef_diff_vs_numpy_f64 y max_pred_diff_vs_numpy_f64.",
        },
        {
            "entry_type": "Anomalía en warm-up",
            "config_index": 9,
            "config_code": "C09",
            "config_label": "100k×100 (50e)",
            "samples_n": 100000,
            "features_d": 100,
            "epochs": 50,
            "matrix_x_mib": 38.15,
            "workload_n_d_e": 500_000_000,
            "implementation_id": "tfjs-webgl",
            "implementation": "TF.js WebGL",
            "limitation_category": "Limitación del framework",
            "secondary_category": "Limitación del entorno (WebGL2/ANGLE)",
            "threshold_or_condition": "Warm-up fila 180 (Etapa 6): MSE=330.19, R²=-3.01, converged=False",
            "detailed_explanation": (
                "Durante la primera ejecución en frío (warm-up) de TF.js WebGL con matriz de 38.15 MiB se "
                "observó falta de convergencia numérica; sin embargo, las 3 repeticiones medidas posteriores "
                "convergieron de manera idéntica a WebGPU nativo (MSE=0.009934, R²=0.999879, Δβ≤1.19e-7)."
            ),
            "statistical_handling": "Documentado en auditoría y análisis de warm-up; no afecta al análisis principal de repeticiones medidas.",
        },
        {
            "entry_type": "Cambio de épocas entre escalas",
            "config_index": 0,
            "config_code": "C04, C08–C12",
            "config_label": "E=100 → E=50 → E=30",
            "samples_n": np.nan,
            "features_d": np.nan,
            "epochs": np.nan,
            "matrix_x_mib": np.nan,
            "workload_n_d_e": np.nan,
            "implementation_id": "all",
            "implementation": "Todas las implementaciones",
            "limitation_category": "Decisión preventiva de experimentación",
            "secondary_category": "Metodología de escalamiento",
            "threshold_or_condition": "E=100 (C01–C03, C05–C07), E=50 (C04, C08–C10), E=30 (C11–C12)",
            "detailed_explanation": (
                "Las configuraciones de mayor tamaño redujeron las épocas de 100 a 50 y 30 para mantener la "
                "campaña completa viable y estable en GPU integrada sin timeouts de navegador. Por ello, los "
                "tiempos totales entre configuraciones con distinto número de épocas no son comparables directamente "
                "sin normalizar a ms/época."
            ),
            "statistical_handling": "En escalabilidad y break-even se normaliza explícitamente a ms/época cuando cambian las épocas.",
        },
    ]
    omitted_rows.extend(structural_limitations)
    df_omitted = pd.DataFrame(omitted_rows)

    return {
        "training_comparison": df_train_comp,
        "total_comparison": df_total_comp,
        "phase_breakdown": df_phase_breakdown,
        "cpu_vs_gpu": df_cpu_gpu,
        "warmup_analysis": df_warmup_analysis,
        "warmup_summary_by_impl": warmup_summary_by_impl,
        "omitted_and_limitations": df_omitted,
    }


if __name__ == "__main__":
    from analysis.scripts.descriptive_analysis import run_descriptive_analysis

    norm = build_normalized_datasets()
    desc = run_descriptive_analysis(norm["measured_runs"], norm["stage5_runs"])
    perf = run_performance_analysis(norm["measured_runs"], norm["warmup_runs"], desc["descriptive_all_phases"])
    print("=== GANADORES ENTRENAMIENTO ===")
    print(perf["training_comparison"][["config_code", "config_label", "webgpu_native_median_ms", "tfjs_webgpu_median_ms", "tf_python_cpu_median_ms", "fastest_implementation"]].to_string(index=False))
    print("\n=== GANADORES TOTAL ===")
    print(perf["total_comparison"][["config_code", "config_label", "webgpu_native_median_ms", "tfjs_webgpu_median_ms", "tf_python_cpu_median_ms", "fastest_implementation"]].to_string(index=False))
    print("\n=== RESUMEN WARM-UP ===")
    for k, v in perf["warmup_summary_by_impl"].items():
        print(k, v)
    print("\n=== OMITIDOS Y LIMITACIONES ===")
    print("Total entradas:", len(perf["omitted_and_limitations"]))
