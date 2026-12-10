# -*- coding: utf-8 -*-
"""Resumen técnico (entregable D). Se genera con: python3 build_documento.py contenido_tecnico"""
I = 'img/'
FECHA = '10 de diciembre de 2026'
TITLE = 'Resumen técnico del proyecto'
SUB = 'Plan A — Renovación integral · Implementación, tecnologías, IA, seguridad, servicios externos y costos de operación'
OUT = 'Resumen_Tecnico_Beristain_Asociados'
FOOT = 'Beristain + Asociados · Resumen técnico · Confidencial'
EYEBROW = 'Anexo técnico de la propuesta · Confidencial'

B = []
a = B.append

a(('h1', '1. Qué se implementa'))
a(('p', 'Renovación integral del sitio institucional de Beristain + Asociados, incluida en el Plan A por **$60,500 MXN + IVA**. El sitio conserva WordPress y el tema Blocksy actuales; se rediseña completo, se migra a un hosting aislado y se agregan el asistente con IA Atrio y los controles de seguridad.'))
a(('table', ['Bloque', 'Alcance técnico'], [
    ['Vistas', '15 vistas: inicio, despacho, socio director, directorio, perfil individual, organigrama, áreas, experiencia, publicaciones y detalle de artículo, reconocimientos, contacto, aviso de privacidad, tarjeta QR, versión móvil y asistente.'],
    ['Contenidos administrables', 'Tipos de contenido para abogados, áreas, fichas de experiencia, publicaciones y reconocimientos, con campos estructurados y relaciones (área ↔ abogados ↔ experiencia ↔ publicaciones).'],
    ['Bilingüe', 'Versión ES/EN con hreflang y equivalencia de URLs.'],
    ['Buscador institucional', 'Búsqueda en abogados, áreas, publicaciones y páginas, con atajo de teclado y opción de preguntar a Atrio.'],
    ['Perfiles', 'Plantilla única, CV en PDF, vCard, QR por integrante y tarjeta digital.'],
    ['Formularios', 'Contacto por ruta, solicitud de cita, boletín y formulario dentro del asistente; registro de solicitudes en el administrador.'],
    ['Asistente Atrio', 'Widget en todas las vistas, servicio intermedio en el servidor, base de conocimiento autorizada, recuperación de fragmentos y canalización.'],
    ['Seguridad', '12 controles del sitio y 8 del asistente, con evidencia.'],
    ['SEO', 'Datos estructurados (LegalService, Person, Article, Organization, BreadcrumbList), sitemap por idioma, Search Console y SEO local.'],
    ['Responsive', 'Todas las vistas en móvil y tableta; barra fija Llamar / Atrio / Buscar / Escribir.'],
    ['Pruebas, capacitación y publicación', 'Pruebas funcionales, móviles, de seguridad y del asistente; sesión de capacitación; puesta en línea y entrega de evidencias.'],
], [24, 76]))
a(('note', 'No se desarrolla un portal administrativo para clientes ni un sistema de expedientes.'))

a(('h1', '2. Tecnologías'))
a(('table', ['Capa', 'Tecnología', 'Observación'], [
    ['Administrador de contenidos', 'WordPress + tema Blocksy (se conservan)', 'Menor curva de aprendizaje y riesgo de migración.'],
    ['Plantillas y estilos', 'Plantillas del tema hijo, CSS propio del sistema visual, JavaScript ligero sin frameworks pesados', 'El prototipo v2 sirve como referencia de maquetación.'],
    ['Tipografías', 'Cormorant Garamond e Inter, servidas localmente', 'Licencia SIL Open Font License.'],
    ['Imágenes', 'WebP con tamaños adaptables y carga diferida', 'Fotografías propias del despacho.'],
    ['Formularios', 'Plugin de formularios (el sitio actual usa Fluent Forms) con anti-bot y validación en servidor', 'Se confirma al iniciar.'],
    ['Asistente', 'Servicio intermedio en el servidor del sitio + API de un proveedor de modelos de IA', 'Proveedor por seleccionar con el despacho.'],
    ['Hosting', 'Entorno administrado y aislado con HTTPS, WAF y respaldos', 'Proveedor por seleccionar.'],
], [22, 46, 32]))

a(('h1', '3. Asistente con IA: arquitectura'))
a(('img', I + 'diagrama_atrio.jpg', 'Flujo de respuesta de Atrio.', 16.5))
a(('table', ['Paso', 'Detalle técnico'], [
    ['1. Pregunta', 'El widget envía la pregunta y la sección de origen al servidor del sitio (nunca directamente al proveedor).'],
    ['2. Filtro de entrada', 'Límite de longitud, detección de datos sensibles y de intentos de alterar instrucciones; límites por sesión e IP.'],
    ['3. Recuperación', 'Búsqueda en un índice de la base de conocimiento autorizada (páginas públicas, preguntas frecuentes aprobadas, contacto, aviso de privacidad). El índice se actualiza al publicar contenido.'],
    ['4. Modelo vía API', 'Se envían al modelo instrucciones fijas y solo los fragmentos recuperados. La llave de API vive en el servidor.'],
    ['5. Verificación', 'Si no hay fragmento de soporte, la respuesta es fija: no hay información publicada y se ofrece contacto.'],
    ['6. Respuesta o canalización', 'Respuesta con la fuente citada, o formulario en el chat con el área sugerida.'],
], [22, 78]))
a(('bul', ['Instrucciones fijas: responder solo con lo recuperado; no dar opiniones jurídicas; no garantizar resultados; no inventar experiencia, clientes ni casos; no pedir documentos; no revelar información interna.',
           'Aviso visible en el panel: respuestas informativas; no constituyen asesoría jurídica; no compartir información confidencial.',
           'Conversaciones: conservación limitada, acceso solo para personal autorizado, tratamiento conforme al aviso de privacidad.']))

