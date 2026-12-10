# -*- coding: utf-8 -*-
"""Contenido del documento ejecutivo. Se renderiza a PDF (HTML + Chromium) y a Word (python-docx)
con build_documento.py. Bloques: ('h1',t) ('h2',t) ('h3',t) ('p',t) ('bul',[..]) ('note',t)
('table',headers,rows,widths%) ('img',ruta,pie,ancho_cm) ('pb',) ('kpis',[(valor,etiqueta)])"""
import json, os

I = 'img/'
FECHA = '10 de diciembre de 2026'
TITLE = 'Propuesta de nuevo sitio web institucional'
SUB = 'Plan A — Renovación integral · Concepto, maquetas, asistente con IA, seguridad e inversión'
OUT = 'Propuesta_Beristain_Asociados'
FOOT = 'Beristain + Asociados · Propuesta de nuevo sitio web · Confidencial'
SEG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'segmentos.json')))

B = []
a = B.append

# ---------------------------------------------------------------- RESUMEN
a(('h1', 'Resumen ejecutivo'))
a(('p', 'Beristain + Asociados cuenta hoy con un sitio web reciente, bien orientado a la captación de asuntos (“Plantear mi caso”) y con una base técnica razonable: WordPress con el tema Blocksy, versión en inglés, sitemap y datos estructurados básicos. Sin embargo, el sitio todavía no presenta a las personas que integran el despacho, no muestra experiencia ni publicaciones y no expone controles de seguridad visibles como HSTS o encabezados de seguridad.'))
a(('p', 'Esta versión de la propuesta trabaja directamente sobre la maqueta anterior y la lleva a un nivel de presentación comercial. Se plantea un concepto creativo propio, **Arquitectura del criterio**, que conserva la identidad de la firma y la expresa con composición editorial, fotografía de arquitectura y elementos gráficos inspirados en el lenguaje jurídico. Se diseñaron quince vistas en escritorio y móvil, se integró un asistente con inteligencia artificial con nombre e identidad propios (**Atrio**) y se documentó la seguridad con evidencia por control.'))
a(('p', 'La propuesta se presenta como un solo plan:'))
a(('kpis', [('$60,500', 'MXN · precio fijo · Plan A · Renovación integral'), ('15', 'Vistas en escritorio y móvil'), ('Atrio', 'Asistente con IA incluido'), ('12 + 8', 'Controles de seguridad con evidencia')]))
a(('bul', ['**Diseño y experiencia:** concepto creativo, UX/UI y rediseño de todas las vistas: inicio, despacho, socio director, directorio, perfiles, organigrama, áreas, experiencia, publicaciones con detalle de artículo, reconocimientos, contacto, aviso de privacidad y tarjeta con QR.',
           '**Asistente con IA Atrio:** disponible en todas las páginas, con preguntas sugeridas según la sección, respuestas basadas solo en información pública autorizada, canalización a un abogado y aviso visible de que no constituye asesoría jurídica.',
           '**Seguridad:** 12 controles para el sitio y 8 para el asistente, cada uno con qué protege, cómo se implementa, qué riesgo reduce y qué evidencia se entrega.',
           '**SEO, responsive, pruebas, capacitación e implementación** incluidos. La IA y la seguridad no son módulos adicionales.']))
a(('note', 'Material de trabajo: las maquetas son una propuesta visual y un prototipo conceptual navegable. Las respuestas de Atrio, el envío de formularios, el mapa y la agenda se muestran como demostración y están rotuladas así en el prototipo; no son integraciones operando. Los datos del despacho provienen exclusivamente de su sitio actual; todo lo marcado como “pendiente” requiere información o autorización de los socios.'))
a(('pb',))

# ---------------------------------------------------------------- 1 REVISIÓN DE LA MAQUETA ANTERIOR
a(('h1', '1. Revisión de la maqueta anterior'))
a(('p', 'Antes de rediseñar se revisó la primera versión de la maqueta (once vistas). Esta revisión orientó los cambios de la versión actual.'))
a(('table', ['Aspecto', 'Hallazgo en la versión anterior', 'Mejora aplicada en esta versión'], [
    ['Lo bien resuelto', 'Identidad respetada (vino, logotipo, fotografías propias). Contenido basado solo en información pública. Pendientes rotulados. Perfil con estructura completa. Tarjeta con QR funcional.', 'Se conservan todos estos criterios como base.'],
    ['Lo que faltaba', 'Socio director, organigrama, reconocimientos, detalle de artículo y aviso de privacidad no tenían vista propia. Sin buscador institucional. Sin estados del asistente.', 'Quince vistas independientes, buscador institucional (Ctrl K), ocho estados del asistente y vista de seguridad para la propuesta.'],
    ['Inconsistencias', 'Las vistas compartían la misma composición (encabezado oscuro + cuadrícula). El asistente se presentaba como una vista aparte, no integrado al recorrido. Se mezclaban planes y precios.', 'Composición distinta por vista, asistente presente en todas las páginas y un solo plan: Plan A — $60,500 MXN.'],
    ['Integración de IA', 'Chatbot genérico, sin nombre, sin reglas visibles ni explicación de funcionamiento.', 'Atrio: nombre, símbolo, tono, preguntas por sección, flujo de recuperación con fuente y seis límites explícitos.'],
    ['Representación de la seguridad', '24 controles en dos bloques; difícil de leer para los socios y con lenguaje técnico en el sitio público.', 'Sección pública no técnica “Confianza, privacidad y seguridad digital” y, en la propuesta, 12 + 8 controles con evidencia.'],
    ['Móvil', 'Solo tres vistas móviles. Barra inferior limitada a llamar y escribir.', 'Siete vistas móviles, incluido el asistente, y barra fija con Llamar, Atrio, Buscar y Escribir.'],
    ['Concepto visual', 'Correcto pero cercano a una plantilla corporativa.', 'Concepto propio “Arquitectura del criterio”: arcos, parágrafos, folio lateral, columnata y composición asimétrica.'],
], [17, 41, 42]))
a(('pb',))

