# -*- coding: utf-8 -*-
"""Contenido del documento ejecutivo. Se renderiza a PDF (HTML + Chromium) y a Word (python-docx)
con build_documento.py. Bloques: ('h1',t) ('h2',t) ('h3',t) ('p',t) ('bul',[..]) ('note',t)
('table',headers,rows,widths%) ('img',ruta,pie,ancho_cm) ('pb',) ('kpis',[(valor,etiqueta)])"""

I = 'img/'
FECHA = '10 de diciembre de 2026'

B = []
a = B.append

# ---------------------------------------------------------------- RESUMEN
a(('h1', 'Resumen ejecutivo'))
a(('p', 'Beristain + Asociados cuenta hoy con un sitio web reciente, bien orientado a la captación de asuntos (“Plantear mi caso”) y con una base técnica razonable: WordPress con el tema Blocksy, versión en inglés, sitemap y datos estructurados básicos. Sin embargo, el sitio todavía no presenta a las personas que integran el despacho, no muestra experiencia ni publicaciones y no expone controles de seguridad visibles como HSTS o encabezados de seguridad.'))
a(('p', 'Frente a las firmas de referencia del mercado mexicano, la mayor brecha no es estética sino de contenido institucional: directorio de abogados con filtros, perfiles individuales completos, experiencia por sector y una sección editorial activa. Estos elementos son los que un director jurídico, un inversionista extranjero o un consejo de administración revisan antes de contratar a un despacho.'))
a(('p', 'Esta propuesta conserva la identidad de la firma (logotipo, vino institucional y estructura serif + sans) y la eleva a un lenguaje editorial más sobrio, con un acento metálico discreto. Incluye once vistas de alta fidelidad y un prototipo navegable. La inversión es única e integra todo el alcance solicitado:'))
a(('kpis', [('$60,500', 'Inversión total · MXN + IVA'), ('24', 'Controles de seguridad con evidencia'), ('IA', 'Asistente virtual incluido'), ('11', 'Vistas diseñadas (escritorio y móvil)')]))
a(('bul', ['Sitio institucional rediseñado sobre WordPress y Blocksy actuales: despacho, socio director, directorio, perfiles con CV, áreas, experiencia, publicaciones, contacto, versión en inglés y tarjeta con QR.',
           'Funciones avanzadas: asistente virtual con inteligencia artificial (chatbot), base de datos de prospectos, inicio de sesión del equipo, roles y permisos, boletín informativo y agenda de citas.',
           'Seguridad integral: 12 controles base (hosting aislado, migración, HTTPS/TLS, HSTS, 2FA, parches, WAF, escaneo, respaldos cifrados, logs y monitoreo, formularios, endurecimiento y encabezados) más 12 controles para las funciones avanzadas, todos con evidencia.',
           'SEO técnico, local, bilingüe y GEO para buscadores y sistemas de respuesta con IA.']))
a(('note', 'Material de trabajo: las maquetas son una propuesta visual y un prototipo conceptual; el asistente, la agenda y el acceso del equipo se muestran como diseño, no como funciones operando. No son un sitio en producción. Los datos del despacho provienen exclusivamente de su sitio actual; todo lo marcado como “pendiente” requiere información o autorización de los socios.'))
a(('pb',))

