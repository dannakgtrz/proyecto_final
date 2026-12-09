"""Sección 3 — Inspección y auditoría en modo solo lectura de los CSV originales (Etapas 5, 6 y 7).

Verifica encabezados, conteo de registros, warm-ups vs repeticiones, duplicados,
valores vacíos, integridad de identificadores, equivalencia de configuraciones (N, D,
épocas, tasa, ruido, semilla) y huellas SHA-256 de los archivos fuente.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]

SOURCE_FILES = {
    "stage5_csv": ROOT_DIR / "results" / "webgpu_linear_regression_results_2026-12-07T22-18-56.csv",
    "stage6_csv": ROOT_DIR / "results" / "comparison_webgpu_vs_tfjs_2026-12-08T01-32-18.csv",
    "stage7_csv": ROOT_DIR / "python" / "results" / "tf_python_experiments.csv",
    "stage7_consolidated_all": ROOT_DIR / "python" / "results" / "consolidated_all_runs_stages5_6_7.csv",
    "stage7_consolidated_summary": ROOT_DIR / "python" / "results" / "consolidated_summary_comparison.csv",
    "stage7_config_json": ROOT_DIR / "python" / "results" / "experiment_config.json",
    "stage7_report_md": ROOT_DIR / "python" / "results" / "stage7_results_report.md",
}


@dataclass
class CsvAuditEntry:
    """Resumen de auditoría de un archivo CSV fuente."""

    key: str
    path: str
    exists: bool
    size_bytes: int
    sha256: str
    row_count: int
    column_count: int
    columns: list[str]
    exact_duplicates: int
    run_type_counts: dict[str, int]
    implementation_counts: dict[str, int]
    null_counts_by_column: dict[str, int]
    unique_experiment_ids: int
    unique_configs_count: int
    time_units_confirmed: str
    notes: list[str]


def compute_sha256(path: Path) -> str:
    """Calcula la huella SHA-256 de un archivo en modo solo lectura.

    Los finales de línea se canonicalizan a CRLF antes de calcular el hash: las huellas
    de analysis_config.json se registraron en Windows (checkout CRLF), mientras que Git
    (``.gitattributes: * text=auto``) entrega LF en Linux/macOS. Sin esta normalización
    la verificación de integridad fallaba en cualquier sistema que no fuera Windows aunque
    el contenido de los CSV fuera idéntico.
    """
    raw = path.read_bytes()
    canonical = raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    return hashlib.sha256(canonical).hexdigest()


def audit_csv_file(key: str, path: Path) -> tuple[pd.DataFrame, CsvAuditEntry]:
    """Lee un CSV en modo solo lectura y verifica su integridad estructural."""
    if not path.exists():
        raise FileNotFoundError(f"No se encontró el archivo fuente obligatorio: {path}")

    raw_bytes = path.read_bytes()
    sha = hashlib.sha256(raw_bytes).hexdigest()
    df = pd.read_csv(path, encoding="utf-8-sig")

    run_types = (
        {str(k): int(v) for k, v in df["run_type"].value_counts(dropna=False).items()}
        if "run_type" in df.columns
        else {}
    )
    impl_counts = (
        {str(k): int(v) for k, v in df["implementation_id"].value_counts(dropna=False).items()}
        if "implementation_id" in df.columns
        else {}
    )
    null_counts = {
        str(col): int(df[col].isna().sum())
        for col in df.columns
        if int(df[col].isna().sum()) > 0
    }
    unique_exp_ids = int(df["experiment_id"].nunique()) if "experiment_id" in df.columns else 0

    cfg_cols = [c for c in ["samples_n", "features_d", "epochs", "learning_rate", "noise_std", "seed"] if c in df.columns]
    unique_cfgs = int(len(df[cfg_cols].drop_duplicates())) if len(cfg_cols) == 6 else 0

    time_cols = [c for c in df.columns if c.endswith("_ms")]
    notes: list[str] = []
    if key == "stage5_csv":
        singles = run_types.get("single", 0)
        if singles > 0:
            notes.append(
                f"Contiene {singles} corridas de tipo 'single' (3 pruebas de validación matemática + 1 prueba de divergencia controlada η=1.5), aparte de las 12 series de calentamiento + repeticiones."
            )
    if key == "stage6_csv":
        notes.append(
            "Contiene las 12 configuraciones de comparación controlada entre WebGPU nativo y TensorFlow.js (CPU, WebGL y WebGPU) con seed=42, σ=0.1, η=0.1."
        )
    if key == "stage7_csv":
        notes.append(
            "Contiene las 12 configuraciones equivalentes ejecutadas en TensorFlow Python 2.21.0 (CPU:0 oneDNN): 12 warm-ups + 48 repeticiones medidas = 60 registros."
        )

    entry = CsvAuditEntry(
        key=key,
        path=str(path),
        exists=True,
        size_bytes=len(raw_bytes),
        sha256=sha,
        row_count=int(len(df)),
        column_count=int(len(df.columns)),
        columns=[str(c) for c in df.columns],
        exact_duplicates=int(df.duplicated().sum()),
        run_type_counts=run_types,
        implementation_counts=impl_counts,
        null_counts_by_column=null_counts,
        unique_experiment_ids=unique_exp_ids,
        unique_configs_count=unique_cfgs,
        time_units_confirmed=f"Milisegundos (ms) en {len(time_cols)} columnas (*_ms)",
        notes=notes,
    )
    return df, entry


def load_and_audit_sources() -> dict[str, Any]:
    """Carga y audita todos los archivos fuente de las Etapas 5, 6 y 7 en modo solo lectura."""
    df_s5, audit_s5 = audit_csv_file("stage5_csv", SOURCE_FILES["stage5_csv"])
    df_s6, audit_s6 = audit_csv_file("stage6_csv", SOURCE_FILES["stage6_csv"])
    df_s7, audit_s7 = audit_csv_file("stage7_csv", SOURCE_FILES["stage7_csv"])
    df_all7, audit_all7 = audit_csv_file(
        "stage7_consolidated_all", SOURCE_FILES["stage7_consolidated_all"]
    )
    df_sum7, audit_sum7 = audit_csv_file(
        "stage7_consolidated_summary", SOURCE_FILES["stage7_consolidated_summary"]
    )

    cfg_json = json.loads(SOURCE_FILES["stage7_config_json"].read_text(encoding="utf-8"))
    cfg_sha = compute_sha256(SOURCE_FILES["stage7_config_json"])
    md_sha = compute_sha256(SOURCE_FILES["stage7_report_md"])

    # Verificar coherencia de conteos 70 + 216 + 60 == 346
    sum_sources = audit_s5.row_count + audit_s6.row_count + audit_s7.row_count
    consolidated_matches = sum_sources == audit_all7.row_count

    # Verificar equivalencia exacta de las 12 configuraciones entre Etapa 6 y Etapa 7
    cfg_cols = ["samples_n", "features_d", "epochs", "learning_rate", "noise_std", "seed"]
    s6_cfgs = (
        df_s6[cfg_cols]
        .drop_duplicates()
        .sort_values(cfg_cols)
        .reset_index(drop=True)
    )
    s7_cfgs = (
        df_s7[cfg_cols]
        .drop_duplicates()
        .sort_values(cfg_cols)
        .reset_index(drop=True)
    )
    stage6_stage7_configs_identical = bool(s6_cfgs.equals(s7_cfgs))

    # Verificar qué configuraciones de la Etapa 5 coinciden exactamente con Etapa 6/7
    # (Nota: en Etapa 5 las 4 series D=2 usaron σ=0 y algunas de 1M usaron otras épocas)
    s5_non_single = df_s5[df_s5["run_type"] != "single"]
    s5_cfgs = s5_non_single[cfg_cols].drop_duplicates().reset_index(drop=True)
    s5_overlap = pd.merge(s5_cfgs, s6_cfgs, on=cfg_cols, how="inner")

    # Comprobar si hubo ejecuciones divergentes (converged == False)
    s5_non_converged = int((df_s5["converged"].astype(str).str.lower() != "true").sum())
    s6_non_converged = int((df_s6["converged"].astype(str).str.lower() != "true").sum())
    s7_non_converged = int((df_s7["converged"].astype(str).str.lower() != "true").sum())

    audit_summary = {
        "counts": {
            "stage5_rows": audit_s5.row_count,
            "stage6_rows": audit_s6.row_count,
            "stage7_rows": audit_s7.row_count,
            "sum_s5_s6_s7": sum_sources,
            "stage7_consolidated_all_rows": audit_all7.row_count,
            "stage7_consolidated_summary_rows": audit_sum7.row_count,
            "consolidated_count_matches_sources": consolidated_matches,
        },
        "integrity_checks": {
            "zero_exact_duplicates_all_sources": (
                audit_s5.exact_duplicates == 0
                and audit_s6.exact_duplicates == 0
                and audit_s7.exact_duplicates == 0
            ),
            "stage6_and_stage7_12_configs_identical": stage6_stage7_configs_identical,
            "stage5_exact_config_overlap_with_stage6": int(len(s5_overlap)),
            "stage5_non_converged_rows": s5_non_converged,
            "stage6_non_converged_rows": s6_non_converged,
            "stage7_non_converged_rows": s7_non_converged,
            "stage5_divergence_explanation": (
                "La única fila no convergente en Etapa 5 corresponde a la prueba deliberada de "
                "inestabilidad numérica (N=1,000, D=2, 40 épocas, η=1.5, run_type='single')."
                if s5_non_converged == 1
                else f"Filas no convergentes en Etapa 5: {s5_non_converged}"
            ),
            "stage5_vs_stage6_role_note": (
                "La Etapa 5 evaluó WebGPU nativo de forma exploratoria (incluyendo σ=0 en D=2 y "
                "100 épocas en 100k×50/100 y 1M×10). La comparación controlada 1:1 entre las 5 "
                "implementaciones se realiza sobre las 12 configuraciones idénticas de Etapa 6 + Etapa 7 "
                "(seed=42, σ=0.1, η=0.1), conservando Etapa 5 en el consolidado para trazabilidad histórica."
            ),
        },
        "source_checksums": {
            "stage5_csv": audit_s5.sha256,
            "stage6_csv": audit_s6.sha256,
            "stage7_csv": audit_s7.sha256,
            "stage7_consolidated_all": audit_all7.sha256,
            "stage7_consolidated_summary": audit_sum7.sha256,
            "stage7_config_json": cfg_sha,
            "stage7_report_md": md_sha,
        },
        "csv_audits": {
            "stage5_csv": asdict(audit_s5),
            "stage6_csv": asdict(audit_s6),
            "stage7_csv": asdict(audit_s7),
            "stage7_consolidated_all": asdict(audit_all7),
            "stage7_consolidated_summary": asdict(audit_sum7),
        },
        "stage7_environment_snapshot": cfg_json.get("environment", {}),
    }

    return {
        "df_stage5": df_s5,
        "df_stage6": df_s6,
        "df_stage7": df_s7,
        "df_stage7_consolidated_all": df_all7,
        "df_stage7_consolidated_summary": df_sum7,
        "stage7_config_json": cfg_json,
        "audit": audit_summary,
    }


if __name__ == "__main__":
    bundle = load_and_audit_sources()
    print(json.dumps(bundle["audit"]["counts"], indent=2, ensure_ascii=False))
    print(json.dumps(bundle["audit"]["integrity_checks"], indent=2, ensure_ascii=False))
    for k, v in bundle["audit"]["csv_audits"].items():
        print(
            f"[{k}] rows={v['row_count']} cols={v['column_count']} dups={v['exact_duplicates']} "
            f"run_types={v['run_type_counts']} cfgs={v['unique_configs_count']} nulls={v['null_counts_by_column']}"
        )

