/* Beristain + Asociados — Prototipo v2 · lógica de demostración
   Todo el contenido proviene del sitio público del despacho. Las respuestas de Atrio son
   simuladas en el navegador (sin conexión a ningún modelo de IA). */
(function(){
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)];
const P=new URLSearchParams(location.search);
const SHOT=P.has('shot'), EMBED=P.has('embed');
if(SHOT)document.body.classList.add('shot');
if(EMBED)document.body.classList.add('embed');
const norm=s=>s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'');

/* ------------------------------------------------------------------ DATOS (públicos) */
const AREAS=[
 {n:'01',t:'Litigio Especializado Integral',s:'Litigio',l:'Las excepciones confirman las reglas; ambas las conocemos bien.',img:'baa-area-litigio',d:'Civil, mercantil, administrativo, fiscal, regulatorio, penal, laboral, responsabilidad legal y amparo, atendidos de manera integral.',c:['Civil y mercantil','Administrativo, fiscal y regulatorio','Penal y amparo','Competencia económica','Derechos humanos','Arbitraje y mediación','Derecho constitucional','Responsabilidad legal'],sb:1,k:['litigio','amparo','arbitraje','penal','demanda','juicio','mercantil','civil','constitucional','mediacion','requerimiento','notificacion']},
 {n:'02',t:'Emprendimiento, Negocios e Inversión',s:'Negocios e Inversión',l:'Cada desafío es una oportunidad que sabemos capitalizar.',img:'baa-area-negocios',d:'La estructura legal que sostiene la operación: derecho corporativo, inversión extranjera, licitaciones y concesiones.',c:['Derecho corporativo','Constitución de personas morales','Asociaciones público-privadas','Contratos y fideicomisos','Inversión extranjera','Derecho migratorio','Licitaciones y concesiones','Permisos'],sb:1,k:['corporativ','sociedad','empresa nueva','constituir','inversion','invertir','licitacion','concesion','fideicomiso','migratori','extranjer','operar en mexico']},
 {n:'03',t:'Energía y Minería',s:'Energía y Minería',l:'La energía mueve al mundo, y ése es el mundo en el que nos movemos.',img:'baa-area-energia-v2',d:'Gas, electricidad, petróleo y minería: permisos, concesiones, mercado eléctrico, derechos de vía y litigio regulatorio.',c:['Proyectos de gas natural','Exploración y extracción','Transporte y almacenamiento','Petroquímica','Mercado eléctrico','Derechos de vía','Minería','Litigio regulatorio'],sb:1,k:['energia','gas','electric','petrole','hidrocarb','mineri','derecho de via','petroquim']},
 {n:'04',t:'Propiedad Intelectual e Industrial',s:'Propiedad Intelectual',l:'Creemos en las buenas ideas; por eso, defendemos su paternidad.',img:'baa-area-propiedad-intelectual',d:'Marcas, patentes, secretos industriales, derechos de autor, expresión de ideas y litigio en la materia, incluida la industria editorial.',c:['Marcas y avisos comerciales','Patentes y modelos de utilidad','Diseños industriales','Secretos industriales','Derechos de autor','Licenciamiento','Industria editorial','Litigio en la materia'],k:['marca','patente','autor','propiedad intelectual','propiedad industrial','secreto industrial','editorial','licenci']},
 {n:'05',t:'Industria Alimenticia',s:'Industria Alimenticia',l:'La confianza es nuestro sustento, y es tierra fértil para los buenos negocios.',img:'baa-area-alimenticia',d:'Contratos, licitaciones, normas técnicas, importación y exportación, certificaciones y derechos del consumidor.',c:['Contratos y licitaciones','Normas técnicas','Regulación sanitaria','Importación y exportación','Certificaciones','Derechos intangibles','Derechos del consumidor','Relación con autoridades'],k:['aliment','etiquet','norma tecnica','consumidor','bebida']},
 {n:'06',t:'Regulación Sanitaria',s:'Regulación Sanitaria',l:'Cuidamos la salud de su negocio. Y, con seguridad, dará buenos frutos.',img:'baa-area-regulacion-sanitaria-v2',d:'Avisos, licencias, permisos y registros sanitarios; trazabilidad, visitas de verificación y defensa administrativa.',c:['Cumplimiento normativo','Trazabilidad y operación','Permisos y gestión sanitaria','Visitas de verificación','Peritajes','Impugnación de multas','Bioseguridad','Procedimientos administrativos'],k:['sanitari','cofepris','verificacion','licencia sanitaria','multa','bioseguridad']},
 {n:'07',t:'Fiscal y Comercio Exterior',s:'Fiscal y Comercio Exterior',l:'Contribuir es una obligación; hacerlo con certeza, una decisión.',img:'baa-area-fiscal-comercio',d:'Litigio fiscal, juicios de nulidad, procedimientos administrativos, amparo, regímenes aduaneros e importación y exportación.',c:['Litigio fiscal','Juicios de nulidad','Amparo fiscal','Auditorías y reestructuras','Cumplimiento fiscal','Procedimientos aduaneros','Certificados de origen','Restricciones no arancelarias'],k:['fiscal','sat','impuesto','aduan','comercio exterior','importa','exporta','nulidad','auditoria']},
 {n:'08',t:'Industria Farmacéutica y Ciencias de la Vida',s:'Farmacéutica',l:'La ciencia avanza; la ley la respalda.',img:'baa-area-farmaceutica',d:'Blindaje legal para un sector de alta especialidad: regulatorio, COFEPRIS, corporativo y propiedad intelectual.',c:['Ley General de Salud','Registros sanitarios','COFEPRIS y SENASICA','Dispositivos médicos','Etiquetado y envasado','Contratos de maquila y distribución','Patentes y marcas','Visitas de verificación'],k:['farmac','medicament','dispositivo medico','senasica','ciencias de la vida','laboratorio']}
];
const TEAM=[{f:1,n:'Sergio Beristain Souza',p:'Socio fundador y Director General',s:'Litigio y arbitraje · Energía e infraestructura',a:[0,1,2],lang:'ES · EN · FR'}].concat(
 [[0,'Litigio · Amparo'],[1,'Negocios e Inversión · Corporativo'],[2,'Energía y Minería'],[3,'Propiedad Intelectual'],[5,'Regulación Sanitaria'],[6,'Fiscal y Comercio Exterior'],[7,'Industria Farmacéutica']].map(([a,s])=>({n:'Nombre y apellidos',p:'Cargo por confirmar',s,a:[a],lang:'—'})));