# ---------------------------------------------------------------- 1 DIAGNÓSTICO
a(('h1', '1. Diagnóstico del sitio actual'))
a(('p', f'Revisión directa de https://www.beristain-abogados.com/ realizada el {FECHA}: páginas de inicio, La firma, Áreas de práctica (ocho páginas), Contacto, Aviso de privacidad y versión en inglés, además del código público, encabezados HTTP, robots.txt y sitemap. No se tuvo acceso al panel de administración.'))
a(('img', I + 'actual_inicio_escritorio_pliegue.jpg', 'Sitio actual · página de inicio en escritorio (primera pantalla, 1440 px).', 16))
a(('h2', '1.1 Hallazgos verificables'))
a(('table', ['Aspecto', 'Situación actual verificada', 'Valoración'], [
    ['Plataforma', 'WordPress (el código público declara la versión 7.0.9), tema Blocksy y formularios Fluent Forms. Un encabezado de respuesta indica hosting compartido (Bluehost).', 'Conservar plataforma; actualizar hosting'],
    ['Identidad visual', 'Paleta del tema: vino #891F03, naranja #F58226, negro #1A1A1A, gris #3D3D3D y marfil #F5F3F1. Tipografías Lora (titulares) e Inter (texto). Logotipo B+A con sello vino.', 'Conservar y evolucionar'],
    ['Menú de navegación', 'Inicio · La firma · Áreas de práctica (8 subpáginas) · English · botón “Plantear mi caso” · teléfonos en barra superior. “Contacto” solo aparece en el pie.', 'Actualizar'],
    ['Página principal', 'Hero con titular “Más de 48 años previniendo problemas…”, cuatro rutas de entrada (“¿Cómo llega usted?”), plazos, ocho áreas, metodología, compromiso, cita institucional y formulario de 6 campos.', 'Conservar mensajes; reorganizar'],
    ['Presentación del despacho', 'Página “La firma”: quiénes somos, siete valores (ética + experiencia + talento + capacitación + eficiencia + confianza + resultados) y equipo descrito en texto.', 'Conservar contenido'],
    ['Áreas de práctica', 'Ocho páginas con lema, descripción, “¿Qué cubre esta área?” y autoridades. Fotografías propias por área.', 'Conservar; agregar equipo y experiencia por área'],
    ['Socio director', 'Semblanza de Sergio Beristain Souza dentro de “La firma” (formación, docencia, idiomas). Sin fotografía, sin página propia y sin CV descargable.', 'Incorporar perfil destacado'],
    ['Abogados', 'No existe directorio ni perfiles individuales. No se nombra a otros integrantes del equipo.', 'Incorporar'],
    ['Publicaciones', 'No se identificó sección editorial; el sitemap de entradas no contiene artículos.', 'Incorporar'],
    ['Experiencia y clientes', 'Solo menciones generales (“hemos representado con éxito a grandes consorcios empresariales…”). Sin fichas, sectores ni empresas representadas.', 'Incorporar'],
    ['Reconocimientos', 'No se identificaron.', 'Incorporar si existen y son verificables'],
    ['Contacto', 'Formulario de 6 campos, dos teléfonos y dirección (Av. Tecamachalco 35, Lomas de Chapultepec, CDMX 11000). No se muestran correo general, WhatsApp, horario ni mapa. El aviso de privacidad usa un correo en el dominio “beristainabogados.com”, distinto del dominio del sitio.', 'Actualizar; validar dominio de correo'],
    ['Versión en inglés', 'Existe (/en/) con páginas equivalentes y etiquetas hreflang ES/EN.', 'Conservar y ampliar'],
    ['Versión móvil', 'Diseño adaptable con menú hamburguesa. El titular del hero ocupa casi toda la primera pantalla y los botones quedan bajo el pliegue.', 'Actualizar'],
    ['Velocidad (observada)', 'Inicio: 23 solicitudes y ~460 KB transferidos; DOMContentLoaded ≈ 1.6 s y carga ≈ 2.0 s desde nuestro entorno de prueba. Imágenes en WebP con tamaños adaptables.', 'Bueno; mantener'],
    ['SEO', 'Título y meta descripción, canonical, hreflang, Open Graph, JSON-LD (LocalBusiness y WebSite), sitemap y robots.txt correctos. Un solo H1. Faltan páginas de personas, contenido editorial y datos estructurados de abogados y servicios.', 'Conservar base; ampliar'],
    ['Seguridad visible', 'HTTP redirige a HTTPS (301). No se observaron HSTS, Content-Security-Policy, X-Frame-Options, X-Content-Type-Options, Referrer-Policy ni Permissions-Policy. El código público expone la versión de WordPress y la API REST lista públicamente una cuenta de usuario (nombre e identificador). XML-RPC responde con un código de rechazo (406).', 'Atender en el proyecto'],
], [18, 62, 20]))
a(('note', 'Limitaciones: las mediciones se hicieron desde un entorno en la nube con un proxy de inspección, por lo que no fue posible verificar de forma independiente el emisor y la vigencia del certificado TLS. Los tiempos de carga varían según red y ubicación. Google Tag Manager no se cargó durante la medición.'))
a(('img', I + 'actual_movil_par.jpg', 'Sitio actual en móvil: inicio y “La firma”.', 11))
a(('h2', '1.2 Conservar, actualizar, incorporar'))
a(('table', ['Conservar', 'Actualizar', 'Incorporar'], [[
    'Logotipo y vino institucional\nMensajes: “más de 48 años”, blindaje legal, visión 360\nOcho áreas y su contenido “Qué cubre”\nFotografías propias de las áreas\nVersión en inglés\nFormulario orientado a plazos',
    'Jerarquía visual y tipografía de titulares\nMenú (agregar Equipo, Experiencia, Publicaciones, Contacto)\nPresentación del socio director\nExperiencia móvil del primer pliegue\nHosting y encabezados de seguridad\nDatos de contacto completos',
    'Directorio con filtros por área\nPerfiles individuales con CV en PDF y vCard\nExperiencia y asuntos relevantes\nPublicaciones y actualidad jurídica\nReconocimientos verificables\nMapa, horario, WhatsApp\nOrganigrama'
]], [33, 33, 34]))
a(('pb',))