a(('h1', '4. Seguridad'))
a(('img', I + 'diagrama_arquitectura.jpg', 'Flujo protegido y Atrio como servicio externo.', 16.5))
a(('table', ['#', 'Control del sitio', 'Implementación', 'Evidencia'], [
    ['1', 'Hosting aislado', 'Migración del hosting compartido a un entorno administrado y aislado.', 'Ficha del entorno y acta de migración.'],
    ['2', 'HTTPS / TLS', 'Certificado con renovación automática, TLS 1.2/1.3, redirección forzada.', 'Reporte de configuración TLS.'],
    ['3', 'HSTS', 'Strict-Transport-Security con vigencia prolongada.', 'Captura de encabezados.'],
    ['4', '2FA', 'Obligatorio para cuentas con acceso al panel.', 'Listado de cuentas con 2FA.'],
    ['5', 'Actualizaciones', 'Calendario con respaldo previo y prueba.', 'Bitácora de versiones.'],
    ['6', 'WAF', 'Reglas administradas y limitación de solicitudes.', 'Configuración y eventos bloqueados.'],
    ['7', 'Escaneo', 'Escaneo programado de núcleo, tema, plugins y archivos.', 'Reportes periódicos.'],
    ['8', 'Respaldos cifrados', 'Automáticos, cifrados, fuera del servidor.', 'Calendario y prueba de restauración.'],
    ['9', 'Logs y monitoreo', 'Registro de accesos y cambios; alertas de disponibilidad.', 'Muestra de registros y alertas.'],
    ['10', 'Formularios', 'Anti-bot, validación en servidor, límites, consentimiento.', 'Prueba de envío.'],
    ['11', 'Endurecimiento WP', 'Versión oculta, API de usuarios restringida, XML-RPC cerrado, editor desactivado.', 'Lista de verificación firmada.'],
    ['12', 'Encabezados', 'CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy.', 'Reporte antes y después.'],
], [5, 19, 48, 28]))
a(('table', ['#', 'Control del asistente', 'Implementación'], [
    ['IA 1', 'Protección de API', 'Llave solo en servidor, permisos mínimos, rotación.'],
    ['IA 2', 'Control de solicitudes', 'Límites por sesión, IP y minuto; bloqueo temporal.'],
    ['IA 3', 'Validación de entradas', 'Longitud, formato, detección de instrucciones maliciosas.'],
    ['IA 4', 'Protección de información', 'Solo el fragmento necesario al modelo; no retención si el proveedor la ofrece.'],
    ['IA 5', 'Datos confidenciales', 'Aviso, detección de patrones sensibles y respuesta que pide no compartirlos.'],
    ['IA 6', 'Gestión de accesos', 'Conversaciones y configuración solo para personal autorizado, con 2FA y roles.'],
    ['IA 7', 'Protección de conversaciones', 'Cifrado en tránsito y en reposo; conservación limitada.'],
    ['IA 8', 'Límites de consumo', 'Tope de gasto mensual, alertas y respuestas acotadas.'],
], [8, 28, 64]))
a(('note', 'Ningún control constituye una certificación ni una garantía absoluta de seguridad. No se incluyen auditorías externas ni certificaciones.'))

a(('h1', '5. Servicios externos y costos de operación'))
a(('p', 'La implementación de todo lo anterior está incluida en el Plan A. La operación requiere servicios de terceros con costo recurrente, que el despacho contrata y paga directamente. Los montos se cotizan al seleccionar a cada proveedor; no se ofrece uso ilimitado del asistente.'))
a(('table', ['Servicio', 'Para qué se usa', 'Modalidad de cobro'], [
    ['Hosting administrado y aislado', 'Alojamiento del sitio, certificados y, según el plan, WAF y respaldos.', 'Mensual o anual.'],
    ['Dominio', 'beristain-abogados.com y su DNS.', 'Anual.'],
    ['API del modelo de IA', 'Redacción de respuestas de Atrio.', 'Por consumo, con tope mensual acordado.'],
    ['Correo transaccional o boletín', 'Confirmaciones de formularios, citas y envío del boletín.', 'Plan según volumen.'],
    ['WAF y respaldos externos', 'Si el hosting elegido no los incluye.', 'Suscripción.'],
    ['Licencias premium', 'Plugins o extensiones de pago, si se eligen.', 'Anual.'],
], [26, 46, 28]))
a(('h1', '6. Entregables técnicos'))
a(('bul', ['Sitio publicado con las quince vistas y el asistente operando.',
           'Evidencias de los 20 controles de seguridad.',
           'Documento de configuración del asistente: fuentes autorizadas, instrucciones, límites y procedimiento de actualización.',
           'Manual breve de uso del administrador y sesión de capacitación.',
           'Prototipo navegable v2 (carpeta “prototipo”) como referencia de diseño; sus funciones de demostración están rotuladas como tales.']))
