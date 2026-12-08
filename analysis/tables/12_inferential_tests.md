# Tabla 12. Pruebas Inferenciales No Paramétricas (Wilcoxon Pareado entre Configuraciones + Holm-Bonferroni)

> Unidades: adimensional (log-razón T_B/T_A y correlación rango-biserial r_rb). Número de configuraciones emparejadas en n_paired_configs (m ∈ {7, 11, 12}). Incluye ajuste Holm-Bonferroni por familia de 5 pares.

| pair | metric_label | n_paired_configs | a_faster_configs | b_faster_configs | observed_median_ratio_b_over_a | practical_difference | p_value_raw | p_value_holm | effect_size_rank_biserial | statistical_evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WebGPU Nativo vs. TF.js WebGPU | Tiempo de entrenamiento | 12 | 10 | 2 | 3.46× | Muy grande (factor 3.46×) | 0.0024 | 0.0073 | 0.923 | Evidencia estadística consistente tras Holm-Bonferroni (p_Holm=0.0073 < 0.05) a favor de WebGPU Nativo entre las 12 configuraciones emparejadas. |
| WebGPU Nativo vs. TF.js WebGL | Tiempo de entrenamiento | 11 | 11 | 0 | 5.02× | Muy grande (factor 5.02×) | 0.0010 | 0.0039 | 1.000 | Evidencia estadística consistente tras Holm-Bonferroni (p_Holm=0.0039 < 0.05) a favor de WebGPU Nativo entre las 11 configuraciones emparejadas. |
| WebGPU Nativo vs. TF.js CPU | Tiempo de entrenamiento | 7 | 7 | 0 | 23.46× | Muy grande (factor 23.46×) | 0.0156 | 0.0312 | 1.000 | Evidencia estadística consistente tras Holm-Bonferroni (p_Holm=0.0312 < 0.05) a favor de WebGPU Nativo entre las 7 configuraciones emparejadas. |
| WebGPU Nativo vs. TF Python CPU | Tiempo de entrenamiento | 12 | 6 | 6 | 0.97× | Pequeña (factor 1.03×) | 0.3804 | 0.3804 | -0.308 | Sin evidencia estadística de dominancia global consistente (p_raw=0.3804, p_Holm=0.3804 ≥ 0.05); el desempeño depende del tamaño/régimen del dataset. |
| TF.js WebGPU vs. TF Python CPU | Tiempo de entrenamiento | 12 | 0 | 12 | 0.32× | Muy grande (factor 3.16×) | 0.0005 | 0.0024 | -1.000 | Evidencia estadística consistente tras Holm-Bonferroni (p_Holm=0.0024 < 0.05) a favor de TF Python CPU entre las 12 configuraciones emparejadas. |
| WebGPU Nativo vs. TF.js WebGPU | Tiempo total comparable (parcial) | 12 | 10 | 2 | 2.21× | Grande (factor 2.21×) | 0.0068 | 0.0205 | 0.846 | Evidencia estadística consistente tras Holm-Bonferroni (p_Holm=0.0205 < 0.05) a favor de WebGPU Nativo entre las 12 configuraciones emparejadas. |
| WebGPU Nativo vs. TF.js WebGL | Tiempo total comparable (parcial) | 11 | 11 | 0 | 3.22× | Muy grande (factor 3.22×) | 0.0010 | 0.0039 | 1.000 | Evidencia estadística consistente tras Holm-Bonferroni (p_Holm=0.0039 < 0.05) a favor de WebGPU Nativo entre las 11 configuraciones emparejadas. |
| WebGPU Nativo vs. TF.js CPU | Tiempo total comparable (parcial) | 7 | 7 | 0 | 11.46× | Muy grande (factor 11.46×) | 0.0156 | 0.0205 | 1.000 | Evidencia estadística consistente tras Holm-Bonferroni (p_Holm=0.0205 < 0.05) a favor de WebGPU Nativo entre las 7 configuraciones emparejadas. |
| WebGPU Nativo vs. TF Python CPU | Tiempo total comparable (parcial) | 12 | 2 | 10 | 0.65× | Grande (factor 1.54×) | 0.0068 | 0.0205 | -0.846 | Evidencia estadística consistente tras Holm-Bonferroni (p_Holm=0.0205 < 0.05) a favor de TF Python CPU entre las 12 configuraciones emparejadas. |
| TF.js WebGPU vs. TF Python CPU | Tiempo total comparable (parcial) | 12 | 0 | 12 | 0.35× | Grande (factor 2.86×) | 0.0005 | 0.0024 | -1.000 | Evidencia estadística consistente tras Holm-Bonferroni (p_Holm=0.0024 < 0.05) a favor de TF Python CPU entre las 12 configuraciones emparejadas. |