# ---------------------------------------------------------------- 1 DIAGNÓSTICO
a(('h1', '2. Diagnóstico del sitio actual'))
a(('p', f'Revisión directa de https://www.beristain-abogados.com/ realizada el {FECHA}: páginas de inicio, La firma, Áreas de práctica (ocho páginas), Contacto, Aviso de privacidad y versión en inglés, además del código público, encabezados HTTP, robots.txt y sitemap. No se tuvo acceso al panel de administración.'))
a(('img', I + 'actual_inicio_escritorio_pliegue.jpg', 'Sitio actual · página de inicio en escritorio (primera pantalla, 1440 px).', 16))
a(('h2', '2.1 Hallazgos verificables'))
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
a(('h2', '2.2 Conservar, actualizar, incorporar'))
a(('table', ['Conservar', 'Actualizar', 'Incorporar'], [[
    'Logotipo y vino institucional\nMensajes: “más de 48 años”, blindaje legal, visión 360\nOcho áreas y su contenido “Qué cubre”\nFotografías propias de las áreas\nVersión en inglés\nFormulario orientado a plazos',
    'Jerarquía visual y tipografía de titulares\nMenú (agregar Equipo, Experiencia, Publicaciones, Contacto)\nPresentación del socio director\nExperiencia móvil del primer pliegue\nHosting y encabezados de seguridad\nDatos de contacto completos',
    'Directorio con filtros por área\nPerfiles individuales con CV en PDF y vCard\nExperiencia y asuntos relevantes\nPublicaciones y actualidad jurídica\nReconocimientos verificables\nMapa, horario, WhatsApp\nOrganigrama'
]], [33, 33, 34]))
a(('h2', '2.3 Sitio actual frente a la propuesta'))
a(('table', ['Elemento', 'Situación actual verificable', 'Referencia de otras firmas', 'Propuesta de mejora', 'Beneficio para B+A'], [
    ['Diseño', 'Diseño limpio con hero fotográfico tonalizado en vino/naranja; Lora + Inter.', 'Diseño editorial sobrio, fotografía de gran formato (Creel, Galicia).', 'Concepto Arquitectura del criterio: vino + tinta + marfil con acento latón, titulares Cormorant, arcos y composición editorial.', 'Percepción de firma consolidada frente a corporativos.'],
    ['Directorio', 'No existe.', 'Filtros por rol, práctica, industria, oficina (Creel); A–Z (VW&S, RRS).', 'Cuadrícula con filtros por área, cargo, idioma y búsqueda.', 'El cliente identifica al especialista adecuado.'],
    ['Perfiles', 'Solo semblanza del socio director en “La firma”.', 'Foto, cargo, correo, vCard, formación, idiomas, rankings (Creel, RRS).', 'Perfil completo con CV en PDF, vCard y QR desde la tarjeta.', 'Confianza personal; reutilizable en propuestas.'],
    ['Áreas de práctica', '8 páginas con alcance detallado.', 'Prácticas e industrias por separado (Creel, VW&S, Cuesta Campos).', 'Agregar integrantes y experiencia por área; vista por sector.', 'Demuestra capacidad multidisciplinaria.'],
    ['Publicaciones', 'No se identificaron.', 'Publicaciones con filtros y fechas (Creel, RRS, Galicia).', 'Sección editorial con categorías, autor y área.', 'Autoridad temática y SEO.'],
    ['Experiencia', 'Menciones generales.', 'Reconocimientos y cifras de trayectoria (Basham, Cuesta Campos).', 'Fichas anonimizadas por tipo de asunto y sector; logotipos solo con autorización.', 'Prueba de experiencia sin vulnerar confidencialidad.'],
    ['SEO', 'Base técnica correcta (meta, hreflang, JSON-LD, sitemap).', 'Contenido profundo por persona y por tema.', 'Datos estructurados de personas y servicios; páginas pilar; contenido bilingüe.', 'Mayor visibilidad orgánica y en respuestas de IA.'],
    ['Contacto', 'Formulario, teléfonos, dirección.', 'Oficinas con dirección y teléfono en pie (Creel, Galicia).', 'Agregar correo, WhatsApp, horario y mapa; protección anti-bot.', 'Menos fricción para iniciar la relación.'],
    ['Seguridad', 'HTTPS sí; sin encabezados de seguridad observados; usuario expuesto en API.', 'Aviso de correo sospechoso (Galicia).', '12 controles del sitio y 8 del asistente, con evidencia; sección pública de confianza.', 'Protección reputacional y de información.'],
    ['Experiencia móvil', 'Adaptable; hero ocupa la primera pantalla.', 'Menús compactos y perfiles adaptados.', 'Siete vistas móviles; barra fija Llamar / Atrio / Buscar / Escribir.', 'Atención inmediata desde el celular.'],
    ['Orientación inmediata', 'Solo formulario y teléfonos.', 'Ninguna de las firmas revisadas mostró un asistente con IA en su sitio.', 'Asistente Atrio con información pública autorizada y canalización.', 'Atención a cualquier hora sin comprometer la confidencialidad.'],
], [12, 20, 22, 26, 20]))
a(('pb',))

# ---------------------------------------------------------------- 2 BENCHMARK
a(('h1', '3. Análisis comparativo de firmas jurídicas'))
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
a(('h2', '3.1 Prácticas seleccionadas para Beristain + Asociados'))
a(('bul', ['Directorio con filtros por área de práctica, cargo e idioma, y búsqueda por nombre.',
           'Perfil individual con fotografía profesional, acciones directas (correo, teléfono, vCard, CV en PDF) y secciones estándar.',
           'Doble lectura de la experiencia: por área de práctica y por sector económico.',
           'Sección editorial con categorías y autor visible, enlazada a cada perfil y cada área.',
           'Trayectoria como cifra protagonista (48+ años) y reconocimientos solo cuando sean verificables.',
           'Contenido para clientes extranjeros en inglés (entrada al mercado mexicano).',
           'Comunicación de seguridad hacia clientes (por ejemplo, alertas ante suplantación de correo).']))
a(('note', 'Lo que no se recomienda replicar: menús extensos de firmas con 100+ abogados, secciones de reclutamiento, sostenibilidad o pro bono sin contenido real que las respalde.'))
a(('pb',))

