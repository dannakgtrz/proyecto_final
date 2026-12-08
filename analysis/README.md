# Módulo de Análisis Estadístico Integral (Etapa 8)

Esta carpeta contiene el pipeline reproducible en Python para auditar, normalizar y analizar estadísticamente los resultados experimentales reales de las **Etapas 5, 6 y 7** sin modificar los CSV originales ni re-ejecutar las 346 corridas de entrenamiento.

## Estructura de directorios

```text
analysis/
├── config/
│   └── analysis_config.json          # Versiones de bibliotecas, parámetros estadísticos y SHA-256 de fuentes
├── scripts/
│   ├── load_results.py               # Auditoría en solo lectura de los CSV originales y huellas SHA-256
│   ├── normalize_results.py          # Esquema común (346 corridas totales; 276 de comparación controlada)
│   ├── descriptive_analysis.py       # Estadística descriptiva, atípicos Tukey IQR (conservados) y calidad matemática
│   ├── performance_analysis.py       # Entrenamiento, tiempo total por fases, warm-up, CPU vs GPU y limitaciones
│   ├── speedup_analysis.py           # Speedup = T_comparada / T_WebGPU y resumen por mediana/media geométrica
│   ├── scalability_analysis.py       # Escalabilidad por N y por D (ms/época, ns/muestra·época, Ops_est, GFLOP/s)
│   ├── breakeven_analysis.py         # Break-even en los 5 pares obligatorios (interpolación log-lineal interna)
│   ├── statistical_tests.py          # IC 95% (t-Student y bootstrap n>=5), Mann-Whitney U y Wilcoxon + Holm-Bonferroni
│   ├── chart_generator.py            # 12 gráficas científicas PNG a 300 DPI
│   └── generate_final_report.py      # Orquestador reproducible integral
├── charts/                           # 12 gráficas científicas finales (PNG @ 300 DPI)
├── tables/                           # 12 tablas finales en formato CSV y Markdown
├── results/                          # Datasets normalizados y resúmenes JSON/CSV auxiliares
├── tests/
│   └── test_analysis_pipeline.py     # Suite de 10 pruebas automatizadas de integridad y fórmulas
└── README.md
```

## Requisitos y entorno verificado

Se reutiliza el entorno virtual aislado de la Etapa 7 (`C:\proyecto_final\python\.venv`):

- **Python:** `3.12.10`
- **Bibliotecas:** `numpy 2.5.5`, `pandas 3.1.2`, `scipy 1.18.1`, `matplotlib 3.11.2`, `scikit-learn 1.9.1`

## Comandos para reproducir íntegramente el análisis

Ejecutar desde la raíz del proyecto (`C:\proyecto_final`) en PowerShell:

### 1. Regenerar todas las tablas, estadísticas, configuraciones y las 12 gráficas (300 DPI)

```powershell
& "C:\proyecto_final\python\.venv\Scripts\python.exe" -m analysis.scripts.generate_final_report
```

### 2. Ejecutar la suite de pruebas automatizadas de validación (10 pruebas)

```powershell
& "C:\proyecto_final\python\.venv\Scripts\python.exe" -m unittest discover -s analysis/tests -v
```

### 3. Ejecutar módulos individuales (opcional)

```powershell
& "C:\proyecto_final\python\.venv\Scripts\python.exe" -m analysis.scripts.load_results
& "C:\proyecto_final\python\.venv\Scripts\python.exe" -m analysis.scripts.normalize_results
& "C:\proyecto_final\python\.venv\Scripts\python.exe" -m analysis.scripts.descriptive_analysis
& "C:\proyecto_final\python\.venv\Scripts\python.exe" -m analysis.scripts.performance_analysis
& "C:\proyecto_final\python\.venv\Scripts\python.exe" -m analysis.scripts.speedup_analysis
& "C:\proyecto_final\python\.venv\Scripts\python.exe" -m analysis.scripts.scalability_analysis
& "C:\proyecto_final\python\.venv\Scripts\python.exe" -m analysis.scripts.breakeven_analysis
& "C:\proyecto_final\python\.venv\Scripts\python.exe" -m analysis.scripts.statistical_tests
```