# Nivel A: Pruebas Mann-Whitney U Exactas por Configuración (Solo n = 5; Omitidas Justificadamente en n = 3)

> Para n1=n2=3 el valor p mínimo bilateral exacto es 0.10 (> α=0.05), por lo que las 48 comparaciones con n=3 se omiten justificadamente y se reportan de forma descriptiva.

| config_code | pair | metric_key | n_a | n_b | observed_ratio_b_over_a | cliffs_delta_b_vs_a | p_value_raw | p_value_holm_family | statistical_evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C01 | WebGPU Nativo vs. TF.js WebGPU | training_time_ms | 5 | 5 | 16.13× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C02 | WebGPU Nativo vs. TF.js WebGPU | training_time_ms | 5 | 5 | 7.83× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C03 | WebGPU Nativo vs. TF.js WebGPU | training_time_ms | 5 | 5 | 7.99× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C05 | WebGPU Nativo vs. TF.js WebGPU | training_time_ms | 5 | 5 | 4.59× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C06 | WebGPU Nativo vs. TF.js WebGPU | training_time_ms | 5 | 5 | 2.29× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C07 | WebGPU Nativo vs. TF.js WebGPU | training_time_ms | 5 | 5 | 0.94× | -0.280 | 0.5476 | 0.5476 | Sin evidencia estadística (p_raw=0.5476, p_Holm=0.5476 ≥ 0.05). |
| C01 | WebGPU Nativo vs. TF.js WebGL | training_time_ms | 5 | 5 | 8.95× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C02 | WebGPU Nativo vs. TF.js WebGL | training_time_ms | 5 | 5 | 5.02× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C03 | WebGPU Nativo vs. TF.js WebGL | training_time_ms | 5 | 5 | 3.59× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C05 | WebGPU Nativo vs. TF.js WebGL | training_time_ms | 5 | 5 | 5.31× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C06 | WebGPU Nativo vs. TF.js WebGL | training_time_ms | 5 | 5 | 4.76× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C07 | WebGPU Nativo vs. TF.js WebGL | training_time_ms | 5 | 5 | 1.25× | 0.760 | 0.0556 | 0.0556 | Sin evidencia estadística (p_raw=0.0556, p_Holm=0.0556 ≥ 0.05). |
| C01 | WebGPU Nativo vs. TF.js CPU | training_time_ms | 5 | 5 | 4.42× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C02 | WebGPU Nativo vs. TF.js CPU | training_time_ms | 5 | 5 | 7.85× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C03 | WebGPU Nativo vs. TF.js CPU | training_time_ms | 5 | 5 | 63.87× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C05 | WebGPU Nativo vs. TF.js CPU | training_time_ms | 5 | 5 | 23.46× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C06 | WebGPU Nativo vs. TF.js CPU | training_time_ms | 5 | 5 | 28.88× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C07 | WebGPU Nativo vs. TF.js CPU | training_time_ms | 5 | 5 | 9.73× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C01 | WebGPU Nativo vs. TF Python CPU | training_time_ms | 5 | 5 | 0.84× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C02 | WebGPU Nativo vs. TF Python CPU | training_time_ms | 5 | 5 | 0.54× | -0.600 | 0.1508 | 0.3016 | Sin evidencia estadística (p_raw=0.1508, p_Holm=0.3016 ≥ 0.05). |
| C03 | WebGPU Nativo vs. TF Python CPU | training_time_ms | 5 | 5 | 1.21× | 0.840 | 0.0317 | 0.0952 | p_raw=0.0317 < 0.05 pero p_Holm=0.0952 ≥ 0.05 tras ajuste por múltiples pruebas. |
| C05 | WebGPU Nativo vs. TF Python CPU | training_time_ms | 5 | 5 | 0.70× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C06 | WebGPU Nativo vs. TF Python CPU | training_time_ms | 5 | 5 | 1.26× | 0.600 | 0.1508 | 0.3016 | Sin evidencia estadística (p_raw=0.1508, p_Holm=0.3016 ≥ 0.05). |
| C07 | WebGPU Nativo vs. TF Python CPU | training_time_ms | 5 | 5 | 0.40× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C01 | TF.js WebGPU vs. TF Python CPU | training_time_ms | 5 | 5 | 0.05× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C02 | TF.js WebGPU vs. TF Python CPU | training_time_ms | 5 | 5 | 0.07× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C03 | TF.js WebGPU vs. TF Python CPU | training_time_ms | 5 | 5 | 0.15× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C05 | TF.js WebGPU vs. TF Python CPU | training_time_ms | 5 | 5 | 0.15× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C06 | TF.js WebGPU vs. TF Python CPU | training_time_ms | 5 | 5 | 0.55× | -0.680 | 0.0952 | 0.0952 | Sin evidencia estadística (p_raw=0.0952, p_Holm=0.0952 ≥ 0.05). |
| C07 | TF.js WebGPU vs. TF Python CPU | training_time_ms | 5 | 5 | 0.42× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C01 | WebGPU Nativo vs. TF.js WebGPU | total_time_ms | 5 | 5 | 6.21× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C02 | WebGPU Nativo vs. TF.js WebGPU | total_time_ms | 5 | 5 | 4.44× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C03 | WebGPU Nativo vs. TF.js WebGPU | total_time_ms | 5 | 5 | 5.49× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C05 | WebGPU Nativo vs. TF.js WebGPU | total_time_ms | 5 | 5 | 2.57× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C06 | WebGPU Nativo vs. TF.js WebGPU | total_time_ms | 5 | 5 | 1.86× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C07 | WebGPU Nativo vs. TF.js WebGPU | total_time_ms | 5 | 5 | 0.89× | -0.600 | 0.1508 | 0.1508 | Sin evidencia estadística (p_raw=0.1508, p_Holm=0.1508 ≥ 0.05). |
| C01 | WebGPU Nativo vs. TF.js WebGL | total_time_ms | 5 | 5 | 3.62× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C02 | WebGPU Nativo vs. TF.js WebGL | total_time_ms | 5 | 5 | 3.22× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C03 | WebGPU Nativo vs. TF.js WebGL | total_time_ms | 5 | 5 | 2.71× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C05 | WebGPU Nativo vs. TF.js WebGL | total_time_ms | 5 | 5 | 2.88× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C06 | WebGPU Nativo vs. TF.js WebGL | total_time_ms | 5 | 5 | 3.50× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C07 | WebGPU Nativo vs. TF.js WebGL | total_time_ms | 5 | 5 | 1.23× | 0.760 | 0.0556 | 0.0556 | Sin evidencia estadística (p_raw=0.0556, p_Holm=0.0556 ≥ 0.05). |
| C01 | WebGPU Nativo vs. TF.js CPU | total_time_ms | 5 | 5 | 1.58× | 0.880 | 0.0317 | 0.0476 | p_raw=0.0317, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=0.88). |
| C02 | WebGPU Nativo vs. TF.js CPU | total_time_ms | 5 | 5 | 4.14× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C03 | WebGPU Nativo vs. TF.js CPU | total_time_ms | 5 | 5 | 41.30× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C05 | WebGPU Nativo vs. TF.js CPU | total_time_ms | 5 | 5 | 11.46× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C06 | WebGPU Nativo vs. TF.js CPU | total_time_ms | 5 | 5 | 20.26× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C07 | WebGPU Nativo vs. TF.js CPU | total_time_ms | 5 | 5 | 8.58× | 1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C01 | WebGPU Nativo vs. TF Python CPU | total_time_ms | 5 | 5 | 0.31× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C02 | WebGPU Nativo vs. TF Python CPU | total_time_ms | 5 | 5 | 0.30× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C03 | WebGPU Nativo vs. TF Python CPU | total_time_ms | 5 | 5 | 0.81× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C05 | WebGPU Nativo vs. TF Python CPU | total_time_ms | 5 | 5 | 0.36× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C06 | WebGPU Nativo vs. TF Python CPU | total_time_ms | 5 | 5 | 0.92× | -0.360 | 0.4206 | 0.4206 | Sin evidencia estadística (p_raw=0.4206, p_Holm=0.4206 ≥ 0.05). |
| C07 | WebGPU Nativo vs. TF Python CPU | total_time_ms | 5 | 5 | 0.37× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C01 | TF.js WebGPU vs. TF Python CPU | total_time_ms | 5 | 5 | 0.05× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C02 | TF.js WebGPU vs. TF Python CPU | total_time_ms | 5 | 5 | 0.07× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C03 | TF.js WebGPU vs. TF Python CPU | total_time_ms | 5 | 5 | 0.15× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C05 | TF.js WebGPU vs. TF Python CPU | total_time_ms | 5 | 5 | 0.14× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
| C06 | TF.js WebGPU vs. TF Python CPU | total_time_ms | 5 | 5 | 0.50× | -0.760 | 0.0556 | 0.0556 | Sin evidencia estadística (p_raw=0.0556, p_Holm=0.0556 ≥ 0.05). |
| C07 | TF.js WebGPU vs. TF Python CPU | total_time_ms | 5 | 5 | 0.41× | -1.000 | 0.0079 | 0.0476 | p_raw=0.0079, p_Holm=0.0476 < 0.05 (distribuciones disjuntas, \|δ\|=1.00). |