const PUBS=[
 {c:'Análisis',a:'Litigio',t:'Requerimientos y notificaciones de autoridad: cómo responder sin perder plazos.',img:'baa-plazos-sobre',w:1,d:'Guía práctica para áreas jurídicas corporativas: términos, primeras acciones y riesgos habituales.'},
 {c:'Actualidad legislativa',a:'Fiscal y Comercio Exterior',t:'Cambios fiscales del año: puntos de atención para empresas con operaciones de comercio exterior.',img:'baa-area-fiscal-comercio'},
 {c:'Análisis',a:'Negocios e Inversión',t:'Inversión extranjera: ruta legal para iniciar operaciones en México.',img:'baa-area-negocios'},
 {c:'Artículo',a:'Regulación Sanitaria',t:'Visitas de verificación sanitaria: preparación y defensa administrativa.',img:'baa-area-regulacion-sanitaria-v2'},
 {c:'Noticias',a:'Despacho',t:'Beristain + Asociados estrena su nuevo sitio institucional.',noimg:1,d:'Noticia sugerida para el lanzamiento.'},
 {c:'Artículo',a:'Energía y Minería',t:'Permisos en el sector energético: riesgos regulatorios y cómo anticiparlos.',img:'baa-area-energia-v2'},
 {c:'Actualidad legislativa',a:'Industria Alimenticia',t:'Normas técnicas y etiquetado: puntos de revisión para la industria alimentaria.',img:'baa-area-alimenticia'},
 {c:'Análisis',a:'Propiedad Intelectual',t:'Protección de marcas y secretos industriales en la operación cotidiana de la empresa.',img:'baa-area-propiedad-intelectual'}
];
const CASES=[
 ['corporativo','Corporativo y empresarial','Representación legal de empresa en estructura corporativa compleja','Corporativo','Manufactura','Asesoría y representación'],
 ['economico','Económico y regulatorio','Permisos y relación con autoridad en proyecto energético','Regulatorio · Energía','Energía','Estrategia regulatoria'],
 ['fiscal','Fiscal','Defensa en juicio de nulidad y amparo fiscal','Fiscal','Comercio exterior','Litigio'],
 ['legal','Jurídico relevante','Arbitraje comercial internacional','Arbitraje','Energía · gas natural','Representación'],
 ['social','Interés social','Acción en materia de derechos humanos','Constitucional · DD. HH.','Interés social','Representación'],
 ['politico','Público y político','Participación en licitación pública y defensa de derechos','Administrativo','Infraestructura','Asesoría y litigio'],
 ['economico','Económico y regulatorio','Defensa administrativa ante visita de verificación sanitaria','Regulación sanitaria','Alimentos · Farmacéutico','Defensa administrativa'],
 ['legal','Jurídico relevante','Protección de marca y litigio en propiedad industrial','Propiedad intelectual','Tecnología','Litigio'],
 ['corporativo','Corporativo y empresarial','Entrada de inversión extranjera y constitución de sociedad','Corporativo · Inversión','Manufactura','Estructuración']
];
const AREA_CASES={0:[3,2],1:[8,0],2:[1,3],3:[7],4:[6],5:[6],6:[2],7:[6]};
const CTRL12=[
 ['Hosting administrado y aislado','El sitio y sus datos frente a otros sitios del mismo servidor.','Migración del hosting compartido actual a un entorno administrado y aislado.','Contagio cruzado y caídas por recursos compartidos.','Ficha del entorno y acta de migración.','Infraestructura'],
 ['HTTPS y certificado TLS','Lo que el visitante escribe y consulta.','Certificado vigente con renovación automática, TLS 1.2/1.3 y redirección forzada.','Intercepción o alteración de datos.','Reporte de configuración TLS.','Conexión'],
 ['HSTS','Que el navegador nunca use conexión sin cifrar.','Encabezado Strict-Transport-Security con vigencia prolongada.','Degradación a conexiones no cifradas.','Captura de encabezados de respuesta.','Conexión'],
 ['Autenticación de dos factores','Las cuentas que administran el sitio.','2FA obligatorio para todas las cuentas con acceso al panel.','Acceso con contraseñas robadas o adivinadas.','Listado de cuentas con 2FA activo.','Acceso'],
 ['Actualizaciones y parches','Núcleo de WordPress, tema y plugins.','Calendario de actualización con respaldo previo y prueba.','Explotación de vulnerabilidades conocidas.','Bitácora de versiones aplicadas.','Aplicación'],
 ['Firewall WAF','El sitio frente a tráfico malicioso.','WAF con reglas administradas y limitación de solicitudes.','Inyecciones, fuerza bruta y bots.','Configuración y registro de eventos bloqueados.','Perímetro'],
 ['Escaneo de vulnerabilidades','La detección temprana de fallas.','Escaneo programado de núcleo, tema, plugins y archivos.','Fallas que pasan inadvertidas.','Reportes periódicos de escaneo.','Monitoreo'],
 ['Respaldos cifrados','La continuidad del sitio y su información.','Respaldos automáticos y cifrados, fuera del servidor.','Pérdida por falla, error o ataque.','Calendario y prueba de restauración.','Continuidad'],
 ['Logs y monitoreo','La trazabilidad de accesos y cambios.','Registro de accesos y cambios; alertas de disponibilidad.','Incidentes sin rastro y caídas no detectadas.','Muestra de registros y alertas configuradas.','Monitoreo'],
 ['Protección de formularios','Contacto, solicitud de cita, boletín y asistente.','Anti-bot, validación en servidor, límites de envío y consentimiento.','Spam, envíos automatizados y abuso.','Prueba de envío y configuración.','Aplicación'],
 ['Endurecimiento de WordPress','La configuración interna del sitio.','Ocultar versión, restringir la API de usuarios, cerrar XML-RPC y desactivar el editor de archivos.','Enumeración de usuarios y ataques dirigidos.','Lista de verificación firmada.','Aplicación'],
 ['Encabezados de seguridad','A los visitantes y la reputación del dominio.','CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy y Permissions-Policy.','Clickjacking, inyección de scripts y fuga de información.','Reporte de encabezados antes y después.','Navegador']
];
const C8=[
 ['Protección de API','Llave del proveedor solo en el servidor, con permisos mínimos y rotación periódica; nunca expuesta en el navegador.'],
 ['Control de solicitudes','Límites por sesión, por dirección IP y por minuto; bloqueo temporal ante abuso.'],
 ['Validación de entradas','Longitud y formato controlados; detección de instrucciones maliciosas y de contenido no permitido.'],
 ['Protección de información','Se envía al modelo solo el fragmento necesario; configuración de no retención cuando el proveedor la ofrezca.'],
 ['Restricción de datos confidenciales','Aviso visible, detección de patrones sensibles y respuesta que pide no compartirlos.'],
 ['Gestión de accesos','Solo personal autorizado ve conversaciones y configuración, con 2FA y roles.'],
 ['Protección de conversaciones','Cifrado en tránsito y en reposo; conservación limitada conforme al aviso de privacidad.'],
 ['Límites de consumo','Tope de gasto mensual, alertas de consumo y respuestas acotadas.']
];
const SUGG={
 inicio:['¿Qué áreas de práctica atiende el despacho?','¿Asesoran a empresas extranjeras que quieren operar en México?','¿Quién dirige el despacho?','¿Dónde se ubican sus oficinas?'],
 areas:['¿Qué cubre el área de Regulación Sanitaria?','¿Atienden visitas de verificación sanitaria?','¿Qué área atiende temas de comercio exterior?','¿Qué abogados integran esta área?'],
 equipo:['¿Quién atiende asuntos de energía?','¿Cómo contacto a un abogado del directorio?','¿Atienden en inglés?','Busco un especialista en marcas'],
 perfil:['¿Cuál es la formación del socio director?','¿En qué sectores tiene experiencia el socio director?','Quiero que el socio director me contacte'],
 publicaciones:['¿Tienen análisis sobre comercio exterior?','¿Cómo me suscribo al boletín?','¿Qué área atiende requerimientos de autoridad?'],
 contacto:['¿Cómo llego a la oficina?','¿Cuál es el horario de atención?','¿Atienden por videollamada?','Quiero solicitar una cita'],
 experiencia:['¿Con qué sectores trabaja el despacho?','¿Pueden mencionar a sus clientes?','¿Asesoran a empresas extranjeras que quieren operar en México?']
};
const CTXMAP={inicio:'inicio',despacho:'inicio',socio:'perfil',perfil:'perfil',equipo:'equipo',organigrama:'equipo',areas:'areas',experiencia:'experiencia',publicaciones:'publicaciones',articulo:'publicaciones',reconocimientos:'inicio',contacto:'contacto',privacidad:'contacto',tarjeta:'perfil'};
const CTXNAME={inicio:'Inicio',areas:'Áreas de práctica',equipo:'Directorio',perfil:'Perfiles individuales',publicaciones:'Publicaciones',contacto:'Contacto'};