# ---------------------------------------------------------------- 4 CONCEPTO
a(('h1', '4. Concepto creativo: Arquitectura del criterio'))
a(('p', 'El concepto parte de dos rasgos que el despacho ya comunica: la fotografía de arquitectura de su sitio actual (arcadas, columnas, archivos) y el lenguaje jurídico de su mensaje (“blindaje legal”, “las excepciones confirman las reglas”). Arquitectura del criterio traduce ambos en un sistema visual: el criterio jurídico se presenta como una estructura sólida, ordenada y con espacio para pensar.'))
a(('img', I + 'diagrama_identidad.jpg', 'Identidad y concepto: se conservan logotipo, vino y combinación serif + sans; se agregan cinco elementos gráficos propios.', 16.5))
a(('table', ['Elemento', 'Cómo se usa', 'Qué comunica'], [
    ['Arco', 'Máscara de las fotografías de arquitectura, retratos y símbolo del asistente.', 'Solidez, tradición y entrada al despacho.'],
    ['Parágrafo (§)', 'Numeración de secciones y vistas (§ 01, § 02…), como en un texto legal.', 'Orden, método y lenguaje propio de la profesión.'],
    ['Folio lateral', 'Indicador vertical de la sección activa en escritorio.', 'Recorrido claro, como el folio de un expediente.'],
    ['Columnata', 'Líneas verticales de fondo que marcan la retícula.', 'Ritmo y estructura sin recargar.'],
    ['Notas al margen', 'Comentarios breves junto a titulares y cifras.', 'Experiencia editorial y precisión.'],
    ['Composición asimétrica', 'Titulares grandes desplazados, imágenes en arco, bloques escalonados.', 'Distinción frente a plantillas corporativas.'],
    ['Microinteracciones', 'Aparición suave al desplazarse, barra de progreso de lectura, vista previa del área al pasar el cursor.', 'Cuidado en el detalle; sin efectos llamativos.'],
], [18, 46, 36]))
a(('note', 'Los sitios del benchmark se toman como nivel de calidad, no como plantilla: composición, módulos y elementos gráficos son propios. No se copiaron textos, fotografías ni componentes de otras firmas.'))
a(('pb',))

# ---------------------------------------------------------------- 5 ARQUITECTURA
a(('h1', '5. Nueva arquitectura web'))
a(('img', I + 'diagrama_sitemap.jpg', 'Mapa del sitio: cinco entradas de menú numeradas, contacto, buscador y asistente en todas las páginas.', 16.5))
a(('table', ['#', 'Vista', 'Función'], [
    ['01', 'Inicio', 'Primera impresión institucional, rutas de entrada por necesidad y acceso a todas las secciones.'],
    ['02', 'El despacho', 'Historia, filosofía, valores, trayectoria y diferenciadores.'],
    ['03', 'Socio director', 'Presentación destacada de Sergio Beristain Souza.'],
    ['04', 'Directorio', 'Búsqueda por nombre, área, cargo e idioma; vista en cuadrícula o lista.'],
    ['05', 'Perfil individual', 'Plantilla única por integrante con CV, vCard, contacto y QR.'],
    ['06', 'Organigrama', 'Estructura por dirección, áreas y niveles de apoyo (pendiente de información).'],
    ['07', 'Áreas de práctica', 'Ocho áreas con alcance, servicios, experiencia relacionada e integrantes.'],
    ['08', 'Experiencia', 'Fichas anonimizadas por tipo de asunto y sector; logotipos solo con autorización.'],
    ['09', 'Publicaciones y detalle de artículo', 'Revista editorial con filtros, artículo con índice y autor, boletín.'],
    ['10', 'Reconocimientos', 'Distinciones verificables y política de publicación.'],
    ['11', 'Contacto', 'Formulario por ruta, solicitud de cita, mapa y asistente en la página.'],
    ['12', 'Aviso de privacidad', 'Texto legal con índice, derechos ARCO y apartado del asistente.'],
    ['13', 'Tarjeta profesional', 'Frente, reverso con QR y tarjeta digital en el teléfono.'],
    ['14', 'Versión móvil', 'Todas las vistas adaptadas; siete presentadas en este documento.'],
    ['15', 'Asistente Atrio', 'Disponible en todas las vistas, con ocho estados de conversación.'],
], [6, 28, 66]))
a(('pb',))