# ---------------------------------------------------------------- 2 BENCHMARK
a(('h1', '2. Análisis comparativo de firmas jurídicas'))
a(('p', 'Se revisaron directamente los sitios de las firmas de referencia el mismo día. Solo se reportan elementos observados; donde un sitio no pudo consultarse se indica expresamente. El objetivo no es copiar a ninguna firma, sino identificar prácticas que eleven la presentación de Beristain + Asociados.'))
a(('table', ['Firma', 'Lo observado', 'Práctica que aporta valor a B+A'], [
    ['Creel, García-Cuéllar, Aiza y Enríquez (creel.mx) · referencia principal',
     'Menú breve (La firma · ¿Qué hacemos? · Nuestro equipo) con menú ampliado; ES/EN; tres oficinas en el pie. Directorio con filtros por rol, práctica, industria y oficina, más búsqueda. Perfil con fotografía de gran formato, cargo, correo, vCard, LinkedIn, prácticas y semblanza extensa. Servicios divididos en Prácticas e Industrias. Publicaciones con filtros por práctica, industria y tipo. Inicio con noticias recientes y menciones de directorios legales (Chambers, Legal 500, Latin Lawyer 250, IFLR).',
     'Perfil con fotografía protagonista y acciones directas (correo, vCard). Doble entrada: por práctica y por industria. Filtros del directorio. Publicaciones fechadas en portada.'],
    ['Von Wobeser y Sierra (vonwobeser.com)',
     'Menú desplegable por bloques: Nuestra firma, Abogados, Prácticas (18), Grupos de industria (7), Insights (artículos, eventos, reconocimientos, boletín) y Talento. Directorio con búsqueda por nombre, filtro por posición y búsqueda A–Z; indica “Socio desde [año]”.',
     'Búsqueda A–Z y por cargo. Agrupar reconocimientos y publicaciones bajo un mismo apartado editorial.'],
    ['Galicia Abogados (galicia.com.mx)',
     'Tipografía serif (Gelasio) con sans (Fira Sans). Menú con Premios y Reconocimientos, Áreas de práctica, Sectores, Equipo y Publicaciones (actualizaciones legales, colaboraciones editoriales, comunicados, entrevistas). Equipo agrupado por socios, consejeros y asociados, con búsqueda. Suscripción con aceptación de aviso de privacidad. Aviso de “correo sospechoso” en el pie.',
     'Categorías editoriales claras. Comunicado público ante suplantación de correo: buena práctica de seguridad y confianza.'],
    ['Basham, Ringe y Correa (basham.com.mx)',
     'Menú: Nosotros, Servicios, Noti Basham, Nuestras Alianzas, Doing Business in Mexico, Bolsa de Trabajo, Nuestro Equipo, Pro Bono, Contacto. ES/EN. Cifra de trayectoria destacada (“112 años”), redes legales internacionales y sección de premios.',
     'Trayectoria como cifra protagonista. Contenido “Doing business in Mexico” para clientes extranjeros, alineado con la ruta “entrada a México” que B+A ya ofrece.'],
    ['Ramos, Ripoll & Schuster (rrs.com.mx)',
     'Menú simple: Inicio, Firma, Prácticas, Equipo, Noticias, Contacto. ES/EN. Directorio A–Z con buscador. Perfil con correo, teléfono, LinkedIn, experiencia profesional, formación académica con años, área de práctica, idiomas, certificaciones y rankings, y testimonios citados de directorios. Noticias fechadas en portada y prácticas numeradas.',
     'Estructura de perfil completa y ordenada, muy adecuada para una firma boutique. Menú corto.'],
    ['Cuesta Campos y Asociados (cuestacampos.com)',
     'Menú: Nosotros, Áreas de Práctica, Industrias, LegalTech, Eventos y Publicaciones, Capital Humano, Contacto. ES/EN. Trayectoria (“más de 47 años”), pertenencia a una red internacional y cita de un directorio legal. Artículos fechados recientes.',
     'Equilibrio entre trayectoria y actualidad: cifras de experiencia junto a publicaciones recientes.'],
    ['Santamarina y Steta',
     'No evaluado: el dominio redirige a un sitio que no pudo consultarse desde el entorno de revisión.',
     'Pendiente de revisión directa.'],
], [22, 50, 28]))
a(('h2', '2.1 Prácticas seleccionadas para Beristain + Asociados'))
a(('bul', ['Directorio con filtros por área de práctica, cargo e idioma, y búsqueda por nombre.',
           'Perfil individual con fotografía profesional, acciones directas (correo, teléfono, vCard, CV en PDF) y secciones estándar.',
           'Doble lectura de la experiencia: por área de práctica y por sector económico.',
           'Sección editorial con categorías y autor visible, enlazada a cada perfil y cada área.',
           'Trayectoria como cifra protagonista (48+ años) y reconocimientos solo cuando sean verificables.',
           'Contenido para clientes extranjeros en inglés (entrada al mercado mexicano).',
           'Comunicación de seguridad hacia clientes (por ejemplo, alertas ante suplantación de correo).']))
a(('note', 'Lo que no se recomienda replicar: menús extensos de firmas con 100+ abogados, secciones de reclutamiento, sostenibilidad o pro bono sin contenido real que las respalde.'))
a(('pb',))

# ---------------------------------------------------------------- 3 OPORTUNIDADES
a(('h1', '3. Oportunidades de mejora'))
a(('table', ['Elemento', 'Situación actual verificable', 'Referencia de otras firmas', 'Propuesta de mejora', 'Beneficio para B+A'], [
    ['Diseño', 'Diseño limpio con hero fotográfico tonalizado en vino/naranja; Lora + Inter.', 'Diseño editorial sobrio, fotografía de gran formato (Creel, Galicia).', 'Paleta vino + tinta + marfil con acento latón; titulares Cormorant; más espacio en blanco.', 'Percepción de firma consolidada frente a corporativos.'],
    ['Directorio', 'No existe.', 'Filtros por rol, práctica, industria, oficina (Creel); A–Z (VW&S, RRS).', 'Cuadrícula con filtros por área, cargo, idioma y búsqueda.', 'El cliente identifica al especialista adecuado.'],
    ['Perfiles', 'Solo semblanza del socio director en “La firma”.', 'Foto, cargo, correo, vCard, formación, idiomas, rankings (Creel, RRS).', 'Perfil completo con CV en PDF, vCard y QR desde la tarjeta.', 'Confianza personal; reutilizable en propuestas.'],
    ['Áreas de práctica', '8 páginas con alcance detallado.', 'Prácticas e industrias por separado (Creel, VW&S, Cuesta Campos).', 'Agregar integrantes y experiencia por área; vista por sector.', 'Demuestra capacidad multidisciplinaria.'],
    ['Publicaciones', 'No se identificaron.', 'Publicaciones con filtros y fechas (Creel, RRS, Galicia).', 'Sección editorial con categorías, autor y área.', 'Autoridad temática y SEO.'],
    ['Experiencia', 'Menciones generales.', 'Reconocimientos y cifras de trayectoria (Basham, Cuesta Campos).', 'Fichas anonimizadas por tipo de asunto y sector; logotipos solo con autorización.', 'Prueba de experiencia sin vulnerar confidencialidad.'],
    ['SEO', 'Base técnica correcta (meta, hreflang, JSON-LD, sitemap).', 'Contenido profundo por persona y por tema.', 'Datos estructurados de personas y servicios; páginas pilar; contenido bilingüe.', 'Mayor visibilidad orgánica y en respuestas de IA.'],
    ['Contacto', 'Formulario, teléfonos, dirección.', 'Oficinas con dirección y teléfono en pie (Creel, Galicia).', 'Agregar correo, WhatsApp, horario y mapa; protección anti-bot.', 'Menos fricción para iniciar la relación.'],
    ['Seguridad', 'HTTPS sí; sin encabezados de seguridad observados; usuario expuesto en API.', 'Aviso de correo sospechoso (Galicia).', '24 controles de seguridad con evidencia.', 'Protección reputacional y de información.'],
    ['Experiencia móvil', 'Adaptable; hero ocupa la primera pantalla.', 'Menús compactos y perfiles adaptados.', 'Hero compacto, barra fija “Llamar / Escribir”, tarjetas de abogado a dos columnas.', 'Atención inmediata desde el celular.'],
], [12, 20, 22, 26, 20]))
a(('pb',))