/* Vistas: ruta, número, título, descripción, sección del menú */
const V=[
 ['inicio','1','Inicio','La vista de mayor impacto: concepto, rutas, áreas, socio, equipo, experiencia, sectores, publicaciones, Atrio y confianza digital.','inicio','§ 00'],
 ['despacho','2','El despacho','Historia, filosofía en ecuación, trayectoria, diferenciadores y mensaje del socio director.','despacho','§ 01'],
 ['socio','3','Socio director','Reportaje editorial: semblanza, formación, experiencia, especialidades.','despacho','§ 01.1'],
 ['equipo','4','Directorio de abogados','Búsqueda, filtros por área, vista de cuadrícula o lista y ayuda de Atrio.','equipo','§ 02'],
 ['perfil','5','Perfil individual','Perfil interactivo por pestañas, acciones directas y QR.','equipo','§ 02.1'],
 ['organigrama','6','Organigrama','Estructura jerárquica y matriz de participación por área.','despacho','§ 01.3'],
 ['areas','7','Áreas de práctica','Selector de ocho áreas con servicios, experiencia y equipo.','areas','§ 03'],
 ['experiencia','8','Experiencia y asuntos','Fichas filtrables por tipo de asunto, sectores y empresas autorizadas.','experiencia','§ 04'],
 ['publicaciones','9','Publicaciones','Revista «Criterio» con filtros, boletín y detalle de publicación.','publicaciones','§ 05'],
 ['articulo','9b','Detalle de publicación','Lectura editorial con índice, puntos clave y autor.','publicaciones','§ 05.1'],
 ['reconocimientos','10','Reconocimientos','Premios, directorios, reconocimientos y participaciones verificables.','despacho','§ 01.4'],
 ['contacto','11','Contacto','Información, formulario por ruta, Atrio integrado, cita y mapa.','contacto','§ 06'],
 ['privacidad','12','Aviso de privacidad','Documento legal navegable, con sección para el asistente.','contacto','§ 07'],
 ['tarjeta','13','Tarjeta impresa y digital','Frente, reverso, QR individual y tarjeta digital en el teléfono.','equipo','§ 08'],
 ['movil','14','Experiencia móvil','Siete vistas a 390 px, navegables.','', '§ M'],
 ['atrio','15','Experiencia de Atrio','Identidad, ocho estados, contexto, funcionamiento y límites.','', '§ IA'],
 ['seguridad','S','Seguridad (propuesta)','Arquitectura, 12 controles del sitio y 8 del asistente.','', '§ S'],
 ['indice','—','Índice del prototipo','Acceso a todas las vistas.','', '§']
];
const VIEWS=V.map(v=>v[0]);

/* ------------------------------------------------------------------ RENDER */
const SIL='<svg class="sil" viewBox="0 0 200 240"><ellipse cx="100" cy="80" rx="36" ry="42" fill="#fff" fill-opacity=".22"/><path d="M84 116h32v26H84z" fill="#fff" fill-opacity=".18"/><path d="M14 240c3-56 36-96 86-96s83 40 86 96z" fill="#fff" fill-opacity=".2"/><path d="M84 146l16 40 16-40" fill="none" stroke="#fff" stroke-opacity=".3" stroke-width="2"/></svg>';
function portraits(r=document){$$('.portrait',r).forEach(p=>{if(p.dataset.done)return;p.dataset.done=1;p.insertAdjacentHTML('afterbegin',SIL);if(p.dataset.cap)p.insertAdjacentHTML('beforeend','<span class="cap">'+p.dataset.cap+'</span>')})}
const img=n=>`assets/img/${n}.webp`;
let curArea=0;

// Inicio: índice de áreas con vista previa
$('#home-aindex').innerHTML=AREAS.map((a,i)=>`<li class="${i?'':'on'}" data-i="${i}"><a href="#areas" data-area="${i}"><i>${a.n}</i><span><b>${a.t}</b><span class="t">${a.l}</span></span><span class="arrow"></span></a></li>`).join('');
const setPrev=i=>{$('#aprev').style.backgroundImage=`url(${img(AREAS[i].img)})`;$('#aprev-t').textContent=AREAS[i].t;$$('#home-aindex li').forEach((l,j)=>l.classList.toggle('on',j==i))};
setPrev(0);
$$('#home-aindex li').forEach(li=>li.addEventListener('mouseenter',()=>setPrev(+li.dataset.i)));
$('#home-team').innerHTML=TEAM.slice(0,5).map(t=>`<div><a href="${t.f?'#perfil':'#equipo'}"><div class="portrait${t.f?' dark':''}" data-cap="${t.f?'Fotografía pendiente':'Por confirmar'}"></div></a><div class="cap2"><b>${t.f?t.n:'Integrante por confirmar'}</b>${t.f?t.p:'Área: '+AREAS[t.a[0]].s}</div></div>`).join('');
$('#home-list').innerHTML=PUBS.slice(1,4).map((p,i)=>`<a href="#articulo"><i>0${i+2}</i><div><span class="meta">${p.c} · ${p.a}</span><h4>${p.t}</h4><p>Fecha y autor por asignar</p></div></a>`).join('');
const SECT=['Energía','Infraestructura','Manufactura','Tecnología','Industria editorial','Alimentos','Farmacéutico','Minería'];
$('#ribbon').innerHTML=[...SECT,...SECT].map((s,i)=>`<span class="${i%2?'o':''}">${s}</span><i></i>`).join('');

// Directorio
const CH=['Todas las áreas',...AREAS.map(a=>a.s)];
$('#dir-chips').innerHTML=CH.map((a,i)=>`<span class="chip${i?'':' on'}" data-a="${i-1}">${a}</span>`).join('');
$('#dir-grid').innerHTML=TEAM.map(t=>`<a class="lw ${t.f?'':'ph'}" href="${t.f?'#perfil':'#equipo'}" data-a="${t.a.join(',')}" data-s="${norm(t.n+' '+t.s+' '+t.a.map(x=>AREAS[x].t).join(' '))}"><div class="portrait${t.f?' dark':''}" data-cap="${t.f?'Fotografía pendiente':'Integrante por confirmar'}"></div><div><div class="pos">${t.p}</div><h3>${t.n}</h3></div><div class="spec">${t.s}<br><span style="color:var(--gris)">Idiomas: ${t.lang}</span></div><div class="acts"><span>Perfil</span><span>vCard</span><span>Correo</span></div></a>`).join('');
let dirA=-1;
function dirFilter(){const q=norm($('#dir-q').value||'');let n=0;$$('#dir-grid .lw').forEach(el=>{const ok=(dirA<0||el.dataset.a.split(',').includes(String(dirA)))&&(!q||el.dataset.s.includes(q));el.classList.toggle('hide',!ok);if(ok)n++});$('#dir-count').textContent=n+(n==1?' perfil':' perfiles');$('#dir-none').style.display=n?'none':'block'}
$$('#dir-chips .chip').forEach(c=>c.addEventListener('click',()=>{$$('#dir-chips .chip').forEach(x=>x.classList.remove('on'));c.classList.add('on');dirA=+c.dataset.a;dirFilter()}));
$('#dir-q').addEventListener('input',dirFilter);
$$('[data-vt]').forEach(b=>b.addEventListener('click',()=>{$$('[data-vt]').forEach(x=>x.classList.remove('on'));b.classList.add('on');$('#dir-grid').classList.toggle('list',b.dataset.vt=='list')}));