## Índice de entregables generados

### Tablas (`analysis/tables/`, cada una disponible en `.csv` y `.md`)

1. `01_descriptive_stats` — Estadísticas descriptivas completas (media, mediana, DE, varianza, mín, máx, rango, Q1, Q3, IQR, CV%, atípicos) + resumen global por implementación.
2. `02_mathematical_quality` — MSE, $R^2$, $\Delta\text{MSE}$, $\Delta R^2$, $\max|\hat{\beta} - \beta_{\text{real}}|$, intercepto $\hat{\beta}_0$, $\Delta\hat{\beta}$ vs. WebGPU y NumPy `float64`.
3. `03_training_time_comparison` — Tiempo de entrenamiento (mediana e IQR en ms) y ganador por configuración.
4. `04_total_time_comparison` — Tiempo total comparable (parcial) + desglose detallado de fases (Init, Prep, Transfer explícita, Train, GPUQuerySet, Readback).
5. `05_speedup_by_config` — Speedup ($T_{\text{comp}} / T_{\text{WebGPU}}$) por configuración + resumen (mín, máx, mediana, media geométrica, % configuraciones ganadas).
6. `06_scalability_by_n` — Escalabilidad según $N$ (`ms/época`, `ns/(muestra·época)`, `ns/Op_est`, GFLOP/s, `% incremento`, exponente $\alpha$).
7. `07_scalability_by_d` — Escalabilidad según $D$ en $N=10\text{k}$ ($E=100$ estrictas) y en $N=100\text{k}, 1\text{M}$ (normalizado).
8. `08_breakeven_analysis` — Break-even point en los 5 pares obligatorios (intervalos medidos, interpolación log-lineal interna o «No observado»).
9. `09_warmup_analysis` — Impacto de la primera ejecución (warm-up vs. medianas medidas, incluyendo anomalía C09 de TF.js WebGL).
10. `10_outliers_tukey_iqr` — Registro íntegro de los 31 valores atípicos Tukey IQR (conservados sin eliminar).
11. `11_omitted_and_limitations` — Configuraciones omitidas y limitaciones clasificadas por categoría.
12. `12_inferential_tests` — Wilcoxon signed-rank pareado entre configuraciones (log-razón + Holm-Bonferroni) y Mann-Whitney U exacto por configuración ($n=5$; omitido justificadamente en $n=3$).

### Gráficas científicas (`analysis/charts/`, PNG a 300 DPI)

1. `01_training_time_comparison.png`
2. `02_total_time_comparison.png`
3. `03_scalability_by_n.png`
4. `04_scalability_by_d.png`
5. `05_mse_comparison.png`
6. `06_r2_comparison.png`
7. `07_speedup_vs_webgpu.png`
8. `08_breakeven_analysis.png`
9. `09_warmup_vs_measured.png`
10. `10_dispersion_variability.png`
11. `11_cpu_vs_gpu_comparison.png`
12. `12_confidence_intervals_95.png`

### Documentación analítica relacionada

- [`docs/FINAL_EXPERIMENTAL_ANALYSIS.md`](../docs/FINAL_EXPERIMENTAL_ANALYSIS.md) — Análisis técnico integral y respuesta fundamentada a las 12 preguntas de investigación.
- [`docs/EXPERIMENTAL_LIMITATIONS.md`](../docs/EXPERIMENTAL_LIMITATIONS.md) — Catálogo detallado de limitaciones técnicas, metodológicas y amenazas a la validez.
- [`analysis/results/master_analysis_summary.json`](results/master_analysis_summary.json) — Resumen estructurado en JSON para consulta programática.

## Garantía de solo lectura

El orquestador calcula las huellas SHA-256 de todos los archivos fuente de las Etapas 5, 6 y 7 antes y después de cada ejecución, abortando con error si cualquier archivo original hubiese cambiado.