# ---------------------------------------------------------------- 4 ARQUITECTURA
a(('h1', '4. Nueva arquitectura web'))
a(('img', I + 'diagrama_sitemap.jpg', 'Mapa del sitio propuesto: siete entradas de menú y catorce secciones.', 16.5))
a(('table', ['#', 'Sección', 'Función'], [
    ['1', 'Inicio', 'Primera impresión institucional y acceso a todas las secciones.'],
    ['2', 'El despacho', 'Historia, trayectoria, filosofía y forma de trabajo.'],
    ['3', 'Socio director', 'Presentación destacada de Sergio Beristain Souza.'],
    ['4', 'Nuestro equipo', 'Directorio filtrable por área, cargo e idioma.'],
    ['5', 'Perfil individual', 'Una página por abogado con CV, contacto y experiencia.'],
    ['6', 'Organigrama', 'Estructura del despacho por áreas (pendiente de información).'],
    ['7', 'Áreas de práctica', 'Ocho áreas con alcance, integrantes y experiencia.'],
    ['8', 'Experiencia y asuntos relevantes', 'Fichas anonimizadas por tipo de asunto y sector.'],
    ['9', 'Empresas representadas', 'Logotipos solo con autorización escrita.'],
    ['10', 'Publicaciones y actualidad jurídica', 'Análisis, actualizaciones legislativas y noticias.'],
    ['11', 'Reconocimientos', 'Solo distinciones verificables.'],
    ['12', 'Contacto y ubicación', 'Formulario, mapa, teléfonos, WhatsApp, horario.'],
    ['13', 'Aviso de privacidad', 'Texto legal vigente, enlazado desde cada formulario.'],
    ['14', 'Versión en inglés', 'Espejo completo, incluidos perfiles.'],
], [6, 30, 64]))
a(('h2', '4.1 Identidad visual propuesta'))
a(('img', I + 'diagrama_identidad.jpg', 'Evolución de la identidad: se conservan logotipo y vino; se retira el naranja de la interfaz y se agrega un acento latón.', 16.5))
a(('pb',))

# ---------------------------------------------------------------- 5-6 VISTAS
a(('h1', '5. Descripción de las vistas y maquetas visuales'))
a(('p', 'Se diseñaron once vistas independientes, coherentes entre sí, en un prototipo navegable (carpeta “prototipo”, archivo index.html). Las capturas siguientes se tomaron del prototipo a 1440 px de ancho en escritorio y 390 px en móvil. Fotografías de ambientes: imágenes que el despacho ya usa en su sitio. Retratos: siluetas neutras rotuladas como pendientes, para no inventar identidades.'))
a(('img', I + 'vista01_inicio_escritorio_pantalla.jpg', 'Vista 1 · Primera pantalla de la página principal.', 16.5))

VIEWS = [
    ('Vista 1 · Página principal', 'vista01_inicio', 4,
     'Encabezado institucional con logotipo, menú de siete entradas y teléfonos; hero de alto impacto con la arcada del sitio actual, mensaje institucional y cifras de trayectoria; presentación del despacho; ocho áreas; socio director; acceso al directorio; experiencia por tipo de asunto; publicaciones; banda de contacto y pie institucional.',
     'La primera pantalla comunica prestigio (tipografía editorial, fotografía arquitectónica, cifras) y lleva al visitante a las secciones que hoy no existen: equipo, experiencia y publicaciones.'),
    ('Vista 2 · El despacho y socio director', 'vista02_despacho', 2,
     'Historia y trayectoria, línea de tiempo (hitos pendientes de confirmar), los siete valores de la firma, presentación ejecutiva del socio director con formación, especialización, experiencia destacada, docencia e idiomas, y metodología de trabajo.',
     'Convierte el texto actual de “La firma” en una página institucional con jerarquía clara y da al socio director una presentación destacada.'),
    ('Vista 3 · Directorio de abogados', 'vista03_equipo', 1,
     'Buscador por nombre, filtros por cargo e idioma, filtros rápidos por las ocho áreas y búsqueda A–Z. Cada tarjeta muestra fotografía, cargo, nombre, especialidad y enlace al perfil.',
     'Hoy el sitio no presenta al equipo. Con el directorio, un cliente corporativo encuentra al especialista correcto en segundos. Nombres y fotografías: pendientes de entrega.'),
    ('Vista 4 · Perfil individual', 'vista04_perfil', 2,
     'Ejemplo con la información pública del socio director: semblanza, experiencia relevante, sectores, formación académica, docencia, especialidades, áreas, idiomas, contacto, descarga de CV en PDF y vCard. Reconocimientos y publicaciones quedan como espacios pendientes.',
     'Formato único para todos los integrantes; reutilizable en propuestas comerciales y enlazado desde la tarjeta con QR.'),
    ('Vista 5 · Áreas de práctica', 'vista05_areas', 2,
     'Índice de las ocho áreas y una ficha por área con lema, descripción, alcance (“qué cubre”), integrantes del área y accesos al directorio filtrado y a la experiencia relacionada.',
     'Permite identificar especialidades y saber qué abogados integran cada área.'),
    ('Vista 6 · Experiencia y asuntos relevantes', 'vista06_experiencia', 2,
     'Filtros por tipo de asunto (corporativo, económico, fiscal, social, público y político, jurídico relevante), fichas con materia, sector, rol del despacho y estado de publicación (anonimizado o autorizado), sectores económicos y espacio para logotipos autorizados.',
     'Muestra experiencia sin revelar información confidencial. Las fichas presentan la estructura; su contenido lo redacta y valida el despacho.'),
    ('Vista 7 · Publicaciones y actualidad jurídica', 'vista07_publicaciones', 2,
     'Artículo destacado, listado editorial con categoría y área, filtros laterales y módulo de suscripción al boletín. Los títulos son temas sugeridos alineados a las áreas del despacho.',
     'Construye autoridad, alimenta el SEO y da contenido a los perfiles.'),
    ('Vista 8 · Contacto y ubicación', 'vista08_contacto', 1,
     'Dirección, teléfonos, correo, WhatsApp y horario (los tres últimos pendientes), formulario con consentimiento de aviso de privacidad y mapa (ilustrativo en el prototipo).',
     'Reduce la fricción para iniciar el contacto y refuerza la confianza con un formulario protegido.'),
]
for title, base, n, what, gain in VIEWS:
    a(('h2', title))
    a(('p', '**Qué representa.** ' + what))
    a(('p', '**Qué mejora aporta.** ' + gain))
    for i in range(1, n + 1):
        a(('img', I + f'{base}_escritorio_seg{i}.jpg', f'{title} · escritorio' + (f' (parte {i} de {n})' if n > 1 else ''), 16.5 if n > 1 else 16.5))
    a(('pb',))