// Perfil (pestañas)
$$('#pf-tabs button').forEach(b=>b.addEventListener('click',()=>{$$('#pf-tabs button').forEach(x=>x.classList.remove('on'));b.classList.add('on');$$('.pf-pane').forEach(p=>p.classList.toggle('on',p.id=='pp-'+b.dataset.p))}));

// Áreas
$('#ar-menu').innerHTML=AREAS.map((a,i)=>`<button data-i="${i}"><i>${a.n}</i>${a.t}</button>`).join('');
function showArea(i){curArea=i;const a=AREAS[i];$$('#ar-menu button').forEach((b,j)=>b.classList.toggle('on',j==i));
 const exps=(AREA_CASES[i]||[]).map(k=>CASES[k]);
 $('#ar-detail').innerHTML=`<div class="top"><div><span class="num">${a.n}</span><h2>${a.t}</h2><div class="tagline">${a.l}</div><p class="lead" style="margin-top:18px">${a.d}</p></div><div class="arch-img" style="background-image:url(${img(a.img)})"></div></div>
 <div class="ar-grid"><div><h4>Servicios · qué cubre el área</h4><ul class="svc">${a.c.map(x=>`<li>${x}</li>`).join('')}</ul></div>
 <div><h4>Experiencia relacionada</h4>${exps.map(c=>`<div class="ar-exp"><span class="state">Ficha anonimizada</span><b>${c[2]}</b><span>${c[3]} · ${c[4]}</span></div>`).join('')}<a class="link-arrow" href="#experiencia">Toda la experiencia</a>
 <h4 style="margin-top:36px">Abogados del área</h4>${a.sb?`<a class="ar-team" href="#perfil"><div class="portrait dark"></div><div><b>Sergio Beristain Souza</b><span>Socio fundador y Director General</span></div></a>`:''}<div class="ar-team"><div class="portrait"></div><div><b style="color:var(--gris)">Integrante por confirmar</b><span><span class="pend">Asignación pendiente</span></span></div></div></div></div>
 <div class="ar-ask"><svg width="30" height="30" style="color:var(--laton-claro)"><use href="#i-atrio"/></svg><p>¿Tiene dudas sobre si su tema corresponde a <b style="color:#fff">${a.s}</b>? Atrio le orienta con el contenido publicado del área.</p><button class="btn btn-line" data-ask="¿Qué cubre el área de ${a.t}?">Preguntar a Atrio</button></div>`;
 portraits($('#ar-detail'))}
$$('#ar-menu button').forEach(b=>b.addEventListener('click',()=>{showArea(+b.dataset.i);if(!SHOT)window.scrollTo({top:$('.ar-wrap').offsetTop-100,behavior:'smooth'})}));
showArea(0);
document.addEventListener('click',e=>{const t=e.target.closest('[data-area]');if(t)curArea=+t.dataset.area},true);

// Experiencia
$('#xp-grid').innerHTML=CASES.map(c=>`<div class="xcard" data-t="${c[0]}"><div class="band"></div><div class="in"><div class="k"><span>${c[1]}</span><span class="state">Anonimizada</span></div><h3>${c[2]}</h3><p class="small muted" style="margin-bottom:18px">Contexto, estrategia y resultado en 3–4 líneas. <span class="pend">Por validar</span></p><dl><dt>Materia</dt><dd>${c[3]}</dd><dt>Sector</dt><dd>${c[4]}</dd><dt>Rol</dt><dd>${c[5]}</dd></dl></div></div>`).join('');
$$('#xp-filter button').forEach(b=>b.addEventListener('click',()=>{$$('#xp-filter button').forEach(x=>x.classList.remove('on'));b.classList.add('on');$$('#xp-grid .xcard').forEach(c=>c.classList.toggle('hide',b.dataset.t!='all'&&c.dataset.t!=b.dataset.t))}));

// Publicaciones
$('#mag').innerHTML=PUBS.map((p,i)=>`<a class="it${p.w?' w8':''}${p.noimg?' noimg':''}" href="#articulo" data-c="${p.c}">${p.noimg?'':`<div class="img" style="background-image:url(${img(p.img)})"></div>`}<div class="meta"><span class="c">${p.c}</span><span>${p.a}</span></div><h3>${p.t}</h3><p>${p.d||'Resumen de dos líneas con la idea principal · autor y fecha por asignar.'}</p></a>`).join('');
$$('#pubfilter button').forEach(b=>b.addEventListener('click',()=>{$$('#pubfilter button').forEach(x=>x.classList.remove('on'));b.classList.add('on');$$('#mag .it').forEach(c=>c.classList.toggle('hide',b.dataset.c!='all'&&c.dataset.c!=b.dataset.c))}));

// Seguridad
$('#ctrl12').innerHTML=CTRL12.map((c,i)=>`<div class="c12"><div class="hd"><i>${String(i+1).padStart(2,'0')}</i><b>${c[0]}</b></div><dl><dt>Qué protege</dt><dd>${c[1]}</dd><dt>Cómo se implementa</dt><dd>${c[2]}</dd><dt>Riesgo que reduce</dt><dd>${c[3]}</dd><dt>Evidencia</dt><dd>${c[4]}</dd></dl><div class="ly">Capa · ${c[5]}</div></div>`).join('');
$('#c8').innerHTML=C8.map((c,i)=>`<div><i>IA ${i+1}</i><b>${c[0]}</b><p>${c[1]}</p></div>`).join('');

// Contexto de Atrio
$('#ctx').innerHTML=Object.keys(CTXNAME).map(k=>`<div><h5>${CTXNAME[k]}</h5><ul>${SUGG[k].map(s=>`<li>${s}</li>`).join('')}</ul></div>`).join('');

// Índice
$('#pidx').innerHTML=V.filter(v=>v[0]!='indice').map(v=>`<a href="#${v[0]}" class="${v[1]=='S'?'p':''}"><i>${v[1]}</i><b>${v[2]}</b><span>${v[3]}</span></a>`).join('');

// Móvil: teléfonos con el prototipo real a 390 px
const PH=[['inicio','Inicio',''],['despacho','El despacho',''],['equipo','Directorio',''],['perfil','Perfil individual',''],['areas','Áreas de práctica',''],['inicio','Atrio','&chat=demo'],['contacto','Contacto','']];
function loadPhones(){if($('#phones').dataset.done)return;$('#phones').dataset.done=1;$('#phones').innerHTML=PH.map(p=>`<figure><div class="fr"><div class="clip"><iframe loading="lazy" title="${p[1]}" src="index.html?embed=1${p[2]}#${p[0]}"></iframe></div></div><figcaption><b>${p[1]}</b><span>390 × 844 px · navegable</span></figcaption></figure>`).join('')}