# ---------------------------------------------------------------- 6 VISTAS
a(('h1', '6. Vistas y maquetas visuales'))
a(('p', 'Las capturas se tomaron del prototipo navegable (carpeta “prototipo”, archivo index.html) a 1440 px de ancho en escritorio y 390 px en móvil. Fotografías de ambientes: imágenes que el despacho ya usa en su sitio. Retratos: siluetas neutras rotuladas como pendientes, para no inventar identidades. Cada vista tiene una composición propia dentro del mismo sistema.'))
a(('img', I + 'vista01_inicio_escritorio_pantalla.jpg', 'Vista 01 · Primera pantalla de inicio.', 16.5))
a(('pb',))
VIEWS = [
    ('Vista 01 · Inicio', 'vista01_inicio',
     'La vista de mayor impacto: titular editorial sobre fondo tinta con la arcada en arco y el sello “48+ años de ejercicio”; rutas “¿Cómo llega usted?” (plazo corriendo, prevención, inversión en México, especialista); buscador; cifras; manifiesto con la frase institucional; índice de las ocho áreas con vista previa al pasar el cursor; socio director; equipo escalonado; experiencia en mosaico; sectores; publicaciones; banda de Atrio con preguntas sugeridas; sección “Confianza, privacidad y seguridad digital” y cierre de contacto.',
     'La primera pantalla comunica prestigio y en un solo recorrido lleva al visitante a lo que hoy no existe: equipo, experiencia, publicaciones y orientación inmediata.'),
    ('Vista 02 · El despacho', 'vista02_despacho',
     'Historia con capitular, ecuación de valores (“Ética + experiencia + talento + capacitación + eficiencia + confianza = resultados”), línea de tiempo con hitos pendientes, cuatro diferenciadores, experiencia institucional y mensaje del socio director.',
     'Convierte el texto de “La firma” en un relato institucional con jerarquía y ritmo editorial.'),
    ('Vista 03 · Socio director', 'vista03_socio',
     'Encabezado con retrato en arco, semblanza, formación en formato de registro, experiencia, especialidades, reconocimientos y publicaciones (espacios pendientes) y acciones directas en columna lateral.',
     'Da al socio fundador una presentación a la altura de su trayectoria, con información pública verificable.'),
    ('Vista 04 · Directorio', 'vista04_equipo',
     'Búsqueda por nombre o especialidad, filtros por área, vista en cuadrícula o lista, y tarjeta de Atrio que orienta a quien no sabe a quién buscar.',
     'Un cliente corporativo encuentra al especialista correcto en segundos. Nombres y fotografías: pendientes de entrega.'),
    ('Vista 05 · Perfil individual', 'vista05_perfil',
     'Retrato a sangre, nombre, cargo, áreas, idiomas y sede; pestañas de trayectoria, formación, especialidades, publicaciones y contacto; columna de acciones (correo, teléfono, CV en PDF, vCard, perfil en inglés), sectores, QR y acceso a Atrio.',
     'Formato único para todos los integrantes; reutilizable en propuestas y enlazado desde la tarjeta.'),
    ('Vista 06 · Organigrama', 'vista06_organigrama',
     'Árbol con Dirección General, socios (pendientes), consultores, coordinaciones de las ocho áreas y niveles de apoyo, y matriz de participación por área.',
     'Muestra la estructura sin inventar nombres: todo cargo no publicado aparece como pendiente.'),
    ('Vista 07 · Áreas de práctica', 'vista07_areas',
     'Menú de las ocho áreas y ficha con número, lema, descripción, servicios, experiencia relacionada, abogados del área y pregunta a Atrio sobre el área.',
     'Permite identificar la especialidad y a las personas que la integran desde una misma pantalla.'),
    ('Vista 08 · Experiencia', 'vista08_experiencia',
     'Filtros por tipo de asunto, fichas con materia, sector y rol del despacho marcadas como anonimizadas, sectores atendidos y espacio para logotipos autorizados.',
     'Prueba de experiencia sin revelar información confidencial. El contenido final lo redacta y valida el despacho.'),
    ('Vista 09 · Publicaciones', 'vista09_publicaciones',
     'Revista editorial con cabecera propia (nombre propuesto, pendiente), filtros por categoría, artículo principal, listado con área y autor y suscripción al boletín.',
     'Construye autoridad temática, alimenta el SEO y da contenido a los perfiles.'),
    ('Vista 09b · Detalle de artículo', 'vista09b_articulo',
     'Encabezado editorial, imagen, índice lateral, recuadro de puntos clave, autor y artículos relacionados. El texto es de muestra y está rotulado así.',
     'Lectura cómoda y citable, adecuada para buscadores y sistemas de respuesta con IA.'),
    ('Vista 10 · Reconocimientos', 'vista10_reconocimientos',
     'Cuatro categorías, espacios para distinciones pendientes de verificar y datos públicos ya publicados por el despacho (mención honorífica, docencia, conferencias, certificación con emisor pendiente), con política de publicación.',
     'Solo se publica lo verificable; protege la credibilidad de la firma.'),
    ('Vista 11 · Contacto', 'vista11_contacto',
     'Datos de oficina y teléfonos, correo, WhatsApp y horario (pendientes), formulario que pregunta “¿Cómo llega usted?”, Atrio integrado en la página, solicitud de cita en cuatro pasos, mapa ilustrativo y aviso de privacidad.',
     'Menos fricción para iniciar la relación y canalización al área correcta desde el primer mensaje.'),
    ('Vista 12 · Aviso de privacidad', 'vista12_privacidad',
     'Índice lateral, ocho apartados, recuadros de derechos ARCO y un apartado específico para el asistente virtual. Incluye la nota para validar el dominio del correo.',
     'Texto legal legible y coherente con el tratamiento de datos del formulario y del asistente.'),
    ('Vista 13 · Tarjeta profesional', 'vista13_tarjeta',
     'Tarjeta impresa (frente y reverso con QR al perfil) y tarjeta digital en el teléfono con llamar, correo, perfil y guardar contacto.',
     'Une la identidad impresa con la digital.'),
    ('Vista 15 · Asistente Atrio', 'vista15_atrio',
     'Identidad, ocho estados de la conversación, preguntas por sección, funcionamiento en seis pasos y límites. Se detalla en el capítulo 7.',
     'Explica a los socios cómo se comporta el asistente antes de implementarlo.'),
]
for title, base, what, gain in VIEWS:
    a(('h2', title))
    a(('p', '**Qué representa.** ' + what))
    a(('p', '**Qué mejora aporta.** ' + gain))
    n = SEG[base + '_escritorio']
    for i in range(1, n + 1):
        a(('img', I + f'{base}_escritorio_seg{i}.jpg', f'{title} · escritorio' + (f' (parte {i} de {n})' if n > 1 else ''), 16.5))
    if base == 'vista13_tarjeta':
        a(('img', I + 'vista13_tarjeta_frente.jpg', 'Tarjeta · frente (90 × 51 mm, representación ampliada).', 11))
        a(('img', I + 'vista13_tarjeta_reverso.jpg', 'Tarjeta · reverso con código QR al perfil.', 11))
        a(('note', 'El código QR apunta a la dirección propuesta del perfil; se regenera si cambia la ruta definitiva.'))
    a(('pb',))
    if base == 'vista13_tarjeta':
        a(('h2', 'Vista 14 · Versión móvil'))
        a(('p', '**Qué representa.** Inicio, despacho, directorio, perfil, áreas, asistente y contacto a 390 px de ancho. Encabezado compacto, menú índice a pantalla completa, barra fija con Llamar, Atrio, Buscar y Escribir, filtros deslizables y asistente a pantalla completa.'))
        a(('p', '**Qué mejora aporta.** El primer pliegue muestra mensaje y acciones; el directorio, los perfiles y el asistente son cómodos desde el celular de un director jurídico.'))
        a(('img', I + 'vista14_movil_composicion.jpg', 'Vista 14 · Siete vistas móviles (primera pantalla de cada una).', 16.5))
        a(('pb',))