a(('h2', 'Vista 9 · Tarjeta profesional con código QR'))
a(('p', '**Qué representa.** Frente con nombre, cargo, identidad gráfica, teléfono, correo (pendiente) y ubicación; reverso con identidad institucional y código QR hacia la URL propuesta del perfil individual (beristain-abogados.com/equipo/sergio-beristain-souza/).'))
a(('p', '**Qué mejora aporta.** Une la identidad impresa con la digital: quien recibe la tarjeta accede al perfil completo, al CV y a los datos de contacto actualizados.'))
a(('img', I + 'vista09_tarjeta_frente.jpg', 'Tarjeta · frente (90 × 51 mm, representación ampliada).', 12))
a(('img', I + 'vista09_tarjeta_reverso.jpg', 'Tarjeta · reverso con código QR al perfil.', 12))
a(('note', 'El código QR apunta a una dirección que existirá al publicarse el nuevo sitio; deberá regenerarse si cambia la ruta definitiva.'))
a(('pb',))
a(('h2', 'Vista 10 · Versión móvil'))
a(('p', '**Qué representa.** Página principal, directorio y perfil individual a 390 px de ancho, con el mismo sistema visual que escritorio: hero compacto, menú hamburguesa, barra fija “Llamar / Escribir”, tarjetas de abogado a dos columnas y botones de contacto a dos columnas en el perfil.'))
a(('p', '**Qué mejora aporta.** El primer pliegue muestra mensaje y acciones; el directorio y los perfiles son cómodos de consultar desde el celular de un director jurídico.'))
a(('img', I + 'vista10_movil_composicion.jpg', 'Vista 10 · Versión móvil: inicio, directorio y perfil (dos primeras pantallas de cada una).', 16.5))
a(('pb',))

# ---------------------------------------------------------------- 6 FUNCIONALIDADES
a(('h1', '6. Alcance y funcionalidades incluidas'))
a(('p', '**Inversión total: $60,500 MXN + IVA.** Un solo proyecto que incluye el sitio institucional, las funciones avanzadas con inteligencia artificial y la seguridad de toda la plataforma.'))
a(('h2', '6.1 Sitio institucional'))
a(('table', ['Componente', 'Incluido'], [
    ['Rediseño', 'Rediseño completo sobre WordPress y el tema Blocksy actuales, conforme a las vistas de este documento.'],
    ['Secciones', 'Inicio, El despacho, Socio director, Nuestro equipo, Perfiles individuales, Organigrama, Áreas de práctica, Experiencia y asuntos relevantes, Empresas representadas, Publicaciones, Reconocimientos, Contacto y ubicación, Aviso de privacidad y versión en inglés.'],
    ['Perfiles', 'Fotografía, cargo, semblanza, trayectoria, formación, especialidades, áreas, idiomas, experiencia, sectores, asuntos representativos, reconocimientos, publicaciones, CV en PDF, vCard, correo y contacto.'],
    ['Directorio', 'Filtros por área de práctica, cargo e idioma; búsqueda por nombre y A–Z.'],
    ['Tarjeta profesional', 'Diseño de frente y reverso con código QR al perfil individual.'],
    ['Infraestructura', 'Hosting administrado y aislado; migración del sitio actual.'],
    ['SEO', 'SEO técnico, local, datos estructurados, Search Console, Google Business Profile, sitemap, contenido bilingüe y GEO.'],
], [22, 78]))
a(('h2', '6.2 Funciones avanzadas'))
a(('table', ['Funcionalidad', 'Descripción'], [
    ['Asistente virtual con inteligencia artificial (chatbot)', 'Responde en español e inglés preguntas generales sobre el despacho, sus áreas y la forma de contacto, con base en el contenido publicado del sitio. Canaliza al formulario o a la agenda. Muestra aviso de que no constituye asesoría jurídica.'],
    ['Base de datos de prospectos', 'Registro centralizado de solicitudes del formulario, del asistente y de la agenda, con estado, área y responsable asignado.'],
    ['Inicio de sesión', 'Acceso exclusivo para el personal del despacho con verificación en dos pasos.'],
    ['Roles y permisos', 'Niveles de acceso diferenciados (por ejemplo socio, coordinación, abogado y editor), con mínimo privilegio.'],
    ['Boletín informativo', 'Suscripción con doble confirmación y envío de análisis y actualizaciones legislativas.'],
    ['Agenda de citas', 'Selección de materia, modalidad (presencial o videollamada), fecha y horario disponible, con confirmación por correo.'],
], [28, 72]))
a(('img', I + 'vista11_asistente_escritorio_seg1.jpg', 'Vista 11 · Asistente con IA, agenda de citas y acceso del equipo (parte 1).', 16.5))
a(('img', I + 'vista11_asistente_escritorio_seg2.jpg', 'Vista 11 · Asistente con IA, agenda de citas y acceso del equipo (parte 2).', 16.5))
a(('note', 'Las funciones avanzadas no constituyen un portal administrativo ni un sistema de expedientes: se limitan a la captación y atención comercial. Los servicios externos que requieren (modelo de IA, envío de correo y calendario) se seleccionan con el despacho; su consumo mensual depende del uso y se factura por el proveedor correspondiente.'))
a(('pb',))

