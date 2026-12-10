# Beristain + Asociados — Propuesta de nuevo sitio web (v2)

Concepto "Arquitectura del criterio", prototipo navegable, maquetas, asistente con IA (Atrio), seguridad y documento ejecutivo (revisión del 10 de diciembre de 2026).

**Plan A — Renovación integral: $60,500 MXN, precio fijo.** Único plan. Incluye UX/UI, rediseño de las 15 vistas, perfiles, organigrama, áreas, experiencia, publicaciones, contacto, tarjetas QR, asistente con IA, 12 controles de seguridad del sitio y 8 del asistente, SEO, responsive, pruebas, capacitación, implementación y publicación. Los costos recurrentes de terceros (hosting, dominio, consumo de API de IA, correo, licencias) se pagan aparte al proveedor.

| Entregable | Ruta |
|---|---|
| A · Prototipo navegable | `prototipo/index.html` (abrir en el navegador; índice en `#indice`) |
| B · Maquetas en imagen (escritorio, móvil, estados de Atrio, tarjeta, seguridad) | `maquetas/vista*.png` |
| B · Diagramas (concepto, sitemap, 12 controles, arquitectura, controles de IA, flujo de Atrio, SEO, cronograma, inversión) | `maquetas/diagrama_*.png` · fuente: `diagramas/index.html` |
| C · Documento ejecutivo (PDF y Word) | `documento/Propuesta_Beristain_Asociados.pdf` / `.docx` |
| D · Resumen técnico (PDF y Word) | `documento/Resumen_Tecnico_Beristain_Asociados.pdf` / `.docx` |
| Capturas del sitio actual | `capturas_actuales/` |

Parámetros del prototipo: `?chat=demo` (conversación de ejemplo), `?chat=open`, `?shot=1` (modo captura), `?embed=1` (sin franja de prototipo).

Regenerar documentos (requiere python-docx y Playwright):

- `python3 documento/build_documento.py` → documento ejecutivo (`documento/contenido.py`)
- `python3 documento/build_documento.py contenido_tecnico` → resumen técnico (`documento/contenido_tecnico.py`)

Notas: material de propuesta / prototipo conceptual. Las respuestas de Atrio, el envío de formularios, el mapa y la agenda son demostraciones rotuladas como tales. Fotografías de ambientes tomadas del sitio actual del despacho; retratos sustituidos por siluetas rotuladas como pendientes. Todo lo marcado "pendiente" requiere información o autorización del despacho.