# ---------------------------------------------------------------- 7 ATRIO
a(('h1', '7. Asistente con IA: Atrio'))
a(('p', 'El atrio es el espacio de entrada de un edificio: recibe, orienta y conduce. Atrio es el asistente institucional del despacho: orienta con información pública autorizada y conecta con un abogado cuando el asunto lo requiere. Su símbolo es una puerta en arco; no tiene avatar humano, rasgos de robot ni emojis.'))
a(('table', ['Rasgo', 'Cómo se expresa'], [
    ['Profesional', 'Trato de usted, frases breves, sin coloquialismos.'],
    ['Discreto', 'No pide ni guarda información confidencial; lo recuerda cuando el visitante la ofrece.'],
    ['Confiable', 'Cita la página de la que toma cada dato; sin fuente, no responde.'],
    ['Claro', 'Respuestas cortas con acciones: ver el área, hablar con un abogado.'],
    ['Institucional', 'Habla en nombre del despacho, no de un abogado en particular.'],
], [22, 78]))
a(('h2', '7.1 Elementos de la interfaz'))
a(('bul', ['Botón flotante con el símbolo y una frase que cambia según la sección.',
           'Panel con encabezado, aviso visible (“Respuestas informativas basadas en información pública del despacho; no constituyen asesoría jurídica. No comparta información confidencial.”) y mensaje de bienvenida.',
           'Preguntas sugeridas por contexto, campo de texto e indicador de procesamiento.',
           'Opción permanente de contactar al despacho, formulario dentro del chat y cierre de conversación con transcripción.',
           'Versión móvil a pantalla completa, accesible desde la barra inferior.']))
a(('h2', '7.2 Ocho estados de la conversación'))
a(('img', I + 'vista15_atrio_ocho_estados.jpg', 'Cerrado, bienvenida, sugerencias, conversación activa, respuesta de la IA, solicitud de contacto, formulario en el chat y conversación finalizada.', 16.5))
a(('img', I + 'vista15_atrio_chat_escritorio.jpg', 'Atrio abierto en la página de inicio (demostración del prototipo).', 16.5))
a(('h2', '7.3 Preguntas según la sección'))
a(('p', 'Atrio está disponible en inicio, áreas, directorio, perfiles, publicaciones y contacto. Las preguntas sugeridas cambian según la página en la que está el visitante.'))
a(('img', I + 'vista15_atrio_preguntas_contextuales.jpg', 'Preguntas sugeridas por sección.', 16.5))
a(('h2', '7.4 Cómo funciona'))
a(('img', I + 'diagrama_atrio.jpg', 'Flujo de respuesta con recuperación de información autorizada y límites.', 16.5))
a(('table', ['Componente', 'Funcionamiento'], [
    ['Conexión vía API', 'El navegador nunca se conecta con el proveedor de IA. El servidor del sitio recibe la pregunta, aplica filtros y llama a la API con una llave guardada solo en el servidor.'],
    ['Base de conocimiento autorizada', 'Páginas públicas del sitio, preguntas frecuentes aprobadas, datos de contacto y aviso de privacidad. El despacho aprueba qué entra y se actualiza al publicar contenido.'],
    ['Recuperación de información', 'Antes de responder se buscan los fragmentos relevantes de la base autorizada; el modelo solo redacta a partir de ellos y cita la fuente.'],
    ['Instrucciones contra respuestas inventadas', 'Instrucciones fijas: responder solo con lo recuperado; si no hay fuente, decirlo y ofrecer contacto; no inferir datos del despacho.'],
    ['Protección ante solicitudes maliciosas', 'Detección de intentos de cambiar las instrucciones o de obtener configuración interna; respuesta fija sin revelar información.'],
    ['Restricciones de confidencialidad', 'El asistente no tiene acceso a correo, expedientes, clientes ni sistemas del despacho; pide no compartir información confidencial.'],
    ['Canalización', 'Ante un asunto concreto, ofrece contactar a un abogado y abre el formulario en el chat con el área sugerida.'],
    ['Manejo de conversaciones', 'Conservación limitada, acceso solo para personal autorizado y tratamiento conforme al aviso de privacidad, que incluye un apartado específico del asistente.'],
], [26, 74]))
a(('h2', '7.5 Lo que Atrio no hace'))
a(('bul', ['No sustituye la asesoría de un abogado.', 'No emite opiniones jurídicas individualizadas.', 'No garantiza resultados.',
           'No inventa experiencia, clientes ni casos.', 'No solicita documentos confidenciales.', 'No revela información interna del despacho.']))
a(('note', 'En el prototipo, las respuestas de Atrio son simuladas con el contenido público del sitio y están rotuladas como demostración. En la implementación se conecta un modelo de IA vía API; el proveedor se selecciona con el despacho.'))
a(('pb',))