# ---------------------------------------------------------------- 9 SEGURIDAD
a(('h1', '7. Seguridad de la plataforma'))
a(('p', 'La seguridad se organiza en 24 controles: 12 controles base para el sitio y su infraestructura, y 12 controles para las funciones avanzadas (asistente IA, prospectos, acceso, boletín y agenda). Cada control se entrega con evidencia.'))
a(('h2', '7.1 Controles base (1 a 12)'))
a(('img', I + 'diagrama_seguridad-a.jpg', 'Controles base en cuatro capas.', 16.5))
CTRL = [
    ['1', 'HTTPS con TLS actualizado', 'Intercepción o alteración de datos entre el visitante y el sitio.', 'Certificado vigente, solo TLS 1.2/1.3, redirección forzada a HTTPS.', 'Reporte de configuración TLS y prueba de redirección.', 'Confidencialidad de lo que el cliente escribe.'],
    ['2', 'HSTS', 'Degradación a conexiones no cifradas.', 'Encabezado Strict-Transport-Security con vigencia prolongada.', 'Captura de encabezados de respuesta.', 'El navegador nunca se conecta sin cifrado.'],
    ['3', 'Firewall WAF', 'Inyecciones, fuerza bruta, bots y tráfico malicioso.', 'WAF con reglas administradas y limitación de solicitudes.', 'Configuración y registro de eventos bloqueados.', 'Menos ataques llegan al sitio.'],
    ['4', 'Hosting administrado y aislado (con migración)', 'Contagio desde otros sitios en hosting compartido.', 'Entorno dedicado; migración controlada sin pérdida de contenido.', 'Ficha del entorno y acta de migración.', 'Estabilidad y menor superficie de riesgo.'],
    ['5', 'Encabezados de seguridad', 'Clickjacking, inyección de scripts, fuga de información.', 'CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy.', 'Reporte de encabezados antes y después.', 'Protege la reputación del dominio.'],
    ['6', 'Actualizaciones y parches', 'Vulnerabilidades conocidas en núcleo, tema o plugins.', 'Programa de actualización con respaldo previo.', 'Bitácora de versiones aplicadas.', 'Sitio vigente y compatible.'],
    ['7', 'Autenticación de dos factores', 'Robo o adivinación de contraseñas del panel.', '2FA obligatorio para cuentas con acceso.', 'Listado de cuentas con 2FA activo.', 'Control de quién publica en nombre del despacho.'],
    ['8', 'Endurecimiento de WordPress', 'Enumeración de usuarios, XML-RPC, edición de archivos desde el panel.', 'Ocultar versión, restringir API de usuarios, cerrar XML-RPC, desactivar editor.', 'Lista de verificación firmada.', 'Atiende hallazgos observados en el sitio actual.'],
    ['9', 'Protección de formularios', 'Spam, envíos automatizados y abuso.', 'Anti-bot, validación en servidor, límites y consentimiento de privacidad.', 'Prueba de envío y configuración.', 'Solicitudes reales y bandeja limpia.'],
    ['10', 'Escaneo periódico de vulnerabilidades', 'Fallas no detectadas a tiempo.', 'Escaneo programado de núcleo, tema y plugins.', 'Reportes periódicos.', 'Detección temprana.'],
    ['11', 'Logs y monitoreo', 'Incidentes sin rastro; caídas no detectadas.', 'Registro de accesos y cambios; alertas de disponibilidad.', 'Muestra de logs y alertas configuradas.', 'Trazabilidad y reacción rápida.'],
    ['12', 'Respaldos cifrados', 'Pérdida de información por falla o ataque.', 'Respaldos automáticos cifrados fuera del servidor.', 'Calendario y prueba de restauración.', 'Continuidad del sitio.'],
]
a(('table', ['#', 'Control', 'Riesgo que atiende', 'Solución', 'Evidencia', 'Beneficio'], CTRL, [4, 15, 21, 23, 19, 18]))
a(('note', 'Agrupación propuesta: la migración se integra al control 4 y “logs” y “monitoreo” forman el control 11, para un total de 12 controles base.'))
a(('pb',))
a(('h2', '7.2 Controles para funciones avanzadas (B1 a B12 · controles 13 a 24)'))
a(('p', 'Las funciones avanzadas introducen cuentas de usuario, datos personales de prospectos e integraciones con servicios externos. Estos controles complementan a los controles base y también están incluidos.'))
a(('img', I + 'diagrama_seguridad-b.jpg', 'Controles para las funciones avanzadas.', 16.5))
a(('table', ['#', 'Tema', 'Se apoya en (control base)', 'Control para funciones avanzadas'], [
    ['B1', 'Autenticación y control de acceso', '2FA para administradores del sitio.', 'Inicio de sesión para personal autorizado con contraseñas robustas y 2FA para todos los roles internos.'],
    ['B2', 'Protección de cuentas', 'WAF con límite de solicitudes.', 'Límite de intentos por cuenta, bloqueo temporal y recuperación segura de contraseña.'],
    ['B3', 'Gestión de roles', '—', 'Roles con mínimo privilegio; revisión periódica de permisos.'],
    ['B4', 'Datos de prospectos', 'Cifrado en tránsito (HTTPS).', 'Acceso restringido, cifrado de campos sensibles, plazos de conservación y aviso de privacidad actualizado conforme a la ley mexicana de protección de datos personales vigente.'],
    ['B5', 'Formularios', 'Protección anti-bot y validación.', 'Mismas protecciones en boletín y agenda; doble confirmación de suscripción.'],
    ['B6', 'Información con el asistente IA', '—', 'Aviso visible, instrucción de no compartir información confidencial, minimización de datos enviados al proveedor y no retención cuando el proveedor lo permita.'],
    ['B7', 'Límites de uso del chatbot', '—', 'Tope de mensajes por sesión y de gasto mensual; temas acotados; leyenda de que no constituye asesoría jurídica.'],
    ['B8', 'Integraciones y API', '—', 'Llaves solo en el servidor, permisos mínimos, rotación periódica y verificación de webhooks.'],
    ['B9', 'Registro de actividad', 'Logs del sitio.', 'Bitácora de accesos, cambios de rol y exportaciones de la base de prospectos.'],
    ['B10', 'Respaldos', 'Respaldos cifrados del sitio.', 'Inclusión de la base de prospectos y citas, con prueba de restauración.'],
    ['B11', 'Gestión de sesiones', '—', 'Expiración por inactividad, cookies Secure/HttpOnly/SameSite y cierre de sesión remoto.'],
    ['B12', 'Accesos no autorizados', 'WAF y endurecimiento.', 'Reglas WAF para los nuevos puntos de acceso y alertas ante patrones anómalos.'],
], [7, 20, 26, 47]))
a(('note', 'Ningún control constituye una certificación ni una garantía absoluta. No se ofrecen certificaciones de seguridad como parte de esta propuesta.'))
a(('h2', '7.3 Diagrama de arquitectura'))
a(('img', I + 'diagrama_arquitectura.jpg', 'Relación entre sitio institucional, servidor, firewall, formulario, chatbot y servicios externos.', 16.5))
a(('pb',))