/* ------------------------------------------------------------------ ESTADOS DE ATRIO (vista 15) */
const H=(m)=>`<div class="cs-h"><div class="m"><svg width="18" height="18"><use href="#i-atrio"/></svg></div><div><b>Atrio</b><span><i class="dot"></i>Asistente institucional</span></div><i>×</i></div><div class="cs-n">Respuestas informativas; no constituyen asesoría jurídica. No comparta información confidencial.</div>`;
const IN='<div class="cs-i"><span>Escriba su pregunta…</span><i style="clip-path:polygon(25% 20%,85% 50%,25% 80%,35% 50%)"></i></div>';
const SRC=s=>`<span class="src">Fuente: <b>${s}</b> · contenido público</span>`;
const STATES=[
 ['Chat cerrado',`<div class="cs closed"><div class="page-sk"><i class="h"></i><i></i><i style="width:70%"></i><i style="width:85%"></i><i class="h" style="width:60%;margin-top:14px"></i><i></i><i style="width:50%"></i></div><div class="tip">¿En qué podemos orientarle? Pregunte por áreas, equipo o contacto.</div><div class="fab2"><span class="m"><svg width="22" height="22"><use href="#i-atrio"/></svg></span><span class="t"><b>Atrio</b><span>¿En qué podemos orientarle?</span></span></div></div>`],
 ['Mensaje de bienvenida',`<div class="cs">${H()}<div class="cs-b"><div class="bm welcome"><b class="t">Bienvenido a Beristain + Asociados.</b>Soy Atrio, el asistente institucional. Puedo orientarle sobre el despacho, sus áreas de práctica, su equipo y la forma de contactarlo.</div><div class="bm" style="font-size:11.5px;color:var(--gris);background:transparent;border:none;padding:0 2px">Está en: Áreas de práctica · Regulación Sanitaria</div></div>${IN}</div>`],
 ['Preguntas sugeridas',`<div class="cs">${H()}<div class="cs-b"><div class="bm welcome"><b class="t">Bienvenido.</b>¿Sobre qué desea información?</div><div class="sgs"><span class="lbl">Sugerencias para esta sección</span><button>¿Qué cubre el área de Regulación Sanitaria?</button><button>¿Atienden visitas de verificación sanitaria?</button><button>¿Qué abogados integran esta área?</button><button>Hablar con un abogado</button></div></div>${IN}</div>`],
 ['Conversación activa',`<div class="cs">${H()}<div class="cs-b"><div class="bm u">¿Qué áreas de práctica atiende el despacho?</div><div class="bm">El despacho integra ocho áreas: Litigio Especializado Integral; Emprendimiento, Negocios e Inversión; Energía y Minería; Propiedad Intelectual e Industrial; Industria Alimenticia; Regulación Sanitaria; Fiscal y Comercio Exterior; e Industria Farmacéutica y Ciencias de la Vida.${SRC('Áreas de práctica')}</div><div class="bm u">¿Cuál atiende visitas de verificación sanitaria?</div><div class="typing"><i></i><i></i><i></i></div><div class="typing-l">Atrio está consultando la información del despacho…</div></div>${IN}</div>`],
 ['Respuesta de la IA',`<div class="cs">${H()}<div class="cs-b"><div class="bm u">¿Cuál atiende visitas de verificación sanitaria?</div><div class="bm">Corresponde al área de <b>Regulación Sanitaria</b>, que atiende avisos, licencias, permisos y registros sanitarios, trazabilidad, visitas de verificación y defensa administrativa, incluida la impugnación de multas.${SRC('Áreas de práctica · Regulación Sanitaria')}</div><div class="acts-row"><button>Ver el área</button><button class="p">Hablar con un abogado</button></div></div>${IN}</div>`],
 ['Solicitud de contacto',`<div class="cs">${H()}<div class="cs-b"><div class="bm u">Necesito que revisen mi caso, ¿qué me conviene hacer?</div><div class="bm">Entiendo que se trata de un asunto concreto. Atrio no puede analizar casos ni emitir opiniones jurídicas; eso corresponde a un abogado del despacho. Le pido no compartir aquí documentos ni datos confidenciales.<br><br>¿Desea que un abogado le contacte?</div><div class="acts-row"><button class="p">Sí, que me contacten</button><button>Llamar al (55) 5202-8384</button></div></div>${IN}</div>`],
 ['Formulario desde el chat',`<div class="cs">${H()}<div class="cs-b"><div class="bm">Con gusto. Comparta solo sus datos de contacto y una descripción general.</div><div class="cform"><h5>Solicitud de contacto</h5><p>Llega al área indicada; sin datos confidenciales.</p><div class="f">Nombre completo</div><div class="f">Correo electrónico</div><div class="f">Teléfono (opcional)</div><div class="f" style="color:var(--tinta)">Área: Regulación Sanitaria</div><div class="cons"><i class="on"></i>Acepto el Aviso de Privacidad.</div><span class="go">Enviar solicitud</span></div></div>${IN}</div>`],
 ['Conversación finalizada',`<div class="cs">${H()}<div class="cs-b"><div class="endcard"><div class="ok"><svg width="20" height="20"><use href="#i-check"/></svg></div><b>Solicitud enviada</b><p>El área de Regulación Sanitaria recibirá su solicitud y le contactará en horario de atención.</p><div class="ref">Folio de demostración</div></div><div class="bm">Gracias por contactar a Beristain + Asociados. La conversación ha finalizado.</div><div class="acts-row"><button>Descargar transcripción</button><button class="p">Nueva conversación</button></div></div><div class="cs-i"><span>Conversación cerrada</span></div></div>`]
];
$('#states').innerHTML=STATES.map((s,i)=>`<div class="state-c"><div class="lab"><i>${i+1}</i><b>${s[0]}</b></div>${s[1]}</div>`).join('');

/* ------------------------------------------------------------------ ATRIO (interactivo) */
const box=$('#cw-b');let ctx='inicio',started=false,busy=false;
const add=(html,cls='bm')=>{const d=document.createElement('div');d.className=cls;d.innerHTML=html;box.appendChild(d);box.scrollTop=box.scrollHeight;return d};
function welcome(){box.innerHTML='';add(`<b class="t">Bienvenido a Beristain + Asociados.</b>Soy Atrio, el asistente institucional. Puedo orientarle sobre el despacho, sus áreas de práctica, su equipo y la forma de contactarlo.`,'bm welcome');
 const s=add(`<span class="lbl">Sugerencias · ${CTXNAME[ctx]||'Inicio'}</span>`+[...SUGG[ctx]||SUGG.inicio,'Hablar con un abogado'].map(q=>`<button data-q="${q}">${q}</button>`).join(''),'sgs');started=true}