# ---------------------------------------------------------------- 8 SEGURIDAD
a(('h1', '8. Seguridad'))
a(('p', 'La seguridad se presenta en dos niveles. En el sitio público, una sección breve y no técnica para clientes. En esta propuesta, el detalle de los controles que se implementan, con evidencia para cada uno.'))
a(('h2', '8.1 En el sitio: Confianza, privacidad y seguridad digital'))
a(('p', 'Sección en la página de inicio y en el pie, con cuatro mensajes: conexión cifrada, formularios protegidos, uso responsable de datos y asistente con reglas claras. Incluye un aviso para verificar las comunicaciones del despacho ante posibles suplantaciones (pendiente de aprobación). No describe configuraciones, proveedores ni versiones, para no dar información útil a un atacante.'))
a(('h2', '8.2 Arquitectura protegida'))
a(('img', I + 'diagrama_arquitectura.jpg', 'Usuario → sitio web → HTTPS/TLS → WAF → servidor → WordPress → servicios internos. Atrio como servicio externo vía API.', 16.5))
a(('h2', '8.3 Doce controles del sitio'))
a(('img', I + 'diagrama_seguridad-a.jpg', 'Doce controles: qué protege, cómo se implementa, qué riesgo reduce y qué evidencia se entrega.', 16.5))
CTRL = [
    ['1', 'Hosting aislado', 'El sitio y sus datos frente a otros sitios del mismo servidor.', 'Migración del hosting compartido actual a un entorno administrado y aislado.', 'Contagio cruzado y caídas por recursos compartidos.', 'Ficha del entorno y acta de migración.'],
    ['2', 'HTTPS / TLS', 'Lo que el visitante escribe y consulta.', 'Certificado vigente con renovación automática, TLS 1.2/1.3 y redirección forzada.', 'Intercepción o alteración de datos.', 'Reporte de configuración TLS.'],
    ['3', 'HSTS', 'Que el navegador nunca use conexión sin cifrar.', 'Encabezado Strict-Transport-Security con vigencia prolongada.', 'Degradación a conexiones no cifradas.', 'Captura de encabezados de respuesta.'],
    ['4', '2FA', 'Las cuentas que administran el sitio.', 'Autenticación de dos factores obligatoria para todas las cuentas con acceso al panel.', 'Acceso con contraseñas robadas o adivinadas.', 'Listado de cuentas con 2FA activo.'],
    ['5', 'Actualizaciones', 'Núcleo de WordPress, tema y plugins.', 'Calendario de actualización con respaldo previo y prueba.', 'Explotación de vulnerabilidades conocidas.', 'Bitácora de versiones aplicadas.'],
    ['6', 'WAF', 'El sitio frente a tráfico malicioso.', 'Firewall de aplicaciones con reglas administradas y limitación de solicitudes.', 'Inyecciones, fuerza bruta y bots.', 'Configuración y registro de eventos bloqueados.'],
    ['7', 'Escaneo', 'La detección temprana de fallas.', 'Escaneo programado de núcleo, tema, plugins y archivos.', 'Fallas que pasan inadvertidas.', 'Reportes periódicos de escaneo.'],
    ['8', 'Respaldos cifrados', 'La continuidad del sitio y su información.', 'Respaldos automáticos y cifrados, fuera del servidor.', 'Pérdida por falla, error o ataque.', 'Calendario y prueba de restauración.'],
    ['9', 'Logs y monitoreo', 'La trazabilidad de accesos y cambios.', 'Registro de accesos y cambios; alertas de disponibilidad.', 'Incidentes sin rastro y caídas no detectadas.', 'Muestra de registros y alertas configuradas.'],
    ['10', 'Protección de formularios', 'Contacto, cita, boletín y asistente.', 'Anti-bot, validación en servidor, límites de envío y consentimiento.', 'Spam, envíos automatizados y abuso.', 'Prueba de envío y configuración.'],
    ['11', 'Endurecimiento WP', 'La configuración interna del sitio.', 'Ocultar versión, restringir la API de usuarios, cerrar XML-RPC, desactivar el editor de archivos.', 'Enumeración de usuarios y ataques dirigidos.', 'Lista de verificación firmada.'],
    ['12', 'Encabezados', 'A los visitantes y la reputación del dominio.', 'CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy y Permissions-Policy.', 'Clickjacking, inyección de scripts y fuga de información.', 'Reporte de encabezados antes y después.'],
]
a(('table', ['#', 'Control', 'Qué protege', 'Cómo se implementa', 'Qué riesgo reduce', 'Evidencia'], CTRL, [4, 13, 20, 27, 19, 17]))
a(('note', 'Los controles 11 y 12 atienden hallazgos observados en el sitio actual: versión de WordPress visible, usuario listado en la API pública y ausencia de HSTS y encabezados de seguridad.'))
a(('pb',))
a(('h2', '8.4 Ocho controles del asistente con IA'))
a(('img', I + 'diagrama_seguridad-b.jpg', 'Controles específicos de Atrio.', 16.5))
a(('table', ['#', 'Control', 'Implementación'], [
    ['IA 1', 'Protección de API', 'Llave del proveedor solo en el servidor, con permisos mínimos y rotación periódica; nunca expuesta en el navegador.'],
    ['IA 2', 'Control de solicitudes', 'Límites por sesión, por dirección IP y por minuto; bloqueo temporal ante abuso.'],
    ['IA 3', 'Validación de entradas', 'Longitud y formato controlados; detección de instrucciones maliciosas y de contenido no permitido.'],
    ['IA 4', 'Protección de información', 'Se envía al modelo solo el fragmento necesario; no retención cuando el proveedor la ofrezca.'],
    ['IA 5', 'Restricción de datos confidenciales', 'Aviso visible, detección de patrones sensibles y respuesta que pide no compartirlos.'],
    ['IA 6', 'Gestión de accesos', 'Solo personal autorizado ve conversaciones y configuración, con 2FA y roles.'],
    ['IA 7', 'Protección de conversaciones', 'Cifrado en tránsito y en reposo; conservación limitada conforme al aviso de privacidad.'],
    ['IA 8', 'Límites de consumo', 'Tope de gasto mensual, alertas de consumo y respuestas acotadas.'],
], [8, 26, 66]))
a(('note', 'Ningún control constituye una certificación ni una garantía absoluta de seguridad. La propuesta no incluye auditorías externas ni certificaciones; si el despacho las requiere, se cotizan por separado con un tercero.'))
a(('pb',))

# ---------------------------------------------------------------- 10 SEO
a(('h1', '9. SEO y posicionamiento'))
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