# ---------------------------------------------------------------- 10 SEO
a(('h1', '8. SEO y posicionamiento'))
a(('img', I + 'diagrama_seo.jpg', 'Organización de contenidos: páginas pilar por área, enlazadas con perfiles, experiencia y publicaciones.', 16.5))
a(('table', ['Frente', 'Acciones'], [
    ['SEO técnico', 'Conservar la base actual (títulos, meta descripciones, canonical, hreflang, sitemap). Mantener velocidad: WebP, caché, carga diferida. URLs limpias para perfiles (/equipo/nombre-apellido/).'],
    ['Datos estructurados', 'Ampliar el JSON-LD actual (LocalBusiness, WebSite) con LegalService, Person para cada abogado, Article para publicaciones y BreadcrumbList.'],
    ['SEO local', 'Google Business Profile verificado con la dirección de Av. Tecamachalco 35; nombre, dirección y teléfono idénticos en sitio, perfil y directorios.'],
    ['SEO para abogados', 'Páginas pilar por área con preguntas frecuentes; autoría visible; enlaces entre área, perfiles y publicaciones.'],
    ['Perfiles', 'Título y descripción por abogado; formación, idiomas y áreas en texto (no en imagen); CV en PDF con texto seleccionable.'],
    ['Metadatos', 'Plantillas de título y descripción por tipo de página, en ambos idiomas.'],
    ['Google Search Console', 'Alta y verificación de ambas versiones de idioma, envío de sitemap y seguimiento de cobertura.'],
    ['Contenido bilingüe', 'Equivalencia ES/EN de perfiles, áreas y publicaciones relevantes para clientes extranjeros.'],
    ['Publicaciones jurídicas', 'Calendario editorial realista (por ejemplo, 2 textos al mes) firmado por los abogados.'],
    ['GEO (respuestas con IA)', 'Textos claros, fechados y firmados; definiciones breves y citables; fuentes normativas precisas; datos estructurados consistentes.'],
], [22, 78]))
a(('note', 'No se garantiza ninguna posición en buscadores ni la aparición en respuestas de sistemas de IA; los resultados dependen de la competencia, del contenido publicado y de los algoritmos de terceros.'))
a(('pb',))

# ---------------------------------------------------------------- 11 BENEFICIOS
a(('h1', '9. Beneficios para el despacho'))
a(('bul', ['**Prestigio comparable** con las firmas de referencia del país, manteniendo el reconocimiento de marca.',
           '**Personas visibles:** cada abogado con un perfil que respalda su experiencia ante clientes corporativos.',
           '**Experiencia demostrable** sin vulnerar la confidencialidad, mediante fichas anonimizadas.',
           '**Mejor captación:** rutas claras hacia el contacto desde cualquier página, en escritorio y móvil.',
           '**Seguridad con evidencia:** 24 controles documentados que atienden hallazgos observados en el sitio actual y protegen las nuevas funciones.',
           '**Atención inmediata:** el asistente con IA orienta a cualquier hora y la agenda convierte visitas en reuniones.',
           '**Seguimiento comercial:** cada solicitud queda registrada como prospecto, asignada al área correspondiente.',
           '**Visibilidad sostenida** en buscadores y sistemas de respuesta con IA, en español e inglés.',
           '**Continuidad tecnológica:** se conserva WordPress y Blocksy, lo que reduce curva de aprendizaje y riesgo de migración.']))