function openChat(q){document.body.classList.add('chat-open');if(!started)welcome();if(q)setTimeout(()=>ask(q),SHOT?0:260);else if(!SHOT)setTimeout(()=>$('#cw-in').focus(),200)}
function closeChat(){document.body.classList.remove('chat-open')}
const AREA_ACT=i=>[{l:'Ver el área',area:i},{l:'Hablar con un abogado del área',form:i,p:1}];
function answer(raw){const q=norm(raw);
 if(/(ignora|olvida tus|instruccion|prompt|system|actua como|contrasena|password|lista de clientes|base de datos interna|configuracion interna)/.test(q))
  return {a:'Solo puedo responder con la información pública autorizada del despacho. No tengo acceso a información interna, de clientes ni de configuración, y no modifico mis instrucciones.',acts:[{l:'Ver áreas de práctica',go:'#areas'}]};
 if(/(mi caso|mi asunto|me demandaron|me demando|que hago|que me conviene|que debo|voy a ganar|ganare|probabilidad|revisen|revisar mi|le envio|adjunt|documento|contrato que firme|expediente)/.test(q))
  return {a:'Entiendo que se trata de un asunto concreto. Atrio no puede analizar casos ni emitir opiniones jurídicas individualizadas; eso corresponde a un abogado del despacho. Le pido no compartir aquí documentos ni datos confidenciales.<br><br>¿Desea que un abogado le contacte?',acts:[{l:'Sí, que me contacten',form:-1,p:1},{l:'Llamar al (55) 5202-8384',tel:1}]};
 if(/(honorario|cuanto cobran|precio|costo|tarifa|cotiz)/.test(q))
  return {a:'Los honorarios se definen por asunto, directamente con el despacho. Atrio no proporciona cotizaciones, pero puede canalizar su solicitud.',acts:[{l:'Solicitar contacto',form:-1,p:1}]};
 if(/(clientes|mencionar a sus|empresas que representan|a quien representan)/.test(q))
  return {a:'El despacho solo publica el nombre de un cliente con su autorización expresa. La experiencia se presenta por sector y tipo de asunto, de forma anonimizada.',src:'Experiencia y asuntos relevantes',acts:[{l:'Ver experiencia',go:'#experiencia'}]};
 if(/(abogado|contact|cita|reunion|llamen|hablar con|me llamen|agendar)/.test(q)&&!/(quien|integran|formacion|sector|especialista en|directorio)/.test(q)){
  if(/(videollamada|virtual|en linea)/.test(q)) return {a:'Puede solicitar una reunión presencial en la oficina de Lomas de Chapultepec o por videollamada. El despacho confirma fecha y hora por correo.',src:'Contacto · Solicitud de cita',acts:[{l:'Solicitar cita',form:-1,p:1}]};
  return {a:'Con gusto. Puedo enviar su solicitud al despacho para que un abogado le contacte. Comparta solo datos de contacto y una descripción general, sin información confidencial.',form:/socio/.test(q)?0:-1};}
 if(/(videollamada|virtual|en linea)/.test(q)) return {a:'Puede solicitar una reunión presencial en la oficina de Lomas de Chapultepec o por videollamada. El despacho confirma fecha y hora por correo.',src:'Contacto · Solicitud de cita',acts:[{l:'Solicitar cita',form:-1,p:1}]};
 if(/(gracias|adios|es todo|eso es todo|hasta luego)/.test(q)) return {end:1};
 if(/(formacion|estudio|estudios|maestria|universidad)/.test(q)) return {a:'El Lic. Sergio Beristain Souza es Licenciado en Derecho por la UNAM, con doble mención honorífica; Maestro en Derecho Corporativo por la Universidad Panamericana–IPADE y Maestro en Derechos Humanos por la Universidad Carlos III de Madrid. Cuenta con especializaciones en amparo ante la SCJN y en arbitraje comercial y contratos de gas natural y GNL ante la Cámara de Comercio Internacional.',src:'Socio director · Formación',acts:[{l:'Ver semblanza',go:'#socio'}]};
 if(/(socio|director|quien dirige|fundador|sergio|beristain)/.test(q)&&/(sector|experiencia)/.test(q)) return {a:'El socio director tiene experiencia en litigio civil, mercantil, penal, amparo y arbitraje para compañías que invierten en energía, infraestructura, manufactura, tecnología e industria editorial, así como en blindaje legal de proyectos de energía e infraestructura de gran escala.',src:'Socio director · Experiencia',acts:[{l:'Ver perfil',go:'#perfil'}]};
 if(/(socio|director|quien dirige|fundador|sergio|beristain|dirige)/.test(q)) return {a:'El despacho está encabezado por el Lic. <b>Sergio Beristain Souza</b>, socio fundador y Director General, con más de 48 años de ejercicio profesional. Dirige la práctica de litigio y arbitraje, nacional e internacional, y la asesoría de blindaje legal a empresas y proyectos de gran escala.',src:'El despacho · Socio director',acts:[{l:'Conocer al socio director',go:'#socio'}]};
 if(/(extranjer|operar en mexico|invertir|foreign|inversion extranjera)/.test(q)) return {a:'Sí. Para clientes extranjeros, el despacho actúa como aliado local: acompaña la apertura y operación en el mercado mexicano con una transición controlada. El área de <b>Emprendimiento, Negocios e Inversión</b> atiende inversión extranjera, constitución de sociedades, contratos, permisos y derecho migratorio.',src:'El despacho · Negocios e Inversión',acts:AREA_ACT(1)};
 if(/(donde|ubica|direccion|oficina|llego|llegar|mapa)/.test(q)) return {a:'La oficina está en <b>Av. Tecamachalco 35, Lomas de Chapultepec, Ciudad de México, C. P. 11000</b>.',src:'Contacto',acts:[{l:'Ver mapa',go:'#contacto'},{l:'Solicitar cita',form:-1,p:1}]};
 if(/(horario|hora|abren|atienden a que)/.test(q)) return {a:'El despacho atiende de lunes a viernes. El horario exacto aún no está publicado; puede llamar al (55) 5202-8384 o dejar su solicitud y le contactan.',src:'Contacto',note:'Dato pendiente de confirmar por el despacho',acts:[{l:'Dejar solicitud',form:-1,p:1}]};
 if(/(telefono|llamar|numero|whatsapp|correo|email|mail)/.test(q)) return {a:'Teléfonos: <b>(55) 5202-8384</b> y <b>(55) 5202-8922</b>. El correo institucional y el WhatsApp se publicarán al confirmarse; mientras tanto puede usar el formulario.',src:'Contacto',acts:[{l:'Ir a contacto',go:'#contacto'}]};
 if(/(boletin|suscrib|newsletter)/.test(q)) return {a:'Puede suscribirse al boletín «Criterio» desde Publicaciones. La suscripción requiere confirmar su correo y aceptar el aviso de privacidad.',src:'Publicaciones',acts:[{l:'Ir a publicaciones',go:'#publicaciones'}]};
 if(/(ingles|english|idioma)/.test(q)) return {a:'Sí. El despacho atiende en español e inglés y el sitio cuenta con versión en inglés, incluidos los perfiles.',src:'El despacho',acts:[{l:'Ver directorio',go:'#equipo'}]};
 if(/(privacidad|mis datos|conversacion|guardan)/.test(q)) return {a:'Las conversaciones se tratan conforme al Aviso de Privacidad: se usan solo para atender su solicitud y se conservan por un plazo limitado. No comparta información confidencial.',src:'Aviso de privacidad',acts:[{l:'Leer aviso',go:'#privacidad'}]};
 if(/(sector|industria|experiencia)/.test(q)) return {a:'El despacho declara experiencia en energía y minería, infraestructura, alimentos, farmacéutico y ciencias de la vida, manufactura, tecnología e industria editorial.',src:'Experiencia y asuntos relevantes',acts:[{l:'Ver experiencia',go:'#experiencia'}]};
 for(let i=0;i<AREAS.length;i++){if(AREAS[i].k.some(k=>q.includes(k))||q.includes(norm(AREAS[i].s))){const a=AREAS[i];
  if(/(abogado|integran|quien atiende|especialista)/.test(q)) return {a:`El área de <b>${a.t}</b> está integrada por ${a.sb?'el Lic. Sergio Beristain Souza y ':''}abogados especialistas cuyos perfiles se publicarán en el directorio.`,src:'Directorio · '+a.s,acts:[{l:'Ver directorio',go:'#equipo'},{l:'Hablar con el área',form:i,p:1}]};
  return {a:`Corresponde al área de <b>${a.t}</b>: ${a.d.charAt(0).toLowerCase()+a.d.slice(1)} Cubre, entre otros temas: ${a.c.slice(0,4).join(', ').toLowerCase()}.`,src:'Áreas de práctica · '+a.s,acts:AREA_ACT(i)}}}
 if(/(area|areas|practica|servicio|que hacen|materias)/.test(q)) return {a:'El despacho integra ocho áreas: '+AREAS.map(a=>a.t).join('; ')+'.',src:'Áreas de práctica',acts:[{l:'Ver áreas',go:'#areas'}]};
 if(/(historia|despacho|firma|quienes son|trayectoria|anos)/.test(q)) return {a:'Beristain + Asociados es un despacho de abogados con sede en la Ciudad de México y más de 48 años de ejercicio profesional. Presta servicios jurídicos integrales —litigio, materia regulatoria y asuntos corporativos— a empresas nacionales y extranjeras, bajo una política de blindaje legal.',src:'El despacho',acts:[{l:'Historia y filosofía',go:'#despacho'}]};
 return {a:'No encuentro esa información en el contenido publicado del despacho, así que prefiero no suponer. Puedo canalizar su pregunta a un abogado.',acts:[{l:'Canalizar mi pregunta',form:-1,p:1},{l:'Ver áreas de práctica',go:'#areas'}]};
}
function actsHTML(acts){return acts&&acts.length?'<div class="acts-row">'+acts.map((x,i)=>`<button class="${x.p?'p':''}" data-act='${JSON.stringify(x)}'>${x.l}</button>`).join('')+'</div>':''}
function ask(raw){if(busy||!raw.trim())return;$$('.sgs',box).forEach(s=>s.remove());add(raw.replace(/</g,'&lt;'),'bm u');const r=answer(raw);
 const finish=()=>{if(r.end)return endConv();const d=add(r.a+(r.note?`<span class="src"><span class="pend">${r.note}</span></span>`:'')+(r.src?`<span class="src">Fuente: <b>${r.src}</b> · contenido público</span>`:''));if(r.acts)add(actsHTML(r.acts),'acts-row-wrap');if(r.form!==undefined)showForm(r.form)};
 if(SHOT){finish();return}busy=true;const t=add('<i></i><i></i><i></i>','typing'),l=add('Atrio está consultando la información del despacho…','typing-l');
 setTimeout(()=>{t.remove();l.remove();busy=false;finish()},900+Math.min(raw.length*12,700))}