# ---------------------------------------------------------------- 10 PLUS
a(('h1', '10. Funciones plus'))
a(('p', 'Funciones que distinguen al sitio. Cada una se clasifica como incluida en los $60,500 MXN o como recomendación futura, que no forma parte de esta propuesta.'))
a(('table', ['', 'Función', 'Qué incluye el Plan A', 'Recomendación futura (no incluida)'], [
    ['A', 'Navegación inteligente', '**Incluida.** Menú numerado, menú índice a pantalla completa, folio de sección, barra de progreso y rutas “¿Cómo llega usted?” según la necesidad del visitante.', '—'],
    ['B', 'Buscador institucional', '**Incluido.** Búsqueda en abogados, áreas, publicaciones y páginas (Ctrl K y botón “Buscar”), con opción de preguntar a Atrio.', 'Búsqueda dentro del texto completo de documentos PDF.'],
    ['C', 'Experiencia editorial', '**Incluida.** Revista con filtros, detalle de artículo con índice, autor y puntos clave, y suscripción al boletín.', 'Boletín segmentado por área de interés con automatizaciones.'],
    ['D', 'Perfil interactivo', '**Incluido.** Pestañas, CV en PDF, vCard, QR y acceso a Atrio desde el perfil.', 'Generación automática del CV a partir de los datos del perfil.'],
    ['E', 'Asistente contextual', '**Incluido.** Atrio con preguntas sugeridas por sección y canalización al área.', 'Analítica de preguntas frecuentes para planear contenidos.'],
    ['F', 'Bilingüe', '**Incluido.** Estructura ES/EN, cambio de idioma en todas las vistas y Atrio en ambos idiomas.', 'Traducción profesional de todo el contenido (la entrega el despacho o se cotiza aparte).'],
    ['G', 'Microinteracciones', '**Incluidas.** Aparición al desplazarse, vista previa de áreas, estados de botones y transiciones sobrias.', '—'],
    ['H', 'Llamados a la acción inteligentes', '**Incluidos.** Llamados que cambian según la vista (área, perfil, contacto) y barra móvil Llamar / Atrio / Buscar / Escribir.', 'Personalización según el comportamiento del visitante y pruebas A/B.'],
], [4, 18, 46, 32]))
a(('h2', '10.1 Funciones de captación incluidas en forma simplificada'))
a(('bul', ['**Registro de prospectos:** las solicitudes del formulario, del asistente y de la cita quedan registradas con área y estado en el administrador del sitio.',
           '**Acceso del equipo:** cuentas de WordPress con roles (por ejemplo, socio, editor) y 2FA.',
           '**Boletín:** suscripción con doble confirmación y aviso de privacidad.',
           '**Solicitud de cita:** el visitante propone materia, modalidad y horario; el despacho confirma por correo.']))
a(('note', 'No se diseña un portal administrativo para clientes ni un sistema de expedientes. Estas funciones se limitan a la atención comercial.'))
a(('pb',))

# ---------------------------------------------------------------- 11 ALCANCE
a(('h1', '11. Alcance del Plan A — Renovación integral'))
a(('p', 'Todo lo siguiente está incluido en el precio. La IA y la seguridad no son módulos adicionales.'))
a(('table', ['#', 'Componente', 'Incluido'], [
    ['1', 'UX/UI', 'Investigación, arquitectura de información, flujos y prototipo navegable.'],
    ['2', 'Rediseño', 'Concepto creativo Arquitectura del criterio y sistema visual completo.'],
    ['3', 'Todas las vistas', 'Las quince vistas de este documento, sobre WordPress y Blocksy.'],
    ['4', 'Perfiles de abogados', 'Plantilla única con CV en PDF, vCard, contacto y versión en inglés.'],
    ['5', 'Organigrama', 'Vista con estructura y matriz de participación por área.'],
    ['6', 'Áreas de práctica', 'Ocho áreas con servicios, experiencia relacionada e integrantes.'],
    ['7', 'Experiencia', 'Fichas por tipo de asunto y sector; logotipos con autorización.'],
    ['8', 'Publicaciones', 'Revista, detalle de artículo, categorías, autor y boletín.'],
    ['9', 'Contacto', 'Formulario por ruta, solicitud de cita, mapa, WhatsApp y Atrio.'],
    ['10', 'Tarjetas QR', 'Diseño de frente y reverso con QR al perfil y tarjeta digital.'],
    ['11', 'Asistente con IA', 'Atrio: base de conocimiento, recuperación, límites, canalización y estados.'],
    ['12', 'Seguridad', '12 controles del sitio y 8 del asistente, con evidencia.'],
    ['13', 'SEO', 'SEO técnico, local, datos estructurados, bilingüe y GEO.'],
    ['14', 'Responsive', 'Adaptación de todas las vistas a móvil y tableta.'],
    ['15', 'Pruebas', 'Funcionales, en móvil, de formularios, de seguridad y del asistente.'],
    ['16', 'Capacitación', 'Sesión para el equipo del despacho: contenidos, perfiles, publicaciones y asistente.'],
    ['17', 'Implementación', 'Configuración del hosting aislado y migración del sitio actual.'],
    ['18', 'Publicación', 'Puesta en línea, verificación y entrega de evidencias.'],
], [5, 22, 73]))
a(('pb',))

# ---------------------------------------------------------------- 12 BENEFICIOS
a(('h1', '12. Beneficios para el despacho'))
a(('bul', ['**Prestigio comparable** con las firmas de referencia del país, con un concepto propio que no se parece a una plantilla.',
           '**Personas visibles:** cada abogado con un perfil que respalda su experiencia ante clientes corporativos.',
           '**Experiencia demostrable** sin vulnerar la confidencialidad, mediante fichas anonimizadas.',
           '**Atención a cualquier hora:** Atrio orienta, responde con fuente y canaliza al área correcta.',
           '**Mejor captación:** rutas claras hacia el contacto desde cualquier página, en escritorio y móvil.',
           '**Seguridad con evidencia:** 20 controles documentados que atienden hallazgos observados en el sitio actual.',
           '**Visibilidad sostenida** en buscadores y sistemas de respuesta con IA, en español e inglés.',
           '**Continuidad tecnológica:** se conservan WordPress y Blocksy, lo que reduce la curva de aprendizaje y el riesgo de migración.']))
a(('pb',))