# ---------------------------------------------------------------- 12 INVERSIÓN
a(('pb',))
a(('h1', '10. Inversión'))
a(('kpis', [('$60,500', 'MXN + IVA · inversión total'), ('≈ $70,180', 'MXN con IVA al 16%')]))
a(('table', ['Concepto', 'Incluido en la inversión'], [
    ['Funcionalidades', 'Rediseño institucional completo sobre WordPress + Blocksy con las 14 secciones de la arquitectura, perfiles con CV, directorio con filtros, experiencia, publicaciones, versión en inglés y tarjeta con QR.'],
    ['Inteligencia artificial', 'Asistente virtual (chatbot) en español e inglés, con límites de uso y aviso legal.'],
    ['Captación de prospectos', 'Formulario protegido, base de datos de prospectos, agenda de citas y boletín informativo.'],
    ['Administración de usuarios', 'Inicio de sesión del equipo con verificación en dos pasos, roles y permisos.'],
    ['Automatización', 'Registro automático de prospectos, confirmaciones de citas, envíos de boletín, respaldos, escaneos y alertas.'],
    ['Seguridad', '24 controles con evidencia: 12 base y 12 para funciones avanzadas.'],
    ['SEO', 'SEO técnico, local, datos estructurados, contenido bilingüe y GEO.'],
    ['Infraestructura', 'Hosting administrado y aislado y migración del sitio actual.'],
], [24, 76]))
a(('note', 'El cálculo con IVA es ilustrativo. Los consumos mensuales de servicios externos que dependen del uso (modelo de IA, envío de correo), así como la renovación anual de hosting y dominio, la redacción de contenidos, la traducción y la sesión fotográfica, se acordarán en la propuesta económica.'))
a(('pb',))

# ---------------------------------------------------------------- 13 RECOMENDACIÓN
a(('h1', '11. Recomendación de implementación'))
a(('p', 'Recomendamos ejecutar el proyecto completo en una sola etapa de aproximadamente diez semanas: primero el sitio institucional, la migración y los controles base; en paralelo, a partir de la quinta semana, el asistente con IA, la base de prospectos, el acceso del equipo, el boletín y la agenda. El asistente se entrena con el contenido aprobado del sitio, por lo que conviene que el despacho entregue pronto perfiles, CV y textos.'))
a(('img', I + 'diagrama_roadmap.jpg', 'Ruta de implementación de referencia (semanas, a confirmar).', 16.5))
a(('h2', '11.1 Pendientes de información o aprobación del despacho'))
a(('table', ['Pendiente', 'Uso en el sitio', 'Responsable'], [
    ['Fotografía profesional de cada integrante (incluido el socio director)', 'Directorio, perfiles, tarjetas', 'Despacho / sesión fotográfica'],
    ['Nombres, cargos, áreas, idiomas y CV de cada abogado', 'Directorio y perfiles', 'Despacho'],
    ['Correo institucional general y correos individuales', 'Contacto, perfiles, tarjetas', 'Despacho'],
    ['Número de WhatsApp y horario de atención', 'Contacto', 'Despacho'],
    ['Año de fundación e hitos de trayectoria', 'El despacho', 'Socios'],
    ['Organigrama', 'El despacho', 'Socios'],
    ['Asuntos representativos (anonimizados) y autorizaciones de clientes', 'Experiencia y empresas representadas', 'Socios'],
    ['Reconocimientos verificables', 'Reconocimientos y perfiles', 'Despacho'],
    ['Aprobación de paleta, tipografía y frase institucional', 'Todo el sitio y tarjetas', 'Socios'],
    ['Dominio de correo del aviso de privacidad (beristainabogados.com vs. beristain-abogados.com)', 'Aviso de privacidad', 'Despacho'],
    ['Preguntas frecuentes y temas permitidos para el asistente con IA', 'Asistente virtual', 'Socios'],
    ['Horarios disponibles y responsables de citas', 'Agenda de citas', 'Despacho'],
    ['Usuarios del equipo y rol de cada uno', 'Acceso, roles y permisos', 'Despacho'],
], [48, 32, 20]))

# ---------------------------------------------------------------- ANEXO
a(('h1', 'Anexo · Metodología y fuentes'))
a(('bul', [f'Fecha de revisión: {FECHA}.',
           'Sitio actual: https://www.beristain-abogados.com/ (inicio, /firma/, /areas/ y sus ocho páginas, /contacto/, /aviso-de-privacidad/, /en/, robots.txt, sitemaps.xml, encabezados HTTP y código público).',
           'Creel: https://www.creel.mx/, /nuestros-abogados/, un perfil individual, /servicios/ y /publicaciones/.',
           'Von Wobeser y Sierra: https://www.vonwobeser.com/ y /abogados.',
           'Galicia Abogados: https://www.galicia.com.mx/ (inicio) y /links/nuestro-equipo.',
           'Basham, Ringe y Correa: https://basham.com.mx/.',
           'Ramos, Ripoll & Schuster: https://www.rrs.com.mx/ y /team.',
           'Cuesta Campos y Asociados: https://cuestacampos.com/.',
           'Santamarina y Steta: no evaluado (sitio no accesible desde el entorno de revisión).',
           'Herramientas: navegador automatizado (Chromium) para capturas y tiempos de carga; consultas HTTP para encabezados y archivos técnicos.',
           'Imágenes de las maquetas: fotografías del sitio actual del despacho; no se usaron fotografías, textos ni componentes de otras firmas.']))