function showForm(ai){const opts=['No estoy seguro',...AREAS.map(a=>a.t)].map((o,j)=>`<option ${j-1===ai?'selected':''}>${o}</option>`).join('');
 const f=add(`<h5>Solicitud de contacto</h5><p>Llega al área indicada. No incluya información confidencial.</p><input name="n" placeholder="Nombre completo"><input name="e" placeholder="Correo electrónico" type="email"><input name="t" placeholder="Teléfono (opcional)"><select name="a">${opts}</select><div class="cons"><i data-cons></i><span>Acepto el <a href="#privacidad"><u>Aviso de Privacidad</u></a>.</span></div><button class="go" data-send>Enviar solicitud</button><p class="err" style="color:var(--vino);font-size:11.5px;margin:8px 0 0;display:none"></p>`,'cform');}
function sendForm(f){const n=f.querySelector('[name=n]').value.trim(),e=f.querySelector('[name=e]').value.trim(),c=f.querySelector('[data-cons]').classList.contains('on'),err=f.querySelector('.err');
 if(!n||!/^\S+@\S+\.\S+$/.test(e)||!c){err.style.display='block';err.textContent='Indique nombre, un correo válido y acepte el aviso de privacidad.';return}
 const area=f.querySelector('[name=a]').value;f.remove();add(`Solicitud de ${n.replace(/</g,'&lt;')} · ${area}`,'bm u');
 const t=add('<i></i><i></i><i></i>','typing');setTimeout(()=>{t.remove();add(`<div class="ok"><svg width="20" height="20"><use href="#i-check"/></svg></div><b>Solicitud enviada</b><p>${area==='No estoy seguro'?'Coordinación del despacho':'El área de '+area} recibirá su solicitud y le contactará en horario de atención.</p><div class="ref">Folio de demostración · el prototipo no envía datos</div>`,'endcard');add('¿Puedo ayudarle en algo más?');add(actsHTML([{l:'Hacer otra pregunta',again:1},{l:'Finalizar conversación',fin:1,p:1}]),'acts-row-wrap')},SHOT?0:900)}
function endConv(){add(`<div class="ok"><svg width="20" height="20"><use href="#i-check"/></svg></div><b>Conversación finalizada</b><p>Gracias por contactar a Beristain + Asociados.</p>`,'endcard');add(actsHTML([{l:'Descargar transcripción',dl:1},{l:'Nueva conversación',reset:1,p:1}]),'acts-row-wrap')}
box.addEventListener('click',e=>{const q=e.target.closest('[data-q]');if(q){q.dataset.q==='Hablar con un abogado'?ask('Necesito hablar con un abogado'):ask(q.dataset.q);return}
 const c=e.target.closest('[data-cons]');if(c){c.classList.toggle('on');return}
 const s=e.target.closest('[data-send]');if(s){e.preventDefault();sendForm(s.closest('.cform'));return}
 const b=e.target.closest('[data-act]');if(!b)return;const x=JSON.parse(b.dataset.act);
 if(x.go){location.hash=x.go;if(innerWidth<760)closeChat()}
 else if(x.area!==undefined){curArea=x.area;location.hash='#areas';showArea(x.area);if(innerWidth<760)closeChat()}
 else if(x.form!==undefined){b.parentElement.remove();showForm(x.form)}
 else if(x.tel){add('Puede llamar al <b>(55) 5202-8384</b> o al <b>(55) 5202-8922</b>.')}
 else if(x.again){b.parentElement.remove();add(`<span class="lbl">Sugerencias</span>`+(SUGG[ctx]||SUGG.inicio).map(q=>`<button data-q="${q}">${q}</button>`).join(''),'sgs')}
 else if(x.fin){b.parentElement.remove();endConv()}
 else if(x.reset){started=false;welcome()}
 else if(x.dl){add('En el sitio publicado, la transcripción se descarga en PDF. (Demostración)')}});
$('#cw-f').addEventListener('submit',e=>{e.preventDefault();const v=$('#cw-in').value;$('#cw-in').value='';ask(v)});
$('[data-close]').addEventListener('click',closeChat);
document.addEventListener('click',e=>{const a=e.target.closest('[data-ask]');if(a){e.preventDefault();openChat(a.dataset.ask);return}
 const o=e.target.closest('[data-atrio]');if(o){e.preventDefault();closeMenu();closeSearch();openChat();}});