# ---------------------------------------------------------------- 13 INVERSIÓN
a(('h1', '13. Inversión'))
a(('kpis', [('$60,500 MXN', 'Plan A — Renovación integral · precio fijo, único plan')]))
a(('p', 'El precio es fijo y total: $60,500 MXN. Cubre el diseño, el desarrollo, la IA, la seguridad, el SEO, las pruebas, la capacitación y la publicación. La siguiente distribución es interna y referencial: muestra cómo se compone el precio, no son módulos que se contraten por separado.'))
a(('img', I + 'diagrama_inversion.jpg', 'Distribución interna de la inversión del Plan A.', 16.5))
a(('table', ['Componente', 'Monto (MXN)'], [
    ['UX/UI, concepto creativo y prototipo', '$9,500'],
    ['Desarrollo de vistas y administrador de contenidos (WordPress, bilingüe, buscador, responsive)', '$17,000'],
    ['Perfiles, organigrama y tarjetas con QR', '$4,500'],
    ['Asistente con IA Atrio', '$9,500'],
    ['Seguridad: 12 controles del sitio y 8 del asistente', '$7,500'],
    ['SEO técnico, local y GEO', '$4,500'],
    ['Pruebas y control de calidad', '$3,000'],
    ['Capacitación', '$2,000'],
    ['Implementación, migración y publicación', '$3,000'],
    ['**Total Plan A**', '**$60,500 MXN**'],
], [78, 22]))
a(('h2', '13.1 Implementación incluida y operación recurrente'))
a(('p', 'La implementación está incluida. La operación del sitio y del asistente requiere servicios de terceros con costo recurrente, que el despacho paga directamente al proveedor elegido. No se promete uso ilimitado del asistente.'))
a(('table', ['Concepto', 'Implementación (incluida)', 'Operación (recurrente, de terceros)'], [
    ['Hosting administrado y aislado', 'Selección, configuración y migración.', 'Renta mensual o anual al proveedor.'],
    ['Dominio', 'Configuración de DNS y certificados.', 'Renovación anual del dominio.'],
    ['API del modelo de IA', 'Integración, base de conocimiento, límites y pruebas.', 'Consumo según uso, con tope mensual acordado con el despacho.'],
    ['Correo o boletín', 'Configuración del envío y plantillas.', 'Plan del servicio de envío según volumen.'],
    ['Firewall y respaldos externos', 'Configuración de reglas y calendario.', 'Suscripción del servicio, si el hosting no lo incluye.'],
    ['Licencias premium', 'Instalación y configuración.', 'Renovación anual de plugins o extensiones de pago, si se eligen.'],
], [26, 37, 37]))
a(('note', 'Los montos recurrentes se cotizan al seleccionar a cada proveedor con el despacho. Tampoco forman parte del precio la redacción de contenidos, la traducción profesional ni la sesión fotográfica.'))
a(('pb',))

# ---------------------------------------------------------------- 14 IMPLEMENTACIÓN
a(('h1', '14. Implementación y pendientes'))
a(('p', 'Se recomienda una sola etapa de aproximadamente diez semanas. El asistente se alimenta del contenido aprobado del sitio, por lo que conviene que el despacho entregue pronto perfiles, CV, textos y autorizaciones.'))
a(('img', I + 'diagrama_roadmap.jpg', 'Ruta de implementación de referencia (semanas, a confirmar).', 16.5))
a(('h2', '14.1 Pendientes de información o aprobación del despacho'))
a(('table', ['Pendiente', 'Uso en el sitio', 'Responsable'], [
    ['Fotografía profesional de cada integrante (incluido el socio director)', 'Directorio, perfiles, tarjetas', 'Despacho / sesión fotográfica'],
    ['Nombres, cargos, áreas, idiomas y CV de cada abogado', 'Directorio, perfiles, organigrama', 'Despacho'],
    ['Correo institucional general y correos individuales', 'Contacto, perfiles, tarjetas', 'Despacho'],
    ['Número de WhatsApp y horario de atención', 'Contacto, Atrio', 'Despacho'],
    ['Hitos de trayectoria y mensaje del socio director', 'El despacho', 'Socios'],
    ['Socios, consultores y coordinadores de área', 'Organigrama', 'Socios'],
    ['Asuntos representativos (anonimizados) y autorizaciones de clientes', 'Experiencia', 'Socios'],
    ['Reconocimientos verificables y emisor de la certificación', 'Reconocimientos, perfiles', 'Despacho'],
    ['Aprobación del concepto, del nombre “Atrio” y del nombre de la revista', 'Todo el sitio', 'Socios'],
    ['Preguntas frecuentes y temas permitidos para Atrio', 'Asistente', 'Socios'],
    ['Aviso de verificación de comunicaciones', 'Sección de confianza', 'Socios'],
    ['Dominio de correo del aviso de privacidad (beristainabogados.com vs. beristain-abogados.com)', 'Aviso de privacidad', 'Despacho'],
    ['Proveedores de hosting, IA y correo, y tope mensual de consumo de la IA', 'Operación', 'Despacho'],
], [48, 32, 20]))
a(('pb',))

# ---------------------------------------------------------------- ANEXO A CHECKLIST
a(('h1', 'Anexo A · Lista de verificación final'))
a(('table', ['Verificación', 'Estado', 'Dónde'], [
    ['Todas las vistas solicitadas existen', 'Cumplido', 'Capítulo 6 y prototipo (15 vistas + detalle de artículo)'],
    ['La IA está integrada en el diseño', 'Cumplido', 'Atrio en todas las vistas; capítulo 7'],
    ['Se muestran los estados del chatbot', 'Cumplido', 'Ocho estados; sección 7.2'],
    ['La seguridad se entiende con claridad', 'Cumplido', 'Sección pública no técnica y capítulo 8'],
    ['Los 12 controles están documentados', 'Cumplido', 'Sección 8.3 (protege, implementa, reduce, evidencia)'],
    ['Se incluye la seguridad del chatbot', 'Cumplido', 'Sección 8.4 (8 controles)'],
    ['Plan A es el único plan', 'Cumplido', 'Capítulos 11 y 13'],
    ['Precio fijo total: $60,500 MXN', 'Cumplido', 'Resumen y capítulo 13'],
    ['No se cobran módulos adicionales', 'Cumplido', 'IA y seguridad incluidas; distribución interna'],
    ['Costos recurrentes de terceros identificados', 'Cumplido', 'Sección 13.1'],
    ['Diseño consistente', 'Cumplido', 'Un sistema visual con composición propia por vista'],
    ['Versión móvil', 'Cumplido', 'Vista 14 (siete vistas móviles)'],
    ['Sin datos ficticios del despacho', 'Cumplido', 'Datos públicos; lo demás rotulado como pendiente o demostración'],
    ['Calidad de presentación comercial', 'Cumplido', 'Prototipo, maquetas, diagramas y este documento'],
], [44, 14, 42]))

# ---------------------------------------------------------------- ANEXO
a(('h1', 'Anexo B · Metodología y fuentes'))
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
           'Maquetas: capturas del prototipo navegable v2 a 1440 px (escritorio) y 390 px (móvil).',
           'Imágenes de las maquetas: fotografías del sitio actual del despacho; no se usaron fotografías, textos ni componentes de otras firmas.']))