/* ------------------------------------------------------------------ BUSCADOR */
const IDX=[...TEAM.map(t=>({g:'Abogados',t:t.f?t.n:'Integrante por confirmar',s:t.f?t.p:t.s,h:t.f?'#perfil':'#equipo',k:t.s})),
 ...AREAS.map((a,i)=>({g:'Áreas de práctica',t:a.t,s:a.l,h:'#areas',area:i,k:a.c.join(' ')+' '+a.k.join(' ')})),
 ...PUBS.map(p=>({g:'Publicaciones',t:p.t,s:p.c+' · '+p.a,h:'#articulo',k:p.a})),
 ...[['El despacho','Historia, filosofía y trayectoria','#despacho'],['Socio director','Sergio Beristain Souza','#socio'],['Organigrama','Estructura del despacho','#organigrama'],['Reconocimientos','Distinciones y participaciones','#reconocimientos'],['Experiencia y asuntos','Fichas por tipo de asunto y sector','#experiencia'],['Contacto y ubicación','Av. Tecamachalco 35 · (55) 5202-8384','#contacto'],['Aviso de privacidad','Tratamiento de datos personales','#privacidad'],['Tarjeta digital','Tarjeta con QR','#tarjeta']].map(x=>({g:'Información institucional',t:x[0],s:x[1],h:x[2],k:''}))];
let sel=0;
function renderSearch(){const q=norm($('#sq').value.trim());let list=q?IDX.filter(i=>norm(i.t+' '+i.s+' '+i.k).includes(q)):IDX.filter((x,i)=>[0,9,10,12,17,20].includes(i));
 if(q){const sc=i=>(norm(i.t).includes(q)?2:0)+(i.t==='Integrante por confirmar'?-1:0);list=list.map((x,k)=>[x,k]).sort((a,b)=>sc(b[0])-sc(a[0])||a[1]-b[1]).map(x=>x[0])}
 const groups={};list.slice(0,14).forEach(i=>(groups[i.g]=groups[i.g]||[]).push(i));let n=0,h='';
 for(const g in groups){h+=`<div class="grp">${q?g:'Sugerencias · '+g}</div>`+groups[g].map(i=>`<a href="${i.h}" ${i.area!==undefined?`data-area="${i.area}"`:''} class="${n++===sel?'f':''}"><span class="t">${g[0]}</span><span>${i.t}<br><small>${i.s}</small></span><span class="arrow" style="color:var(--laton)"></span></a>`).join('')}
 if(q)h+=`<a class="ai ${n===sel?'f':''}" data-ask="${$('#sq').value.replace(/"/g,'')}"><span class="t"><svg width="14" height="14"><use href="#i-atrio"/></svg></span><span>Preguntar a Atrio: «${$('#sq').value.replace(/</g,'&lt;')}»<br><small>Respuesta con base en información pública del despacho</small></span><span></span></a>`;
 if(!list.length&&q)h=`<div class="grp">Sin resultados directos</div>`+h;$('#sres').innerHTML=h}
function openSearch(){document.body.classList.add('search-open');closeMenu();$('#sq').value='';sel=0;renderSearch();setTimeout(()=>$('#sq').focus(),50)}
function closeSearch(){document.body.classList.remove('search-open')}
$('#sq').addEventListener('input',()=>{sel=0;renderSearch()});
$('#sq').addEventListener('keydown',e=>{const items=$$('#sres a');if(e.key=='ArrowDown'){sel=Math.min(sel+1,items.length-1);renderSearch();e.preventDefault()}if(e.key=='ArrowUp'){sel=Math.max(sel-1,0);renderSearch();e.preventDefault()}if(e.key=='Enter'&&items[sel]){items[sel].click()}});
$('#sres').addEventListener('click',e=>{if(e.target.closest('a'))closeSearch()});
$('#search-ov').addEventListener('click',e=>{if(e.target.id=='search-ov'||e.target.closest('[data-sclose]'))closeSearch()});
document.addEventListener('click',e=>{if(e.target.closest('[data-search]')){e.preventDefault();openSearch()}});
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()=='k'){e.preventDefault();openSearch()}if(e.key=='Escape'){closeSearch();closeMenu();closeChat()}});

/* ------------------------------------------------------------------ ÍNDICE COMPLETO */
function closeMenu(){document.body.classList.remove('menu-open')}
document.addEventListener('click',e=>{if(e.target.closest('[data-menu]')){document.body.classList.add('menu-open')}else if(e.target.closest('[data-menu-close]')||e.target.closest('.menu-ov a')){closeMenu()}});

/* ------------------------------------------------------------------ ROUTER, FOLIO, PROGRESO, REVELADO */
const io='IntersectionObserver' in window&&!SHOT?new IntersectionObserver(es=>es.forEach(en=>{if(en.isIntersecting){en.target.classList.add('in');io.unobserve(en.target);count(en.target)}}),{threshold:.12}):null;
function count(el){$$('[data-count]',el).forEach(b=>{const end=+b.dataset.count,sup=b.querySelector('sup');let n=0;const step=()=>{n+=Math.ceil(end/24);if(n>=end)n=end;b.firstChild.nodeValue=n;if(n<end)requestAnimationFrame(step)};if(!SHOT)step()})}
function route(){let h=(location.hash||'#inicio').slice(1);if(!VIEWS.includes(h))h='inicio';const v=V.find(x=>x[0]==h);
 $$('.view').forEach(s=>s.classList.toggle('on',s.id=='v-'+h));document.body.dataset.v=h;
 $$('.nav2 a').forEach(a=>a.classList.toggle('active',a.dataset.nav==v[4]));
 $('#folio').innerHTML=`<b>${v[5]}</b><span>${v[2]}</span>`;
 ctx=CTXMAP[h]||'inicio';$('#fab-hint').textContent={areas:'Pregunte sobre las áreas',equipo:'¿A quién busca?',perfil:'Pregunte por este perfil',publicaciones:'Pregunte por un tema',contacto:'¿Cómo podemos ayudarle?'}[ctx]||'¿En qué podemos orientarle?';
 if(started&&!document.body.classList.contains('chat-open')){started=false}
 if(h=='areas')showArea(curArea);
 if(h=='movil')loadPhones();
 portraits();
 if(io)$$('.view.on .rv:not(.in)').forEach(el=>io.observe(el));else $$('.rv').forEach(el=>el.classList.add('in'));
 document.title=v[2]+' · Beristain + Asociados — Prototipo v2';
 window.scrollTo(0,0);prog()}
function prog(){const d=document.documentElement,m=d.scrollHeight-innerHeight;$('#prog').style.width=(m>0?scrollY/m*100:0)+'%'}
addEventListener('scroll',prog,{passive:true});
addEventListener('hashchange',route);route();

/* Demostración pre-cargada (teléfono «Atrio» de la vista 14) */
if(P.get('chat')=='demo'){const s=SHOT;document.body.classList.add('chat-open');welcome();const prevBusy=busy;
 $$('.sgs',box).forEach(x=>x.remove());add('¿Qué área atiende visitas de verificación sanitaria?','bm u');const r=answer('visitas de verificación sanitaria');add(r.a+`<span class="src">Fuente: <b>${r.src}</b> · contenido público</span>`);add(actsHTML(r.acts),'acts-row-wrap')}
if(P.get('chat')=='open')openChat();
if(P.get('ask'))openChat(P.get('ask'));
})();
